#!/usr/bin/env bash
# Génération du scénario SUMO "Mérignac" pour le TP C-ITS / VANET.
# À exécuter pendant la construction de la VM (accès Internet requis pour OSM).
#
# Produit, pour chaque densité de trafic (faible, moyenne, forte) :
#   merignac.<densite>.rou.xml       routes des véhicules
#   merignac.<densite>.sumo.cfg      configuration SUMO
#   merignac.<densite>.launchd.xml   fichier de lancement pour veins_launchd
# ainsi que le réseau (merignac.net.xml), les bâtiments (merignac.poly.xml)
# et une trace FCD de la densité moyenne pour la partie 1 du TP.

set -euo pipefail

# ---------------------------------------------------------------------------
# Paramètres
# ---------------------------------------------------------------------------
# Emprise : minlon,minlat,maxlon,maxlat (par défaut : Mérignac Centre, ~1,6 km x 1,6 km)
BBOX="${BBOX:--0.6560,44.8320,-0.6360,44.8460}"
NAME="merignac"
DEPART_END=300      # les véhicules partent entre t=0 et t=DEPART_END (s)
SIM_END=400         # fin de la simulation SUMO (s)
STEP=0.1            # pas SUMO (s), à aligner avec *.manager.updateInterval dans omnetpp.ini
FCD_PERIOD=1        # période d'échantillonnage de la trace FCD (s)
SEED=42

# Densité : période moyenne entre deux départs (s). Plus petite = trafic plus dense.
DENSITES=(faible moyenne forte)
declare -A PERIODE=( [faible]=2.0 [moyenne]=1.0 [forte]=0.5 )

# ---------------------------------------------------------------------------
if [ -z "${SUMO_HOME:-}" ]; then
  echo "La variable SUMO_HOME n'est pas définie" >&2
  exit 1
fi
for outil in netconvert polyconvert sumo python3; do
  command -v "$outil" >/dev/null || { echo "Outil introuvable : $outil" >&2; exit 1; }
done

cd "$(dirname "$0")"

# 1. Extrait OpenStreetMap
# Les serveurs Overpass publics sont souvent saturés (erreurs 502/503/504) :
# on essaie plusieurs serveurs, plusieurs fois, et on vérifie le contenu reçu.
# Un fichier .osm obtenu autrement peut être fourni : OSM_FILE=/chemin/vers/fichier.osm ./build_scenario.sh
OVERPASS_SERVERS=(
  "https://overpass-api.de/api/map"
  "https://overpass.kumi.systems/api/map"
  "https://overpass.private.coffee/api/map"
  "https://maps.mail.ru/osm/tools/overpass/api/map"
)
TENTATIVES=3      # tours complets sur la liste des serveurs
PAUSE=30          # secondes entre deux tours

osm_valide() {    # vrai si le fichier contient des données OSM et pas un message d'erreur
  [ -s "$1" ] && grep -q "<osm" "$1" && grep -q "<way" "$1" && ! grep -q "<remark>" "$1"
}

if [ -n "${OSM_FILE:-}" ]; then
  cp "$OSM_FILE" "$NAME.osm"
fi

if ! osm_valide "$NAME.osm"; then
  rm -f "$NAME.osm"
  echo ">> Téléchargement OSM (bbox $BBOX)"
  for ((t = 1; t <= TENTATIVES; t++)); do
    for serveur in "${OVERPASS_SERVERS[@]}"; do
      echo "   tour $t/$TENTATIVES : $serveur"
      if wget -q --timeout=180 --tries=1 -O "$NAME.osm.part" "$serveur?bbox=$BBOX" \
         && osm_valide "$NAME.osm.part"; then
        mv "$NAME.osm.part" "$NAME.osm"
        break 2
      fi
      rm -f "$NAME.osm.part"
    done
    [ "$t" -lt "$TENTATIVES" ] && { echo "   échec sur tous les serveurs, nouvel essai dans ${PAUSE} s"; sleep "$PAUSE"; }
  done
fi

if ! osm_valide "$NAME.osm"; then
  echo "ERREUR : impossible d'obtenir l'extrait OSM. Réessayer plus tard, ou fournir un fichier avec OSM_FILE=..." >&2
  exit 1
fi
echo ">> Extrait OSM : $(du -h "$NAME.osm" | cut -f1)"

# 2. Réseau routier (voitures uniquement)
echo ">> netconvert"
netconvert --osm-files "$NAME.osm" -o "$NAME.net.xml" \
  --keep-edges.by-vclass passenger \
  --remove-edges.isolated \
  --geometry.remove --roundabouts.guess --ramps.guess \
  --junctions.join --tls.guess-signals --tls.discard-simple --tls.join \
  --output.street-names --output.original-names

# 3. Bâtiments et polygones (utiles pour la visualisation et un éventuel modèle d'obstacles)
echo ">> polyconvert"
polyconvert --net-file "$NAME.net.xml" --osm-files "$NAME.osm" \
  --type-file "$SUMO_HOME/data/typemap/osmPolyconvert.typ.xml" \
  -o "$NAME.poly.xml"

# 4. Demande de trafic, configuration SUMO et fichier launchd par densité
for d in "${DENSITES[@]}"; do
  echo ">> Demande de trafic : densité $d (période ${PERIODE[$d]} s)"
  python3 "$SUMO_HOME/tools/randomTrips.py" -n "$NAME.net.xml" \
    -o "$NAME.$d.trips.xml" -r "$NAME.$d.rou.xml" \
    -b 0 -e "$DEPART_END" -p "${PERIODE[$d]}" \
    --fringe-factor 5 --min-distance 300 --validate --seed "$SEED" \
    --trip-attributes 'departLane="best" departSpeed="max"'

  cat > "$NAME.$d.sumo.cfg" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<configuration>
    <input>
        <net-file value="$NAME.net.xml"/>
        <route-files value="$NAME.$d.rou.xml"/>
        <additional-files value="$NAME.poly.xml"/>
    </input>
    <time>
        <begin value="0"/>
        <end value="$SIM_END"/>
        <step-length value="$STEP"/>
    </time>
    <processing>
        <time-to-teleport value="60"/>
    </processing>
    <random_number>
        <seed value="$SEED"/>
    </random_number>
    <report>
        <no-step-log value="true"/>
    </report>
</configuration>
EOF

  # basedir : dossier absolu des fichiers SUMO (sinon Veins prend le dossier de omnetpp.ini).
  # Si le dépôt est déplacé, relancer ce script pour régénérer ces fichiers.
  cat > "$NAME.$d.launchd.xml" <<EOF
<?xml version="1.0"?>
<launch>
    <copy file="$NAME.net.xml"/>
    <copy file="$NAME.$d.rou.xml"/>
    <copy file="$NAME.poly.xml"/>
    <copy file="$NAME.$d.sumo.cfg" type="config"/>
    <basedir path="$(pwd)/"/>
</launch>
EOF
done

# 5. Trace FCD (densité moyenne) pour la partie 1, convertie en CSV
echo ">> Trace FCD (densité moyenne)"
sumo -c "$NAME.moyenne.sumo.cfg" \
  --fcd-output "$NAME.moyenne.fcd.xml" --device.fcd.period "$FCD_PERIOD"
python3 "$SUMO_HOME/tools/xml/xml2csv.py" "$NAME.moyenne.fcd.xml" \
  -s ";" -o "$NAME.moyenne.fcd.csv"

# 6. Position de la RSU dans le repère OMNeT++ (fichier inclus par simulations/omnetpp.ini)
echo ">> Géométrie OMNeT++"
python3 generate_geometry.py "$NAME.net.xml" "$NAME.geometry.ini"

echo ">> Scénario généré."
