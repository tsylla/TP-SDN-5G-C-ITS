# Fiche 04 : et pour la perception élargie, qu'est-ce que ça change ?

**Séance 2, environ 40 minutes (plus 20 minutes facultatives)**

Jusqu'ici, nous avons regardé le réseau pour lui-même : des paquets qui partent, des paquets qui arrivent. Mais un réseau véhiculaire n'existe que pour servir des applications. Revenons donc à l'une des plus prometteuses vues en cours : la **perception élargie**.

L'idée est simple. Chaque voiture voit son environnement immédiat avec ses capteurs (caméras, radars, lidar). Si elle partage ce qu'elle perçoit avec ses voisines, chacune dispose d'une **carte locale dynamique** bien plus large que ce que ses propres capteurs couvrent : la voiture masquée par un camion, le piéton derrière l'angle de la rue. En Europe, ce service est normalisé par l'ETSI sous le nom de *Collective Perception* (messages CPM).

Dans nos simulations, cette application est modélisée de façon simplifiée :

- chaque voiture diffuse, **deux fois par seconde**, un message de 300 octets qui résume sa carte locale ;
- ce message part **à un seul saut** (`224.0.0.1`, TTL = 1) : il n'utilise pas le protocole de routage, il est simplement entendu par les voitures à portée ;
- il n'est **pas acquitté** : s'il est perdu, personne ne le renvoie.

La question de cette fiche est donc subtile : **un protocole de routage peut-il dégrader une application qu'il ne transporte même pas ?**

---

## 1. Deux indicateurs pour juger une carte dynamique (5 min)

Pour une voiture A et une voisine B réellement située à moins de 300 m, on regarde à chaque seconde ce que A sait de B.

**L'âge de l'information (AoI, *Age of Information*).** Le temps écoulé depuis l'émission du dernier message de B reçu par A. Si B émet toutes les 0,5 s et que tout arrive, l'AoI oscille entre presque 0 et 0,5 s. Chaque message perdu le fait grimper de 0,5 s supplémentaire.

**La complétude.** La part des voisines réelles de A que A connaît par une information de moins d'**une seconde**. Au-delà, on considère la position trop ancienne pour être utile : à 50 km/h, une voiture parcourt 14 m en une seconde.

**Q1.** Si aucun message n'était jamais perdu, quelle serait la valeur médiane de l'AoI ? (Raisonnez sur un message émis toutes les 0,5 s, observé à un instant quelconque.)

## 2. Un run à la loupe (10 min)

Dans `~/tp-cits-vanet/analyse`, créez `fiche04_un_run.py` :

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import outils_tp as tp

runs = tp.runs_perception()
print(len(runs), "runs disposent d'un journal de perception")
prefixe = [r for r in runs if tp.decrire_run(r)["protocole"] == "AODV" and "moyenne" in r][0]
print("Run étudié :", prefixe)

q = tp.qualite_perception(prefixe, rayon=300)
print(q.head())
print(tp.resume_perception(q, validite=1.0).round(1))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))

# complétude selon la distance entre les deux voitures
q["tranche"] = pd.cut(q["distance"], bins=range(0, 301, 25))
par_distance = q.groupby("tranche", observed=True)["aoi"].apply(lambda a: 100 * (a <= 1.0).mean())
ax1.plot([i.mid for i in par_distance.index], par_distance.values, marker="o")
ax1.set_xlabel("distance entre les deux voitures (m)")
ax1.set_ylabel("complétude (%)")
ax1.grid(alpha=0.3)

# distribution de l'âge de l'information
aoi = q.loc[np.isfinite(q["aoi"]) & (q["aoi"] <= 3), "aoi"]
ax2.hist(aoi, bins=60)
ax2.axvline(1.0, color="red", linestyle="--", label="seuil de validité (1 s)")
ax2.set_xlabel("âge de l'information (s)")
ax2.set_ylabel("nombre d'observations")
ax2.legend()
tp.enregistrer(fig, "fiche04_un_run.png")
```

Chaque ligne du tableau `q` est une observation : à l'instant `t`, le récepteur `recepteur` a pour voisine réelle la voiture `emetteur`, à `distance` mètres, et la dernière nouvelle qu'il en a reçue date de `aoi` secondes (`inf` s'il n'en a jamais rien reçu).

**Q2.** La médiane de l'AoI est-elle proche de votre réponse à la Q1 ? Sinon, que traduit l'écart ?

**Q3.** Comment la complétude évolue-t-elle avec la distance ? Les voitures lointaines sont-elles moins bien connues uniquement parce que le signal est plus faible ? Pensez aux collisions : deux voitures qui ne s'entendent pas l'une l'autre peuvent émettre en même temps vers une troisième (le problème du **terminal caché**).

**Q4.** Au-delà de 0,5 s, l'histogramme de l'AoI forme des paliers successifs d'environ 0,5 s de large, de plus en plus bas. À quoi correspond chacun de ces paliers ?

## 3. Tous les protocoles, toutes les densités (15 min)

Le journal de perception est disponible pour la première répétition de chaque combinaison, soit 12 runs. Créez `fiche04_comparaison.py` (le calcul prend une à deux minutes) :

```python
import matplotlib.pyplot as plt
import pandas as pd
import outils_tp as tp

lignes = []
for prefixe in tp.runs_perception():
    q = tp.qualite_perception(prefixe, rayon=300)
    lignes.append({**tp.decrire_run(prefixe), **tp.resume_perception(q, validite=1.0).to_dict()})
    print("traité :", prefixe.split("/")[-1])

perception = pd.DataFrame(lignes)
perception.to_csv("perception.csv", index=False)

tableau = perception.pivot_table(index="protocole", columns="densite", values="completude")
print("\nComplétude (%) :")
print(tableau[["faible", "moyenne", "forte"]].round(1))

fig, ax = plt.subplots(figsize=(6, 4))
for proto, g in perception.groupby("protocole"):
    g = g.set_index("densite").loc[["faible", "moyenne", "forte"]]
    ax.plot(g.index, g["completude"], marker="o", label=proto)
ax.set_xlabel("densite")
ax.set_ylabel("complétude de la carte (%)")
ax.grid(alpha=0.3)
ax.legend()
tp.enregistrer(fig, "fiche04_completude.png")
```

**Q5.** Comment la complétude évolue-t-elle avec la densité ? Un même message de perception a plus de voisines à informer quand la densité augmente : est-ce un avantage ou un inconvénient pour le canal ?

**Q6.** À densité égale, la complétude varie-t-elle selon le protocole de routage ? Pourtant, les messages de perception n'utilisent pas le routage. Proposez une explication. (Indice : votre figure `fiche03_canal.png`.)

Pour en avoir le cœur net, croisons la qualité de perception avec la charge du canal mesurée en fiche 03 :

```python
import matplotlib.pyplot as plt
import pandas as pd
import outils_tp as tp

perception = pd.read_csv("perception.csv")
campagne = pd.read_csv("campagne.csv")
campagne = campagne[campagne["repetition"] == 0]
campagne["trames_par_s"] = campagne[["tx_donnees", "tx_perception", "tx_routage", "tx_mac", "tx_arp"]].sum(axis=1) / 100

fusion = perception.merge(campagne, on=["protocole", "densite", "repetition"])
fig, ax = plt.subplots(figsize=(6, 4))
for proto, g in fusion.groupby("protocole"):
    ax.scatter(g["trames_par_s"], g["completude"], s=60, label=proto)
    for _, ligne in g.iterrows():
        ax.annotate(ligne["densite"], (ligne["trames_par_s"], ligne["completude"]),
                    textcoords="offset points", xytext=(5, 3), fontsize=8)
ax.set_xscale("log")
ax.set_xlabel("trames émises par seconde dans le quartier (échelle log)")
ax.set_ylabel("complétude de la carte (%)")
ax.grid(alpha=0.3)
ax.legend()
tp.enregistrer(fig, "fiche04_charge_vs_perception.png")
```

**Q7.** Décrivez la relation entre la charge du canal et la complétude. Quel protocole « coûte » le plus cher à l'application de perception ? Comment expliqueriez-vous ce résultat à quelqu'un qui pense que le choix du routage ne concerne que les applications qui l'utilisent ?

## 4. Sensibilité aux hypothèses (5 min)

Les fonctions acceptent deux paramètres que nous avons fixés un peu arbitrairement : le `rayon` dans lequel on considère qu'une voisine « compte » (300 m) et la `validite` d'une information (1 s).

**Q8.** Reprenez le run de la section 2 avec une validité de 0,5 s, puis de 2 s. Comment la complétude change-t-elle ? Pour une application de sécurité (alerte de collision à une intersection), quel seuil vous paraît raisonnable, et pourquoi ?

**Q9.** Reprenez-le avec un rayon de 500 m, puis de 700 m. Que constatez-vous ? Faites le lien avec la remarque sur la portée radio à la fin de la fiche 01.

## 5. Pour aller plus loin : la puissance d'émission (20 min, facultatif)

Augmenter la puissance d'émission semble une bonne idée : plus de portée, donc plus de voisins, donc des routes plus courtes. Vérifions. La configuration `Puissance` lance AODV à densité moyenne avec 10, 20 et 40 mW. Avec `veins_launchd -c sumo` actif :

```bash
cd ~/tp-cits-vanet/simulations
opp_runall -j3 ./run -u Cmdenv -c Puissance
```

Comptez une dizaine de minutes. Puis, dans `analyse/` :

```python
import outils_tp as tp

df = tp.indicateurs(f"{tp.SIMULATIONS}/results")
df = df[df["protocole"] == "Puissance"].sort_values("puissance")
print(df[["puissance", "pdr", "nrl", "delai_moyen_ms"]].round(1).to_string(index=False))

for prefixe in tp.runs_perception(f"{tp.SIMULATIONS}/results"):
    infos = tp.decrire_run(prefixe)
    if infos["protocole"] == "Puissance":
        q = tp.qualite_perception(prefixe, rayon=300)
        print(infos["puissance"], tp.resume_perception(q).round(1).to_dict())
```

**Q10.** La puissance améliore-t-elle tous les indicateurs ? Repérez celui qui se dégrade, et expliquez pourquoi en pensant à ce qui se passe quand chaque émetteur est entendu (et donc gêne) beaucoup plus loin.

---

## Pour conclure le TP

Prenez dix minutes, seul ou en binôme, pour rédiger une conclusion d'une demi-page qui réponde à cette question :

> *Dans un quartier urbain, que faut-il savoir sur la mobilité des véhicules, sur les protocoles de routage et sur le partage du canal radio pour qu'un service C-ITS comme la perception élargie fonctionne correctement ?*

Appuyez-vous sur au moins un chiffre de chaque fiche. Il n'y a pas de réponse unique : ce qui est attendu, c'est un raisonnement qui relie la circulation, le réseau et l'application.
