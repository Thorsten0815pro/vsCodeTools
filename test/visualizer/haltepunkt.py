"""Setzt einen Haltepunkt auf die Zeile mit der Marke HALTEPUNKT in main().

Wird von launch.json (F5) und pruefen.sh per `source` geladen. Die Zeile ist die
einzige ihrer Datei mit der Marke  // <<< HALTEPUNKT.

- Programm schon geladen (pruefen.sh): die Datei wird ueber das Symbol main gefunden.
- Programm noch nicht geladen (cpptools fuehrt die setupCommands vorher aus): vorgemerkte
  Haltepunkte fuer alle Dateien in src/ mit der Marke. gdb setzt beim Laden den passenden,
  die uebrigen bleiben ohne Wirkung.

Wer lieber selbst einen Haltepunkt setzt, kann den Aufruf in launch.json weglassen."""

import glob
import os
import re

import gdb

MARKE = re.compile(r'//\s*<<<\s*HALTEPUNKT\s*$')


def zeile_mit_marke(quelle):
    """Nummer der markierten Zeile oder None."""
    with open(quelle, encoding='utf-8') as f:
        for nummer, zeile in enumerate(f, 1):
            if MARKE.search(zeile.rstrip()):
                return nummer
    return None


def haltepunkt_setzen():
    symbol = gdb.lookup_global_symbol('main') if gdb.objfiles() else None
    if symbol is not None and symbol.symtab is not None:
        quelle = symbol.symtab.fullname()
        nummer = zeile_mit_marke(quelle)
        if nummer is None:
            raise gdb.GdbError(f'haltepunkt.py: keine Zeile mit der Marke HALTEPUNKT in {quelle}')
        gdb.execute(f'break {quelle}:{nummer}')
        return
    if gdb.objfiles():
        raise gdb.GdbError('haltepunkt.py: Symbol main nicht gefunden (ohne Debuginfos gebaut?)')

    ordner = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')
    gefunden = False
    for quelle in sorted(glob.glob(os.path.join(ordner, '*.cpp'))):
        nummer = zeile_mit_marke(quelle)
        if nummer is not None:
            # gdb.Breakpoint merkt unbekannte Stellen ohne Rueckfrage vor
            gdb.Breakpoint(f'{quelle}:{nummer}')
            gefunden = True
    if not gefunden:
        raise gdb.GdbError(f'haltepunkt.py: keine Zeile mit der Marke HALTEPUNKT in {ordner}')


haltepunkt_setzen()
