---
schema: 1
kind: mcp
name: coffre-parent
description: Lire et écrire dans les fichiers du coffre parent `Mon coffre/` via un serveur MCP « fichiers » monté sur sa racine. À charger quand le harness n'ouvre pas déjà la racine du coffre comme dossier de travail. Le serveur peut écrire partout ; les zones autorisées restent celles du §7.3.
module: coffre-obsidian
type: tool
transport: stdio
permission: elevated
outils_lecture:
  - read_file
  - read_text_file
  - read_media_file
  - read_multiple_files
  - list_directory
  - list_directory_with_sizes
  - directory_tree
  - search_files
  - get_file_info
  - list_allowed_directories
---

# MCP — Coffre parent (serveur de fichiers)

Serveur MCP « fichiers » monté sur la **racine du coffre parent** — le dossier
`Mon coffre/`, celui qui contient `OBSIA/` et les dossiers de connaissance.
C'est la troisième des voies d'accès du §7.6 : celle qu'on emploie quand le
harness ne sait pas ouvrir la racine du coffre comme dossier de travail, ni
ajouter des répertoires supplémentaires.

Gabarit de config prêt à copier : `IA/MCP/mcp.example.json`, entrée
`coffre-parent`, où le chemin fictif est à remplacer par le chemin réel.

## Pourquoi cette fiche existe

Le serveur voit **toute** la racine du coffre et peut y écrire partout. Le
contrat, lui, n'en ouvre qu'une poignée en écriture — la liste fait foi au
§7.3, et n'est pas recopiée ici. Aucune de ces
limites n'est portée par le serveur : elles vivent ici, et c'est pourquoi le
§10.2 impose de lire cette fiche avant d'appeler un de ses outils.

Un serveur de fichiers ne refuse rien. C'est l'agent qui refuse.

**Classes d'effet** : seuls les outils de lecture sont classés
(`outils_lecture`). Aucune écriture ne l'est — `write_file`, `edit_file`,
`append_file`, `copy_file`, `move_file`, `create_directory`, `delete_file`,
`delete_directory` — et chacune se demande donc à tout niveau : le chemin est
libre, une classe par outil ne sait pas dire « seulement dans les zones du
§7.3 », et le preview du §7.4 doit rester visible avant l'écriture. Les noms
sont ceux du serveur de fichiers en service ; un outil qu'un autre serveur
exposerait sans figurer dans la liste reste non déclaré.

## Permissions

`permission: elevated`. Le serveur ne sort pas de la machine, mais il écrit
dans `Mon coffre/`, hors du dépôt OBSIA, et **ne commite rien** : le dépôt de
données du coffre (§7.1) ne rattrape une écriture erronée qu'une fois
commitée, et rien ne rattrape ce qu'elle a écrasé avant. C'est ce risque qui
justifie le niveau, pas la distance.

Ce qui reste autorisé, malgré la portée du serveur :

| Zone | Lecture | Écriture |
| --- | --- | --- |
| `Mon coffre/EN-VRAC/` | oui | oui — remplir, tagger, rétrolier |
| `Mon coffre/SAVOIRS/` | oui | compléter seulement, sans déplacer |
| `Mon coffre/_MAINTENANCE/` | oui | oui — previews, actions, registre |
| `Mon coffre/PROJETS/` | oui | le dossier `<projet>/` : résumé, vision (visionnaire seul), carnets, documents (§7.3) — jamais `code/`, qui ne s'écrit que par commit dans son dépôt ; sinon classement seul |
| `Mon coffre/MEMOIRES/` | oui | `préférences/` et `<nom-agent>/expériences/` : **oui**, corrigés sur place ; les dossiers de chantiers clos : **non** — gelés ; on ne rouvre pas un dossier gelé, on rouvre le chantier dans `PROJETS/` (§6) |
| `Mon coffre/DOCUMENTS/`, `PERSONNELS/` | oui | **classement seul** : y déposer une note venue d'`EN-VRAC/` |
| `Mon coffre/OBSIA/` | oui | non par ce serveur — le dépôt passe par Git (§2) |

Le détail fait foi au §7.3 du contrat, qui n'est pas reformulé ici.

## Règles d'usage

- **Preview avant écriture** : toute action touchant plusieurs fichiers,
  déplaçant une note ou écrivant hors d'`EN-VRAC/` s'affiche d'abord et se
  consigne, datée, dans `Mon coffre/_MAINTENANCE/` (§7.4). Sans Git, le
  preview *est* la trace.
- **Consigner l'usage** : tout appel de ce serveur laisse une ligne dans le log
  de session (§9) — quoi, où, résultat.
- **Ne pas recopier** : le coffre parent est privé, le dépôt se publie (§7.2).
  Rien de ce qu'on y lit ne migre dans `OBSIA/`. Dans l'autre sens, la note de
  suivi d'un projet s'écrit **ici**, sous `PROJETS/`, jamais dans `OBSIA/`
  (§7.3.1).
- **Ne pas toucher la structure** : les dossiers de premier niveau
  appartiennent à l'utilisateur (§7.1). Ce serveur pourrait en créer un ; il
  ne le fait pas.

## Sécurité

- Le chemin réel du coffre n'entre **jamais** dans le dépôt : il vit dans la
  configuration du harness, hors dépôt. `mcp.example.json` ne porte qu'un
  chemin fictif.
- Le chemin contient une espace (`Mon coffre`) : le citer dans toute commande.
- Les dossiers de mémoire n'ont pas de préfixe : un chemin s'écrit tel quel —
  `Mon coffre/SAVOIRS/` (§7).
- `Mon coffre/PERSONNELS/` porte du contenu personnel. Il se lit et se relie
  (§7.3), mais son contenu ne sort pas du coffre.
- Monter le serveur sur la racine du coffre, jamais plus haut : un serveur
  pointé sur `$HOME` donnerait accès à tout le poste.
