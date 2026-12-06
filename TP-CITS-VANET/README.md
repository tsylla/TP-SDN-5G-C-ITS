# TP : Traitement des données appliqué aux systèmes de transports intelligents coopératifs (C-ITS)

Travaux pratiques sur les réseaux ad hoc véhiculaires (VANETs) par couplage **SUMO / OMNeT++** (Veins + INET), sur un scénario urbain réel : un quartier de **Mérignac** (Gironde).

> Dept Télécom, S9 RSC 2026 - 2027

## Res

* **Hasnaa Aniss** - [@Email](tidiane.sylla@univ-eiffel.fr)
* **Tidiane Sylla** - [@Email](tidiane.sylla@univ-eiffel.fr)
Les rapports de TP sont à envoyer à la fin du TP à M. Sylla.

## Objectifs pédagogiques

À l'issue du TP, vous serez capable de :

1. Exploiter des traces de mobilité issues d'un simulateur de trafic (SUMO) pour caractériser un réseau véhiculaire : densité, durée de vie des liens V2V.
2. Mettre en œuvre une simulation couplée trafic / réseau (SUMO + OMNeT++ via TraCI) et en piloter une campagne paramétrée.
3. Comparer quantitativement des stratégies de routage réactives, proactives et géographiques à l'aide de métriques normalisées : taux de livraison (PDR), charge de routage normalisée (NRL), délai de bout en bout.
4. Relier ces performances réseau à la qualité de service d'une application C-ITS de perception élargie (partage de cartes locales dynamiques).

## Prérequis

- Cours théorique : architecture C-ITS, V2V / V2I, IEEE 802.11p / 802.11bd / C-V2X, protocoles de routage ad hoc.
- Notions de Linux (terminal) et de Python (pandas, matplotlib).

## Déroulé (2 séances de 2 h)

| Séance | Durée | Fiche | Contenu |
|---|---|---|---|
| 1 | 30 min | [00 - Prise en main de la VM](docs/00-prise-en-main-vm.md) | Import de la VM, vérification de la chaîne SUMO / OMNeT++ |
| 1 | 45 min | [01 - Traces de mobilité](docs/01-traces-mobilite.md) | Traces FCD, densité, durée des liens V2V |
| 1 | 45 min | [02 - Campagne de routage](docs/02-campagne-routage.md) | Runs courts AODV, DSR, DSDV, GPSR ; observation sous Qtenv |
| 2 | 60 min | [03 - Analyse des performances](docs/03-analyse-performances.md) | PDR, NRL, délai sur la campagne fournie |
| 2 | 40 min | [04 - Impact sur la perception élargie](docs/04-impact-cits-perception.md) | Âge de l'information, complétude des cartes dynamiques |
| 2 | 20 min | Option | Influence de la puissance d'émission |

Les flux de routage sont des flux V2I (véhicules vers une RSU fixe, en multi-sauts) ; le V2V
intervient dans les traces de mobilité (fiche 01) et dans la perception élargie (fiche 04).

## Protocoles de routage étudiés

| Famille | Protocole | Implémentation |
|---|---|---|
| Réactif, saut par saut | AODV | INET |
| Réactif, routage par la source | DSR | INETMANET 4.x (DSR-UU) |
| Proactif | DSDV | INET |
| Géographique | GPSR | INET |

GPSR tient lieu du protocole géographique GRP présenté en cours : GRP est propre à OPNET/Riverbed et n'existe pas dans OMNeT++.
DSDV remplace OLSR, dont l'implémentation INETMANET plante en cours de simulation (voir [simulations/README.md](simulations/README.md)).

## Pile logicielle (versions figées)

| Composant | Version | Remarque |
|---|---|---|
| Ubuntu | 22.04 LTS | Système invité de la VM |
| OMNeT++ | 6.1.0 | Version la plus récente validée par Veins 5.3.1 |
| INETMANET | 4.x, commit `e1c382c87` (base INET 4.5) | Fournit DSR et OLSR ; voir [construction de la VM](enseignant/construction-vm.md) |
| Veins + veins_inet | 5.3.1 | Couplage TraCI, mobilité SUMO vers INET |
| SUMO | 1.22.0 | Version la plus récente validée par Veins 5.3.1 |
| Python | 3.10 + pandas, matplotlib | Analyse des résultats |

## Arborescence

```
tp-cits-vanet/
├── README.md
├── docs/                     Fiches étudiantes (une par partie)
├── scenario/merignac/        Génération du scénario SUMO (OSM vers SUMO)
├── simulations/              Configurations OMNeT++, moniteur, scripts de lancement
├── analyse/                  Scripts Python d'analyse                      
└── resultats-precalcules/    Campagne complète fournie aux élèves         
```

## Données cartographiques

Le réseau routier et les bâtiments proviennent d'OpenStreetMap, © les contributeurs d'OpenStreetMap, sous licence ODbL.

