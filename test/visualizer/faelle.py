"""Testfaelle fuer src/main.cpp (std, boost, Zeiger/Referenzen).

Jeder Eintrag in FAELLE:   (Ausdruck, Erwartung)   oder   (Ausdruck, Erwartung, Optionen)

  Ausdruck   Variable (oder beliebiger gdb-Ausdruck, z. B. '*zeiger_string') am Haltepunkt.
             Geprueft wird die Ausgabe des gdb-Befehls `output <Ausdruck>`, also so, wie
             gdb den Wert mit den Pretty-Printern zeigt (ohne "$1 = ").
  Erwartung  - ein regulaerer Ausdruck (re.search; mit ^ und $ auf die ganze Ausgabe festlegen), oder
             - eine Liste davon: alle muessen passen, oder
             - eine Funktion text -> True (passt) oder False/Fehlertext.
  Optionen   dict mit Optionen aus gdbinit.py, die nur fuer diesen Fall gelten, z. B. {'printaddr': True}.

Eine Ausgabe mit <Fehler: ...> (ein Printer hat eine Ausnahme abgefangen) gilt immer als
Abweichung, ausser die Erwartung nennt <Fehler ausdruecklich.

Reihenfolge, Adressen und Kapazitaeten, die sich nicht herleiten lassen, bewusst locker pruefen.
"""

import gdb

HEX = r'0x[0-9a-f]+'


def genau_50_paare(text):
    """genau 50 Schluessel/Wert-Paare (maxchildren = 50) bei 60 Eintraegen"""
    n = text.count('] = ')
    return n == 50 or f'{n} Paare'


def adresse_von_mehrfach(text):
    """(Mehrfach *) mit der Adresse des ganzen Objekts, nicht der des Basisteils"""
    adresse = hex(int(gdb.parse_and_eval('&mehrfach')))
    return text.startswith(f'(Mehrfach *) {adresse} = ') or f'&mehrfach ist {adresse}'


def begrenzt(text):
    """hoechstens 200000 Zeichen"""
    return len(text) <= 200000 or f'{len(text)} Zeichen'


FAELLE = [
    # ---- std::string, std::string_view ----
    ('s_gefuellt', r'^"Hallo Welt"$'),
    ('s_leer', r'^""$'),
    ('sv_gefuellt', r'"ansicht"'),

    # ---- Sequenzen ----
    ('v_gefuellt', r'^std::vector of length 3, capacity 3 = \{1, 2, 3\}$'),
    ('v_leer', r'^std::vector of length 0, capacity 0$'),
    ('v_verschachtelt',
     r'^std::vector of length 2, capacity 2 = \{std::vector of length 2, capacity 2 = \{1, 2\}, '
     r'std::vector of length 1, capacity 1 = \{3\}\}$'),
    ('v_strings', r'^std::vector of length 2, capacity 2 = \{"a", "b"\}$'),
    ('v_bool', r'\{true, false, true\}'),
    ('v_gross', [r'^std::vector of length 300', r'\.\.\.']),
    # neuere libstdc++ haben einen std::array-Printer ([0] = 1, ...), aeltere zeigen {_M_elems = {1, 2, 3}}
    ('a_gefuellt', r'(\[0\] = )?1, (\[1\] = )?2, (\[2\] = )?3'),
    ('d_gefuellt', r'\{1, 2, 3\}'),
    ('l_gefuellt', r'\[0\] = 1, \[1\] = 2, \[2\] = 3'),
    ('l_leer', r'^empty std::(__cxx11::)?list'),
    ('bits_gesetzt', [r'\[0\] = 1', r'\[2\] = 1']),

    # ---- Assoziative Container ----
    ('m_gefuellt', r'^std::map with 2 elements = \{\[1\] = "eins", \[2\] = "zwei"\}$'),
    ('m_leer', r'^std::map with 0 elements$'),
    ('m_verschachtelt',
     r'^std::map with 1 elements? = \{\["a"\] = std::vector of length 2, capacity 2 = \{1, 2\}\}$'),
    ('set_gefuellt', r'^std::set with 3 elements = \{(\[0\] = )?1, (\[1\] = )?2, (\[2\] = )?3\}$'),
    ('set_leer', r'^std::set with 0 elements$'),
    ('um_gefuellt', [r'^std::unordered_map with 2 elements = \{', r'\[1\] = "eins"', r'\[2\] = "zwei"']),
    ('um_leer', r'^std::unordered_map with 0 elements$'),
    ('us_gefuellt', r'^std::unordered_set with 1 elements? = \{(\[0\] = )?7\}$'),

    # ---- Paare, Tupel, optional, variant ----
    ('paar', [r'first = 1', r'second = "eins"']),
    # libstdc++ zaehlt bis GCC 11 ab [1], spaeter (13, 16) ab [0]
    ('tupel', r'^std::tuple containing = \{(\[0\] = 1, \[1\]|\[1\] = 1, \[2\]) = "eins"\}$'),
    ('opt_gefuellt', r'contained value\] = 5'),
    ('opt_leer', r'no contained value'),
    ('var_int', r'\b7\b'),
    ('var_string', r'"text"'),

    # ---- std Smart Pointer: Ziel mit Printer -> der Wert selbst ----
    ('up_string', r'^"eindeutig"$'),
    ('up_null', r'0x0\b'),
    ('sp_string', r'^"geteilt"$'),
    ('sp_string_kopie', r'^"geteilt"$'),
    ('sp_null', r'0x0\b|empty'),
    ('wp_lebend', r'^"geteilt"$'),
    ('wp_abgelaufen', r'expired'),
    # Ziel ohne Printer (int): libstdc++ zeigt den Zeiger
    ('up_int', r'get\(\) = ' + HEX),
    ('sp_int', r'use count 1'),
    ('v_unique', r'^std::vector of length 2, capacity 2 = \{"x", "y"\}$'),

    # ---- Zeiger, Referenzen, Typedefs (deref_printers) ----
    ('zeiger_int', r'^\(int \*\) ' + HEX + r'$'),  # int hat keinen Printer: gdb zeigt den Zeiger
    ('zeiger_string', r'^"Hallo Welt"$'),
    ('zeiger_zeiger_string', r'^"Hallo Welt"$'),
    ('zeiger_const', r'^"Hallo Welt"$'),
    ('zeiger_null', r'\) 0x0$'),
    ('zeiger_void', r'^\(void \*\) ' + HEX + r'$'),
    ('zeiger_vektor', r'^std::vector of length 3, capacity 3 = \{1, 2, 3\}$'),
    ('ref_string', r'^"Hallo Welt"$'),
    ('ref_vektor', r'^std::vector of length 3, capacity 3 = \{1, 2, 3\}$'),
    ('feld_strings', r'^\{"eins", "zwei"\}$'),
    ('v_zeiger', r'^std::vector of length 2, capacity 2 = \{"Hallo Welt", 0x0\}$'),
    ('*zeiger_string', r'^"Hallo Welt"$'),
    ('namen_typedef', r'^std::vector of length 2, capacity 2 = \{"x", "y"\}$'),
    ('sp_typedef', r'^"geteilt"$'),
    ('zeiger_typedef', r'^"Hallo Welt"$'),
    # dynamischer Typ: Zeiger auf Basis, Objekt ist Abgeleitet
    ('basis_zeiger', [r'^\(Abgeleitet \*\) ' + HEX, r'id = 1', r'extra = 7']),
    ('basis_zeiger_echt', r'^\(Basis \*\) ' + HEX + r'$'),
    ('basis_ref', r'id = 1'),
    ('zweite_zeiger', [adresse_von_mehrfach, r'id = 4', r'z = 3', r'eigen = 5']),
    ('up_basis', [r'get\(\) = \(Abgeleitet \*\) ' + HEX, r'id = 3', r'extra = 8']),
    ('sp_basis', [r'use count 1', r'get\(\) = \(Abgeleitet \*\) ' + HEX, r'id = 4', r'extra = 9']),
    ('bsp_basis', [r'use count 1', r'\(Abgeleitet \*\) ' + HEX, r'id = 5', r'extra = 10']),
    # zyklischer Objektgraph: gdb muss fertig werden (siehe maxstructs in gdbinit.py)
    ('ring_zeiger', [begrenzt, r'^\(Kettenglied \*\) ' + HEX, r'nr = 1', r'nr = 2', r'nr = 3']),
    ('ring_vektor', [begrenzt, r'^std::vector of length 3', r'nr = 1', r'nr = 2', r'nr = 3']),

    # ---- Optionen aus gdbinit.py ----
    ('zeiger_string', r'^@' + HEX + r': "Hallo Welt"$', {'printaddr': True}),
    ('ref_string', r'^@' + HEX + r': "Hallo Welt"$', {'printaddr': True}),
    ('zeiger_string', r'^\(std::(__cxx11::)?(basic_)?string.* \*\) ' + HEX + '$', {'deref': False}),

    # ---- Struktur mit Membern, die Printer haben ----
    ('person', [r'name = "Anna"',
                r'werte = std::vector of length 2, capacity 2 = \{4, 5\}',
                r'info = "geteilt"',
                r'roh = "Hallo Welt"',
                r'ort = \{x = 1, y = 2\}']),

    # ---- boost::optional ----
    ('bo_gefuellt', r'^5$'),
    ('bo_leer', r'^<empty>$'),
    ('bo_string', r'^"boost"$'),
    ('bo_vektor', r'^std::vector of length 2, capacity 2 = \{1, 2\}$'),
    ('bo_ref', r'^42$'),
    ('bo_ref_leer', r'^<empty>$'),
    ('bo_ref_string', r'^"Hallo Welt"$'),

    # ---- boost::unordered_map / unordered_set (Reihenfolge unbestimmt) ----
    ('bm_gefuellt', [r'^map of size 2 = \{', r'\[1\] = "eins"', r'\[2\] = "zwei"']),
    ('bm_leer', r'^map of size 0$'),
    ('bm_verschachtelt', r'^map of size 1 = \{\["a"\] = std::vector of length 2, capacity 2 = \{1, 2\}\}$'),
    ('bm_gross', [r'^map of size 60 = ', genau_50_paare]),
    ('bus_gefuellt', r'^set of size 1 = \{42\}$'),
    ('bus_drei', [r'^set of size 3 = \{', r'\b1\b', r'\b2\b', r'\b3\b']),
    ('bus_leer', r'^set of size 0$'),
    ('bm_weit', r'^map of size 1 = \{\[4999999\] = 1\}$'),

    # ---- boost Smart Pointer ----
    ('bsp_string', r'^"boost geteilt"$'),
    ('bsp_null', r'^boost::shared_ptr <null>$'),
    ('bsp_int', r'^boost::shared_ptr ' + HEX + r' \(use count 1, weak count \d+\)'),
    ('bwp_lebend', r'^"boost geteilt"$'),
    ('bwp_leer', r'^boost::weak_ptr <expired>$'),
    ('bwp_abgelaufen', r'^boost::weak_ptr <expired>'),
    ('bsc_int', r'^boost::scoped_ptr ' + HEX),
    ('bsc_null', r'^boost::scoped_ptr <null>$'),
    ('bip_gefuellt', r'^boost::intrusive_ptr ' + HEX),
    ('bip_null', r'^boost::intrusive_ptr <null>$'),

    # ---- Attrappen fuer Firmen-Printer ----
    ('rs_zeit', r'^01:01:01\b'),
    ('rs_zeit_negativ', r'^-00:01:30\b'),
    ('rs_dauer_negativ', r'^-1m 30s\b'),
    ('rs_kante', r'^\("A"\.\."B", 123\.5 m\)'),
]
