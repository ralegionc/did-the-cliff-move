#!/usr/bin/env bash
# Build every solver natively on Windows with MinGW-w64 (WinLibs GCC 16.2, UCRT).
#
# Solver sources are NOT redistributed (zChaff's licence forbids it). Run fetch.sh
# first: it downloads them into solvers/dl. This script unpacks into solvers/src,
# applies the small portability patches listed below, and writes solvers/bin/*.exe.
#
# Uniform flags for every solver: -O3 -DNDEBUG -mno-ms-bitfields.
#   -mno-ms-bitfields: MinGW defaults to MSVC bitfield packing, which turns
#   Kissat's 4-byte watch union into 8 bytes and crashes it. GCC layout = Linux layout.
# compat/ holds tiny POSIX shims (getrusage, alarm, zlib for plain files, random());
# compat/legacy/ maps pre-standard C++ headers (iostream.h, hash_map.h) for zChaff 2001.
# None of the patches touch search logic; they only make the code compile.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DL="$HERE/dl"; SRC="$HERE/src"; BIN="$HERE/bin"; COMPAT="$HERE/compat"
mkdir -p "$SRC" "$BIN"
CW="$(cygpath -m "$COMPAT")"; export CPATH="$CW;$CW/legacy"
MAKE=mingw32-make
J=8
FLAGS="-O3 -DNDEBUG -mno-ms-bitfields -static"
CXXOLD="g++ $FLAGS -fpermissive -w -D__STDC_LIMIT_MACROS -D__STDC_FORMAT_MACROS -include wincompat.h"

unpack() { # dir archive
  rm -rf "$SRC/$1"; mkdir -p "$SRC/$1"
  case "$2" in
    *.zip) (cd "$SRC/$1" && unzip -q "$DL/$2") ;;
    *) tar xzf "$DL/$2" -C "$SRC/$1" --strip-components=1 2>/dev/null || true ;;
  esac
}

build_configure() { # dir archive target outname
  unpack "$1" "$2"; cd "$SRC/$1"
  ./configure >/dev/null 2>&1 || true
  sed -i -E '/^(CXX|CC)=/s|$| -mno-ms-bitfields -static -include wincompat.h|; /^LD=/s|$| -static|' build/makefile
  $MAKE -C build -j$J "$3" >/dev/null 2>&1
  cp "build/$3.exe" "$BIN/$4.exe"
}

build_minisat22_like() { # dir archive outname [extra sources]
  unpack "$1" "$2"; cd "$SRC/$1"
  $CXXOLD -I. simp/Main.cc simp/SimpSolver.cc core/Solver.cc ${4:-} \
    utils/System.cc utils/Options.cc "$COMPAT/minisat_mem.cc" -o "$BIN/$3.exe"
}

build_minisat114() {
  unpack minisat-1.14 minisat-1.14.zip; cd "$SRC/minisat-1.14/MiniSat_v1.14"
  $CXXOLD -x c++ -ffloat-store -I. Main.C Solver.C -o "$BIN/minisat-1.14.exe"
}

build_zchaff2007() {
  unpack zchaff-2007 zchaff-2007-nrdennis.tar.gz; cd "$SRC/zchaff-2007"
  rm -f ./*.o ./*.a   # the mirror ships Linux objects
  $CXXOLD -I. sat_solver.cpp zchaff_utils.cpp zchaff_solver.cpp zchaff_base.cpp \
    zchaff_dbase.cpp zchaff_c_wrapper.cpp zchaff_cpp_wrapper.cpp -o "$BIN/zchaff-2007.3.12.exe"
}

build_zchaff2001() {
  unpack zchaff-2001 zchaff-2001.2.17.tar.gz; cd "$SRC/zchaff-2001"
  # Old SGI STL had raw-pointer vector iterators and allowed repeated default args.
  sed -i -E 's/add_clause\(([A-Za-z_]+)\.begin\(\)/add_clause(\&*\1.begin()/g' ./*.h ./*.cpp
  sed -i -E 's/ostream & os = cout\)/ostream \& os)/; s/ios::in\|ios::nocreate/ios::in/;
             s/SAT_AddClause\(mng, ?temp\.begin\(\)/SAT_AddClause(mng, \&*temp.begin()/;
             s/ptr - variables\(\)\.begin\(\)/ptr - \&*variables().begin()/' ./*.cpp
  # The DIMACS reader uses a 4096-byte line buffer and its overflow check can never fire, so on
  # industrial files with longer clause lines it silently stops reading and solves a truncated
  # formula (it answered SAT on an UNSAT SAT-Race instance). Parser only: 1 MiB static buffer.
  sed -i -E 's/#define MAX_LINE_LENGTH +4096/#define MAX_LINE_LENGTH    1048576/;
             s/^( *)char line_buffer\[MAX_LINE_LENGTH\];/\1static char line_buffer[MAX_LINE_LENGTH];/' sat_solver.cpp
  $CXXOLD -include cassert -include queue -include cstring -I. sat_solver.cpp asap_utils.cpp \
    asap_solver.cpp asap_dbase.cpp asap_c_wrapper.cpp asap_cpp_wrapper.cpp -o "$BIN/zchaff-2001.2.17.exe"
}

want() { [ "$TARGET" = all ] || [ "$TARGET" = "$1" ]; }
TARGET="${1:-all}"
want zchaff-2001.2.17 && (build_zchaff2001)
want zchaff-2007.3.12 && (build_zchaff2007)
want minisat-1.14     && (build_minisat114)
want minisat-2.2.0    && (build_minisat22_like minisat-2.2.0 minisat-2.2.0.tar.gz minisat-2.2.0)
want glucose-3.0      && (build_minisat22_like glucose-3.0 glucose-3.0.tgz glucose-3.0)
want glucose-4.2.1    && (build_minisat22_like glucose-4.2.1 glucose-4.2.1.tar.gz glucose-4.2.1 core/lcm.cc)
want cadical-1.0.0    && (build_configure cadical-1.0.0 cadical-1.0.0.tar.gz cadical cadical-1.0.0)
want kissat-sc2020    && (build_configure kissat-sc2020 kissat-1.0.3.tar.gz kissat kissat-sc2020)
want cadical-2.1.0    && (build_configure cadical-2.1.0 cadical-2.1.0.tar.gz cadical cadical-2.1.0)
want kissat-4.0.1     && (build_configure kissat-4.0.1 kissat-4.0.1.tar.gz kissat kissat-4.0.1)
ls -la "$BIN"
