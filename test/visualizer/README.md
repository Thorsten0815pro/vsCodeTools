# Testprojekt fuer die gdb-Pretty-Printer (`gdbinit.py`)

Ein kleines Konsolenprogramm legt von jedem Typ, den `gdbinit.py` ausser den Firmentypen kennt, feste
Beispielwerte an (gefuellt, leer, null, verschachtelt). Ein Skript haelt in gdb an der Marke
`// <<< HALTEPUNKT` an und vergleicht die Anzeige mit den erwarteten Werten. Dasselbe geht in VS Code mit F5.

- **`src/main.cpp`**: ohne Qt. std (libstdc++), boost, Zeiger, Referenzen, Typedefs, Smart Pointer, dynamischer Typ.
- **`src/qt_main.cpp`**: optional, nur wenn Qt5 gefunden wird. Ohne Qt5 laeuft alles andere unveraendert.
- Firmentypen (`RS...`) sind nicht dabei, nur Attrappen fuer zwei Printer (Einheiten, Kante) mit den Feldern, die
  `gdbinit.py` selbst nennt.

## In die VM bringen

Der gemeinsame VirtualBox-Ordner eignet sich nicht zum Bauen. Ordner ins Home kopieren und dort arbeiten:

```
cp -r /media/sf_Arbeit ~/Arbeit
cd ~/Arbeit/test/visualizer
```

Nichts braucht Ausfuehrungsrechte: Skripte immer mit `bash ...` aufrufen. `gdbinit.py` wird relativ zum
Projekt geladen (`../../gdbinit.py`), getestet wird also die Datei in der Kopie.

## Einrichten (einmal)

```
bash einrichten.sh              # clang, gdb, cmake, ninja, mold, boost-Header, libstdc++-Printer, VS Code + Erweiterungen
bash einrichten.sh --mit-qt     # dasselbe plus Qt5 (optional)
```

Das Skript fragt einmal nach dem sudo-Passwort und kann wiederholt werden.

## Pruefen ohne VS Code

```
bash pruefen.sh                 # bauen (Preset linux-debug) und alle Faelle pruefen; Exitcode 0 = gruen
bash pruefen.sh -f vektor       # nur Faelle, deren Variable auf den Regex passt
bash pruefen.sh -n              # nicht neu bauen
bash pruefen.sh -v              # auch gelungene Faelle mit ihrer Ausgabe zeigen
bash pruefen.sh -i              # gdb interaktiv am Haltepunkt (mit -q: Qt-Programm); dort z. B. print v_gefuellt
bash pruefen.sh -h              # alle Optionen
```

Bei einer Abweichung steht je Fall die Variable, der erwartete und der tatsaechliche Wert, die Abweichung
und die Ursache: der zustaendige Printer und, falls er eine Ausnahme abgefangen hat (`<Fehler: ...>`),
der vollstaendige Python-Traceback. Tracebacks aus `gdbinit.py` selbst (gdb mit `python print-stack full`)
erscheinen im Abschnitt "gdb-Ausgabe". Die ganze gdb-Ausgabe liegt in `build/pruefen_<programm>.log`.

## Debuggen in VS Code

```
code --new-window --force-user-env .
```

Dann **F5** (Konfiguration "visualizer (std, boost) mit gdbinit.py"): baut per Preset, startet gdb mit
`gdbinit.py` und haelt an der Marke in `main()`. Die Variablen stehen im Fenster "Variablen"; im
Debug-Konsolen-Fenster zeigt `-exec print v_gefuellt` die Ausgabe wie in gdb. Laedt der Haltepunkt nicht
(Meldung in der Debug-Konsole), in `main.cpp` auf die Zeile mit der Marke selbst einen Haltepunkt setzen.

clangd ist der Sprachserver (`.vscode/settings.json`, `--pch-storage=memory`), cpptools-IntelliSense ist aus.

## Neuen Testfall hinzufuegen

1. In `src/main.cpp` (oder `src/qt_main.cpp`) eine Variable **in `main()` vor der Marke** anlegen, mit festem Wert.
2. In `faelle.py` (bzw. `faelle_qt.py`) einen Eintrag in `FAELLE` ergaenzen:

   ```python
   ('v_neu', r'^std::vector of length 2, capacity 2 = \{"a", "b"\}$'),
   ```

   Die Erwartung ist ein regulaerer Ausdruck (`re.search`), eine Liste davon (alle muessen passen) oder
   eine Funktion `text -> True/False/Fehlertext`. Ein drittes Element setzt Optionen aus `gdbinit.py` fuer diesen
   Fall, z. B. `{'printaddr': True}`. Details stehen oben in `faelle.py`. Was sich nicht sicher
   herleiten laesst (Adressen, Kapazitaeten, Reihenfolge in Hash-Containern), locker pruefen.
   Dauert die Anzeige laenger als 5 s, ist der Fall auch bei richtigem Wert rot.
3. `bash pruefen.sh -f v_neu`. Den Haltepunkt braucht man nicht anzufassen, er sucht die Marke selbst.

## Dateien

| Datei | Zweck |
|---|---|
| `einrichten.sh` | Pakete, VS Code, Erweiterungen (openSUSE Tumbleweed) |
| `pruefen.sh`, `pruefen_gdb.py` | Bauen und Pruefen in gdb (Batch), Auswertung und Fehlerbericht |
| `faelle.py`, `faelle_qt.py` | Variable und erwartete Anzeige |
| `haltepunkt.py` | setzt den Haltepunkt auf die Marke (F5 und `pruefen.sh`) |
| `CMakeLists.txt`, `CMakePresets.json` | Preset `linux-debug`: clang++, Ninja, mold, `-O0 -g` |
| `.vscode/` | `launch.json` (cppdbg/gdb, laedt `gdbinit.py`), `tasks.json`, `settings.json` |

## Stand der letzten Laeufe

Nur unter Windows gelaufen (gdb 11.2; gcc 11.2, gcc 13.1 und clang 17 mit libstdc++; boost 1.74, 1.83 und 1.88;
Qt 5.15.2; dazu die Printer aus dem openSUSE-Paket der libstdc++ 16), nicht auf der Ziel-VM: alle Faelle gruen.

Die beiden Fehler aus den ersten Laeufen (`QPointer` auf ein lebendes `QObject` zeigte `<expired>`, `gdb.LazyString`
fehlt in gdb vor Version 16) und die danach gefundenen sind in `gdbinit.py` behoben; was sich mit einem festen Wert zeigen laesst, hat hier
einen Fall.
