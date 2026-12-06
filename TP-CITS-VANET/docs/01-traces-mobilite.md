# Fiche 01 : ce que nous disent les traces de mobilité

**Séance 1, environ 45 minutes**

Avant de parler protocoles, regardons la route. Un réseau véhiculaire, c'est d'abord un réseau dont la topologie est dictée par la circulation : deux voitures ne peuvent communiquer directement que si elles sont assez proches, et elles ne le restent pas longtemps. Toute la difficulté du routage vient de là.

Dans cette fiche, vous allez exploiter les traces produites par SUMO pour répondre à deux questions très concrètes :

- combien de voitures y a-t-il dans le quartier, et à quelle vitesse roulent-elles ?
- quand deux voitures sont à portée radio l'une de l'autre, **combien de temps le restent-elles ?**

Vous ne lancerez aucune simulation réseau ici : tout se passe en Python, sur les fichiers de SUMO. C'est exactement ce que font les chercheurs avant de choisir un protocole : regarder les données de mobilité.

---

## 1. Produire les traces (5 min)

SUMO sait enregistrer, à chaque pas de temps, la position et la vitesse de chaque véhicule. On appelle cela une trace **FCD** (*Floating Car Data*). La trace de la densité moyenne a déjà été produite pour vous ; générez les deux autres :

```bash
cd ~/tp-cits-vanet/scenario/merignac
for d in faible forte; do
  sumo -c merignac.$d.sumo.cfg --fcd-output merignac.$d.fcd.xml --device.fcd.period 1
  python3 $SUMO_HOME/tools/xml/xml2csv.py merignac.$d.fcd.xml -s ";" -o merignac.$d.fcd.csv
done
ls -lh merignac.*.fcd.csv
```

Chaque trace couvre 400 s de circulation, échantillonnée toutes les secondes. Jetez un œil au contenu :

```bash
head -4 merignac.moyenne.fcd.csv
```

Les colonnes qui nous intéressent sont `timestep_time` (l'instant), `vehicle_id` (l'identifiant de la voiture), `vehicle_x` et `vehicle_y` (sa position en mètres) et `vehicle_speed` (sa vitesse en m/s). Les autres, comme la voie ou l'angle, ne nous serviront pas.

## 2. Densité et vitesses (10 min)

Placez-vous dans le dossier `analyse/`. C'est là que vous écrirez vos scripts, à côté de la boîte à outils `outils_tp.py`.

```bash
cd ~/tp-cits-vanet/analyse
```

Créez un fichier `fiche01_densite.py` avec le contenu suivant, puis lancez-le avec `python3 fiche01_densite.py`.

```python
import matplotlib.pyplot as plt
import outils_tp as tp

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))

for densite in ["faible", "moyenne", "forte"]:
    fcd = tp.lire_fcd(f"{tp.SCENARIO}/merignac.{densite}.fcd.csv")
    nb = fcd.groupby("t")["id"].count()           # nombre de voitures présentes à chaque instant
    ax1.plot(nb.index, nb.values, label=densite)
    ax2.hist(fcd["vitesse"] * 3.6, bins=40, histtype="step", density=True, label=densite)
    print(f"{densite:8s} : {fcd['id'].nunique():4d} véhicules au total, "
          f"{nb.loc[100:300].mean():4.0f} présents en moyenne entre 100 et 300 s, "
          f"vitesse moyenne {3.6 * fcd['vitesse'].mean():3.0f} km/h")

ax1.axvspan(100, 300, color="grey", alpha=0.15, label="fenêtre de mesure")
ax1.set_xlabel("temps (s)")
ax1.set_ylabel("véhicules présents")
ax1.legend()
ax2.set_xlabel("vitesse (km/h)")
ax2.set_ylabel("densité de probabilité")
ax2.legend()
tp.enregistrer(fig, "fiche01_densite.png")
```

Ouvrez la figure produite (dans l'explorateur de fichiers, ou avec `xdg-open figures/fiche01_densite.png`).

**Q1.** Décrivez la courbe du nombre de véhicules. Pourquoi ne démarre-t-elle pas directement à sa valeur « normale » ? Vous comprenez maintenant pourquoi toutes nos mesures réseau commencent à t = 100 s : expliquez ce choix en une phrase.

**Q2.** L'histogramme des vitesses présente un pic très marqué à 0 km/h. Que représente-t-il dans la réalité ? Comment évolue-t-il quand la densité augmente, et pourquoi ?

## 3. Combien de temps dure un lien radio ? (15 min)

On considère que deux voitures sont **liées** si elles sont à moins de R mètres l'une de l'autre. C'est une simplification (la radio réelle est plus capricieuse qu'un cercle parfait), mais elle suffit pour comprendre l'essentiel.

La fonction `tp.liens_v2v(fcd, R)` parcourt la trace seconde par seconde, repère l'apparition et la disparition de chaque lien, et renvoie leurs durées. Ouvrez `outils_tp.py` et lisez-la : elle tient en une trentaine de lignes et utilise un arbre k-d (`cKDTree`) pour trouver rapidement les paires de voitures proches.

Un détail compte : certains liens existent déjà au début de la fenêtre observée, ou existent encore à la fin. On ne connaît donc pas leur vraie durée, seulement une valeur minimale. On dit que ces mesures sont **censurées**, et on les écarte des statistiques de durée.

Créez `fiche01_liens.py` :

```python
import matplotlib.pyplot as plt
import numpy as np
import outils_tp as tp

fcd = tp.lire_fcd(f"{tp.SCENARIO}/merignac.moyenne.fcd.csv")
fcd = fcd[(fcd["t"] >= 100) & (fcd["t"] <= 300)]      # même fenêtre que les mesures réseau

fig, ax = plt.subplots(figsize=(6, 4))
for portee in [150, 300, 500]:
    liens, instants = tp.liens_v2v(fcd, portee)
    complets = liens[~liens["censure"]]                # on écarte les liens censurés
    d = np.sort(complets["duree"].to_numpy())
    ax.plot(d, np.arange(1, len(d) + 1) / len(d), label=f"R = {portee} m")
    print(f"R = {portee:3d} m : {len(complets):5d} liens complets, "
          f"durée médiane {np.median(d):4.0f} s, "
          f"{100 * (d <= 10).mean():3.0f} % durent 10 s ou moins, "
          f"{instants['degre_moyen'].mean():5.1f} voisins en moyenne")

ax.set_xlabel("durée du lien (s)")
ax.set_ylabel("proportion des liens (fonction de répartition)")
ax.set_xlim(0, 120)
ax.grid(alpha=0.3)
ax.legend()
tp.enregistrer(fig, "fiche01_liens.png")
```

Le calcul prend quelques secondes. La figure est une **fonction de répartition** : pour une durée x en abscisse, la courbe indique la proportion des liens qui ont duré x secondes ou moins.

**Q3.** Pourquoi serait-il trompeur de garder les liens censurés dans le calcul de la durée médiane ? Dans quel sens le résultat serait-il faussé ?

**Q4.** Comment évoluent la durée médiane des liens et le nombre moyen de voisins quand la portée R augmente ? Expliquez avec vos mots, en pensant à deux voitures qui se croisent.

**Q5.** Une voiture qui roule à 50 km/h en croise une autre qui roule en sens inverse à la même vitesse. Avec R = 300 m, combien de temps au maximum restent-elles en contact ? Comparez à la durée médiane mesurée : qu'en concluez-vous sur la façon dont les liens se rompent en ville ?

## 4. Et quand la densité change ? (10 min)

Modifiez votre script pour fixer R = 300 m et faire varier la densité (`faible`, `moyenne`, `forte`) à la place. Une boucle sur les densités, avec la lecture de la trace à l'intérieur, suffit.

Complétez ensuite ce tableau, que vous réutiliserez en séance 2 :

| Densité | Véhicules présents (moyenne 100 à 300 s) | Vitesse moyenne (km/h) | Voisins moyens (R = 300 m) | Durée médiane d'un lien (s) |
|---|---|---|---|---|
| faible | | | | |
| moyenne | | | | |
| forte | | | | |

**Q6.** Plus de voitures, est-ce plus de voisins ? Des liens plus longs, ou plus courts ? Essayez de justifier chaque tendance.

## 5. Ce qu'il faut retenir pour la suite (5 min)

Imaginez une route à trois sauts entre une voiture et la RSU. Elle n'est utilisable que tant que **ses trois liens** existent en même temps.

**Q7.** À partir de vos mesures, donnez un ordre de grandeur de la durée de vie d'une telle route. Puis mettez-le en regard de ces trois chiffres, que nous retrouverons dans la fiche 02 :

- DSDV diffuse ses tables toutes les 5 s ;
- GPSR envoie une balise de position toutes les secondes ;
- AODV ne cherche une route que lorsqu'il a un paquet à envoyer.

Lequel de ces fonctionnements vous paraît le mieux adapté à la mobilité que vous venez d'observer ? Notez votre pronostic : on le confrontera aux résultats en séance 2.

> **Un mot sur la portée.** Dans nos simulations, la propagation est calculée en espace libre, sans les bâtiments. Avec 20 mW, une trame peut alors être décodée jusqu'à 700 ou 800 m. En ville réelle, les immeubles masquent souvent le signal au-delà de 100 à 300 m. Gardez en tête que nos résultats sont donc plutôt optimistes.
