"""Boîte à outils du TP C-ITS / VANET.

Ce module regroupe les fonctions de lecture et de calcul utilisées dans les fiches.
Vous pouvez (et devez !) lire son code : rien n'y est magique, ce sont des calculs
que vous auriez pu écrire vous-mêmes avec un peu plus de temps.

    import outils_tp as tp
"""

from __future__ import annotations

import glob
import os
import re

import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial import cKDTree

# Dossiers du dépôt, calculés à partir de l'emplacement de ce fichier
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENARIO = os.path.join(RACINE, "scenario", "merignac")
SIMULATIONS = os.path.join(RACINE, "simulations")
CAMPAGNE = os.path.join(RACINE, "resultats-precalcules")
FIGURES = os.path.join(RACINE, "analyse", "figures")


# ---------------------------------------------------------------------------
# Fiche 01 : traces de mobilité SUMO
# ---------------------------------------------------------------------------

def lire_fcd(chemin: str) -> pd.DataFrame:
    """Lit une trace FCD convertie en CSV (xml2csv) et garde les colonnes utiles.

    Colonnes renvoyées : t (s), id (identifiant SUMO), x, y (m), vitesse (m/s).
    """
    fcd = pd.read_csv(chemin, sep=";", dtype={"vehicle_id": str})
    fcd = fcd.rename(columns={"timestep_time": "t", "vehicle_id": "id", "vehicle_x": "x",
                              "vehicle_y": "y", "vehicle_speed": "vitesse"})
    fcd = fcd.dropna(subset=["id"])  # lignes des pas de temps sans véhicule
    return fcd[["t", "id", "x", "y", "vitesse"]].reset_index(drop=True)


def liens_v2v(fcd: pd.DataFrame, portee: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reconstitue les liens V2V : deux véhicules sont liés s'ils sont à moins de `portee` mètres.

    Renvoie deux tableaux :
      - liens : un lien par ligne (vehicule_a, vehicule_b, debut, fin, duree, censure).
        censure = True si le lien existait encore au début ou à la fin de la trace :
        sa vraie durée est alors plus longue que celle mesurée.
      - instants : pour chaque pas de temps, le nombre de véhicules et le degré moyen
        (nombre moyen de voisins par véhicule).
    """
    pas = np.median(np.diff(np.sort(fcd["t"].unique())))
    t_premier, t_dernier = fcd["t"].min(), fcd["t"].max()
    actifs: dict[tuple[str, str], float] = {}   # lien -> instant d'apparition
    termines = []
    lignes_instants = []

    for t, groupe in fcd.groupby("t", sort=True):
        ids = groupe["id"].to_numpy()
        paires = set()
        if len(ids) >= 2:
            arbre = cKDTree(groupe[["x", "y"]].to_numpy())
            for i, j in arbre.query_pairs(portee):
                a, b = sorted((ids[i], ids[j]))
                paires.add((a, b))
        # liens apparus
        for p in paires - actifs.keys():
            actifs[p] = t
        # liens rompus : ils existaient au pas précédent et plus maintenant
        for p in list(actifs.keys() - paires):
            debut = actifs.pop(p)
            termines.append((p[0], p[1], debut, t, t - debut, debut <= t_premier))
        n = len(ids)
        lignes_instants.append((t, n, 2 * len(paires) / n if n else 0.0))

    for p, debut in actifs.items():  # liens encore actifs à la fin de la trace
        termines.append((p[0], p[1], debut, t_dernier + pas, t_dernier + pas - debut, True))

    liens = pd.DataFrame(termines, columns=["vehicule_a", "vehicule_b", "debut", "fin", "duree", "censure"])
    instants = pd.DataFrame(lignes_instants, columns=["t", "vehicules", "degre_moyen"])
    return liens, instants


# ---------------------------------------------------------------------------
# Fiche 03 : résultats OMNeT++ (.sca)
# ---------------------------------------------------------------------------

def lire_sca(chemin: str) -> dict:
    """Lit un fichier de scalaires OMNeT++ (.sca) sans dépendance particulière.

    Renvoie un dictionnaire :
      attributs : attributs du run (configname, repetition...)
      itervars  : variables d'itération (densite, puissance...)
      scalaires : {(module, nom): valeur}
      stats     : {(module, nom): {"champs": {...}, "bins": [(borne_inf, effectif), ...]}}
    """
    res = {"attributs": {}, "itervars": {}, "scalaires": {}, "stats": {}}
    courant = None
    with open(chemin, encoding="utf-8") as f:
        for ligne in f:
            mots = ligne.split(None, 3)
            if not mots:
                continue
            cle = mots[0]
            if cle == "attr" and courant is None and len(mots) >= 3:
                res["attributs"][mots[1]] = ligne.split(None, 2)[2].strip().strip('"')
            elif cle == "itervar":
                res["itervars"][mots[1]] = ligne.split(None, 2)[2].strip().strip('"')
            elif cle == "scalar":
                module, nom, valeur = ligne.split(None, 3)[1:4]
                res["scalaires"][(module, nom)] = float(valeur)
                courant = None
            elif cle == "statistic":
                module, nom = ligne.split(None, 2)[1:3]
                courant = {"champs": {}, "bins": []}
                res["stats"][(module, nom.strip())] = courant
            elif cle == "field" and courant is not None:
                courant["champs"][mots[1]] = float(mots[2])
            elif cle == "bin" and courant is not None:
                courant["bins"].append((float(mots[1]), float(mots[2])))
            elif cle in ("run", "config", "par", "vector"):
                courant = None
    return res


def part_sous_seuil(bins: list[tuple[float, float]], seuil: float) -> float:
    """Part (en %) des valeurs d'un histogramme OMNeT++ inférieures à `seuil`.

    Exacte si `seuil` tombe sur une borne de classe (c'est le cas de 100 ms pour les
    histogrammes de délai du TP), approchée par interpolation linéaire sinon.
    """
    if not bins:
        return float("nan")
    bornes = [b for b, _ in bins] + [float("inf")]
    total = sum(n for _, n in bins)
    if total == 0:
        return float("nan")
    dessous = 0.0
    for k, (bas, n) in enumerate(bins):
        haut = bornes[k + 1]
        if haut <= seuil:
            dessous += n
        elif bas < seuil and np.isfinite(bas) and np.isfinite(haut):
            dessous += n * (seuil - bas) / (haut - bas)
    return 100 * dessous / total


def lire_delais(chemin_vec: str, module: str = "CitsScenario.rsu.app[0]",
                nom: str = "endToEndDelay:vector") -> np.ndarray:
    """Lit dans un fichier de vecteurs OMNeT++ (.vec) les délais de bout en bout (en s)
    de chaque paquet reçu par la RSU. Renvoie un tableau vide si le vecteur est absent."""
    if not os.path.exists(chemin_vec):
        return np.array([])
    ident = None
    valeurs = []
    with open(chemin_vec, encoding="utf-8") as f:
        for ligne in f:
            if ligne.startswith("vector "):
                mots = ligne.split()
                if mots[2] == module and mots[3] == nom:
                    ident = mots[1]
            elif ident is not None and ligne[:1].isdigit():
                mots = ligne.split()
                if mots[0] == ident:
                    valeurs.append(float(mots[-1]))
    return np.array(valeurs)


def indicateurs(dossier: str = CAMPAGNE) -> pd.DataFrame:
    """Calcule les indicateurs réseau de chaque run trouvé dans `dossier`.

    Une ligne par run : protocole, densite, repetition (et puissance si elle varie),
    paquets envoyés et reçus, PDR (%), NRL, délai moyen, médian, 95e centile et maximal (ms),
    part des paquets livrés en moins de 100 ms (%),
    et les trames émises par nature (données, perception, routage, MAC, ARP).
    """
    lignes = []
    for chemin in sorted(glob.glob(os.path.join(dossier, "*.sca"))):
        r = lire_sca(chemin)
        sc = r["scalaires"]
        envoyes = sum(v for (m, n), v in sc.items() if n == "packetSent:count" and ".app[1]" in m)
        recus = sc.get(("CitsScenario.rsu.app[0]", "packetReceived:count"), 0.0)
        mon = "CitsScenario.monitor"
        delai = r["stats"].get(("CitsScenario.rsu.app[0]", "endToEndDelay:histogram"), {"champs": {}, "bins": []})
        ligne = {
            "protocole": r["attributs"].get("configname", "?").replace("Campagne_", ""),
            "densite": r["itervars"].get("densite", "?"),
            "repetition": int(r["attributs"].get("repetition", 0)),
            "envoyes": envoyes,
            "recus": recus,
            "pdr": 100 * recus / envoyes if envoyes else float("nan"),
            "nrl": sc.get((mon, "txRouting:count"), float("nan")) / recus if recus else float("nan"),
            "delai_moyen_ms": 1000 * delai["champs"].get("mean", float("nan")),
            "delai_median_ms": float("nan"),
            "delai_p95_ms": float("nan"),
            "delai_max_ms": 1000 * delai["champs"].get("max", float("nan")),
            "sous_100ms": part_sous_seuil(delai["bins"], 0.100),
            "tx_donnees": sc.get((mon, "txData:count"), float("nan")),
            "tx_perception": sc.get((mon, "txPerception:count"), float("nan")),
            "tx_routage": sc.get((mon, "txRouting:count"), float("nan")),
            "tx_mac": sc.get((mon, "txMacControl:count"), float("nan")),
            "tx_arp": sc.get((mon, "txArp:count"), float("nan")),
            "fichier": os.path.basename(chemin),
        }
        # délais paquet par paquet (fichier .vec du même run) : médiane, 95e centile et
        # part sous 100 ms exacts ; à défaut, la part sous 100 ms est estimée sur l'histogramme
        d = lire_delais(chemin[:-4] + ".vec")
        if len(d):
            ligne["delai_median_ms"] = 1000 * np.median(d)
            ligne["delai_p95_ms"] = 1000 * np.percentile(d, 95)
            ligne["sous_100ms"] = 100 * (d < 0.100).mean()
        if "puissance" in r["itervars"]:
            ligne["puissance"] = r["itervars"]["puissance"]
        lignes.append(ligne)
    if not lignes:
        raise FileNotFoundError(f"Aucun fichier .sca dans {dossier}")
    df = pd.DataFrame(lignes)
    ordre = [d for d in ("faible", "moyenne", "forte") if d in set(df["densite"])]
    if ordre:
        df["densite"] = pd.Categorical(df["densite"], categories=ordre, ordered=True)
    return df


def moyenne_ic(df: pd.DataFrame, colonne: str, par: list[str], niveau: float = 0.95) -> pd.DataFrame:
    """Moyenne et demi-largeur de l'intervalle de confiance (loi de Student) de `colonne`, par groupe."""
    def resume(serie):
        x = serie.dropna().to_numpy()
        n = len(x)
        m = x.mean() if n else float("nan")
        if n >= 2:
            demi = stats.t.ppf(0.5 + niveau / 2, n - 1) * x.std(ddof=1) / np.sqrt(n)
        else:
            demi = float("nan")
        return pd.Series({"moyenne": m, "ic": demi, "n": n})
    return df.groupby(par, observed=True)[colonne].apply(resume).unstack().reset_index()


# ---------------------------------------------------------------------------
# Fiche 04 : perception élargie
# ---------------------------------------------------------------------------

def qualite_perception(prefixe: str, rayon: float = 300.0) -> pd.DataFrame:
    """Confronte, chaque seconde, ce que chaque véhicule sait de ses voisins à la réalité.

    `prefixe` est le chemin d'un run sans extension, par exemple
    ".../Campagne_AODV-densite=moyenne-#0" : on lit alors "<prefixe>-positions.csv"
    et "<prefixe>-perception.csv".

    Pour chaque instant t du journal des positions, et pour chaque paire (récepteur, voisin)
    réellement à moins de `rayon` mètres, on cherche le dernier message de perception
    du voisin reçu par le récepteur avant t. L'âge de l'information est t - (instant
    d'émission de ce message) ; il vaut l'infini si aucun message n'a jamais été reçu.

    Les deux premières secondes du journal sont écartées (aucun message n'a encore pu
    être reçu). Colonnes renvoyées : t, recepteur, emetteur, distance (m), aoi (s).
    """
    pos = pd.read_csv(prefixe + "-positions.csv", sep=";", dtype={"noeud": str})
    pos = pos[pos["noeud"] != "rsu"].copy()
    pos["noeud"] = pos["noeud"].astype(int)
    rec = pd.read_csv(prefixe + "-perception.csv", sep=";")

    paires = []
    for t, g in pos.groupby("t", sort=True):
        if len(g) < 2:
            continue
        xy = g[["x", "y"]].to_numpy()
        ids = g["noeud"].to_numpy()
        for i, j in cKDTree(xy).query_pairs(rayon):
            d = float(np.hypot(*(xy[i] - xy[j])))
            paires.append((t, ids[i], ids[j], d))
            paires.append((t, ids[j], ids[i], d))
    voisins = pd.DataFrame(paires, columns=["t", "recepteur", "emetteur", "distance"])

    voisins["t"] = voisins["t"].astype(float)
    # Le journal de perception ne commence qu'à la fin de la chauffe : pendant les toutes
    # premières secondes, personne n'a encore rien reçu. On écarte ces instants.
    if len(rec):
        voisins = voisins[voisins["t"] >= rec["t_rx"].min() + 2.0]
    for col in ("recepteur", "emetteur"):
        voisins[col] = voisins[col].astype("int64")
        rec[col] = rec[col].astype("int64")
    voisins = voisins.sort_values("t")
    rec = rec.sort_values("t_rx")
    fusion = pd.merge_asof(voisins, rec[["t_rx", "recepteur", "emetteur", "t_tx"]],
                           left_on="t", right_on="t_rx", by=["recepteur", "emetteur"],
                           direction="backward")
    fusion["aoi"] = (fusion["t"] - fusion["t_tx"]).fillna(np.inf)
    return fusion[["t", "recepteur", "emetteur", "distance", "aoi"]].reset_index(drop=True)


def resume_perception(q: pd.DataFrame, validite: float = 1.0) -> pd.Series:
    """Résume la qualité de perception d'un run.

    completude : part des voisins réels connus par une information de moins de `validite` s (%)
    aoi_mediane, aoi_p95 : âge de l'information parmi les voisins connus (ms)
    """
    connus = q["aoi"] <= validite
    aoi = q.loc[connus, "aoi"]
    return pd.Series({
        "completude": 100 * connus.mean(),
        "aoi_mediane_ms": 1000 * aoi.median(),
        "aoi_p95_ms": 1000 * aoi.quantile(0.95),
        "paires_observees": len(q),
    })


def runs_perception(dossier: str = CAMPAGNE) -> list[str]:
    """Liste les préfixes des runs qui possèdent un journal de perception."""
    fichiers = sorted(glob.glob(os.path.join(dossier, "*-perception.csv")))
    return [f[: -len("-perception.csv")] for f in fichiers]


def decrire_run(prefixe: str) -> dict:
    """Extrait du nom d'un run sa configuration, sa densité, sa répétition (et sa puissance)."""
    nom = os.path.basename(prefixe)
    infos = {"protocole": nom.split("-")[0].replace("Campagne_", "")}
    m = re.search(r"densite=([a-z]+)", nom)
    infos["densite"] = m.group(1) if m else "?"
    m = re.search(r"puissance=([0-9.]+mW)", nom)
    if m:
        infos["puissance"] = m.group(1)
    m = re.search(r"#(\d+)$", nom)
    infos["repetition"] = int(m.group(1)) if m else 0
    return infos


def courbes_ic(ax, df: pd.DataFrame, colonne: str, x: str = "densite", series: str = "protocole") -> pd.DataFrame:
    """Trace la moyenne de `colonne` en fonction de `x`, une courbe par valeur de `series`,
    avec l'intervalle de confiance à 95 % en barres d'erreur. Renvoie le tableau tracé."""
    resume = moyenne_ic(df, colonne, [series, x])
    categories = list(resume[x].cat.categories) if hasattr(resume[x], "cat") else sorted(resume[x].unique())
    noms = sorted(resume[series].unique())
    for k, nom in enumerate(noms):
        g = resume[resume[series] == nom]
        pos = [categories.index(v) + (k - (len(noms) - 1) / 2) * 0.06 for v in g[x]]
        ax.errorbar(pos, g["moyenne"], yerr=g["ic"], marker="o", capsize=4, label=nom)
    ax.set_xticks(range(len(categories)))
    ax.set_xticklabels([str(c) for c in categories])
    ax.set_xlabel(x)
    ax.grid(alpha=0.3)
    ax.legend()
    return resume


def enregistrer(fig, nom: str) -> str:
    """Enregistre une figure matplotlib dans analyse/figures/ et renvoie son chemin."""
    os.makedirs(FIGURES, exist_ok=True)
    chemin = os.path.join(FIGURES, nom)
    fig.savefig(chemin, dpi=150, bbox_inches="tight")
    print(f"Figure enregistrée : {chemin}")
    return chemin
