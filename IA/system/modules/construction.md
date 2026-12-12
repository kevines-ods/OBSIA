---
schema: 1
kind: module
name: construction
description: Construire des applications, sites et outils, ou faire évoluer un projet existant — les agents batisseur et codeur, les portes de création et le parcours de reprise, de refactoring et de dette technique.
description_en: Build applications, websites and tools, or evolve an existing project — the builder and coder agents, the creation gates and the recovery, refactoring and technical-debt path.
essentiel: false
question: Veux-tu que les agents t'aident à construire des applications, des sites ou des outils, ou à faire évoluer un projet existant ?
question_en: Do you want the agents to help you build applications, websites or tools, or to evolve an existing project?
sondes:
  - commande:git
requiert:
  - noyau
  - equipe
  - controle-des-sauvegardes
---

## Ce que ce module apporte

Les agents `batisseur` et `codeur`, et les skills de leurs deux parcours. La création : les six
portes de cadrage — ou la voie rapide pour un petit outil —, l'amorçage, le
plancher de qualité, la construction par tranches, les tests d'abord, la
vérification aux sources, l'investigation de
bug, la livraison Git et la mise en ligne. L'évolution d'un projet existant :
la reprise, les tests de caractérisation, le refactoring sûr, la montée de
version, la dette technique, la migration de données et la documentation. Plus le MCP `git-hub`.

## Pourquoi un seul module et pas vingt-deux

Les deux parcours se jouent avec les mêmes skills. Le `batisseur` les orchestre,
du cadrage à la livraison ; le `codeur` exécute la construction d'une tranche
déjà découpée — les étapes 1 à 5 de `construction-dune-tranche` — et s'arrête
avant la revue et la livraison. Le parcours de la création est une procédure
ordonnée : chaque skill nomme le suivant et refuse de s'exécuter si
le précédent n'a pas produit son document. En retirer un au milieu ne laisse
pas une chaîne plus courte — il laisse une chaîne cassée, qui s'arrête sans
rien dire.

Celui de l'évolution n'est pas une chaîne : ses skills se choisissent selon le
changement. Mais ils n'ont pas d'usage sans l'agent qui les enchaîne, et se
renvoient les uns aux autres (`dette-technique` vers `refactoring-sur` ou
`montee-de-version`). Un module à part ne s'installerait jamais seul : il
coûterait une question de plus à l'installation, sans rien apporter.

## Pourquoi il entraîne le contrôle des sauvegardes

`migration-de-donnees` et `mise-en-ligne` commencent par charger
`sauvegardes` : sans lui, leur première étape renverrait dans le vide.

## La sonde ne prouve rien

`git` est présent partout. Elle ne sert qu'à ne pas proposer ce module sur une
machine qui n'a même pas de quoi versionner.
