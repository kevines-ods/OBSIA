---
schema: 1
kind: module
name: revue
description: Relecture adverse en lecture seule absolue — chercher ce qui cloche dans un diff, auditer la sécurité d'un projet entier, et cross-examiner une décision avant qu'elle tienne.
description_en: Adverse read-only review — find what is wrong in a diff, audit the security of a whole project, and cross-examine a decision before it stands.
essentiel: false
question: Veux-tu un agent relecteur qui vérifie le travail des autres et repère les erreurs et les failles de sécurité, sans rien modifier lui-même ?
question_en: Do you want a reviewer agent that checks the other agents' work and spots errors and security flaws, without modifying anything itself?
requiert:
  - noyau
---

## Ce que ce module apporte

L'agent `contradicteur` et les skills `revue-de-code`, `audit-de-securite` et `relecture-adverse`.

## Pourquoi aucune sonde

Rien sur une machine ne dit si son propriétaire veut être contredit. C'est une
question de méthode de travail, pas de configuration.
