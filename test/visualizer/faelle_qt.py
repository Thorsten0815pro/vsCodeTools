"""Testfaelle fuer src/qt_main.cpp (optional, nur Qt5). Format wie in faelle.py.

Die Erwartungen sind aus dem Printer-Code in gdbinit.py hergeleitet."""

HEX = r'0x[0-9a-f]+'

FAELLE = [
    # ---- QString, QByteArray ----
    ('q_string', r'^"Hallo Qt"$'),
    ('q_string_leer', r'^""$'),
    ('q_string_lang', r'^"(0123456789){8}\[\.\.\.\]"$'),  # auf maxstrlen = 80 gekuerzt
    ('q_bytes', r'^"Bytes"$'),
    ('q_bytes_leer', r'^""$'),
    ('q_string_halb', r'^"(0123456789){7}012345678\[\.\.\.\]"$'),  # ohne das angeschnittene Zeichen
    ('q_bytes_halb', r'^"(0123456789){7}012345678\[\.\.\.\]"$'),
    ('q_string_kaputt', r'^"<Fehler: invalid size -5>"$'),
    ('q_bytes_kaputt', r'^"<Fehler: invalid size -5>"$'),

    # ---- Datum und Zeit ----
    ('q_datum', r'^15\.03\.2024$'),
    ('q_datum_null', r'^<invalid date>$'),
    ('q_zeit', r'^13:45:30\.250$'),
    ('q_zeit_null', r'^<invalid time>$'),
    ('q_datumzeit', r'^15\.03\.2024/13:45:30\.250$'),
    ('q_datumzeit_zone', r'^15\.03\.2024/13:45:30\.250$'),
    ('q_datumzeit_zone_null', r'^<invalid datetime>$'),
    ('q_datumzeit_1960', r'^06\.05\.1960/07:08:09\.010$'),
    ('q_datum_vor_chr', r'^15\.03\.-0?44$'),
    ('q_zeit_25h', r'^<invalid time>$'),

    # ---- Container ----
    ('q_liste', r'^QList with 3 elements = \{1, 2, 3\}$'),
    ('q_liste_leer', r'^QList with 0 elements$'),
    ('q_liste_verschachtelt',
     r'^QList with 2 elements = \{QList with 2 elements = \{1, 2\}, QList with 1 elements = \{3\}\}$'),
    ('q_stringliste', r'^QList with 2 elements = \{"eins", "zwei"\}$'),
    ('q_liste_enum', r'^QList with 2 elements = \{Farbe::Gruen, Farbe::Blau\}$'),
    ('q_liste_struct', r'^QList with 2 elements = \{\{x = 1, y = 2\}, \{x = 3, y = 4\}\}$'),
    ('q_liste_paar', r'^QList with 2 elements = \{\{first = 1, second = 2\}, \{first = 3, second = 4\}\}$'),
    ('q_liste_map', r'^QList with 2 elements = \{QMap with 1 elements = \{\[1\] = 2\}, QMap with 0 elements\}$'),
    ('q_liste_hash', r'^QList with 1 elements = \{QHash with 1 elements = \{\[1\] = 2\}\}$'),
    ('q_liste_char', r"^QList with 2 elements = \{97 'a', 98 'b'\}$"),
    ('q_liste_double', r'^QList with 2 elements = \{1\.5, 2\.5\}$'),
    ('q_liste_datum', r'^QList with 1 elements = \{15\.03\.2024\}$'),
    ('q_liste_datumzeit', r'^QList with 1 elements = \{15\.03\.2024/13:45:30\.250\}$'),
    ('q_liste_vektor', r'^QList with 1 elements = \{QVector with 2 elements = \{1, 2\}\}$'),
    ('q_liste_qpaar', [r'^QList with 1 elements = \{\(1, 2\)', r'first = 1', r'second = 2']),
    ('q_vektor', r'^QVector with 3 elements = \{10, 20, 30\}$'),
    ('q_vektor_leer', r'^QVector with 0 elements$'),
    ('q_paar', [r'^\(1, eins\)', r'first = 1', r'second = "eins"']),
    ('q_paar_std', [r'^\(1, "?eins"?\)', r'second = "eins"']),
    ('q_paar_ansicht', [r'^\(1, "?eins"?\)', r'second = "eins"']),
    ('q_paar_ansicht_leer', [r'^\(1, ("")?\)', r'second = ""']),
    ('q_map', r'^QMap with 2 elements = \{\[1\] = "eins", \[2\] = "zwei"\}$'),
    ('q_map_leer', r'^QMap with 0 elements$'),
    ('q_map_verschachtelt', r'^QMap with 1 elements = \{\["a"\] = QList with 2 elements = \{"x", "y"\}\}$'),
    ('q_hash', [r'^QHash with 2 elements = \{', r'\[1\] = "eins"', r'\[2\] = "zwei"']),  # Reihenfolge unbestimmt
    ('q_hash_leer', r'^QHash with 0 elements$'),
    ('q_hash_weit', r'^QHash with 1 elements = \{\[5\] = 6\}$'),
    ('q_set', [r'^QSet with 3 elements = \{', r'\b1\b', r'\b2\b', r'\b3\b']),

    # ---- QVariant ----
    ('q_var_leer', r'^<invalid QVariant>$'),
    ('q_var_int', r'^\(int\) 42'),
    ('q_var_string', r'^\(QString\) text'),
    ('q_var_double', r'^\(double\) 2\.5'),
    ('q_var_bool', r'^\(bool\) true'),
    ('q_var_datum', r'^\(QDate\) 15\.03\.2024'),
    ('q_var_liste', r'^QList with 3 elements = \{\(int\) 1.*\(QString\) zwei.*\(double\) 3\.5'),

    # ---- Smart Pointer (Ziel mit Printer: der Wert selbst) ----
    ('q_shared', r'^"Zeiger"$'),
    ('q_shared_null', r'^QSharedPointer <null>$'),
    ('q_shared_int', r'^QSharedPointer ' + HEX + r' \(strong 1, weak 1\)'),
    ('q_shared_int', r'^QSharedPointer ' + HEX + r' \(strong 1, weak 1\)', {'maxdepth': 1}),
    ('q_weak', r'^"Zeiger"$'),
    ('q_weak_null', r'^QWeakPointer <null>$'),
    ('q_scoped', r'^"scoped"$'),
    ('q_pointer', r'^QPointer ' + HEX),
    # der QWeakPointer darin: Objekt lebt, gehoert aber keinem QSharedPointer (strongref -1)
    ('q_pointer.wp', r'^QWeakPointer ' + HEX + r' \(strong none, weak \d+\)'),
    ('q_pointer_null', r'^QPointer <null>'),
    ('q_pointer_abgelaufen', r'^QPointer <expired>'),

    # ---- gewoehnlicher Zeiger auf einen Qt-Typ ----
    ('q_zeiger', r'^"Hallo Qt"$'),
    ('q_zeiger_null', r'\) 0x0$'),
    ('q_zeiger_liste', r'^QList with 3 elements = \{1, 2, 3\}$'),
]
