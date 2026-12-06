#!/usr/bin/env bash
# Compilation de la bibliothèque du TP (module CitsMonitor).
# À exécuter une fois lors de la construction de la VM, après INET, Veins et veins_inet.
#
# Les logiciels sont cherchés dans ~/src (inet, veins) ; autre emplacement : CITS_SRC=/chemin ./build.sh

set -euo pipefail

SRC="${CITS_SRC:-$HOME/src}"
INET_SRC="$SRC/inet/src"
[ -f "$INET_SRC/inet/common/INETDefs.h" ] || { echo "INET introuvable dans $SRC/inet" >&2; exit 1; }
command -v opp_makemake >/dev/null || { echo "OMNeT++ non chargé (source setenv)" >&2; exit 1; }

cd "$(dirname "$0")/src"
opp_makemake -f --deep --make-so -o tpcits -O out -I. \
  -I"$INET_SRC" -L"$INET_SRC" -l'INET$(D)' -DINET_IMPORT
make -j"$(nproc)" MODE=release
echo ">> Bibliothèque construite : $(pwd)/libtpcits.so"
