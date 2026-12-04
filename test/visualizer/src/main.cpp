// Testprogramm fuer die gdb-Pretty-Printer aus ../../../gdbinit.py (ohne Qt):
// std (libstdc++), boost, Zeiger/Referenzen/Typedefs/Smart Pointer.
//
// Von jedem Typ gibt es Werte, die gefuellt, leer, null (bzw. abgelaufen)
// und verschachtelt sind. Alle Werte sind fest, nichts ist zufaellig.
// Die Variablen stehen alle in main(), damit sie am Haltepunkt
// (Zeile mit der Marke am Ende von main) zusammen sichtbar sind.
//
// Ein neuer Fall: Variable hier anlegen, in ../faelle.py den erwarteten
// Wert eintragen (siehe README.md).

#include <array>
#include <bitset>
#include <cstdio>
#include <deque>
#include <list>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <variant>
#include <vector>

#include <boost/intrusive_ptr.hpp>
#include <boost/optional.hpp>
#include <boost/scoped_ptr.hpp>
#include <boost/shared_ptr.hpp>
#include <boost/unordered_map.hpp>
#include <boost/unordered_set.hpp>
#include <boost/weak_ptr.hpp>

struct Punkt {
    int x;
    int y;
};

// Klasse mit virtuellem Destruktor: Zeiger auf die Basis zeigen auf ein
// abgeleitetes Objekt (dynamischer Typ, DynamicPtrPrinter).
struct Basis {
    explicit Basis(int i) : id(i) {}
    virtual ~Basis() = default;
    int id;
};

struct Abgeleitet : Basis {
    Abgeleitet(int i, int e) : Basis(i), extra(e) {}
    int extra;
};

// Zeiger auf die zweite Basis zeigen mitten in das Objekt.
struct Zweite {
    virtual ~Zweite() = default;
    int z = 3;
};

struct Mehrfach : Basis, Zweite {
    Mehrfach() : Basis(4) {}
    int eigen = 5;
};

// Jeder zeigt auf jeden: "print" folgt den Zeigern ohne Ende.
struct Glied {
    virtual ~Glied() = default;
    int nr = 0;
    Glied *a = nullptr;
    Glied *b = nullptr;
    Glied *c = nullptr;
};

struct Kettenglied : Glied {};

struct Person {
    std::string name;
    std::vector<int> werte;
    std::shared_ptr<std::string> info;
    std::string *roh;
    Punkt ort;
};

// Fuer boost::intrusive_ptr.
struct Gezaehlt {
    int zaehler = 0;
    int wert = 11;
};

void intrusive_ptr_add_ref(Gezaehlt *p) { ++p->zaehler; }
void intrusive_ptr_release(Gezaehlt *p) {
    if (--p->zaehler == 0)
        delete p;
}

// Attrappen fuer zwei Firmen-Printer. Nur Namen und Felder, die gdbinit.py selbst nennt.
namespace RSBase { namespace Units {
struct Duration { int m_Value; };
struct Time { int m_Value; };
struct Length { double m_Value; };
}}
namespace RSInfra {
struct Kante {
    std::string *m_pStartKnoten;
    std::string *m_pZielKnoten;
    RSBase::Units::Length m_Laenge;
};
}

using Namen = std::vector<std::string>;
using StringPtr = std::shared_ptr<std::string>;
using StringZeiger = std::string *;

int main() {
    // ---- std::string, std::string_view ----
    std::string s_gefuellt = "Hallo Welt";
    std::string s_leer;
    std::string_view sv_gefuellt = "ansicht";

    // ---- Sequenzen ----
    std::vector<int> v_gefuellt{1, 2, 3};
    std::vector<int> v_leer;
    std::vector<std::vector<int>> v_verschachtelt{{1, 2}, {3}};
    std::vector<std::string> v_strings{"a", "b"};
    std::vector<bool> v_bool{true, false, true};
    std::vector<int> v_gross;  // mehr Elemente als gdb standardmaessig zeigt (print elements 200)
    for (int i = 0; i < 300; ++i)
        v_gross.push_back(i);
    std::array<int, 3> a_gefuellt{{1, 2, 3}};
    std::deque<int> d_gefuellt{1, 2, 3};
    std::list<int> l_gefuellt{1, 2, 3};
    std::list<int> l_leer;
    std::bitset<8> bits_gesetzt(5);

    // ---- Assoziative Container ----
    std::map<int, std::string> m_gefuellt{{1, "eins"}, {2, "zwei"}};
    std::map<int, std::string> m_leer;
    std::map<std::string, std::vector<int>> m_verschachtelt{{"a", {1, 2}}};
    std::set<int> set_gefuellt{3, 1, 2};
    std::set<int> set_leer;
    std::unordered_map<int, std::string> um_gefuellt{{1, "eins"}, {2, "zwei"}};
    std::unordered_map<int, std::string> um_leer;
    std::unordered_set<int> us_gefuellt{7};

    // ---- Paare, Tupel, optional, variant ----
    std::pair<int, std::string> paar{1, "eins"};
    std::tuple<int, std::string> tupel{1, "eins"};
    std::optional<int> opt_gefuellt = 5;
    std::optional<int> opt_leer;
    std::variant<int, std::string> var_int = 7;
    std::variant<int, std::string> var_string = std::string("text");

    // ---- std Smart Pointer ----
    // Ziel mit eigenem Printer (std::string): der Zeiger zeigt direkt den Wert.
    std::unique_ptr<std::string> up_string = std::make_unique<std::string>("eindeutig");
    std::unique_ptr<std::string> up_null;
    std::shared_ptr<std::string> sp_string = std::make_shared<std::string>("geteilt");
    std::shared_ptr<std::string> sp_string_kopie = sp_string;  // use count 2
    std::shared_ptr<std::string> sp_null;
    std::weak_ptr<std::string> wp_lebend = sp_string;
    std::weak_ptr<std::string> wp_abgelaufen;
    {
        std::shared_ptr<std::string> kurzlebig = std::make_shared<std::string>("weg");
        wp_abgelaufen = kurzlebig;
    }
    // Ziel ohne Printer (int): libstdc++ zeigt den Zeiger selbst.
    std::unique_ptr<int> up_int = std::make_unique<int>(42);
    std::shared_ptr<int> sp_int = std::make_shared<int>(42);
    // verschachtelt: Vektor von Smart Pointern
    std::vector<std::unique_ptr<std::string>> v_unique;
    v_unique.push_back(std::make_unique<std::string>("x"));
    v_unique.push_back(std::make_unique<std::string>("y"));

    // ---- Zeiger, Referenzen, Typedefs (deref_printers) ----
    int zahl = 42;
    int *zeiger_int = &zahl;
    std::string *zeiger_string = &s_gefuellt;
    std::string **zeiger_zeiger_string = &zeiger_string;
    const std::string *const zeiger_const = &s_gefuellt;
    std::string *zeiger_null = nullptr;
    void *zeiger_void = &s_gefuellt;
    std::vector<int> *zeiger_vektor = &v_gefuellt;
    const std::string &ref_string = s_gefuellt;
    std::vector<int> &ref_vektor = v_gefuellt;
    std::string feld_strings[2] = {"eins", "zwei"};
    std::vector<std::string *> v_zeiger{&s_gefuellt, nullptr};

    Namen namen_typedef{"x", "y"};
    StringPtr sp_typedef = sp_string;
    StringZeiger zeiger_typedef = &s_gefuellt;

    Abgeleitet abgeleitet(1, 7);
    Basis basis_objekt(2);
    Basis *basis_zeiger = &abgeleitet;        // dynamischer Typ: Abgeleitet
    Basis *basis_zeiger_echt = &basis_objekt;  // dynamischer Typ = statischer Typ
    Basis &basis_ref = abgeleitet;
    Mehrfach mehrfach;
    Zweite *zweite_zeiger = &mehrfach;
    std::unique_ptr<Basis> up_basis = std::make_unique<Abgeleitet>(3, 8);
    std::shared_ptr<Basis> sp_basis = std::make_shared<Abgeleitet>(4, 9);
    boost::shared_ptr<Basis> bsp_basis(new Abgeleitet(5, 10));

    Kettenglied ring[3];
    for (int i = 0; i < 3; ++i) {
        ring[i].nr = i + 1;
        ring[i].a = &ring[(i + 1) % 3];
        ring[i].b = &ring[(i + 2) % 3];
        ring[i].c = &ring[(i + 1) % 3];
    }
    Glied *ring_zeiger = &ring[0];
    std::vector<Glied *> ring_vektor(3, &ring[0]);

    // ---- Struktur mit Membern, die Printer haben ----
    Person person{"Anna", {4, 5}, sp_string, &s_gefuellt, {1, 2}};

    // ---- boost::optional ----
    boost::optional<int> bo_gefuellt(5);
    boost::optional<int> bo_leer;
    boost::optional<std::string> bo_string(std::string("boost"));
    boost::optional<std::vector<int>> bo_vektor(std::vector<int>{1, 2});
    boost::optional<int &> bo_ref(zahl);
    boost::optional<int &> bo_ref_leer;
    boost::optional<std::string &> bo_ref_string(s_gefuellt);

    // ---- boost::unordered_map / unordered_set ----
    boost::unordered_map<int, std::string> bm_gefuellt;
    bm_gefuellt[1] = "eins";
    bm_gefuellt[2] = "zwei";
    boost::unordered_map<int, std::string> bm_leer;
    boost::unordered_map<std::string, std::vector<int>> bm_verschachtelt;
    bm_verschachtelt["a"] = {1, 2};
    boost::unordered_map<int, int> bm_gross;  // mehr als maxchildren (50)
    for (int i = 0; i < 60; ++i)
        bm_gross[i] = 2 * i;
    boost::unordered_set<int> bus_gefuellt;
    bus_gefuellt.insert(42);
    boost::unordered_set<int> bus_drei;
    bus_drei.insert(1);
    bus_drei.insert(2);
    bus_drei.insert(3);
    boost::unordered_set<int> bus_leer;
    boost::unordered_map<int, int> bm_weit;  // 1 Element in Millionen Buckets
    bm_weit.reserve(5000000);
    bm_weit[4999999] = 1;

    // ---- boost Smart Pointer ----
    boost::shared_ptr<std::string> bsp_string(new std::string("boost geteilt"));
    boost::shared_ptr<std::string> bsp_null;
    boost::shared_ptr<int> bsp_int(new int(7));
    boost::weak_ptr<std::string> bwp_lebend = bsp_string;
    boost::weak_ptr<std::string> bwp_leer;
    boost::weak_ptr<std::string> bwp_abgelaufen;
    {
        boost::shared_ptr<std::string> kurzlebig(new std::string("weg"));
        bwp_abgelaufen = kurzlebig;
    }
    boost::scoped_ptr<int> bsc_int(new int(9));
    boost::scoped_ptr<int> bsc_null;
    boost::intrusive_ptr<Gezaehlt> bip_gefuellt(new Gezaehlt);
    boost::intrusive_ptr<Gezaehlt> bip_null;

    // ---- Attrappen fuer Firmen-Printer ----
    RSBase::Units::Time rs_zeit{3661};
    RSBase::Units::Time rs_zeit_negativ{-90};
    RSBase::Units::Duration rs_dauer_negativ{-90};
    std::string knoten_a = "A";
    std::string knoten_b = "B";
    RSInfra::Kante rs_kante{&knoten_a, &knoten_b, {123.5}};

    std::puts("Werte angelegt");  // <<< HALTEPUNKT
    return 0;
}
