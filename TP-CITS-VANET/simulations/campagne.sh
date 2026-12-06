#!/usr/bin/env bash
# Campagne complète pré-calculée pour la séance 2 :
#   4 protocoles x 3 densités x 5 répétitions = 60 runs de 205 s simulées.
# Les runs sont lancés densité par densité (faible, puis moyenne, puis forte) : les résultats
# exploitables arrivent tôt, et la densité forte, de loin la plus longue, passe en dernier.
# Résultats écrits dans ../resultats-precalcules/
#
# Prérequis : veins_launchd lancé dans un autre terminal
#   ~/src/veins/bin/veins_launchd -vv -c sumo
#
# Nombre de runs en parallèle : JOBS=4 ./campagne.sh   (par défaut : nombre de cœurs)
# Un seul protocole :           ./campagne.sh AODV

set -euo pipefail
cd "$(dirname "$0")"

JOBS="${JOBS:-$(nproc)}"
PROTOCOLES=("${@:-AODV DSR GPSR DSDV}")
# shellcheck disable=SC2206
PROTOCOLES=(${PROTOCOLES[*]})   # DSDV en dernier : c'est de loin le plus long à simuler
SORTIE="../resultats-precalcules"
mkdir -p "$SORTIE"

# numéros de runs : la densité est la boucle externe, la répétition la boucle interne
for plage in "0..4:faible" "5..9:moyenne" "10..14:forte"; do
  for p in "${PROTOCOLES[@]}"; do
    echo ">> $(date +%T) Campagne_$p, densité ${plage#*:} ($JOBS runs en parallèle)"
    opp_runall -j"$JOBS" ./run -u Cmdenv -c "Campagne_$p" -r "${plage%%:*}" --result-dir="$SORTIE"
  done
done
echo ">> $(date +%T) Campagne terminée : $SORTIE"
