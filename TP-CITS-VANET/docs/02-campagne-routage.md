# Fiche 02 : quatre protocoles de routage sur le même quartier

**Séance 1, environ 45 minutes**

Place au réseau. Dans le quartier de Mérignac, une dizaine de voitures envoient régulièrement des données à la RSU, l'antenne fixe installée au carrefour central. Quand la voiture est trop loin pour la joindre directement, les autres voitures doivent relayer ses paquets : c'est le travail du **protocole de routage**.

Vous allez comparer quatre protocoles qui représentent les grandes familles vues en cours :

| Protocole | Famille | Idée en une phrase |
|---|---|---|
| **AODV** | réactif, saut par saut | je cherche une route seulement quand j'en ai besoin, et chaque relais retient le prochain saut |
| **DSR** | réactif, routage par la source | je cherche une route quand j'en ai besoin, et j'écris le chemin complet dans chaque paquet |
| **DSDV** | proactif | tout le monde diffuse régulièrement sa table de routage, pour qu'une route soit toujours prête |
| **GPSR** | géographique | je ne retiens pas de route : je donne le paquet au voisin le plus proche de la destination |

Tous les autres paramètres sont identiques : mêmes voitures, mêmes trajets, même radio, même trafic. Seul le routage change. C'est le principe d'une expérience bien conduite.

> **Une précision sur GPSR.** Le cours mentionne GRP, le protocole géographique d'OPNET. Il n'existe pas dans OMNeT++ ; GPSR est son équivalent le plus proche et le plus étudié.

À la fin de cette fiche, vous aurez lancé vos propres simulations, observé un protocole en action et obtenu vos premiers chiffres.

---

## 1. Lancer les quatre simulations tout de suite (5 min)

Les simulations prennent du temps : environ une minute pour AODV, DSR et GPSR, mais un bon quart d'heure pour DSDV. On les lance donc **en premier**, en parallèle, et on travaille pendant qu'elles tournent.

**Terminal 1** : le démon, cette fois sans interface graphique pour SUMO.

```bash
~/src/veins/bin/veins_launchd -vv -c sumo
```

**Terminal 2** : les quatre simulations, la plus longue en premier.

```bash
cd ~/tp-cits-vanet/simulations
mkdir -p results
for c in DSDV DSR GPSR AODV; do
  ( debut=$(date +%s); ./run -u Cmdenv -c $c > results/$c.log 2>&1
    echo ">> $c terminé (code $?) en $(( $(date +%s) - debut )) s" ) &
done
```

Le terminal vous rend la main tout de suite. Un message `>> ... terminé` s'affichera à la fin de chaque simulation. Un code 0 signifie que tout s'est bien passé ; sinon, regardez la fin du fichier `results/<protocole>.log`.

Chaque run simule 205 s : 100 s de chauffe (le temps que le quartier se remplisse, vous avez vu pourquoi en fiche 01), puis 100 s pendant lesquelles les voitures sources envoient 2 paquets de 512 octets par seconde à la RSU.

**Avant de continuer, pariez.** Pour chaque protocole, notez votre pronostic : quelle part des paquets arrivera à la RSU ? Lequel produira le plus de trafic de contrôle ? Vous comparerez avec les résultats à la fin de la fiche. Se tromper n'a aucune importance ; ce qui compte, c'est de comprendre pourquoi.

| | AODV | DSR | DSDV | GPSR |
|---|---|---|---|---|
| Paquets livrés (mon pari, en %) | | | | |
| Trafic de contrôle (classement de 1 à 4) | | | | |

## 2. Regarder AODV travailler (15 min)

Pendant que les calculs tournent, observons un protocole de près. Il faut un **second démon** avec l'interface graphique de SUMO, sur un autre port pour ne pas gêner le premier.

**Terminal 3** :

```bash
~/src/veins/bin/veins_launchd -vv -c sumo-gui -p 9998
```

**Terminal 4** :

```bash
cd ~/tp-cits-vanet/simulations
./run -u Qtenv -c Observation
```

La configuration `Observation` est un run AODV avec deux affichages en plus : les **liaisons radio** empruntées par les paquets de données (en bleu) et les **routes** complètes de bout en bout (en rouge).

Les sources ne commencent à émettre qu'à t = 100 s. Pour y arriver vite, utilisez **Simulate > Run Until...**, saisissez 100 comme temps de simulation et choisissez le mode **Fast**. Ensuite, repassez en mode **Run** normal (F5), et ralentissez avec le curseur de vitesse si besoin.

Observez pendant quelques minutes, puis répondez :

**Q1.** Combien de sauts comptent les routes les plus longues que vous voyez ? Où se trouvent les voitures qui servent de relais ?

**Q2.** Choisissez une voiture source éloignée de la RSU et suivez-la. Sa route reste-t-elle la même ? Que se passe-t-il quand un relais s'éloigne ou quitte le quartier ?

**Q3.** Avant t = 100 s, des trames radio circulent déjà alors qu'aucune donnée n'est envoyée à la RSU. De quoi s'agit-il ? (Indice : regardez la section « Applications » de `omnetpp.ini`.)

Vous pouvez fermer Qtenv (bouton Stop, puis fermer la fenêtre) et arrêter le démon du terminal 3 (Ctrl+C) quand vous avez terminé.

## 3. Lire la configuration (15 min)

Ouvrez `simulations/omnetpp.ini` dans un éditeur de texte (par exemple `gedit omnetpp.ini &`, ou `nano omnetpp.ini` si vous préférez rester dans le terminal). C'est un fichier long, mais très commenté. Vous n'avez pas à tout comprendre ; voici les passages qui comptent.

**La couche radio.** Repérez les lignes qui fixent le mode 802.11p, le débit et la puissance d'émission.

**Q4.** Quelle est la puissance d'émission des voitures ? Quel est le débit utilisé, et pourquoi n'utilise-t-on pas le débit maximal du 802.11p (27 Mbit/s) dans un réseau véhiculaire ? Pensez à la robustesse d'une modulation face au bruit.

**Les applications.** Chaque voiture porte une ou deux applications. Repérez `app[0]` et `app[1]`.

**Q5.** `app[0]` envoie des messages vers l'adresse `224.0.0.1` avec `timeToLive = 1`. Que signifient ces deux réglages ? Pourquoi ce trafic n'a-t-il pas besoin du protocole de routage ?

**Q6.** Lisez la ligne qui fixe `numApps` dans la section `[General]`. Elle est un peu cryptique : traduisez-la en français. Pourquoi la proportion de voitures sources baisse-t-elle quand la densité augmente ? Pourquoi le sous-ensemble des sources change-t-il d'une répétition à l'autre ?

**Q7.** La ligne `startTime = simTime() + uniform(0s, 0.5s)` décale le premier envoi de chaque voiture d'un temps aléatoire. Que se passerait-il, à votre avis, si toutes les voitures créées au même instant émettaient exactement en même temps ?

**Les protocoles.** Regardez les sections `[Config _AODV]`, `[Config _DSR]`, `[Config _DSDV]` et `[Config _GPSR]`.

**Q8.** Pour DSR, on ne change pas seulement un module de routage : on change le type de nœud entier (`DsrRouter`). Pourquoi, d'après ce que vous savez de DSR (où l'information de route est-elle stockée) ?

**Q9.** Pour GPSR, les intervalles de balise ont été modifiés par rapport aux valeurs par défaut d'INET (10 s et 45 s). Lisez le commentaire, puis faites le lien avec vos mesures de durée de lien de la fiche 01.

## 4. Vos premiers chiffres (10 min)

Quand les quatre messages `>> ... terminé` sont apparus (DSDV arrive en dernier), calculez les indicateurs. Dans le dossier `analyse/`, créez `fiche02_resultats.py` :

```python
import outils_tp as tp

df = tp.indicateurs(f"{tp.SIMULATIONS}/results")
df = df[df["protocole"].isin(["AODV", "DSR", "DSDV", "GPSR"])]   # on écarte le run d'observation
print(df[["protocole", "envoyes", "recus", "pdr", "nrl", "delai_moyen_ms", "delai_median_ms", "sous_100ms"]]
      .round(1).to_string(index=False))
```

Les colonnes se lisent ainsi :

- `pdr` : taux de livraison, la part des paquets envoyés qui sont arrivés à la RSU (en %) ;
- `nrl` : charge de routage normalisée, le nombre de trames de routage émises sur le canal pour chaque paquet livré ;
- `delai_moyen_ms` et `delai_median_ms` : délai moyen et délai médian de bout en bout des paquets livrés ;
- `sous_100ms` : part des paquets livrés en moins de 100 ms, un seuil souvent cité pour les applications de sécurité routière.

**Q10.** Comparez avec vos paris. Qu'est-ce qui vous surprend le plus ?

**Q11.** Ces chiffres viennent d'**une seule** simulation par protocole. Pourquoi serait-il imprudent d'en tirer des conclusions définitives ? Que faudrait-il faire ?

La réponse à la Q11 est précisément ce qui vous attend en séance 2 : une campagne de 60 simulations a été calculée pour vous, avec trois densités de trafic et cinq répétitions de chaque expérience. Pensez à garder vos réponses et votre tableau de la fiche 01 : vous en aurez besoin.
