---
schema: 1
kind: contract
name: contrat-taches
description: Détail des tâches planifiées : registre, invariant d'instance, nommage, raison de chaque règle ; sens d'un suivi armé (§10).
module: noyau
---

# Annexe du contrat — taches

> **À lire avant de créer, modifier, suspendre ou instancier une tâche, d'en retirer une instance, ou d'annoncer un suivi (§10).** Annexe du contrat (`../VAULT-CONTRACT.md`).
> Elle précise, elle n'ajoute aucune règle : toute règle qu'on peut enfreindre
> sans avoir rien chargé est aussi au noyau, et en cas de contradiction le
> noyau fait foi — l'annexe est alors à corriger. La correspondance avec l'ancien
> contrat est suivie dans `registre.md`, document de travail non normatif.

## 10. Un suivi ne s'annonce qu'armé

Le noyau (§10) porte la règle ; cette section en dit le sens et les cas limites.

**Origine.** Un agent a écrit qu'il serait prévenu à la fin d'une CI et
fusionnerait si elle était verte ; aucun moyen ne devait le relancer, la CI
était déjà finie, et l'utilisateur a attendu une nuit un retour qui ne pouvait
pas venir. La règle vaut pour toute attente : CI, compilation, téléchargement,
déploiement, sous-agent.

**Armé** veut dire : un moyen extérieur au tour de l'agent existe déjà, et il
le relancera quand l'attente finit, ou à l'échéance qu'il a annoncée (« dans un
mois »). Selon ce que le harness ou l'interface offre :

- un **outil de réveil** — s'il est un MCP, son appel va au carnet (§9) ;
- une **commande en arrière-plan** dont le harness relance l'agent à sa sortie ;
- pour une échéance, une **instance de tâche** : elle vient d'une tâche
  déclarée et suit les règles du §12 ci-dessous — préfixe `obsia-`, au plus une
  instance, ligne au carnet. Une tâche `mode: commande` ne relance aucun agent.

Une intention (« je regarderai plus tard ») ou une note au carnet ne relance
personne : elle n'arme donc rien.

**L'état d'abord.** Un moyen armé sur une attente déjà finie ne se déclenche
jamais — d'où l'état lu avant d'armer ; et l'attente peut encore finir entre
cette lecture et l'armement.

**Attendre dans son tour** — une commande qui bloque jusqu'au résultat — ne
promet aucun retour : l'agent rend le résultat lui-même, dans le même tour.

**Sans interlocuteur** (tâche planifiée, sous-agent) : « dis » se lit comme
dans « Une tâche ne s'étire pas » — au carnet et dans le compte rendu à qui a
déclenché. Un agent `read_only: true` n'a pas de carnet (§6) : les formes qui
en demandent une ligne lui sont fermées ; à défaut d'une autre, il lit l'état
et rend le suivi à son appelant.

## 12. Tâches planifiées

Une tâche planifiée est déclarée **dans le coffre**, jamais seulement chez
celui qui l'exécute. Deux emplacements, selon ce que la tâche fait :

| La tâche… | Vit dans | Écriture |
| --- | --- | --- |
| est générique — elle vaudrait pour toute installation d'OBSIA | `IA/tâches/<nom>.md` (dépôt produit) | patch Git revu |
| est **propre à cette installation** — elle sert, nomme un rôle d'une machine précise du parc de l'utilisateur, ou n'a de sens que pour le mainteneur de ce coffre (une publication depuis son dépôt privé, par exemple) — rien qui vaudrait pour toute installation d'OBSIA | `Mon coffre/PROJETS/tâches-planifiées/<nom>.md` (coffre parent) | écriture directe tracée (§7.4) |

Le fichier retrouvé, où qu'il soit, est la source de vérité pour cette tâche ;
le timer systemd, le planificateur du harness ou le cron de la machine n'en
sont que des **instances** — jetables, reconstructibles. Le registre du coffre
ne se publie pas (`publier.py` n'atteint pas le coffre parent, §13.5) : il fait
foi pour ses propres tâches sans jamais apparaître dans le miroir public.
`IA/system/taches-index.md`, généré et versionné, ne liste donc que
`IA/tâches/` ; une ligne y signale qu'un registre privé existe, sans nommer ses
tâches.

Le motif est le même qu'au §11 pour les index : ce qui n'existe qu'à un seul
endroit se perd sans que rien ne le signale. Sans registre, changer de harness
ou de machine efface silencieusement des tâches dont plus personne ne connaît
l'existence. Avec registre, la perte se répare : on relit le registre et on
ré-instancie.

Cinq règles en découlent :

- **Le registre déclare une intention, jamais un état.** Ni identifiant
  d'instance, ni nom de machine, ni date du dernier déclenchement : ces
  informations vieillissent mal, et le dépôt se publie (§13.5). L'état se lit
  chez l'exécutant, au moment où on le demande. `exécutant` n'y déroge pas :
  il dit quelle **classe** d'exécutant a le droit de déclencher la tâche, pas
  où elle tourne en ce moment — une règle, pas un constat.
- **Une tâche = au plus une instance vivante, tous exécutants confondus.**
  C'est l'invariant du registre. Sans lui, une tâche créée par le
  planificateur du harness puis instanciée en timer local se déclenche deux
  fois — et la réconciliation, qui ne regarderait qu'un seul exécutant,
  fabriquerait elle-même le doublon en croyant réparer un manque. Le champ
  `exécutant` du §5 tranche d'avance : il dit qui, et donc qui pas.
- **Un même nom ne se déclare pas aux deux emplacements.** Les deux registres
  comptent ensemble pour l'invariant ci-dessus : un nom présent à la fois dans
  `IA/tâches/` et dans le registre du coffre est un doublon de déclaration,
  même sans instance — le skill `cron` le signale en listant les deux côtés
  avant d'agir.
- **Une instance porte le nom de sa tâche, préfixé `obsia-`.** C'est la seule
  clé qui permette de rapprocher registre et exécutant quel que soit ce
  dernier ; le préfixe distingue au passage ce qui vient du coffre de ce que
  l'utilisateur a planifié par ailleurs.
- **L'instruction d'une tâche est auto-suffisante.** Au déclenchement il n'y a
  plus de conversation : le corps du fichier est tout ce qui sera reçu.

Créer, modifier ou suspendre une tâche du dépôt touche `IA/tâches/` : **patch
Git revu** (§2) ; une tâche propre à cette installation touche le registre
privé du coffre :
**écriture directe tracée** (§7.4 de `contrat-coffre-preview`). Instancier ou
retirer une instance chez l'exécutant est une action à effet externe : une
ligne horodatée au carnet (§9).

`IA/system/taches-index.md` en est l'index généré, toujours présent en
contexte : c'est par lui qu'un harness neuf apprend qu'une tâche existe.
**Savoir n'est pas instancier** — l'index informe, il ne déclenche rien ; c'est
ce qui permet de constater qu'une tâche déclarée ne tourne nulle part.

La procédure — lister, créer, instancier, réconcilier — vit dans le skill
`cron` (`IA/skills/cron/cron.md`). Ce contrat ne nomme aucun exécutant : il dit
*quoi* planifier, le harness fournit *avec quoi*.
