# Übergabe an Claude in der VM

Stand: 2026-12-03. Antworten bitte auf Deutsch, kurz und mit fertigen Befehlen.

## Ziel

`gdbinit.py` (gdb-Pretty-Printer für std, boost, Qt) soll in dieser VM genauso laufen wie auf dem
Arbeits-PC, damit Fehler hier gefunden und behoben werden können. Entscheidend ist die Anzeige in
VS Code (cpptools/cppdbg mit gdb). Qt ist Nebensache. Gebaut wird alles lokal, ohne icecc.

## Regeln

- Nichts committen und nichts hochladen. Das GitHub-Repo ist öffentlich, das Testprojekt bleibt lokal.
- Die RailSys-Printer in `gdbinit.py` (firmeneigene Typen) nicht ändern, darum kümmert sich der Nutzer.
- Gearbeitet wird in der Kopie `~/Arbeit`, nicht direkt in `/media/sf_Arbeit` (das ist der echte
  Ordner auf dem Windows-PC).
- Erst nachstellen, dann beheben. Für jeden behobenen Fehler einen Testfall ergänzen (siehe `README.md`).
  Bestehende Erwartungen nicht aufweichen, nur damit der Lauf grün wird.
- Befehle mit `sudo` startet der Nutzer selbst in einer eigenen Konsole.

## Was schon erledigt ist

- `gdbinit.py` wurde unter Windows durchgesehen und korrigiert (Smart Pointer, zyklische Objekte,
  große Hash-Container, `boost::optional<T&>`, `gdb.LazyString`, `QPointer`, `QList` und mehr).
  Neu ist die Option `maxstructs` (300).
- Testläufe unter Windows mit gdb 11.2: std/boost 95 von 95, Qt 5.15.2 68 von 68.

- In dieser VM: `einrichten.sh` ist gelaufen, `pruefen.sh` zeigt 95 von 95 grün (gdb 16.3, clang 23.1.6,
  libstdc++ 16, boost 1.92), ohne Qt.
- F5 in VS Code hält an der Zeile `<<< HALTEPUNKT` und zeigt die Werte. Die rote Meldung „Exception has
  occurred. Hit breakpoint 1“ ist normal: Den Haltepunkt setzt `haltepunkt.py`, nicht VS Code.

## Vorgehen bei einem neuen Fehler

1. Den Typ als Variable in `src/main.cpp` und als Zeile in `faelle.py` nachstellen (siehe `README.md`).
2. `bash pruefen.sh` ausführen und klären, ob es an `gdbinit.py`, an der Erwartung oder an einem Printer
   von libstdc++ liegt.
3. `gdbinit.py` beheben, danach den ganzen Lauf wiederholen und in VS Code mit F5 ansehen.
4. Ist alles grün, die Datei zurückgeben: `cp ~/Arbeit/gdbinit.py /media/sf_Arbeit/`

## Fallstricke

- Die Dateien kommen aus Windows. `gdbinit.py` hat dort CRLF-Zeilenenden, im Git aber LF. Änderungen
  deshalb mit `git diff --ignore-space-at-eol` ansehen und die Zeilenenden nicht nebenbei umstellen.
- Bekannte Grenze: Mit gdb 11 bis 13 dauert das Aufklappen eines Vektors aus 300 zyklisch verbundenen
  Objekten in VS Code noch etwa 15 bis 25 s.
- Die gdb-Version auf dem Arbeits-PC ist noch unbekannt. Korrekturen müssen deshalb auch mit älteren
  gdb-Versionen laufen.
