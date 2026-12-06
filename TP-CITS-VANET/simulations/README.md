# Simulations OMNeT++ (Veins + INET) du TP

## Contenu

| Fichier | Rôle |
|---|---|
| `omnetpp.ini` | Configurations : runs étudiants, option puissance, campagne complète |
| `src/tpcits/CitsScenario.ned` | Réseau : gestionnaire TraCI, RSU fixe, moniteur, véhicules |
| `src/tpcits/CitsMonitor.*` | Moniteur : comptage des trames par nature, journaux CSV |
| `build.sh` | Compilation de la bibliothèque `libtpcits.so` (une fois, à la construction de la VM) |
| `run` | Lancement d'une simulation (`./run -u Cmdenv -c AODV`) |
| `campagne.sh` | Campagne complète (60 runs, densité par densité) vers `../resultats-precalcules/` |

## Modèle simulé

- **Véhicules** : créés et détruits au rythme de SUMO (scénario Mérignac, trois densités).
- **RSU** : fixe, sur le carrefour le plus central (position calculée par `scenario/merignac/generate_geometry.py`).
- **Radio** : IEEE 802.11p (mode OCB), 6 Mbit/s, 20 mW, propagation en espace libre, sans obstacles.
- **Trafic V2I** : 2 paquets/s de 512 octets vers la RSU (routage multi-sauts), émis par un véhicule sur 5, 10 ou 20 selon la densité (faible, moyenne, forte), soit une quinzaine de sources dans tous les cas.
- **Perception V2V** : chaque véhicule diffuse à un saut un message de 300 octets à 2 Hz (carte locale simplifiée).
- **Fenêtre de mesure** : de t = 100 s (fin de la chauffe) à t = 200 s (arrêt des sources) ; runs de 205 s.

| Protocole | Famille | Implémentation | Réglages |
|---|---|---|---|
| AODV | réactif, saut par saut | INET | par défaut |
| DSR | réactif, routage par la source | INETMANET (DSR-UU) | par défaut |
| DSDV | proactif, vecteur de distance | INET | par défaut |
| GPSR | géographique | INET | balises 1 s, validité des voisins 3 s |

OLSR (INETMANET) a été écarté : lors des essais, il plante (erreur de segmentation dans le calcul
de la table de routage) vers 140 s simulées et il est environ 20 fois plus lent qu'AODV.

## Résultats produits par run

| Fichier | Contenu |
|---|---|
| `<run>.sca` | Scalaires : envois des sources, réceptions et délai à la RSU, trames émises par nature |
| `<run>-positions.csv` | Position et vitesse de chaque nœud, toutes les secondes, à partir de t = 100 s |
| `<run>-perception.csv` | Chaque réception d'un message de perception : instant, récepteur, émetteur, instant d'émission |

Scalaires du moniteur (`CitsScenario.monitor`), comptés sur la fenêtre de mesure :
`txData`, `txPerception`, `txRouting`, `txMacControl` (acquittements 802.11), `txArp`
(`:count` en trames, `:bytes` en octets), et le détail `txRouting:<type de paquet>`.

Indicateurs de la fiche 03 :

- PDR = `rsu.app[0].packetReceived:count` / somme des `node[*].app[1].packetSent:count`
- NRL = `monitor.txRouting:count` / `rsu.app[0].packetReceived:count` (trames de routage émises à chaque saut, par paquet livré)
- Délai = `rsu.app[0].endToEndDelay` : moyenne dans le `.sca` ; délai de chaque paquet dans le `.vec`, d'où médiane, 95e centile et part sous 100 ms (`analyse/outils_tp.py`)

## Durées de calcul mesurées (campagne Mérignac, VM à 2 cœurs, 2 runs en parallèle)

| Densité | AODV | DSR | GPSR | DSDV |
|---|---|---|---|---|
| faible (5 runs) | 1 min | 1 min | 1 min | 2 min 30 |
| moyenne (5 runs) | 3 min | 2 min | 4 min | 33 min |
| forte (5 runs) | 15 min | 10 min | 16 min | 5 h 15 |

Campagne complète : 6 h 45. DSDV en densité forte représente à lui seul près de 80 % du
temps de calcul : il inonde le réseau de ses tables même sans trafic de données. Un run court
étudiant (densité moyenne) prend environ une minute pour AODV, DSR et GPSR, et un quart
d'heure pour DSDV.

## Pourquoi la charge applicative est constante

Une première version gardait un véhicule source sur cinq quelle que soit la densité. En densité
forte, cela faisait plus de 60 sources : chaque découverte de route était relayée par des centaines
de véhicules (tempête de diffusion), et un seul run demandait plus de 12 heures de calcul.
Avec une quinzaine de sources dans tous les cas, le coût reste raisonnable et le plan
d'expériences est plus propre : seule la densité varie entre deux expériences.

