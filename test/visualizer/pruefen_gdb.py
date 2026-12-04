"""Prueft die Pretty-Printer am Haltepunkt. Wird von pruefen.sh in gdb ausgefuehrt.

Umgebungsvariablen (von pruefen.sh gesetzt):
  PRUEFEN_FAELLE    Pfad der Datei mit der Liste FAELLE (z. B. faelle.py)
  PRUEFEN_FILTER    optional: nur Faelle, deren Variable auf diesen regulaeren Ausdruck passt
  PRUEFEN_AUSFUEHRLICH  optional: 1 = auch erfolgreiche Faelle zeigen

Alle Zeilen dieses Skripts beginnen mit '@@ ', damit pruefen.sh sie von der
uebrigen gdb-Ausgabe trennen kann. Ende mit `quit`: 0 = alles gut, 1 = Abweichung,
2 = Programm nicht am Haltepunkt."""

import itertools
import os
import re
import sys
import time
import traceback

import __main__
import gdb

PRAEFIX = '@@ '
MAX_SEKUNDEN = 5  # laenger darf die Anzeige eines Werts nicht dauern


def melde(text):
    print(PRAEFIX + text.replace('\n', '\n' + PRAEFIX))
    sys.stdout.flush()


def einruecken(text, spalten=14):
    return text.replace('\n', '\n' + ' ' * spalten)


def regeln(erwartet):
    """Die Erwartung als Liste (Regex-Strings oder Funktionen)."""
    if isinstance(erwartet, (str, bytes)) or callable(erwartet):
        return [erwartet]
    return list(erwartet)


def beschreibung(erwartet):
    teile = []
    for regel in regeln(erwartet):
        if callable(regel):
            teile.append('Bedingung: ' + (regel.__doc__ or regel.__name__).strip())
        else:
            teile.append('Regex ' + regel)
    return '\n'.join(teile)


def abweichung(text, erwartet):
    """None, wenn die Ausgabe zur Erwartung passt, sonst die Beschreibung der Abweichung."""
    probleme = []
    if '<Fehler' in text and not any(isinstance(r, str) and '<Fehler' in r for r in regeln(erwartet)):
        probleme.append('Ausgabe enthaelt <Fehler: ...> (ein Printer hat eine Ausnahme abgefangen)')
    for regel in regeln(erwartet):
        if callable(regel):
            ergebnis = regel(text)
            if ergebnis is not True:
                probleme.append('Bedingung nicht erfuellt: ' + (regel.__doc__ or regel.__name__).strip()
                                + (f' ({ergebnis})' if isinstance(ergebnis, str) else ''))
        elif not re.search(regel, text):
            probleme.append(f'Regex passt nicht: {regel}')
    return '\n'.join(probleme) if probleme else None


def ursache(ausdruck):
    """Welcher Printer zustaendig ist und, falls er eine Ausnahme abfaengt, deren Traceback.

    gdbinit.py verpackt to_string()/children() so, dass sie nie werfen (functools.wraps,
    das Original steht in __wrapped__). Hier wird das Original direkt aufgerufen."""
    zeilen = []
    try:
        wert = gdb.parse_and_eval(ausdruck)
        zeilen.append(f'Typ: {wert.type}')
        printer = gdb.default_visualizer(wert)
        if printer is None:
            zeilen.append('Kein Pretty-Printer zustaendig (gdb zeigt den Wert nativ).')
            return '\n'.join(zeilen)
        klasse = type(printer)
        zeilen.append(f'Printer: {klasse.__module__}.{klasse.__qualname__}')
        for methode in ('to_string', 'children'):
            roh = getattr(getattr(klasse, methode, None), '__wrapped__', None)
            if roh is None:
                continue
            try:
                ergebnis = roh(printer)
                if methode == 'children':
                    list(itertools.islice(ergebnis, 200))
            except Exception:
                zeilen.append(f'Traceback aus {methode}():')
                zeilen.append(traceback.format_exc().rstrip())
    except Exception:
        zeilen.append('Diagnose selbst fehlgeschlagen:')
        zeilen.append(traceback.format_exc().rstrip())
    return '\n'.join(zeilen)


def lade_faelle(pfad):
    namensraum = {'__file__': pfad}
    with open(pfad, encoding='utf-8') as f:
        exec(compile(f.read(), pfad, 'exec'), namensraum)
    return namensraum['FAELLE']


def zeige(ausdruck, optionen):
    """Ausgabe von `output <ausdruck>` und Dauer; optionen: Variablen aus gdbinit.py, nur solange gesetzt."""
    vorher = {name: getattr(__main__, name) for name in optionen}
    vars(__main__).update(optionen)
    start = time.monotonic()
    try:
        # output: wie print, aber ohne "$1 = " und Zeilenumbruch; nutzt die Pretty-Printer
        return gdb.execute(f'output {ausdruck}', to_string=True), time.monotonic() - start
    finally:
        vars(__main__).update(vorher)


def main():
    pfad = os.environ['PRUEFEN_FAELLE']
    filter_re = os.environ.get('PRUEFEN_FILTER') or None
    ausfuehrlich = os.environ.get('PRUEFEN_AUSFUEHRLICH') == '1'

    try:
        frame = gdb.selected_frame()
        if frame.name() != 'main':
            raise gdb.error(f'Frame ist {frame.name()}, nicht main')
    except gdb.error as e:
        melde(f'FEHLER Programm steht nicht am Haltepunkt in main: {e}')
        gdb.execute('quit 2')
        return

    faelle = lade_faelle(pfad)
    melde(f'{len(faelle)} Faelle aus {os.path.basename(pfad)}')
    ok = 0
    fehler = 0
    for fall in faelle:
        ausdruck, erwartet = fall[0], fall[1]
        optionen = fall[2] if len(fall) > 2 else {}
        name = ausdruck + ''.join(f' ({o} = {w})' for o, w in optionen.items())
        if filter_re and not re.search(filter_re, ausdruck):
            continue
        try:
            text, dauer = zeige(ausdruck, optionen)
        except gdb.error as e:
            text = f'<gdb-Fehler: {e}>'
            problem = f'gdb konnte den Ausdruck nicht auswerten: {e}'
            diagnose = 'Tippfehler im Variablennamen? Gibt es die Variable in main()?'
        else:
            problem = abweichung(text, erwartet)
            if dauer > MAX_SEKUNDEN:
                problem = (problem + '\n' if problem else '') + f'Anzeige dauert {dauer:.1f} s'
            diagnose = None
        if problem is None:
            ok += 1
            if ausfuehrlich:
                melde(f'ok      {name}\n        {einruecken(text, 8)}')
            continue
        fehler += 1
        melde(f'FEHLER  {name}\n'
              f'  erwartet:     {einruecken(beschreibung(erwartet), 16)}\n'
              f'  tatsaechlich: {einruecken(text, 16)}\n'
              f'  Abweichung:   {einruecken(problem, 16)}\n'
              f'  Ursache:      {einruecken(diagnose or ursache(ausdruck), 16)}')
    melde(f'ERGEBNIS {ok} ok, {fehler} Fehler')
    gdb.execute('quit 1' if fehler else 'quit 0')


main()
