// OPTIONALES Testprogramm fuer die Qt-Printer aus ../../../gdbinit.py.
// Wird nur gebaut, wenn CMake Qt5 findet (siehe CMakeLists.txt). Die Qt-Printer
// in gdbinit.py kennen das Qt5-Speicherlayout. Die erwarteten Werte stehen in
// ../faelle_qt.py.
//
// Die Variablen stehen alle in main(); der Haltepunkt ist die Zeile mit der Marke am Ende.

#include <cstdio>
#include <string>
#include <string_view>
#include <utility>

#include <QByteArray>
#include <QDate>
#include <QDateTime>
#include <QHash>
#include <QList>
#include <QMap>
#include <QObject>
#include <QPair>
#include <QPointer>
#include <QScopedPointer>
#include <QSet>
#include <QSharedPointer>
#include <QString>
#include <QStringList>
#include <QTime>
#include <QTimeZone>
#include <QVariant>
#include <QVector>
#include <QWeakPointer>

enum class Farbe { Rot, Gruen, Blau };

struct Punkt {
    int x;
    int y;
};

int main() {
    // ---- QString, QByteArray ----
    QString q_string("Hallo Qt");
    QString q_string_leer;
    QString q_string_lang = QString("0123456789").repeated(10);  // 100 Zeichen > maxstrlen (80)
    QByteArray q_bytes("Bytes");
    QByteArray q_bytes_leer;
    // Bei 80 Zeichen abgeschnitten, mitten in einem Zeichen (Surrogatpaar bzw. UTF-8-Folge).
    QString q_string_halb = QString("0123456789").repeated(8).left(79) + QString::fromUtf8("\xf0\x9f\x98\x80") + "ende";
    QByteArray q_bytes_halb = QByteArray("0123456789").repeated(8).left(79) + "\xc3\xb6" "ende";
    // Nicht angelegter oder ueberschriebener Speicher: negative Laenge.
    QArrayData kaputt_daten = {Q_BASIC_ATOMIC_INITIALIZER(-1), -5, 0, 0, sizeof(QArrayData)};
    QArrayData *kaputt = &kaputt_daten;
    QString &q_string_kaputt = reinterpret_cast<QString &>(kaputt);
    QByteArray &q_bytes_kaputt = reinterpret_cast<QByteArray &>(kaputt);

    // ---- Datum und Zeit ----
    QDate q_datum(2024, 3, 15);
    QDate q_datum_null;
    QTime q_zeit(13, 45, 30, 250);
    QTime q_zeit_null;
    QDateTime q_datumzeit(q_datum, q_zeit, Qt::UTC);
    QDateTime q_datumzeit_zone(q_datum, q_zeit, QTimeZone::utc());
    QDateTime q_datumzeit_zone_null(QDate(), QTime(), QTimeZone::utc());
    QDateTime q_datumzeit_1960(QDate(1960, 5, 6), QTime(7, 8, 9, 10), Qt::UTC);
    QDate q_datum_vor_chr(-44, 3, 15);  // Qt kennt kein Jahr 0
    QTime q_zeit_25h = QTime::fromMSecsSinceStartOfDay(25 * 3600 * 1000);

    // ---- Container ----
    QList<int> q_liste{1, 2, 3};
    QList<int> q_liste_leer;
    QList<QList<int>> q_liste_verschachtelt{{1, 2}, {3}};
    QStringList q_stringliste{"eins", "zwei"};
    // QList legt die Werte je nach Typ in die Liste selbst oder hinter einen Zeiger, auch kleine.
    QList<Farbe> q_liste_enum{Farbe::Gruen, Farbe::Blau};
    QList<Punkt> q_liste_struct{{1, 2}, {3, 4}};
    QList<std::pair<int, int>> q_liste_paar{{1, 2}, {3, 4}};
    QList<QMap<int, int>> q_liste_map{{{1, 2}}, {}};
    QList<QHash<int, int>> q_liste_hash{{{1, 2}}};
    QList<char> q_liste_char{'a', 'b'};
    QList<double> q_liste_double{1.5, 2.5};
    QList<QDate> q_liste_datum{q_datum};
    QList<QDateTime> q_liste_datumzeit{q_datumzeit};
    QList<QVector<int>> q_liste_vektor{{1, 2}};
    QList<QPair<int, int>> q_liste_qpaar{{1, 2}};
    QVector<int> q_vektor{10, 20, 30};
    QVector<int> q_vektor_leer;
    QPair<int, QString> q_paar(1, QString("eins"));
    QPair<int, std::string> q_paar_std(1, "eins");
    QPair<int, std::string_view> q_paar_ansicht(1, std::string_view("eins und zwei", 4));
    QPair<int, std::string_view> q_paar_ansicht_leer(1, std::string_view());
    QMap<int, QString> q_map;
    q_map.insert(1, "eins");
    q_map.insert(2, "zwei");
    QMap<int, QString> q_map_leer;
    QMap<QString, QStringList> q_map_verschachtelt;
    q_map_verschachtelt.insert("a", QStringList{"x", "y"});
    QHash<int, QString> q_hash;
    q_hash.insert(1, "eins");
    q_hash.insert(2, "zwei");
    QHash<int, QString> q_hash_leer;
    QHash<int, int> q_hash_weit;  // 1 Element in Millionen Buckets
    q_hash_weit.reserve(5000000);
    q_hash_weit.insert(5, 6);
    QSet<int> q_set;
    q_set.insert(1);
    q_set.insert(2);
    q_set.insert(3);

    // ---- QVariant ----
    QVariant q_var_leer;
    QVariant q_var_int(42);
    QVariant q_var_string(QString("text"));
    QVariant q_var_double(2.5);
    QVariant q_var_bool(true);
    QVariant q_var_datum(q_datum);
    QList<QVariant> q_var_liste{QVariant(1), QVariant(QString("zwei")), QVariant(3.5)};

    // ---- Smart Pointer ----
    QSharedPointer<QString> q_shared(new QString("Zeiger"));
    QSharedPointer<QString> q_shared_null;
    QSharedPointer<int> q_shared_int(new int(7));
    QWeakPointer<QString> q_weak = q_shared;
    QWeakPointer<QString> q_weak_null;
    QScopedPointer<QString> q_scoped(new QString("scoped"));
    QObject objekt;
    QPointer<QObject> q_pointer(&objekt);
    QPointer<QObject> q_pointer_null;
    QObject *geloescht = new QObject;
    QPointer<QObject> q_pointer_abgelaufen(geloescht);
    delete geloescht;

    // ---- gewoehnlicher Zeiger auf einen Qt-Typ ----
    QString *q_zeiger = &q_string;
    QString *q_zeiger_null = nullptr;
    QList<int> *q_zeiger_liste = &q_liste;

    std::puts("Werte angelegt");  // <<< HALTEPUNKT
    return 0;
}
