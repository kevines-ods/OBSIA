---
schema: 1
kind: skill
name: livraison-git
description: Livrer une tranche terminée — branche préfixée depuis la branche par défaut à jour, vérifications du projet passées, commit nommant le pourquoi, poussée et pull request soumise à revue humaine. À charger à la fin de chaque tranche verticale, jamais pour empiler plusieurs tranches. Refuse de committer sur la branche par défaut et refuse d'ajouter un fichier de secrets.
module: construction
type: outil
read_only: false
---

# Skill — Livraison Git

> **Adaptation.** Fusionne `/branche` et `/livre` de
> `naiersaidane/claude-mastery` (MIT) en une seule procédure, alignée sur le
> §3 du contrat : toute modification d'un dépôt passe par un patch revu. Le tri
> asymétrique des constats vient des consignes de revue
> d'`alibaba/open-code-review` (Apache-2.0).

Une tranche finie qu'on ne livre pas n'existe pas. Trois tranches livrées
ensemble ne se revoient plus : la revue devient un survol.

## 1. Une branche, avant de toucher au code

```bash
git checkout main && git pull origin main
git checkout -b feat/<sujet-court>
```

Préfixes : `feat/` pour une fonctionnalité, `fix/` pour une correction. Si la
branche par défaut ne s'appelle pas `main`, utiliser son vrai nom — le lire
plutôt que le supposer.

**Jamais de commit direct sur la branche par défaut** (§3). Si le travail a
commencé dessus par inadvertance, créer la branche maintenant : les
modifications non commitées la suivent.

## 2. Les vérifications du projet, avant de proposer

Lancer ce qu'un contributeur lancerait localement : formatage, analyse
statique, tests. Le §3 l'exige, et une branche qui casse la CI coûte un
aller-retour et de la confiance.

Pour ce coffre-ci, les vérifications sont dans `scripts/verifier_coffre.py` ;
pour un autre dépôt, elles sont dans son fichier de contribution ou sa
configuration d'intégration continue. Les trouver, pas les inventer.

Si le projet a un `CONSTRAINTS.md`, le garde de `plancher-qualite` passe
**aussi**, et avant la poussée : il voit dans le diff ce qu'aucune suite de
tests ne voit — un test mis en `skip`, une assertion retirée, un seuil
desserré.

## 3. Commit

```bash
git status --short
git diff
git log --oneline -5        # pour reprendre le style des commits du dépôt
```

Ajouter les fichiers **nommément**, jamais `git add -A` : c'est ainsi qu'un
`.env` ou une clé finit poussé. Un fichier de secrets ne s'ajoute pas, même
temporairement — un secret poussé une fois reste dans l'historique (§4).

Le message dit **pourquoi**, pas quoi : le diff dit déjà quoi.

## 4. Pousser

```bash
git push -u origin HEAD
```

**Après le push, suivre la CI de la branche jusqu'à son verdict.** Un contrôle
rouge se lit dans son journal avant toute correction ; le correctif reste dans
la tranche et repart en relecture (§5). Un conflit avec la branche par défaut
se règle par reprise sur elle, jamais par fusion dans la branche. **Deux
essais sans vert, puis on remonte** à l'utilisateur, avec le contrôle et la
ligne fautive. Un contrôle déjà instable sur la branche par défaut se signale,
il ne se corrige pas dans cette PR. Un contrôle qui n'a pas tourné (facturation,
quota, permissions) ne compte pas parmi les deux essais : il se remonte à
l'utilisateur avec son journal. Ce suivi ne fusionne jamais.

Rendre la main avant le verdict suppose un réveil armé sur la tête poussée
(contrat §10, « Un suivi ne s'annonce qu'armé ») ; après un nouveau push, on le
réarme. Ce que le réveil couvre, sa description le dit. On suit la CI soi-même,
comme ci-dessus, dans tous les autres cas : aucun réveil, un contrôle qu'il ne
couvre pas, un refus, aucun retour, une reprise sans le verdict attendu.

Si le dépôt n'a pas encore de distant — cas d'un projet créé à la porte 3 —
demander à l'utilisateur avant de créer le dépôt en ligne : publier est une
action à effet externe, et le choix public/privé lui appartient.

## 5. Pull request

Titre court. Le corps de la PR se construit **à partir du modèle du dépôt**
(`.github/pull_request_template.md`), dont on reprend les rubriques et la case
« Relu par le contradicteur ». Cette case reste **présente et vide** tant que la
relecture n'est pas faite : présente, c'est le seul endroit que l'utilisateur
peut cocher ; vide, on ne coche qu'après la relecture. Un corps écrit de mémoire
la fait disparaître : il ne reste alors rien à cocher (le voyant, lui, s'allume
dès le premier envoi). Renvoyer l'URL à l'utilisateur.

La PR se crée par le MCP `git-hub` — lire `IA/MCP/git-hub.md` avant le
premier appel (§10.2) : il est en `permission: elevated` et écrit sur un dépôt
distant.

La PR est le moment de la revue humaine exigée par le §3. Ne pas la fusionner
soi-même.

Une relecture du diff peut précéder la soumission — cinq axes, constats
classés par gravité — mais elle ne se mène pas ici : elle appartient à
l'agent `contradicteur`, en lecture seule, et **dans une session neuve**.
Relire son propre diff dans la conversation qui l'a produit ne réfute rien ;
ça valide ses propres conclusions. Proposer la relecture, ne pas la simuler.

**Un gros diff se relit par lots.** Au-delà d'une quinzaine de fichiers du diff
(générés exclus), la relecture se demande en lots : un par dossier ou par
couche, chacun avec les mêmes consignes, puis un lot **transverse** qui ne
relit que les contrats entre lots (une signature changée, un appelant oublié).
Sa fiche ne donne au contradicteur aucun outil de délégation : c'est l'auteur qui découpe et
envoie les lots.

**Trier les constats reçus.** La règle est asymétrique : un constat ne
s'écarte que s'il est **prouvé faux** — par une lecture ou une mesure qu'on
cite. « Je n'arrive pas à le reproduire », « peu probable », « ça me semble
correct » ne sont pas des preuves. Garder un constat faux coûte quelques
minutes ; en écarter un vrai le détruit en silence. Chaque constat finit donc
dans l'une de trois cases, dites dans la PR :

| Sort | Ce qu'il faut |
| --- | --- |
| **corrigé** | le correctif, dans cette PR |
| **écarté** | la preuve qu'il est faux, citée |
| **reporté** | vrai mais hors de la tranche (un durcissement, par exemple) : le dire, et l'inscrire dans `docs/DETTE.md` (`dette-technique`), son remboursement dans `docs/PLAN.md`. L'humain qui fusionne en décide |

Le correctif poussé repasse chez le contradicteur, en session neuve, avec ses
constats en main — le diff du correctif seul, et la preuve de chaque constat
écarté — avant de cocher la case.

Le modèle de PR (`.github/pull_request_template.md`) garde la trace de cette
relecture : la ligne « Relecture : », qui résume les deux tours (constats et
sort de chacun, puis la mention « contre-relecture faite », ou « aucun
correctif » si le premier tour n'en a demandé aucun), et la case « Relu par le
contradicteur ». Le contrôle lit la case et cherche la mention sur la ligne
— c'est un signal, pas une preuve : il vérifie que la mention est écrite, pas
qu'elle est vraie (« pas de contre-relecture faite » passerait). Le contrôle
`scripts/verifier_relecture.py`, déclenché par
`.github/workflows/relecture-adverse.yml`, vire au rouge tant qu'elle n'est pas
cochée — un signal, pas un verrou : la fusion reste possible, et cocher la case
relance le contrôle. Qui coche : l'auteur de la PR, le lead, ou l'utilisateur —
jamais le relecteur, en lecture seule, pas même quand son verdict est
favorable.

Deux limites de ce contrôle, à connaître plutôt qu'à découvrir :

- Le script qui juge vient de la base de la PR, pas de sa tête, sans quoi la PR
  relue desserrerait le contrôle qu'elle doit passer. C'est un **demi-verrou** :
  la définition du workflow, GitHub la lit dans la tête de la PR, donc une PR
  peut encore réécrire ces lignes-là. Seule une protection de branche fermerait
  ce dernier pas. **Corollaire :** une PR qui corrige le message de ce contrôle
  n'en voit pas l'effet sur elle-même tant qu'elle n'est pas fusionnée, le
  script qui s'exécute étant celui de la base. Il faut la fusionner, puis
  regarder la PR suivante — ou toute PR dont le contrôle se relance après la
  fusion.
- Il ne tourne que sur le dépôt privé. Sur le miroir public, la case n'a pas à
  être cochée : la relecture adverse est un pas interne, et le modèle le dit.

## 6. Consigner

L'appel d'un MCP — la création de la PR en est un — se consigne dans le log de
session (§9), en une ligne : quoi, où, résultat. Sans adresse interne ni
identifiant : le dépôt est public.
