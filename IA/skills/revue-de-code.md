---
schema: 1
kind: skill
name: revue-de-code
description: Relire un diff sur cinq axes — justesse, lisibilité, architecture, sécurité, performance — et rendre des constats classés par gravité, chacun accompagné du scénario d'échec concret qui le prouve. À charger avant de fusionner un changement, écrit par soi, par un agent ou par quelqu'un d'autre. Constate et rapporte sans rien modifier ; ne double pas ce que l'outillage du projet contrôle déjà.
module: revue
type: outil
read_only: true
---

# Skill — Revue de code

> **Adaptation.** Condense `code-review-and-quality`, `security-and-hardening`
> et le persona de revue d'`addyosmani/agent-skills` (MIT) en une procédure.
> L'axe sécurité reprend l'essentiel de leur liste de menaces. L'inventaire de
> couverture et l'extrait cité viennent des consignes de
> revue d'`alibaba/open-code-review` (Apache-2.0), comme les règles par chemin et le
> découpage des gros diffs.

Une relecture sans méthode trouve ce qui saute aux yeux : le nommage et le
style. Ce sont les deux choses qu'un outil fait mieux, et pendant qu'on les
regarde, l'erreur de logique passe.

D'où cinq axes, **dans cet ordre** : le premier est celui qui coûte le plus
cher quand on le rate.

## Avant les axes : les règles du projet, et la taille du diff

Si le dépôt porte un `CONSTRAINTS.md` avec des **règles de revue par chemin**
(`plancher-qualite`), chaque règle dont le chemin est touché par le diff
devient une question de la revue ; une règle non tenue est un constat **à
corriger**, et l'inventaire final nomme les règles appliquées.

Au-delà d'**une quinzaine de fichiers du diff** (générés exclus), une seule
revue survole. Le dire, et demander le découpage en lots plutôt que rendre une
revue mince sur tout (`livraison-git` dit comment l'auteur découpe).

**La profondeur suit le risque**, et se dit en tête de la revue :

| Profondeur | Quand | Ce qui s'ajoute |
| --- | --- | --- |
| rapide | texte, documentation, configuration sans effet sur un accès | justesse et lisibilité seulement |
| standard | le cas courant | les cinq axes |
| profonde | authentification, secret, entrée externe, données persistées, permissions | l'axe 4 (sécurité) mené sur chaque entrée touchée, sans en écarter ; `relecture-adverse` si le changement porte une décision difficile à défaire |

## L'ordre des axes

### 1. Justesse — est-ce que ça fait ce que ça prétend ?

C'est l'axe qui compte. Le seul qui produise un défaut invisible à la lecture
rapide.

- Le comportement correspond-il aux critères d'acceptation de la tranche ?
- Les cas limites : zéro, vide, un seul élément, négatif, valeur absente,
  dépassement, deux appels simultanés ?
- Les erreurs sont-elles traitées, ou avalées ? Un `catch` qui ne fait rien
  cache la panne au lieu de la gérer.
- La condition inversée, le `<=` qui devait être `<`, l'indice décalé d'un.
- Une vérification qui passerait **sans** le correctif ne prouve rien : un
  `all(...)` sur une liste vide, une sonde qui cherche au mauvais endroit, un
  processus lancé dont on ne lit pas le code de sortie. La question : ce test
  échouerait-il si l'on retirait la ligne qu'il prétend garder ? (Sauf si le
  plancher du projet mesure déjà la mutation.)

### 2. Lisibilité — le prochain lecteur comprendra-t-il ?

Le prochain lecteur, c'est souvent l'utilisateur dans six mois, sans le
contexte.

- Les noms disent-ils l'intention, ou la mécanique ?
- Faut-il un commentaire pour comprendre *ce que* fait le code ? C'est que le
  code devrait être réécrit — un commentaire explique *pourquoi*, pas *quoi*.
- Reste-t-il du code mort, une sortie de débogage, un bloc commenté ?

### 3. Architecture — est-ce à sa place ?

- La logique métier est-elle mêlée à l'affichage ou à l'accès aux données ?
- La même règle est-elle écrite à deux endroits ? Elles divergeront.
- L'abstraction introduite sert-elle **deux** cas réels, ou un seul imaginé ?
- Le changement dépasse-t-il la tranche annoncée ? C'est un constat de revue
  autant qu'un défaut de discipline.

### 4. Sécurité — y a-t-il une entrée qu'on n'a pas questionnée ?

Le tableau court, dans l'ordre de fréquence réelle :

| À chercher | Le signe |
| --- | --- |
| entrée non fiable employée telle quelle | valeur d'un formulaire, d'une URL, d'un en-tête, d'un fichier, concaténée dans une requête, une commande, un chemin, un gabarit |
| chemin construit depuis une entrée | `../` possible, donc lecture hors du dossier prévu |
| requête sortante vers une adresse fournie | le serveur devient un relais vers le réseau interne |
| autorisation absente | l'authentification dit *qui* ; elle ne dit pas *s'il a le droit sur cet objet-là* |
| secret dans le code, un journal, un message d'erreur | une clé, un jeton, un mot de passe qui sort |
| dépendance ajoutée | qui la maintient, depuis quand, combien de mainteneurs ? |
| donnée personnelle | est-elle nécessaire ? journalisée par accident ? |

Une entrée dont on ne peut pas dire d'où elle vient est une entrée non fiable.

### 5. Performance — seulement si une mesure le justifie

En dernier, et **sans supposition**. Ce qui se relève sans mesurer :

- une requête dans une boucle — le motif qui fait mille appels au lieu d'un ;
- une lecture complète là où une lecture partielle suffirait ;
- un travail refait à chaque appel alors que le résultat ne change pas.

Le reste demande un profil. « Ça pourrait être lent » n'est pas un constat.

## Rendre les constats

Classés par gravité, la plus forte d'abord :

| Gravité | Ce que ça veut dire |
| --- | --- |
| **bloquant** | ça produit un résultat faux, une faille atteignable, ou une perte de données |
| **à corriger** | ça marche, mais ça coûtera cher plus tard, et le coût est nommé |
| **à discuter** | un choix défendable des deux côtés — poser la question, pas le verdict |
| **préexistant** | un défaut réel que le diff n'a pas introduit : il ne bloque pas la tranche, il va à `docs/DETTE.md` (`dette-technique`) |

**Avant de rendre, chaque constat se revérifie contre le code** — le fichier
rouvert, le scénario suivi jusqu'au résultat faux — et porte l'un de deux
verdicts : **confirmé** (le chemin est suivi de bout en bout) ou **plausible**
(un maillon reste supposé, et il est nommé). Un constat qui ne survit pas à
cette relecture ne se rend pas.

Chaque constat porte **trois** choses : l'emplacement, ce qui cloche, et **le
scénario d'échec** — quelles entrées produisent quel résultat faux.
L'emplacement, c'est `fichier:ligne` **et la ligne citée** telle qu'elle est
dans le diff : un numéro seul dérive dès que le diff bouge, l'extrait se
retrouve.

Un constat sans scénario est une opinion. « Cette fonction est fragile » ne
s'actionne pas ; « avec une liste vide, elle renvoie `None` et l'appelant fait
`len(None)` » se corrige en trois minutes.

La revue se termine par **ce qui a été relu** : chaque fichier de
`git diff --stat`, relu, survolé ou exclu — et pour chaque exclu, la raison
(généré, binaire, hors de la tranche). « Relu » veut dire ouvert dans cette
revue ; un fichier parcouru en diagonale se dit survolé. Un fichier qui n'apparaît nulle part est un
fichier dont personne ne sait s'il a été lu.

**Au second tour** — la contre-relecture d'un correctif —, la revue part des
constats du premier : chacun est confirmé fermé, la preuve de chaque constat
écarté est vérifiée, puis le diff du correctif se relit pour ce qu'il a pu
casser (le tri et ses trois sorts : `livraison-git`).

Ce qui ne se rapporte **pas** : ce que le formateur range, ce que l'analyse
statique signale, ce que le plancher de qualité du projet contrôle déjà, et le
goût personnel. Les doubler noie les trois constats qui comptaient.

## Rationalisations

| Ce qu'on se dit | La réalité |
| --- | --- |
| « le diff est petit, un coup d'œil suffit » | les défauts de justesse tiennent en une ligne. C'est la taille du risque qui compte, pas celle du diff |
| « les tests passent, c'est donc bon » | les tests vérifient ce qu'on a pensé à vérifier. La revue cherche ce qu'on n'a pas pensé |
| « je dois bien trouver quelque chose » | une relecture qui doit rapporter un défaut en fabrique un. « Rien trouvé, voici ce que j'ai vérifié » est un résultat |
| « je corrige, c'est plus rapide que d'expliquer » | alors le défaut disparaît sans que personne n'apprenne qu'il existait — et il reviendra |
| « ce nom est mal choisi » | si c'est le seul constat, la revue n'a pas eu lieu. Commencer par la justesse |

## Contraintes

Ce skill est `read_only: true` : il lit un diff et rapporte. Il ne modifie
aucun fichier, n'exécute aucune commande qui change l'état du système, et ne
fusionne rien — la fusion passe par une revue humaine (§3 de
`../system/VAULT-CONTRACT.md`).

Lire le diff se fait en local :

```bash
git diff main...HEAD
git diff --stat main...HEAD
```
