# Fiche 00 : prise en main de la machine virtuelle

**Séance 1, environ 30 minutes**

Bienvenue dans ce TP. Pendant deux séances, vous allez faire rouler quelques centaines de voitures dans un vrai quartier de Mérignac, les équiper d'une radio 802.11p, et regarder ce qui se passe quand elles essaient de communiquer entre elles et avec une unité de bord de route (RSU). Vous verrez assez vite que « communiquer en roulant » est beaucoup moins simple qu'il n'y paraît.

Cette première fiche est volontairement courte. L'objectif est que tout fonctionne sur votre poste et que vous compreniez comment les logiciels s'articulent. Le reste du TP repose là-dessus.

À la fin de cette fiche, vous saurez :

- démarrer la machine virtuelle et vérifier qu'elle est complète ;
- expliquer le rôle de SUMO, d'OMNeT++, de Veins et d'INET ;
- lancer une simulation couplée et la regarder tourner dans les deux fenêtres.

---

## 1. Importer la machine virtuelle (5 min)

La machine virtuelle (VM) contient tout le nécessaire : rien à installer, rien à compiler.

1. Dans VirtualBox (ou VMware), faites **Fichier > Importer un appareil virtuel** et choisissez le fichier `tp-cits-vanet.ova` fourni.
2. Si votre poste le permet, donnez-lui **4 processeurs et 8 Go de mémoire**. Avec moins, cela fonctionnera, mais plus lentement.
3. Démarrez la VM. La session `etudiant` s'ouvre automatiquement.

> Si l'import échoue ou si la VM refuse de démarrer, appelez l'enseignant tout de suite plutôt que de chercher seul : c'est souvent un réglage de virtualisation du poste, et cela se règle en deux minutes.

## 2. Faire le tour du propriétaire (5 min)

Ouvrez un terminal (Ctrl+Alt+T) et tapez les commandes suivantes une par une. Prenez le temps de lire ce qu'elles affichent.

```bash
ls ~/src                 # les logiciels : omnetpp-6.1, inet, veins, ...
ls ~/tp-cits-vanet       # le dépôt du TP : fiches, scénario, simulations, analyse
sumo --version | head -1 # le simulateur de trafic
opp_run -v | head -2     # le simulateur réseau
echo $SUMO_HOME          # le dossier des outils SUMO (utile en fiche 01)
```

Vous devez voir SUMO 1.22.0 et OMNeT++ 6.1. Si l'une de ces commandes répond « commande introuvable », fermez le terminal, ouvrez-en un nouveau et réessayez : l'environnement est chargé à l'ouverture de chaque terminal.

Le dépôt `~/tp-cits-vanet` est organisé ainsi :

| Dossier | Ce qu'on y trouve |
|---|---|
| `docs/` | les fiches que vous êtes en train de lire |
| `scenario/merignac/` | le quartier (réseau routier, bâtiments) et le trafic, au format SUMO |
| `simulations/` | la configuration des simulations réseau (`omnetpp.ini`) et les scripts de lancement |
| `analyse/` | une petite boîte à outils Python (`outils_tp.py`) et vos propres scripts |
| `resultats-precalcules/` | les résultats d'une grande campagne de simulations, utilisés en séance 2 |

## 3. Comprendre qui fait quoi (5 min)

Une simulation de réseau véhiculaire mélange deux mondes qui n'ont rien à voir : la circulation (des voitures, des feux, des priorités) et les télécommunications (des ondes, des trames, des protocoles). Plutôt que d'écrire un logiciel géant qui ferait tout, on fait collaborer deux simulateurs spécialisés.

```mermaid
flowchart LR
    subgraph Trafic
        SUMO["SUMO<br/>voitures, routes, feux"]
    end
    subgraph Réseau
        direction TB
        VEINS["Veins<br/>synchronisation et mobilité"]
        INET["INET<br/>802.11p, IPv4, UDP,<br/>AODV, DSR, DSDV, GPSR"]
        VEINS --- INET
    end
    SUMO <-- "TraCI (TCP)<br/>positions, vitesses" --> LD["veins_launchd"]
    LD <--> VEINS
```

- **SUMO** fait rouler les voitures dans les rues de Mérignac. Il ne sait rien des radios.
- **OMNeT++** est le moteur de simulation à événements discrets. Avec la bibliothèque **INET**, il modélise tout ce qui touche au réseau : la propagation radio, la couche MAC 802.11p, IP, UDP et les protocoles de routage.
- **Veins** fait le lien. Toutes les 0,1 seconde, il demande à SUMO où sont les voitures, crée un nœud réseau quand une voiture entre dans le quartier, le déplace, puis le détruit quand elle en sort.
- **TraCI** est le protocole qu'ils utilisent pour se parler, par une simple connexion TCP.
- **`veins_launchd`** est un petit démon : quand OMNeT++ démarre une simulation, il lance pour lui une copie de SUMO et relaie la connexion.

Retenez surtout ceci : **dans nos simulations, les nœuds réseau naissent et meurent au rythme de la circulation.** C'est une différence de taille avec les réseaux que vous avez simulés jusqu'ici, et ce sera au cœur des difficultés des protocoles de routage.

## 4. Mérignac vu par SUMO seul (5 min)

Commençons par le trafic seul, sans aucun réseau.

```bash
cd ~/tp-cits-vanet/scenario/merignac
sumo-gui -c merignac.moyenne.sumo.cfg
```

Dans la fenêtre qui s'ouvre, réglez le champ **Delay** (en haut) sur 50 ms, puis cliquez sur le bouton vert ▶. Laissez tourner une minute de temps simulé. Zoomez avec la molette, cliquez sur une voiture pour voir sa vitesse et sa route.

Le quartier fait environ 1,6 km de côté. Trois niveaux de trafic ont été préparés : `faible`, `moyenne` et `forte`, qui correspondent à une voiture qui entre dans le quartier toutes les 2 s, 1 s et 0,5 s.

Fermez sumo-gui quand vous avez vu ce qu'il fallait voir.

## 5. Premier run couplé (10 min)

Il vous faut **deux terminaux** côte à côte.

**Terminal 1** : lancez le démon, en lui demandant d'ouvrir SUMO avec son interface graphique.

```bash
~/src/veins/bin/veins_launchd -vv -c sumo-gui
```

Il affiche `Listening on port 9999` puis attend. C'est normal, laissez-le ouvert.

**Terminal 2** : lancez une simulation réseau avec l'interface graphique d'OMNeT++.

```bash
cd ~/tp-cits-vanet/simulations
./run -u Qtenv -c AODV
```

La fenêtre Qtenv s'ouvre, mais rien ne bouge encore. Cliquez sur **Run** (ou appuyez sur F5). C'est à ce moment seulement qu'OMNeT++ contacte le démon, qui lance SUMO : la fenêtre sumo-gui apparaît alors. Il peut falloir appuyer aussi sur ▶ dans sumo-gui.

Observez les deux fenêtres pendant quelques dizaines de secondes de temps simulé. Les voitures apparaissent dans SUMO, et des nœuds `node[...]` apparaissent en même temps dans Qtenv. Vous voyez aussi la RSU, l'antenne fixe placée au carrefour central.

> **Le journal du démon affiche `Error ([Errno 111] Connection refused)` ?** Ce n'est pas une erreur. Le démon essaie de joindre SUMO un peu avant que celui-ci soit prêt, puis réessaie. Tant que la ligne suivante dit `Starting proxy mode`, tout va bien.

Pour arrêter proprement : bouton **Stop** dans Qtenv, puis fermez Qtenv, puis Ctrl+C dans le terminal 1.

## 6. Les fichiers à connaître

Vous n'avez pas besoin de tout comprendre maintenant. Gardez simplement ce tableau sous le coude : vous y reviendrez.

| Fichier | Rôle |
|---|---|
| `scenario/merignac/merignac.net.xml` | le réseau routier, issu d'OpenStreetMap |
| `scenario/merignac/merignac.<densite>.rou.xml` | les trajets des voitures, pour chaque densité |
| `scenario/merignac/merignac.<densite>.sumo.cfg` | la configuration SUMO qui assemble le tout |
| `scenario/merignac/merignac.<densite>.launchd.xml` | la liste des fichiers que le démon envoie à SUMO |
| `simulations/omnetpp.ini` | tous les paramètres des simulations réseau |
| `simulations/results/*.sca` | les résultats chiffrés de vos runs (scalaires) |
| `simulations/results/*.csv` | les journaux de positions et de perception (fiche 04) |

## Questions

Répondez brièvement, en quelques lignes chacune.

**Q1.** Pourquoi faut-il deux simulateurs ? Qu'est-ce qui serait difficile si OMNeT++ devait aussi gérer les feux, les priorités et les embouteillages ?

**Q2.** Veins interroge SUMO toutes les 0,1 s. Une voiture roule à 50 km/h : de combien de mètres avance-t-elle entre deux mises à jour ? Est-ce gênant pour une simulation radio dont la portée est de quelques centaines de mètres ?

**Q3.** Dans Qtenv, les nœuds n'ont pas tous des numéros consécutifs (par exemple `node[12]` puis `node[15]`). Pourquoi, d'après vous ?

**Q4.** Citez une conséquence concrète, pour un protocole de routage, du fait que les nœuds apparaissent et disparaissent en permanence.
