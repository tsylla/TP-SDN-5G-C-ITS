# Fiche 03 : analyser une campagne de simulations

**Séance 2, environ 60 minutes**

En séance 1, vous avez obtenu un chiffre par protocole. C'est un bon début, mais un seul run peut tomber sur un trafic particulièrement favorable, ou au contraire sur une voiture relais qui quitte le quartier au mauvais moment. Pour conclure sérieusement, il faut **répéter** les expériences et **faire varier** les conditions.

C'est ce qui a été fait pour vous : une campagne de 60 simulations a tourné pendant une nuit. Votre travail consiste à en tirer des conclusions solides, chiffres et graphiques à l'appui. C'est le cœur du TP.

---

## 1. Le plan d'expériences (5 min)

La campagne croise deux facteurs :

| Facteur | Valeurs |
|---|---|
| Protocole de routage | AODV, DSR, DSDV, GPSR |
| Densité de trafic | faible, moyenne, forte |

Chaque combinaison est répétée **5 fois**, avec des graines aléatoires différentes, et un sous-ensemble différent de voitures sources à chaque fois. Cela fait 4 × 3 × 5 = 60 runs. Chaque run simule 205 s, et les mesures portent sur la fenêtre de 100 à 200 s, comme vos runs de la séance 1.

Un détail de conception compte pour l'interprétation : le nombre de voitures **sources** est à peu près le même quelle que soit la densité (une quinzaine). Quand la densité augmente, on ajoute donc des voitures qui relaient et qui encombrent le canal, mais pas de trafic de données supplémentaire.

Les fichiers se trouvent dans `~/tp-cits-vanet/resultats-precalcules/`. Pour chaque run, vous y trouverez :

- un fichier `.sca` avec les scalaires (paquets envoyés et reçus, délais, trames émises par nature) ;
- un fichier `-positions.csv` avec la position de chaque voiture toutes les secondes ;
- pour la première répétition seulement, un fichier `-perception.csv` utilisé en fiche 04.

**Q1.** Pourquoi changer de graine aléatoire **et** de voitures sources à chaque répétition ? Que mesurerait-on si on gardait toujours les mêmes ?

## 2. Charger les résultats (5 min)

Placez-vous dans `~/tp-cits-vanet/analyse` et créez `fiche03_chargement.py` :

```python
import outils_tp as tp

df = tp.indicateurs()          # lit tous les .sca de resultats-precalcules/
print(len(df), "runs lus")
print(df.groupby(["protocole", "densite"], observed=True).size().unstack())
df.to_csv("campagne.csv", index=False)
print(df[["protocole", "densite", "repetition", "pdr", "nrl", "delai_moyen_ms"]].head(10).round(1))
```

Le tableau des effectifs doit afficher 5 partout. Le fichier `campagne.csv` contient tout ce dont vous aurez besoin ; vous pouvez aussi l'ouvrir dans un tableur pour le parcourir.

## 3. Rappel des indicateurs (5 min)

Prenez le temps de bien relire ces définitions : la moitié des erreurs d'interprétation viennent d'un indicateur mal compris.

**Taux de livraison (PDR, *Packet Delivery Ratio*).** La part des paquets envoyés par les sources qui sont effectivement arrivés à la RSU.

$$\text{PDR} = \frac{\text{paquets reçus par la RSU}}{\text{paquets envoyés par les sources}} \times 100$$

**Charge de routage normalisée (NRL, *Normalized Routing Load*).** Le nombre de trames de contrôle du routage émises sur le canal radio pour chaque paquet de données livré. Une trame relayée par trois voitures compte trois fois : c'est bien le coût réel sur le canal.

$$\text{NRL} = \frac{\text{trames de routage émises (tous sauts confondus)}}{\text{paquets reçus par la RSU}}$$

**Délai de bout en bout.** Le temps entre la création d'un paquet par la source et sa réception par la RSU, **pour les paquets livrés uniquement**. Gardez ce « uniquement » en tête : il réserve une surprise. On dispose de la moyenne, de la médiane et du 95e centile (la valeur sous laquelle se trouvent 95 % des délais). Ne vous étonnez pas d'une moyenne bien plus forte que la médiane : quelques paquets qui attendent plusieurs secondes une route suffisent à tirer la moyenne vers le haut.

**Part sous 100 ms.** La proportion des paquets livrés en moins de 100 ms.

## 4. Le taux de livraison (15 min)

Créez `fiche03_pdr.py` :

```python
import matplotlib.pyplot as plt
import pandas as pd
import outils_tp as tp

df = pd.read_csv("campagne.csv")
df["densite"] = pd.Categorical(df["densite"], ["faible", "moyenne", "forte"], ordered=True)

fig, ax = plt.subplots(figsize=(6, 4))
resume = tp.courbes_ic(ax, df, "pdr")
ax.set_ylabel("taux de livraison (%)")
ax.set_ylim(0, 100)
tp.enregistrer(fig, "fiche03_pdr.png")
print(resume.round(1).to_string(index=False))
```

Chaque point est la moyenne des 5 répétitions ; la barre d'erreur est l'**intervalle de confiance à 95 %**. En simplifiant : si l'on refaisait la campagne, la vraie moyenne aurait de fortes chances de se trouver dans cette barre. Deux barres qui ne se chevauchent pas indiquent une différence qu'on peut considérer comme réelle ; deux barres qui se chevauchent largement invitent à la prudence.

**Q2.** Classez les protocoles selon leur taux de livraison à densité moyenne. Les écarts sont-ils significatifs, au sens des intervalles de confiance ?

**Q3.** Comment le taux de livraison évolue-t-il avec la densité, pour chaque protocole ? Reprenez votre tableau de la fiche 01 (nombre de voisins, durée des liens) et proposez une explication. Attention : plus de voitures, c'est aussi plus de relais possibles, mais aussi plus de monde qui parle sur le même canal.

**Q4.** GPSR ne retient aucune route et se contente d'envoyer le paquet au voisin le plus proche de la RSU. Pourquoi cette stratégie, si séduisante sur le papier, peut-elle échouer dans un quartier urbain ? Pensez aux impasses, aux rues qui ne mènent pas vers la RSU, et à l'âge des positions annoncées par les balises.

## 5. Le coût du routage et le délai (15 min)

À vous de jouer. En vous inspirant du script précédent, tracez trois nouvelles figures :

1. la NRL en fonction de la densité, **avec une échelle logarithmique** (`ax.set_yscale("log")`), vous comprendrez vite pourquoi ;
2. le délai médian (`delai_median_ms`) et le 95e centile (`delai_p95_ms`), ce dernier lui aussi en échelle logarithmique ;
3. la part des paquets livrés en moins de 100 ms (`sous_100ms`).

**Q5.** Quel protocole a la charge de routage la plus élevée ? D'où vient-elle ? Pourquoi augmente-t-elle avec la densité ? Rappelez-vous ce que fait DSDV toutes les 5 secondes, et combien de voitures doivent relayer chaque annonce.

**Q6.** Comparez la NRL d'AODV et celle de DSR. Les deux sont réactifs : qu'est-ce qui, dans leur fonctionnement, peut expliquer l'écart ?

**Q7.** Pour AODV, comparez la médiane et le 95e centile du délai : d'où viennent les paquets très en retard ? Ensuite, un protocole affiche un délai très bas alors que son taux de livraison est médiocre. Ce délai est-il vraiment une bonne nouvelle ? Relisez la définition du délai dans la section 3 et expliquez le piège. On parle de **biais du survivant**.

## 6. Qui occupe le canal radio ? (10 min)

Le moniteur de la simulation a compté toutes les trames émises, classées par nature. Regardons comment le canal est partagé, à densité moyenne :

```python
import matplotlib.pyplot as plt
import pandas as pd
import outils_tp as tp

df = pd.read_csv("campagne.csv")
natures = {"tx_donnees": "données V2I", "tx_perception": "perception V2V",
           "tx_routage": "contrôle de routage", "tx_mac": "acquittements MAC", "tx_arp": "ARP"}
duree_mesure = 100   # secondes (de 100 à 200 s)

m = df[df["densite"] == "moyenne"].groupby("protocole")[list(natures)].mean() / duree_mesure
fig, ax = plt.subplots(figsize=(7, 4))
m.rename(columns=natures).plot.bar(stacked=True, ax=ax, rot=0)
ax.set_ylabel("trames émises par seconde (tout le quartier)")
tp.enregistrer(fig, "fiche03_canal.png")
print(m.rename(columns=natures).round(0))
```

**Q8.** Pour chaque protocole, quelle part des trames émises sert réellement à transporter des données ? Le trafic de perception (fiche 04) devrait être identique pour tous les protocoles, puisque chaque voiture émet le même message deux fois par seconde. Vérifiez-le en densité forte (changez `"moyenne"` en `"forte"` dans le script) : un protocole fait-il exception ? Que deviennent les messages qu'une voiture n'arrive pas à émettre quand le canal est saturé ?

**Q9.** Calculez, pour chaque protocole, le rapport `tx_donnees / recus`. Il donne le nombre moyen de transmissions radio nécessaires par paquet livré (sauts et retransmissions compris). Que vous apprend-il sur GPSR ?

## 7. Synthèse (5 min)

Remplissez ce tableau pour la densité moyenne (moyenne et intervalle de confiance) :

| Protocole | PDR (%) | NRL | Délai médian (ms) | Part < 100 ms (%) |
|---|---|---|---|---|
| AODV | | | | |
| DSR | | | | |
| DSDV | | | | |
| GPSR | | | | |

**Q10.** Un exploitant routier vous demande lequel de ces quatre protocoles choisir pour faire remonter des données de trafic vers ses RSU. Répondez-lui en cinq lignes maximum, en vous appuyant sur vos chiffres, et en précisant au moins une limite de notre étude (pensez à la propagation sans bâtiments, au trafic applicatif choisi, ou aux implémentations utilisées).

Revenez enfin à vos paris de la fiche 02 et à votre pronostic de la fiche 01. Aviez-vous vu juste ?
