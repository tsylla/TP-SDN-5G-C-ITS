#!/usr/bin/env python3
"""Calcule la position de la RSU pour OMNeT++ à partir du réseau SUMO.

La RSU est placée sur le carrefour (de préférence à feux) le plus proche du
centre de l'emprise du réseau. Les coordonnées sont converties dans le repère
OMNeT++ utilisé par Veins :
    x_omnet = x_sumo - xmin + marge
    y_omnet = ymax - y_sumo + marge      (axe y inversé)
avec marge = 25 m (paramètre `margin` par défaut du gestionnaire TraCI de Veins).

Usage : generate_geometry.py merignac.net.xml merignac.geometry.ini
"""

import math
import sys
import xml.etree.ElementTree as ET

MARGE = 25.0
RAYON_RECHERCHE = 250.0  # m autour du centre pour préférer un carrefour à feux


def main(net_file: str, ini_file: str) -> None:
    root = ET.parse(net_file).getroot()
    xmin, ymin, xmax, ymax = map(float, root.find("location").get("convBoundary").split(","))
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2

    candidats = []
    for j in root.iter("junction"):
        jtype = j.get("type", "")
        if jtype in ("internal", "dead_end"):
            continue
        x, y = float(j.get("x")), float(j.get("y"))
        d = math.hypot(x - cx, y - cy)
        candidats.append((d, jtype == "traffic_light", j.get("id"), x, y))
    if not candidats:
        sys.exit("Aucun carrefour trouvé dans " + net_file)

    a_feux = [c for c in candidats if c[1] and c[0] <= RAYON_RECHERCHE]
    d, feux, jid, x, y = min(a_feux or candidats)

    x_om = x - xmin + MARGE
    y_om = ymax - y + MARGE
    largeur = xmax - xmin + 2 * MARGE
    hauteur = ymax - ymin + 2 * MARGE

    with open(ini_file, "w", encoding="utf-8") as f:
        f.write("# Fichier généré par generate_geometry.py, ne pas modifier à la main.\n")
        f.write(f"# Réseau : {net_file}, emprise SUMO {xmin:.1f},{ymin:.1f} -> {xmax:.1f},{ymax:.1f}\n")
        f.write(f"# Aire OMNeT++ : {largeur:.0f} m x {hauteur:.0f} m\n")
        f.write(f"# RSU sur le carrefour '{jid}' ({'feux' if feux else 'sans feux'}), à {d:.0f} m du centre\n")
        f.write('*.rsu.mobility.typename = "StationaryMobility"\n')
        f.write("*.rsu.mobility.initFromDisplayString = false\n")
        f.write(f"*.rsu.mobility.initialX = {x_om:.1f}m\n")
        f.write(f"*.rsu.mobility.initialY = {y_om:.1f}m\n")
        f.write("*.rsu.mobility.initialZ = 3m\n")
    print(f">> RSU : carrefour {jid} ({'feux' if feux else 'sans feux'}), "
          f"OMNeT++ ({x_om:.1f} m, {y_om:.1f} m), aire {largeur:.0f} x {hauteur:.0f} m -> {ini_file}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
