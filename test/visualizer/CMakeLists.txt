cmake_minimum_required(VERSION 3.21)
project(visualizer LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)  # fuer clangd

# Keine Optimierung, volle Debuginfos: alle Variablen bleiben am Haltepunkt sichtbar.
# -fstandalone-debug: clang laesst sonst Typbeschreibungen weg, die es "anderswo" vermutet
# (z. B. Klassen mit virtuellen Methoden); gdb braucht sie fuer die Printer.
set(CMAKE_CXX_FLAGS_DEBUG "-g -O0")
add_compile_options(-Wno-unused)  # die Testvariablen werden absichtlich nur angelegt
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-fstandalone-debug)
endif()

# ---- Hauptprogramm: std, boost, Zeiger/Referenzen (ohne Qt) ----
# boost wird nur als Header gebraucht (libboost_headers-devel).
include(CheckIncludeFileCXX)
check_include_file_cxx(boost/optional.hpp HAVE_BOOST_HEADERS)
if(NOT HAVE_BOOST_HEADERS)
  message(FATAL_ERROR "boost-Header nicht gefunden (openSUSE: libboost_headers-devel). Siehe einrichten.sh.")
endif()

add_executable(visualizer src/main.cpp)

# ---- Optional: Qt5-Printer. Ohne Qt5 wird dieses Programm einfach nicht gebaut. ----
find_package(Qt5 QUIET COMPONENTS Core)
if(Qt5_FOUND)
  message(STATUS "Qt5 gefunden: Zusatzprogramm visualizer_qt wird gebaut")
  add_executable(visualizer_qt src/qt_main.cpp)
  target_link_libraries(visualizer_qt PRIVATE Qt5::Core)
  set_target_properties(visualizer_qt PROPERTIES POSITION_INDEPENDENT_CODE ON)
else()
  message(STATUS "Qt5 nicht gefunden: visualizer_qt wird uebersprungen (optional)")
endif()
