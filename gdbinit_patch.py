"""Nachrüstung für ~/gdbinit.py: robuste Pretty-Printer für VS Code (cpptools).

Laden NACH gdbinit.py, z. B. in ~/.gdbinit:

    source ~/gdbinit.py
    source ~/gdbinit_patch.py

Was das Modul tut (alles im Namensraum von __main__, in dem gdb die
Python-Skripte ausführt):

1. Alle Printer-Klassen aus gdbinit.py bekommen abgesicherte to_string() und
   children(). Eine Exception führt nicht mehr dazu, dass cpptools alle
   restlichen Kinder verwirft; children() ist durch maxchildren begrenzt.
2. deref_printers wird durch eine abgesicherte Fassung ersetzt (gleicher Name,
   gleiche Position, Zustand enabled/disabled bleibt erhalten).
3. pp() wird ersetzt: kein "None" mehr, Tiefensperre über maxdepth.
4. Optional: RailSys-Printer ohne children() zeigen die Rohfelder als Kinder.

Nicht abgedeckt (braucht den Originalcode, siehe Bug-Liste der Übergabe):
KnotenPrinter.print_name/print_id, DezimalZeitPrinter/UnitPrinter (>=),
QStringPrinter (errors='replace'), LongFlags/BoolArray (sizeof),
exit(1) -> RuntimeError, while True in KantenBelegungPrinter.print_zeiten.
"""

import functools

import __main__

import gdb

_ns = vars(__main__)

# Altes deref_printers merken, bevor es (bei gemeinsamem Namensraum) durch
# die Definition weiter unten überschrieben wird.
_old_deref = _ns.get('deref_printers')

# Rohfelder als Kinder für RailSys-Printer ohne children() (Punkt 4).
rohfelder = True


# ---------------------------------------------------------------------------
# Optionen: deref, maxdepth, maxchildren (werden zur Laufzeit gelesen)
# ---------------------------------------------------------------------------

def _opt_int(name, default):
    v = _ns.get(name)
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
        _ns[name] = default
        return default
    return v


_opt_int('maxchildren', 1000)
_opt_int('maxdepth', 10)
if 'deref' not in _ns:
    _ns['deref'] = True


def _maxchildren():
    return _opt_int('maxchildren', 1000)


def _maxdepth():
    return _opt_int('maxdepth', 10)


# ---------------------------------------------------------------------------
# 1. Absicherung der Printer-Methoden
# ---------------------------------------------------------------------------

def _safe_to_string(fn):
    @functools.wraps(fn)
    def wrapper(self):
        try:
            return fn(self)
        except Exception as e:
            return f'<printer error: {e}>'
    wrapper._rs_safe = True
    return wrapper


def _safe_children(fn):
    @functools.wraps(fn)
    def wrapper(self):
        limit = _maxchildren()
        try:
            for i, child in enumerate(fn(self)):
                if i >= limit:
                    return
                yield child
        except Exception:
            return
    wrapper._rs_safe = True
    return wrapper


def trace_class(cls):
    """Printer-Methoden gegen Exceptions absichern (idempotent)."""
    for name in ('to_string', 'children'):
        attr = cls.__dict__.get(name)
        if attr is None or not callable(attr) or getattr(attr, '_rs_safe', False):
            continue
        if name == 'to_string':
            setattr(cls, name, _safe_to_string(attr))
        else:
            setattr(cls, name, _safe_children(attr))
    return cls


def _harden_all_classes():
    count = 0
    for obj in list(_ns.values()):
        if not isinstance(obj, type) or obj.__module__ != '__main__':
            continue
        if 'to_string' in obj.__dict__ or 'children' in obj.__dict__:
            trace_class(obj)
            count += 1
    return count


# ---------------------------------------------------------------------------
# 2. Ersatz für DynamicPtrPrinter + deref_printers
# ---------------------------------------------------------------------------

def struct_children(obj):
    """Member (inkl. Basisklassen) eines Objekts als Kinder liefern."""
    try:
        fields = obj.type.strip_typedefs().fields()
    except (gdb.error, TypeError):
        return
    for f in fields:
        if not hasattr(f, 'bitpos'):          # statische Member überspringen
            continue
        try:
            if f.is_base_class:
                yield f.name, obj.cast(f.type)
            else:
                yield f.name or '<anon>', obj[f]
        except gdb.error:
            continue


@trace_class
class ObjectPrinter:
    """Objekt hinter Pointer/Referenz mit echtem Typ anzeigen."""
    def __init__(self, obj: gdb.Value):
        self.obj = obj

    def to_string(self):
        addr = self.obj.address
        if addr is None:
            return f'({self.obj.type})'
        return f'({self.obj.type}) @{int(addr):#x}'

    def children(self):
        return struct_children(self.obj)


class SafePrinter:
    """Kapselt einen Printer und fängt alle Exceptions ab."""
    def __init__(self, inner):
        self.inner = inner
        if hasattr(inner, 'children'):
            self.children = self._children
        if hasattr(inner, 'display_hint'):
            self.display_hint = inner.display_hint

    def to_string(self):
        try:
            return self.inner.to_string()
        except Exception as e:
            return f'<printer error: {e}>'

    def _children(self):
        limit = _maxchildren()
        try:
            for i, c in enumerate(self.inner.children()):
                if i >= limit:
                    return
                yield c
        except Exception:
            return


def _deref_target(target: gdb.Value):
    try:
        dyn = target.dynamic_type
        if dyn.strip_typedefs().unqualified() != target.type.strip_typedefs().unqualified():
            target = target.cast(dyn)
    except gdb.error:
        pass
    printer = gdb.default_visualizer(target)
    if printer is not None:
        return printer
    if target.type.strip_typedefs().code == gdb.TYPE_CODE_STRUCT:
        return ObjectPrinter(target)
    return None


_SMART_PTRS = (('std::shared_ptr<', 'dereference_shared_ptr'),
               ('std::unique_ptr<', 'dereference_unique_ptr'),
               ('std::weak_ptr<', 'dereference_weak_ptr'))


def _deref_impl(val: gdb.Value):
    code = val.type.code
    if code == gdb.TYPE_CODE_PTR:
        if int(val) == 0:
            return None
        if val.type.target().strip_typedefs().code == gdb.TYPE_CODE_VOID:
            return None
        return _deref_target(val.dereference())
    if code in (gdb.TYPE_CODE_REF, gdb.TYPE_CODE_RVALUE_REF):
        return _deref_target(val.referenced_value())
    if code == gdb.TYPE_CODE_TYPEDEF:
        return gdb.default_visualizer(val.cast(val.type.strip_typedefs()))
    t = str(val.type)
    for prefix, fn_name in _SMART_PTRS:
        if t.startswith(prefix):
            fn = _ns.get(fn_name)           # Helfer aus gdbinit.py
            if fn is None:
                return None
            ptr = fn(val)
            if ptr is None or int(ptr) == 0:
                return None
            return _deref_target(ptr.dereference())
    return None


def deref_printers(val: gdb.Value):
    """Auto dereference pointers, references and typedefs."""
    if not _ns.get('deref', True):
        return None
    try:
        p = _deref_impl(val)
        return SafePrinter(p) if p is not None else None
    except Exception:
        return None


def _is_old_deref(p):
    return ((_old_deref is not None and p is _old_deref)
            or getattr(p, '__name__', None) == 'deref_printers'
            or getattr(p, 'name', None) == 'deref_printers')


def _install_deref():
    printers = gdb.pretty_printers
    for i, p in enumerate(printers):
        if p is deref_printers:
            return 'schon aktiv'
        if _is_old_deref(p):
            deref_printers.enabled = getattr(p, 'enabled', True)
            printers[i] = deref_printers
            _ns['deref_printers'] = deref_printers
            return 'ersetzt'
    printers.insert(0, deref_printers)
    _ns['deref_printers'] = deref_printers
    return 'neu eingefügt'


# ---------------------------------------------------------------------------
# 3. pp() mit Tiefensperre
# ---------------------------------------------------------------------------

_pp_depth = 0


def pp(val: gdb.Value) -> str:
    global _pp_depth
    if _pp_depth >= _maxdepth():
        return '…'
    _pp_depth += 1
    try:
        v = gdb.default_visualizer(val)
        if v is None:
            return str(val)
        s = v.to_string()
        return str(s.value()) if isinstance(s, gdb.LazyString) else str(s)
    except (gdb.error, gdb.MemoryError) as e:
        return f'<{e}>'
    finally:
        _pp_depth -= 1


# ---------------------------------------------------------------------------
# 4. Rohfelder für RailSys-Printer ohne children()
# ---------------------------------------------------------------------------

def _raw_children(self):
    val = getattr(self, 'val', None)
    if val is None:
        return iter(())
    return struct_children(val)


def _all_printer_lists():
    yield gdb.pretty_printers
    try:
        yield gdb.current_progspace().pretty_printers
    except Exception:
        pass
    for objfile in gdb.objfiles():
        yield objfile.pretty_printers


def _add_raw_children():
    count = 0
    for printers in _all_printer_lists():
        for p in printers:
            if getattr(p, 'name', None) != 'RailSys':
                continue
            for sp in getattr(p, 'subprinters', None) or ():
                cls = getattr(sp, 'gen_printer', None)
                if isinstance(cls, type) and not hasattr(cls, 'children'):
                    cls.children = _safe_children(_raw_children)
                    count += 1
    return count


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------

def _install():
    _ns['trace_class'] = trace_class
    _ns['struct_children'] = struct_children
    _ns['ObjectPrinter'] = ObjectPrinter
    _ns['SafePrinter'] = SafePrinter
    _ns['pp'] = pp
    n_cls = _harden_all_classes()
    status = _install_deref()
    n_raw = _add_raw_children() if rohfelder else 0
    print(f'gdbinit_patch: {n_cls} Printer-Klassen abgesichert, '
          f'deref_printers {status}, {n_raw} RailSys-Printer mit Rohfeldern, '
          f'maxchildren={_maxchildren()}, maxdepth={_maxdepth()}')


_install()
