---
schema: 1
kind: module
name: planification
description: Tâches planifiées — registre `IA/tâches/`, instanciation en timers, réconciliation après un changement de machine ou de harness.
description_en: Scheduled tasks — the `IA/tâches/` register, timers, reconciliation after a machine or harness change.
essentiel: false
question: Veux-tu que les agents puissent lancer des tâches automatiquement à heure fixe (par exemple ranger tes notes chaque matin) ?
question_en: Do you want the agents to run tasks automatically at a fixed time (for example filing your notes every morning)?
sondes:
  - commande:systemctl
requiert:
  - noyau
---

## Ce que ce module apporte

Le skill `cron`, le registre `IA/tâches/` et son outillage d'instanciation.

## Une sonde qui ne prouve pas grand-chose

`systemctl` est présent sur presque toute machine Linux moderne : la sonde dit
que l'instanciation en timers est *possible*, pas qu'elle est *voulue*. La
question tranche, la sonde ne fait que proposer une réponse par défaut.
