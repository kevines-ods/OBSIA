# CLAUDE.md — OBSIA

Ce dépôt est l'outil OBSIA : agents, skills, tâches planifiées et scripts y
vivent comme fichiers Markdown. La mémoire, elle, vit dans le coffre parent
(`Mon coffre/`), sous `PROJETS/`, `SAVOIRS/`, `PERSONNELS/`… (§6, §7.1).
Applique le contrat et l'index des agents ci-dessous à chaque demande, en plus de ton
comportement habituel de Claude Code.

@IA/system/VAULT-CONTRACT.md

@IA/system/agents-index.md

Un coffre peut porter des skills personnels, propres à cette installation : un
registre privé `skills-personnels/` sous ses projets (§7.3). S'il existe, lis
son index `sommaire-des-skills.md` au démarrage.

Les index des skills (`IA/system/skills-index.md`) et des tâches
(`IA/system/taches-index.md`) ne sont pas chargés d'office : ta fiche d'agent
liste tes skills. Lis l'index des skills pour un skill hors de ta liste, celui
des tâches pour une tâche planifiée.

Pour un harness autre que Claude Code (aider, goose, opencode…), régénérer le
prompt système complet avec `python3 scripts/generer_prompt.py`.

Sur un clone neuf, `python3 scripts/installer.py --sonder` dit ce que la machine
porte et quels modules cela suggère ; `--appliquer` écrit le profil et arme les
crochets de pré-commit (`core.hooksPath = .githooks`, §13). Sans profil,
tout le catalogue est actif (§13). L'index des modules,
`IA/system/modules-index.md`, n'est pas chargé d'office : il ne sert qu'à
l'installation. Le lire quand une question porte sur les modules retenus.
