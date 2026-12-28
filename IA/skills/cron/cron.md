---
schema: 1
kind: skill
name: cron
description: Gérer les tâches planifiées dès qu'une action doit se répéter à heure fixe — tous les jours, tous les lundis matin — : registre `IA/tâches/`, instanciation outillée chez l'exécutant, réconciliation après un changement de harness ou de machine. À charger toujours avant d'en créer une. Ne couvre ni le cron système ni les tâches root.
module: planification
type: outil
read_only: false
---

# Skill — Tâches planifiées

## Principe

Deux objets, à ne jamais confondre :

| | Où | Ce que c'est | Durée de vie |
| --- | --- | --- | --- |
| **la tâche générique** | `IA/tâches/<nom>.md` | l'intention : quoi, quand, pour quel agent | versionnée, suit le dépôt produit, patch revu |
| **la tâche propre à cette installation** | `Mon coffre/PROJETS/tâches-planifiées/<nom>.md` | la même chose, pour une tâche qui sert ou nomme une machine du parc de l'utilisateur, ou n'a de sens que pour son mainteneur | versionnée, suit le dépôt de données du coffre, écriture directe tracée |
| **l'instance** | timer systemd, planificateur du harness… | ce qui déclenche réellement | jetable, propre à une machine |

**Deux registres, un seul invariant.** `IA/tâches/` est publié avec le dépôt ;
`Mon coffre/PROJETS/tâches-planifiées/` ne l'est jamais (`publier.py` n'atteint
pas le coffre parent) — c'est pourquoi une tâche propre à cette installation va
là, jamais dans le dépôt produit (garde-fous ci-dessous). Chacun
fait foi pour ses propres tâches ; aucun nom ne se déclare aux deux endroits à
la fois. Le registre fait foi (§12 du contrat). Une instance perdue se recrée
depuis le registre qui la déclare ; une tâche qui n'existe que sous forme
d'instance est perdue au premier changement de harness ou de machine.

**Clé de rapprochement : `obsia-<name>`.** Toute instance porte ce nom, quel
que soit l'exécutant. C'est ce qui rend la réconciliation possible.

## Choisir l'exécutant — une fois, et une seule

**Une tâche = au plus une instance vivante, tous exécutants confondus.** C'est
l'invariant du registre (§12 de `../../system/VAULT-CONTRACT.md`, qui fait foi
sur tout ce qui suit). Le champ `exécutant` le rend applicable : il
dit qui a le droit de déclencher, donc qui n'en a pas.

| Besoin | `exécutant` | Instance |
| --- | --- | --- |
| toucher des fichiers locaux, ou `mode: commande` | `local` | timer systemd utilisateur |
| machine allumée, harness lançable en ligne de commande | `local` | timer systemd qui appelle le harness |
| partir même machine éteinte, ou travail purement distant | `harness` | planificateur du harness, s'il en a un |

> ⚠️ **Le piège du double déclenchement.** Si le harness offre lui-même une
> fonction de planification et que tu t'en sers, ça ne dispense pas de
> déclarer la tâche au registre — et ça **interdit** d'instancier en plus un
> timer local. Deux instances, deux déclenchements. La tâche porte alors
> `exécutant: harness`, et l'étape 3 ne crée rien côté systemd.

Le coffre ne privilégie aucun exécutant : il exige seulement qu'on en désigne
un, et que l'instance porte le nom `obsia-<name>`.

## L'outil : `IA/skills/cron/scripts/appliquer_taches.py`

Il fait mécaniquement ce que les étapes 1, 3 et 6 décrivent à la main, pour le
seul exécutant `local` :

```bash
python3 IA/skills/cron/scripts/appliquer_taches.py             # aperçu, n'écrit rien
python3 IA/skills/cron/scripts/appliquer_taches.py --appliquer  # exécute
python3 IA/skills/cron/scripts/appliquer_taches.py --config     # gabarit de config
python3 IA/skills/cron/scripts/appliquer_taches.py --tache NOM [--appliquer]  # une seule tâche
```

L'outil lit **les deux registres** — `IA/tâches/` et, s'il le trouve,
`Mon coffre/PROJETS/tâches-planifiées/` — et refuse (sortie 2, rien écrit) un
nom présent aux deux à la fois : c'est un doublon de déclaration, à corriger
par patch avant de continuer.

**Sur une machine qui ne porte pas tout le registre, nommer la tâche.** Sans
`--tache`, `--appliquer` pose toutes les tâches actives `exécutant: local`,
y compris celles qui en visent une autre — une tâche propre à une machine du
parc ne tourne que sur celle qu'elle sert. Avec `--tache NOM`, l'aperçu comme
l'application ne voient que cette tâche ; un nom ni dans l'un ou l'autre
registre ni parmi les instances `obsia-*` est refusé (sortie 2), sans rien
écrire — de même qu'un `--tache` répété : une seule tâche par passage.

L'aperçu **est** le preview du §2 : le lancer d'abord, montrer le tableau,
n'appliquer qu'ensuite. Il ne touche que les unités préfixées `obsia-`, et
laisse en place toute instance orpheline — une instance dont on ignore
l'intention ne se supprime pas en aveugle.

Deux choses qu'il ne fera pas à ta place :

- **`mode: agent` exige une configuration locale.** Le coffre n'impose aucun
  harness (§3) : la commande qui lance un agent vit dans
  `~/.config/obsia/appliquer.conf`, hors dépôt. Sans elle, le script refuse
  d'instancier une tâche `mode: agent` plutôt que d'en poser une inerte.
- **`exécutant: harness` n'est pas de son ressort.** Il se contente de
  signaler le cas — et de crier `DOUBLON` si un timer local existe malgré
  tout.

Ce qu'il retire est archivé sous `~/.local/share/obsia/archive/`, **hors du
dépôt** : une unité systemd porte des chemins de la machine, et le dépôt est
public (§9). L'esprit du §2 est respecté — rien n'est détruit — sans publier
ce qui n'a pas à l'être.

Lire le tableau de l'étape 6 pour interpréter ses verdicts : ce sont les mêmes.

## Procédure

### 1. Lister — toujours en premier

Le registre du dépôt :

```bash
ls IA/tâches/
grep -H -E '^(name|quand|fuseau|mode|actif):' IA/tâches/*.md
```

Le registre privé, lui, ne se devine pas par `..` : depuis un *worktree* lié,
`..` mène au hangar à worktrees, pas au coffre parent (même piège documenté
dans `scripts/publier.py`, fonction `depot_reel`). Ne pas le lister à la
main : `appliquer_taches.py` le résout correctement et affiche les deux
registres, confrontés aux instances réelles de cette machine :

```bash
systemctl --user list-timers --all 'obsia-*'
python3 IA/skills/cron/scripts/appliquer_taches.py    # les deux registres, et les instances
```

Si le harness a son propre planificateur, lister aussi de son côté — c'est la
moitié de l'inventaire qu'on oublie. Ne jamais créer avant d'avoir regardé les
deux : un doublon déclenche deux fois, et rien ne le signale.

### 2. Créer la tâche

**Choisir l'emplacement avant d'écrire.** La tâche est-elle propre à cette
installation — sert ou nomme une machine précise du parc de l'utilisateur (ex.
« poste secondaire »), ou n'a de sens que pour le mainteneur de ce coffre (une
publication depuis son dépôt privé, par exemple) — rien qui vaudrait pour
toute installation d'OBSIA ? Elle va dans
`Mon coffre/PROJETS/tâches-planifiées/<nom>.md`, écriture directe tracée
(§7.4 du contrat coffre-parent) — ce registre ne se publie jamais. Sinon,
générique, elle va dans `IA/tâches/<nom>.md`, patch Git revu. Frontmatter
conforme au §5 du contrat dans les deux cas — le détail des champs est dans
l'annexe `../../system/contrat/contrat-frontmatter.md` :

```yaml
---
schema: 1
kind: tâche
name: nom-de-la-tache
description: Une ligne — quoi, et à quel rythme.
mode: agent
quand: "0 9 * * 1"
fuseau: Europe/Paris
exécutant: local
agent: assistant
actif: true
---
```

Les guillemets autour de `quand` sont obligatoires : `*/15 * * * *` non quoté
est une ancre YAML invalide.

Puis le corps : `## Intention`, et `## Instruction` (mode agent) ou
`## Commande` (mode commande).

**Le corps et le frontmatter nomment des rôles, jamais des machines.** Un nom
d'hôte, une adresse IP privée, un VMID nommé, un domaine interne ou un nom de
dépôt privé vient de l'inventaire du parc (note de référence sous
`PERSONNELS/`) et n'a rien à faire ici : `IA/tâches/` est publié (§9).
Écrire « poste secondaire », « serveur principal », « dépôt privé ». Ce qui
doit désigner une machine précise se lit à l'exécution dans une configuration
hors dépôt — voir les garde-fous.

`IA/tâches/` n'est pas une zone d'écriture directe : patch soumis à revue.
`Mon coffre/PROJETS/tâches-planifiées/` suit, elle, le preview et la copie
datée dans `_MAINTENANCE/` (§7.4).

### 3. Instancier — **à l'endroit déclaré, et nulle part ailleurs**

Lire `exécutant` avant de faire quoi que ce soit. `local` → la section
systemd ci-dessous. `harness` → la section suivante, et **rien** côté systemd.

Pour `exécutant: local`, `appliquer_taches.py --appliquer` fait tout ce qui
suit. Ce qui suit reste utile pour comprendre ce qu'il pose, et pour le faire
à la main là où il ne tourne pas.

**Timer systemd utilisateur** (`exécutant: local`) — deux fichiers dans
`~/.config/systemd/user/`.

`obsia-<nom>.service` :

```ini
[Unit]
Description=OBSIA — <description lisible>

[Service]
Type=oneshot
WorkingDirectory=%h/chemin/vers/OBSIA
ExecStart=/chemin/vers/la/commande
```

`obsia-<nom>.timer` :

```ini
[Unit]
Description=OBSIA — déclenche <description lisible>

[Timer]
OnCalendar=Mon *-*-* 09:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now obsia-<nom>.timer
```

`Persistent=true` rattrape un déclenchement manqué si la machine était éteinte.
Sans lui, une tâche hebdomadaire saute une semaine entière.

Pour qu'un timer survive à une déconnexion de session :
`loginctl enable-linger $USER`.

**Planificateur du harness** (`exécutant: harness`) — mêmes règles : nom
`obsia-<name>`, horaire converti dans le fuseau attendu (souvent UTC), et le
corps `## Instruction` recopié **tel quel**, sans le reformuler.

Si le harness courant n'a pas de planificateur, ne pas basculer en local
d'autorité : la tâche a été déclarée `harness` pour une raison. Le signaler,
et laisser trancher — changer `exécutant` est un patch, pas une improvisation.

### 4. Vérifier — avant d'annoncer quoi que ce soit

```bash
systemctl --user status obsia-<nom>.timer
systemctl --user start obsia-<nom>.service   # déclenchement à blanc
journalctl --user -u obsia-<nom>.service -n 30
```

Ne jamais affirmer qu'une tâche est créée sans l'avoir constaté. Si la commande
échoue, rapporter l'erreur telle quelle.

### 5. Modifier, suspendre, supprimer

| Geste | Registre | Instance |
| --- | --- | --- |
| changer l'horaire | patch sur `quand` | éditer le `.timer`, `daemon-reload`, `restart` |
| suspendre | `actif: false` | `systemctl --user disable --now obsia-<nom>.timer` |
| supprimer | archiver le fichier dans `.archive/` avant retrait | `disable --now`, puis archiver les deux unités |

Les deux vont toujours ensemble. Une instance désactivée mais restée `actif:
true` au registre sera ressuscitée à la prochaine réconciliation — et c'est le
comportement voulu : la suspension se déclare, elle ne s'improvise pas.

### 6. Réconcilier — après un changement de harness ou de machine

C'est la raison d'être du registre. `appliquer_taches.py` produit ce tableau
pour l'exécutant `local` ; le côté harness reste à inventorier à la main, et
c'est justement la moitié qu'on oublie. Inventorier **tous** les exécutants
avant de conclure — systemd *et* le planificateur du harness. Une tâche jugée
« absente » parce qu'on n'a regardé qu'un seul côté, puis instanciée, devient
un doublon : c'est la réconciliation elle-même qui casse alors la règle.

| Écart | Lecture | Geste |
| --- | --- | --- |
| `actif: true`, aucune instance nulle part | cas normal après migration | instancier chez l'exécutant déclaré (étape 3) |
| `actif: true`, instance présente chez l'exécutant déclaré | rien à faire | ne pas toucher |
| **instance des deux côtés** | double déclenchement en cours | retirer celle qui n'est pas chez l'exécutant déclaré, puis vérifier qu'il n'en reste qu'une |
| instance présente, mais chez l'autre exécutant | déclaration et réalité ont divergé | soit déplacer l'instance, soit corriger `exécutant` par patch — jamais les deux à la fois |
| `actif: false`, instance présente | suspension jamais appliquée | désactiver l'instance |
| horaire divergent | le registre a raison | corriger l'instance |
| commande divergente (`mode: commande`, enveloppe posée par l'outil) | le corps de la tâche a changé depuis la pose | réécrire l'enveloppe, **depuis l'arbre principal** : elle fait `cd` vers le dépôt d'où l'outil est lancé |
| instance `obsia-*` sans tâche au registre | créée hors registre, ou renommée | retrouver l'intention, la déclarer, puis renommer l'instance |
| instance sans préfixe `obsia-` | ne vient pas du coffre | ne rien modifier, mais la **signaler une fois** : c'est peut-être une tâche à faire entrer au registre |

Afficher le tableau des écarts **avant** d'agir : c'est une action
multi-fichiers, le preview du §2 s'applique. Consigner ensuite les gestes
effectués au carnet — du chantier ou du jour, à défaut le journal de `_MAINTENANCE/` — (§9).

## Syntaxe de `quand`

Cron à 5 champs — `minute heure jour-du-mois mois jour-de-semaine` — parce que
c'est la seule notation que tous les exécutants comprennent ou savent traduire.

| Besoin | `quand` | `OnCalendar` systemd |
| --- | --- | --- |
| tous les jours à 10 h | `"0 10 * * *"` | `*-*-* 10:00:00` |
| chaque lundi à 9 h | `"0 9 * * 1"` | `Mon *-*-* 09:00:00` |
| toutes les heures | `"0 * * * *"` | `hourly` |
| le 1er de chaque mois | `"0 0 1 * *"` | `*-*-01 00:00:00` |
| en semaine à 18 h | `"0 18 * * 1-5"` | `Mon..Fri *-*-* 18:00:00` |

Vérifier l'expression systemd avant de l'utiliser :

```bash
systemd-analyze calendar "Mon *-*-* 09:00:00"
```

Deux pièges de conversion :

- **Le fuseau.** systemd suit l'horloge locale ; un planificateur distant
  raisonne le plus souvent en UTC. Convertir, et si le décalage franchit
  minuit, décaler aussi le jour de la semaine.
- **La fréquence minimale.** Beaucoup de planificateurs distants refusent en
  dessous de l'heure. Un besoin à la minute relève de systemd, pas d'eux.

## Rédiger l'instruction

Au déclenchement, il n'y a plus de conversation ni de contexte : ce que le
corps du fichier contient est tout ce que l'agent recevra.

| L'utilisateur dit | Mauvais message | Bon message |
| --- | --- | --- |
| « rappelle-moi de boire de l'eau » | Rappelle-moi de boire de l'eau | Envoie un rappel amical de boire de l'eau. |
| « résume l'actu IA le lundi » | Résume l'actu IA | Cherche l'actualité IA de la semaine écoulée et produis un résumé en puces. |
| « régénère les sommaires le soir » | Régénère les sommaires | Exécute `scripts/regenerate_sommaire.py` depuis la racine du coffre, puis rapporte les fichiers modifiés. |

Nommer les chemins, l'agent visé et le format de sortie attendu. Une
instruction qui suppose la conversation en cours ne se déclenchera jamais
correctement.

## Garde-fous

- Aucun secret dans une unité systemd ni dans un fichier de tâche : les deux
  se lisent en clair, et `IA/tâches/` est versionné dans un dépôt public.
- **Aucun nom de l'infrastructure non plus, dans une tâche comme dans son
  script.** Nom d'hôte, adresse IP privée, VMID nommé, domaine interne, nom de
  dépôt privé : ces noms vivent dans l'inventaire du parc (note de référence
  sous `PERSONNELS/`), jamais dans le dépôt, qui est public (§9). Le
  fichier parle de **rôles** — « poste secondaire », « serveur principal »,
  « dépôt privé ». Ce qui doit
  désigner une machine précise est lu à l'exécution dans une configuration hors
  dépôt sous `~/.config/obsia/`, sur le modèle de la clé `commande_agent` (voir
  `IA/skills/cron/scripts/appliquer_taches.py`) : sans elle, le script sort sans
  rien faire, exactement comme sur un poste inattendu. Ne pas compter sur le
  contrôle de fuite de `scripts/publier.py` pour rattraper l'écart — il ne
  reconnaît que les noms d'hôtes en **forme de domaine** (suffixes `.lan`,
  `.local`, `.internal`), pas un nom d'hôte nu.
- Une tâche déclenchée n'échappe à aucune règle du contrat : ce que l'agent
  n'a pas le droit de faire en conversation, il ne l'a pas davantage à 9 h le
  lundi.
- Avant de créer quoi que ce soit, se demander : est-ce que cette tâche
  tourne déjà quelque part ? Un doublon ne produit aucune erreur, il produit
  simplement deux fois l'effet — c'est la panne la plus discrète du lot.
- Ne pas redemander confirmation quand la demande a déjà été formulée.
- Confirmer en langage normal : nom de la tâche et horaire lisible, pas
  d'identifiant interne.

## Rationalisations

| L'excuse | Ce qu'elle coûte réellement |
| --- | --- |
| « Le nom de la machine est plus clair que "poste secondaire". » | Le dépôt est public : c'est une machine de l'infrastructure donnée à lire. Le rôle dit la même chose et reste vérifiable dans l'inventaire. |
| « Écrire le nom en dur est plus simple que lire une configuration. » | La constante en dur oblige à modifier le script pour changer de poste, et elle fuit. `~/.config/obsia/` est le geste que `commande_agent` fait déjà. |
| « Le contrôle de publication est vert, donc c'est bon. » | Ce contrôle ne cherche que les noms d'hôtes en forme de domaine. Un vert prouve ce qu'il cherche, pas ce qu'on craint. |
