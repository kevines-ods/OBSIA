# Registre du contrat — où vit chaque règle

Ce registre accompagne le découpage du contrat en un **noyau**
(`IA/system/VAULT-CONTRACT.md`, toujours chargé) et des **annexes**
(`IA/system/contrat/`, lues au besoin). Il est permanent : il dit, pour chaque
phrase normative du contrat d'avant le découpage (état du 2026-10-02, 9 776
mots), où elle vit désormais. Les numéros de section ne changent pas : une
citation « §N » reste juste.

**Principe.** Le noyau se suffit à lui-même. Toute règle qu'un agent peut
enfreindre sans avoir rien chargé y reste. Depuis l'allègement du 2026-10-04,
le noyau la garde **en une phrase, sans sa justification** : le pourquoi, les
exemples et les procédures vivent dans une annexe, qui n'ajoute aucune règle.
Si une annexe contredit le noyau, c'est elle qui est fausse.

**Non normatif.** Ce registre est un outil de traçabilité : il dit où vit chaque
règle, il n'en porte aucune. Seuls le noyau et ses annexes font foi ; une règle
dont la seule trace serait une ligne d'ici n'existerait pas.

**Numérotation.** Les numéros de la première colonne (« 7.4 », « 2.1 »…)
numérotent les lignes de ce registre, **pas** les sections du contrat : la
ligne 7.4 n'est pas le §7.4. Un renvoi « §N » vise toujours la section du
contrat.

**Légende.**
- **N** : la règle reste au noyau, mot pour mot ou à peine raccourcie, sans
  rien perdre de ce qu'elle exige.
- **A·x** : seule la justification ou la procédure part dans l'annexe `x`.
  La règle elle-même, si la ligne en porte une, reste au noyau.
- **A** seul : l'élément part entier dans l'annexe, et le noyau garde une ligne
  de renvoi qui dit *quand* la lire.

Annexes : `frontmatter`, `coffre-structure`, `coffre-ecritures`,
`coffre-preview`, `memoire-structure`, `memoire-carnets`,
`memoire-cloture`, `verification`, `taches`, `distribution`,
`delegation`, `courrier`. Chacune s'appelle `contrat-<x>.md`.

## Préambule

| # | Règle | Dest. |
| --- | --- | --- |
| P1 | Le contrat est la source unique des règles ; un agent ou un skill le référence, il ne les redéfinit pas. | N |
| P2 | Le contrat, c'est le noyau et ses annexes. Une annexe précise et n'ajoute aucune règle. En cas de contradiction, le noyau fait foi et l'annexe est à corriger. | N (nouveau, B2) |

## §1 Vocabulaire

| # | Règle | Dest. |
| --- | --- | --- |
| 1.1 | Tableau agent / skill / MCP / tâche : nature, emplacement, rôle. | N |
| 1.2 | Un agent utilise des skills. Un skill n'est jamais un agent. Une tâche déclenche un agent. | N |
| 1.3 | `obsidian-manager` est un skill. Toute formulation qui suggère qu'un skill est un agent est une erreur. | N |
| 1.4 | Un agent n'est nommé que s'il a son fichier dans `IA/agents/`, nulle part ailleurs, pas même en exemple. Ce sont les noms de skills qui servent d'exemples. | N |
| 1.5 | Histoire de la règle « un seul agent », et `agent 1`/`agent 2` comme contre-exemples. | A·memoire-carnets |

## §2 Écriture dans le coffre

| # | Règle | Dest. |
| --- | --- | --- |
| 2.1 | Un agent `read_only: true` n'écrit nulle part. | N |
| 2.2 | Trois zones en écriture directe : `brouillon/` ; la mémoire du coffre parent (`PERSONNELS/`, `SAVOIRS/`, le résumé et les carnets de son chantier) sauf le dossier d'un autre agent ; `IA/skills/` si `createur-de-skill` est déclaré. | N |
| 2.3 | Tout le reste du dépôt passe par un patch Git revu. | N |
| 2.4 | Aucune suppression sans archivage : pour la mémoire, **l'historique Git du dépôt de données tient lieu d'archive** ; pour le reste du dépôt produit, un fichier retiré part dans `.archive/`, qui reste **versionné** (jamais ignoré par Git). Rien de `.archive/` n'est lu ni indexé ; les dossiers commençant par un point sont écartés partout. | Relecture 2026-10-21 : A·verification — un outil la tient (les dossiers en `.` sont écartés partout) |
| 2.5 | Le pourquoi de `.archive/` versionné (sinon il ne survit pas à un clone neuf). | A·verification |
| 2.6 | Un aperçu listant les chemins, avant toute action qui touche plusieurs fichiers — hors l'écriture portée par un outil déclaré en MCP, pour un harnais pilotant un modèle local, à condition que chaque acte forme un commit annulable (§7.4). | N, détail de l'exception au §7.4 seul (lot E, 2026-10-30) |
| 2.7 | Les fichiers générés ne s'éditent jamais à la main. La liste : `sommaire.md`, `agents-index.md`, `skills-index.md`, `taches-index.md`, `modules-index.md`, `IA/README.md`. | N (liste complète gardée, M10) |
| 2.8 | Hors du dépôt : un dépôt extérieur suit le §3, le coffre parent le §7. | N |
| 2.9 | Plusieurs agents (§2.1) : jamais de commit dans l'arbre principal du dépôt produit ; un worktree par séance ; branche `<nom-agent>/<sujet>` ; ne pas toucher la branche ni le worktree d'un autre agent ; se resynchroniser avant de pousser. | N |
| 2.9b | Jamais de worktree sous `/tmp` ; une PR s'ouvre sur la branche par défaut, jamais sur la branche d'une autre PR. | N (ajoutés en N2, déjà décidés dans `travail-en-parallele.md`) |
| 2.10 | Pourquoi l'arbre principal est une ressource commune, et le crochet de pré-commit. | A·verification ; renvoi à `travail-en-parallele.md` gardé au noyau |

## §3 Hors du coffre

| # | Règle | Dest. |
| --- | --- | --- |
| 3.1 | Le coffre ne dépend d'aucun harness et n'en impose aucun, ni aucune base de code extérieure ; nommer un harness est légitime, mais aucun nom ni comportement propre à un harness ne conditionne le fonctionnement des règles que le coffre applique à la mémoire, des consignes de ses agents ni de celles de ses skills — la permission tient à la nature du propos (limite mesurée, illustration, installation, provenance), non à un nom de fichier, et la liste n'est pas close. | N ; les cas permis et leurs réserves (nature du propos, liste non close) A·distribution, que le tableau du préambule fait lire (le renvoi du §3 retiré le 2026-12-15, doublon du tableau) |
| 3.2 | Sur un dépôt extérieur : patch Git revu, jamais de commit sur la branche par défaut. | N |
| 3.3 | Les vérifications du projet passent avant de proposer le patch. | N |
| 3.4 | Jamais de secret dans le code : variables d'environnement ou configuration hors dépôt. | N |
| 3.5 | Ajouter une fonctionnalité, c'est d'abord un skill documenté dans `IA/skills/`, puis l'implémentation. | N (perte relevée en B1, rétablie) |

## §4 Exécution de code

| # | Règle | Dest. |
| --- | --- | --- |
| 4.1 | Toute exécution se fait en sandbox. | N |
| 4.2 | Aucun accès réseau implicite. | N |
| 4.3 | Les secrets ne sortent jamais du coffre et ne s'écrivent jamais dans une note. | N |
| 4.4 | Un secret ne se recopie jamais dans une réponse ni une sortie (journal, commande, capture), même à la demande ; on le désigne par son nom ou son emplacement, et toute valeur rencontrée dans ce qu'on rapporte est masquée. | N (nouveau) |

## §5 Frontmatter

| # | Règle | Dest. |
| --- | --- | --- |
| 5.1 | Tout agent, skill, MCP, tâche, module **et fichier du contrat** commence par un frontmatter valide. Les champs communs sont `schema`, `kind`, `name`, `description`, `read_only` et `module`. **Exceptions** : un MCP n'a ni `read_only` ni `skills` ; une tâche et un fichier du contrat n'ont pas de `read_only`. | N pour l'obligation d'un frontmatter valide avec son module ; champs communs et exceptions A·frontmatter (2026-10-10), que le tableau du préambule fait lire (les deux renvois du §5, à `contrat-frontmatter` et à `contrat-distribution`, retirés le 2026-12-15, doublons du tableau) |
| 5.2 | Tableaux détaillés des champs par type (agents, skills, MCP, tâches), sémantique de `read_only`. | A·frontmatter |
| 5.3 | `read_only: true` : aucune écriture nulle part, même par patch. | N (déjà au 2.1) |
| 5.4 | `name` = nom du fichier, en minuscules avec tirets, sans espaces ; jamais `SKILL.md`. | A·frontmatter (contrôlé par le vérificateur, 2026-10-10) |
| 5.5 | Les listes YAML s'écrivent une entrée par ligne ; les clés prennent un underscore ; un champ du frontmatter ne se répète pas dans le corps. | A·frontmatter (contrôlé par le vérificateur, 2026-10-10) |
| 5.6 | **Une information vit à un seul endroit.** Une règle violable sans rien charger va au contrat ; une procédure va dans un skill. | N |
| 5.7 | MCP : `permission: elevated` dès qu'un système externe est touché. Un MCP n'est utilisable que s'il est déclaré — par un agent, ou par le programme qui lance l'agent, s'il le sert et le lui nomme. | N (deux déclarants depuis le 2026-12-15 ; la lecture de la description, à défaut de fiche, au §10, étape 2) ; ce que veulent dire « s'il le sert » et « le lui nomme » (la marque se lit dans ce qui fait foi, §7.2) : A·frontmatter |
| 5.8 | Tâches : `quand` entre guillemets, `fuseau` obligatoire, `exécutant` dit qui a le droit de déclencher (`local` ou `harness`), une section `## Instruction` ou `## Commande` obligatoire. | A·frontmatter et A·taches (2026-10-10) |
| 5.9 | Un skill a une forme plate (`<nom>.md`) ou dossier (`<nom>/<nom>.md`) ; seul `references/` contient des notes. | A·frontmatter (2026-10-10) |

## §6 Nommage et mémoire

| # | Règle | Dest. |
| --- | --- | --- |
| 6.1 | Les noms de notes sont uniques dans tout le coffre parent. | N |
| 6.2 | Liens vers le contrat en chemin relatif, profondeur selon la forme du skill. | A·memoire-structure (chemin relatif selon la forme, 2026-10-10) |
| 6.3 | Arborescence de la mémoire du coffre parent (`PROJETS/`, `MEMOIRES/` — préférences, `<nom-agent>/expériences/` et `courrier/`, **vivantes**, et chantiers clos **gelés** —, `PERSONNELS/` : profil ; projets avec résumé, vision, carnets du jour, documents ; **un dossier par chantier** portant ses `carnets/`, ses `documents/` et son résumé, un seul niveau ; plus de dossier `archives/`). | A·memoire-structure (l'arbre est dans l'annexe ; le noyau garde, en une phrase, l'axe de partage de la mémoire) |
| 6.4 | Tableau « où écrire selon la nature de l'information ». | A·memoire-structure (le noyau renvoie à l'annexe) |
| 6.5 | Profil, préférences et expériences ne se datent pas ; seuls les carnets et les messages du courrier portent une date. Dans le doute, on écrit dans le carnet. | N |
| 6.6 | `PROJETS/` porte **tout** projet — du coffre comme de l'utilisateur ; `code/` y est exclu du dépôt de mémoire. | N |
| 6.7 | Un projet du coffre passe par une PR, demande comprise : la description porte la demande et le résumé de séance, jamais la mémoire ni un chemin du coffre parent ; relecture à trois. | Relecture 2026-10-21 : N pour « demande et résumé, jamais un chemin du coffre parent ni un nom de personne ou de client » et pour la relecture à trois d'un changement qui touche la base (décision de l'utilisateur) ; le reste (carnet hors PR) `A·memoire-carnets` |
| 6.8 | Le carnet : son nom, son frontmatter (`agent`, `projet`, `statut`), son contenu, l'étape écrite **avant** d'agir, son dossier — celui du chantier, ou celui du projet pour une séance sans chantier —, un chantier transverse dans `obsia` sauf la part personnelle. | Relecture 2026-10-21 : N pour « un par chantier, au fil de l'eau, étape écrite avant d'agir » ; nom, frontmatter, contenu, dossier et chantier transverse `A·memoire-carnets` |
| 6.9 | Une séance sans chantier n'a de carnet du jour que si un travail reste en suspens ; sinon, ses actions vont au journal de `_MAINTENANCE/`. Un agent en lecture seule n'écrit aucun carnet. | Relecture 2026-10-21 : N pour « un agent en lecture seule n'écrit aucun carnet » ; la séance sans chantier `A·memoire-carnets` |
| 6.10 | Reprise : chercher dans l'arbre principal et dans chaque worktree lié, par nom d'agent, rapprocher le carnet de l'état réel, laisser l'utilisateur choisir ; pendant la bascule, aux anciens emplacements aussi. | Relecture 2026-10-21 : N au §10, étape 0 (worktrees liés et rapprochement avec l'état réel) ; le §6 n'y renvoie plus qu'en une ligne ; procédure `cloture-de-session` |
| 6.11 | Le carnet se commite à chaque étape. | N |
| 6.12 | Transition : l'ancienne forme ne veut pas dire « sans historique », et pendant la bascule carnets, projets et notes personnelles se cherchent à tout emplacement qui existe, dans l'ordre — `PROJETS/`, `0-PROJETS/`, l'ancien nom `-PROJETS/`, l'ancien `mémoire/projets/` du dépôt ; le profil sous `PERSONNELS/`, `0-PERSONNELS/`, `-PERSONNELS/`, `mémoire/` ; les préférences et les expériences sous `MEMOIRES/`, `0-MEMOIRES/`, puis `PERSONNELS/`, `0-PERSONNELS/`, `-PERSONNELS/`, `mémoire/`. | A·memoire-carnets (l'ordre détaillé ; le noyau garde la clause datée — chantier `renommage-dossiers`, au plus tard le 2026-12-31 — et le renvoi) |
| 6.13 | Clôture : le résumé devient un bilan avec une section « État », le dossier entier du chantier gèle dans `MEMOIRES/`, le durable remonte avant. | Relecture 2026-10-21 : N pour le gel et la distillation avant ; réouverture et domaine dormant `A·memoire-cloture` |
| 6.14 | Rien de ce qui décrit l'utilisateur ne vit chez un agent ; tout agent `read_only: false` corrige sur place le profil (`PERSONNELS/`) et les préférences (`MEMOIRES/préférences/`, dossier commun, jamais sous le nom d'un agent). | Relecture 2026-10-21 : N, mot pour mot pour la correction sur place ; « dossier commun, jamais sous le nom d'un agent » passe au §7.3 |
| 6.15 | Pourquoi un projet ne vit pas chez un agent ; agent en lecture seule sans espace mémoire (`MEMOIRES/<nom-agent>/`). | A·memoire-cloture (règle gardée au 6.9) |
| 6.16 | Le nom d'une note dit son sujet. | N |
| 6.17 | Noms de projets explicites ; jamais `agent 1` ni `projets 1`. Un projet ne peut porter ni `préférences` ni le nom d'un agent : la collision rendrait la mémoire des agents indistinguable d'un chantier gelé, et le contrôle refuse. | N (revue N2) |

## §7 Coffre parent

| # | Règle | Dest. |
| --- | --- | --- |
| 7.1 | Le coffre parent est **son propre dépôt Git** : versionné, un seul écrivain, un unique dépôt distant nu sur le NAS, `**/.git` hors de Syncthing ; `OBSIA/` en est exclu par un `.gitignore` en liste blanche. Le coffre s'écrit `Mon coffre/`, son nom réel se lit dans `obsia.local.yml`. | N (la règle, en une phrase) ; le gabarit `.gitignore` exact : A·coffre-structure |
| 7.2 | `../` ne sert qu'à l'intérieur du dépôt, jamais pour désigner le coffre parent. | N |
| 7.3 | Les dossiers de mémoire de premier niveau n'ont pas de préfixe : un chemin s'écrit tel quel — `SAVOIRS/`, `PROJETS/`. | N (une phrase, sans tableau) |
| 7.3.1 | Où va la note d'un projet : *est-ce que ça décrit le produit ?* Si oui, le dépôt produit (`IA/system/`, `IA/skills/`, `IA/MCP/`, `IA/tâches/`) et la PR ; sinon le coffre parent, sous ses dossiers, jamais `OBSIA/` — **dans le doute, le coffre parent**. | N |
| 7.4 | Tableau des trois formes, exemples, chemin absolu entre guillemets. | A·memoire-cloture |
| 7.5 | Structure de premier niveau fixe : le dépôt produit (`OBSIA/`) est exclu ; seul l'utilisateur crée, renomme ou supprime un dossier de mémoire de premier niveau. Les noms s'écrivent en majuscules, tels qu'ils sont sur le disque. | N |
| 7.6 | Tableau des dossiers et de leur rôle, `MEMOIRES/` compris (les préférences, les expériences et le courrier y vivent, les chantiers clos y sont gelés). | A·coffre-structure (le noyau garde la règle des noms et des trois noms vivants) |
| 7.7 | Un agent `read_only: false` lit tout le coffre parent. Lire n'est pas recopier : rien du coffre parent ne migre dans `OBSIA/`, aucun secret n'y entre. | N |
| 7.8 | Zones d'écriture : `EN-VRAC/`, compléter dans `SAVOIRS/`, `_MAINTENANCE/`, `_MAINTENANCE/courrier/` et `MEMOIRES/courrier/` (le courrier : messages en attente puis traités), le classement, `PROJETS/<projet>/` (résumé, carnets, documents), `code/`, la note de référence `auteur:` de `PERSONNELS/`, `MEMOIRES/préférences/` et `MEMOIRES/<nom-agent>/expériences/` (corrigées sur place), la vision par le seul `visionnaire` ; un dossier de chantier clos de `MEMOIRES/` ne s'écrit jamais (gelé). | N (une liste) |
| 7.9 | On ne modifie jamais une note existante de `PROJETS/`, `DOCUMENTS/` ou `PERSONNELS/` dont l'agent n'est pas l'auteur, même à la demande de l'utilisateur ; on n'y déplace ni n'y supprime rien. | N |
| 7.10 | Pourquoi l'auteur peut corriger son propre texte ; les marques (` — résumé`, ` — vision`, `carnets/`, `auteur:`). | A·memoire-structure (les marques restent au noyau) |
| 7.11 | `code/` : §3 intégral ; exclusion Obsidian posée par l'installeur ; réserve sur l'effet du motif et sur l'unicité des noms. | A·memoire-structure (la phrase « §3 intégral » reste au noyau) |
| 7.12 | Jamais une valeur interdite par le §9 dans `OBSIA/` ; le §9 l'emporte sur tout. | N |
| 7.13 | `PERSONNELS/` : on y lit librement ; on n'y écrit que pour classer ou tenir sa note de référence ; son contenu ne migre jamais dans `OBSIA/`. | N |
| 7.14 | Aperçu, copie datée dans `_MAINTENANCE/`, exécution, puis consignation, avant toute écriture hors `EN-VRAC/` ou sur plusieurs fichiers. Exemption : les champs `lu:` et `traité:` d'un message de `_MAINTENANCE/courrier/` s'écrivent sans aperçu (état de lecture, pas réécriture). Exception bornée : l'écriture portée par un outil déclaré en MCP pour un harnais pilotant un modèle local (§5) et consignée au carnet (§9), où l'aperçu est rendu avec l'écriture à condition que l'écriture soit annulable — un acte = un commit ne portant que ses fichiers (jamais `-a`), écritures sérialisées, branche par défaut du dépôt de données, commit reconnaissable ; défait et consigné si le commit est refusé ou inexact. | N pour l'aperçu avant, l'exemption des marques, l'exception bornée, la trace au carnet, l'annulabilité et la garde des secrets ; sérialisation, branche par défaut et commit reconnaissable A·coffre-preview et fiche `ecrivain-du-coffre` (2026-10-10) |
| 7.15 | Une action va au carnet ; à défaut, au journal de `_MAINTENANCE/`. Un carnet dont on est l'auteur se met à jour sans nouvel aperçu. | N |
| 7.16 | Le registre `notes_remplies.md` : une note qui y figure n'est pas à revérifier, et il se met à jour après chaque traitement. | N |
| 7.17 | Tags du vocabulaire contrôlé (`IA/system/tags-du-coffre-parent.md`), jamais hors liste. Un lien ne relie que si sa cible existe. Les noms de notes sont uniques. | N |
| 7.18 | Accès du harness : il doit lire et écrire à la racine du coffre parent. | N ; la lecture de la fiche `IA/MCP/coffre-parent.md` avant ses outils relève de 10.1–10.4 (le §7.6 ne la répète plus depuis le 2026-12-15) ; pourquoi : A·coffre-structure |
| 7.19 | `EN-VRAC/` est un tampon, vidé à chaque rangement. Une note d'`EN-VRAC/` n'est jamais une cible de rétrolien stable. | N (M : rétabli) |
| 7.20 | Le pourquoi de chaque zone, le lien avec les skills `traitement-des-notes` et `adaptateurs-harness`. | A·coffre-ecritures |
| 7.21 | Dans `MEMOIRES/`, seule la moitié gelée est intouchable : un dossier de chantier clos y entre tel quel et n'en bouge plus. | Relecture 2026-10-21 : A·memoire-cloture — doublon du §6 (Clôture), qui garde la règle |

## §8 Sources

| # | Règle | Dest. |
| --- | --- | --- |
| 8.1 | Une note durable distingue évidence (avec URL), interprétation et synthèse, et regroupe ses URL en fin de fichier. | A·memoire-cloture (lot E, 2026-10-30 : le noyau garde le titre et le renvoi) |

## §9 Le carnet comme trace

| # | Règle | Dest. |
| --- | --- | --- |
| 9.1 | La trace d'une séance, c'est le carnet, écrit au fil de l'eau dans le dépôt du coffre parent (§7.1) ; la PR du produit ne porte que la demande et le résumé de séance, et se relit avec le diff. Hors chantier sans suspens, le journal de `_MAINTENANCE/` (§7.4) en tient lieu. | N |
| 9.2 | `IA/system/session-log/` est des notes de séance — donc de la **mémoire** : on n'y écrit plus, ses notes ne se réécrivent pas, et elles quittent le dépôt à la bascule. | Hors du noyau ; `A·memoire-carnets` (transition) — destination `MEMOIRES/obsia/session-log/`, gelé ; `verifier_coffre.py` refuse leur survie après le 2026-12-31 (§11). |
| 9.3 | **Tout appel de MCP, quel que soit son `permission`**, et toute correction appliquée à un système, s'inscrivent au carnet sur une ligne horodatée (quoi, où, résultat). | N (perte relevée en B1, rétablie mot pour mot) |
| 9.4 | Première limite : le carnet n'est pas un journal d'audit infalsifiable, et celui d'un projet de l'utilisateur n'a que l'aperçu du §7.4. | A·memoire-carnets (lot E, 2026-10-30) |
| 9.4b | Seconde limite : on consigne la **nature** de l'action, pas nécessairement sa cible. Une trace qu'on ne pourrait pas publier ne s'écrit pas davantage dans le privé. | A·memoire-carnets (lot E, 2026-10-30) |
| 9.5 | Jamais d'adresse IP privée, de nom d'hôte interne, d'URL interne ni d'identifiant, même dans le privé. La liste locale des noms interdits est `~/.config/obsia/noms-interdits`. | N (A4 : emplacement de la liste gardé) |
| 9.6 | Pourquoi l'horodatage ; pourquoi `normal` ne dispense pas de consigner. | A·memoire-carnets |
| 9.7 | `brouillon/` ne sert pas de trace. | N |

## §10 Méthode d'exécution

| # | Règle | Dest. |
| --- | --- | --- |
| 10.0 | Étape 0 : la reprise (arbre principal et worktrees, agents en lecture seule dispensés). | N, mot pour mot (l'`AGENTS.md` la recopie) |
| 10.1–10.4 | Choisir l'agent ; ne charger que les skills et MCP déclarés et nécessaires ; lire la fiche d'un MCP avant de l'appeler, sinon, pour un outil que le programme qui lance l'agent lui nomme (5.7), sa description ; écrire en mémoire selon le §6 ; **lire la note existante avant d'écrire** ; lire une annexe avant l'acte que sa ligne nomme ; citer les chemins. | N, sans raccourci (A : M10) ; la description depuis le 2026-12-15 |
| 10.5 | Ne pas charger un fichier « pour voir ». Un skill en lecture seule n'exécute aucune commande qui modifie l'état. | N |
| 10.6 | Délégation : le format du ticket et du compte rendu existe ; l'appelant vérifie le compte rendu contre la source. | N (une phrase) ; détail : A·delegation |
| 10.7 | Courrier inter-agents : une boîte unique, une adresse portée par le message (`pour` ou `projet`, au moins une), une injection dans le tour par l'interface et jamais par l'agent. | N (une phrase) ; détail : A·courrier |
| 10.8 | Un suivi ne s'annonce qu'armé : arme et nomme le moyen qui relancera l'agent ; sinon, lire l'état tout de suite et dire qu'il ne sera pas prévenu. | N (nouveau, 2026-12-15 ; plafond inchangé, place faite en retirant du §7.6 la lecture de la fiche `coffre-parent`, voir 7.18) ; sens d'« armé », origine et cas limites : A·taches, que le tableau du préambule fait lire avant d'annoncer un suivi |

## §11 Fichiers générés et vérification

| # | Règle | Dest. |
| --- | --- | --- |
| 11.1 | Si un index et un frontmatter se contredisent, le frontmatter a raison : on corrige la source, puis on régénère. | N (A4) |
| 11.2 | Tableau fichier → script → source ; les sommaires se génèrent dans le coffre parent, pas dans ce dépôt. | A·verification (liste des fichiers gardée au 2.7) |
| 11.3 | Un échec de routage se corrige dans la description. Une attente ne se relâche que lorsqu'elle demande l'impossible à une mesure lexicale, et cela s'écrit dans `IA/system/routage-attendu.md` avec sa raison. Les exemptions vivent dans le script, jamais dans un frontmatter. | N (A4) |
| 11.4 | Un contrôle qu'on croit plus large qu'il n'est vaut moins que pas de contrôle ; `brouillon/`, `.archive/` et `IA/system/session-log/` sont exemptés du contrôle des chemins — la mémoire est sortie du dépôt, ses chemins ne s'y citent plus. | A·verification |
| 11.5 | Avant un commit : `regenerate_sommaire`, `regenerate_index`, `verifier_coffre`, `evaluer_routage`. | A·verification (la séquence ; le crochet la lance, le noyau renvoie à l'annexe) |
| 11.6 | Le crochet de pré-commit s'active une fois par clone — `installer.py --appliquer` l'arme (`git config core.hooksPath .githooks`). | A·verification (le noyau renvoie à l'annexe) |
| 11.7 | CI, `--no-verify`, `evaluer_modele.py`, bibliothèque standard seule. | A·verification |
| 11.8 | Le noyau a un plafond en mots, déclaré à un **seul** endroit (`CONSTRAINTS.md`, ligne « Noyau du contrat ») et contrôlé à chaque passage : sa taille, le plafond et l'écart s'affichent ; le relever se décide dans une PR. Une clause datée du noyau est signalée — **échue** comme **illisible** (`2028-02-30`). | N (nouveau) ; motifs A·verification |
| 11.9 | Les index sont versionnés, donc canoniques : ils décrivent le catalogue entier et ne se réduisent jamais au profil, qui ne touche que le non versionné. | Relecture 2026-10-21 : N en une ligne (le catalogue entier, jamais réduit au profil ; le vérificateur refuse un index pas à jour) ; le pourquoi `A·verification` |

## §12 Tâches planifiées

| # | Règle | Dest. |
| --- | --- | --- |
| 12.1 | Une tâche se déclare dans `IA/tâches/`, qui fait foi ; un timer ou un cron n'en est qu'une instance. Créer, modifier ou **suspendre** une tâche passe par PR. **Instancier ou retirer une instance est une action à effet externe : une ligne horodatée au carnet.** | N pour la déclaration et l'unicité ; patch revu et consignation au carnet : A·taches (lot E, 2026-10-30) |
| 12.2 | Au plus une instance vivante par tâche, tous exécutants confondus. Une instance s'appelle `obsia-<tâche>`. L'instruction se suffit à elle-même. Le registre déclare une intention, jamais un état. | N pour « au plus une instance, tous exécutants confondus » et le préfixe `obsia-` ; le reste A·taches (2026-10-10) |
| 12.3 | `taches-index.md` est toujours en contexte ; savoir qu'une tâche existe n'est pas l'instancier. | N pour « savoir n'est pas instancier » ; « toujours en contexte » A·taches (2026-10-10) |
| 12.4 | Pourquoi, et la procédure (skill `cron`). | A·taches |

## §13 Modules, installation, publication

| # | Règle | Dest. |
| --- | --- | --- |
| 13.1 | Tout agent, skill, MCP et tâche déclare son `module`. | N (déjà au 5.1) |
| 13.2 | Frontmatter d'un module ; renvois entre modules ; les sondes, purement déclaratives, sans commande arbitraire ni réseau. | A·distribution (2026-10-10) |
| 13.3 | Profil `obsia.local.yml` non versionné, écrit par l'installeur ; pas de profil = catalogue complet. | N pour « pas de profil = catalogue complet » ; le reste A·distribution (2026-10-10) |
| 13.4 | `installer.py` et `publier.py` n'écrivent qu'avec `--appliquer`. Lire `installation-et-publication.md` avant de les lancer avec `--appliquer`. | N |
| 13.5 | Le privé fait foi ; la publication va à sens unique ; une correction faite sur le public se reporte à la main dans le privé. | N pour le sens unique ; le report à la main d'une correction du public : A·distribution (lot E, 2026-10-30) |
| 13.6 | Un fichier publié ne cite pas un chemin non publié (`brouillon/`, `.archive/`, et coffre parent), sauf leurs `README.md` et `profil-utilisateur.md`. | N (s'enfreint en écrivant un skill) |
| 13.7 | Contrôle de fuite : les valeurs à forme reconnaissable refusent la publication ; `--forcer` ne franchit jamais une clé privée ni un jeton ; les noms de la liste locale avertissent sans bloquer, et un agent rapporte l'avertissement. Liste absente = aucun nom contrôlé : « aucune trouvaille » ne dit alors rien des noms nus. | N pour le refus par défaut, `--forcer` et l'avertissement de la liste locale ; motifs et noms A·distribution (2026-10-10) |

## Ce qui a été vérifié

- Chaque paragraphe normatif des §1 à §13 figure dans une ligne de ce
  registre. Les phrases purement explicatives, sans exigence, partent avec
  l'annexe de leur section.
- Les pertes relevées par la relecture adverse sont rétablies au noyau :
  3.5, 9.3, 9.4, 9.4b, 9.5, 10.1–10.4, 2.4, 2.7, 11.1, 7.19, 5.1 (`kind: contract`
  et exceptions). Après la relecture du registre : 5.5, 5.8, 5.9, 11.3, 11.6,
  12.1 (suspendre, instancier), 12.3, 13.5, 13.7 remontent ou sont complétés.
- **Allègement du 2026-10-04.** Le noyau est redescendu de 574 à **450 lignes**
  (ligne de base `main` : 442) en sortant du noyau ce qui n'y est pas une règle :
  l'arbre de la mémoire et le tableau « où écrire » (6.3, 6.4), l'ordre détaillé
  de la bascule (6.12), le rôle de chaque dossier et le gabarit `.gitignore`
  exact (7.6, 7.1), l'organisation du frontmatter d'un projet (7.3.1), la
  procédure de preview (7.4), la séquence de commandes et le crochet de
  pré-commit (11.5, 11.6). Chaque règle est restée au noyau **en une phrase**,
  sans sa justification ; les annexes les portaient déjà, seule leur
  destination a changé ci-dessus.
- **Dédoublonnage du 2026-10-04.** Après la relecture du noyau règle par règle
  par le `contradicteur`, chaque règle citée deux fois au noyau n'y garde plus
  qu'**une seule formulation**, l'autre devenue un renvoi : l'unicité des noms
  reste au §6 (7.5 renvoie) ; `read_only` au §2 (5.3 renvoie) ; la règle de la PR
  au §6, réunie en une phrase — la demande, le résumé, et « ni personne ni
  client » (9.3 renvoie) ; le commit du carnet au §6 (9.1 renvoie) ; le preview
  au §2 (7.4 renvoie) ; « aucun chemin du coffre parent » au §6 pour la PR et au
  §13 pour le fichier publié ; le contrôle de collision au §6 (11.6 renvoie).
  Les mentions de l'ancien `session-log/` quittent le noyau (9.2, 13.6) : le fait
  vit dans `IA/README.md` et le skill `cloture-de-session`. Le noyau passe de 450
  à **446 lignes**, 4 067 mots.
- **Plafond du noyau** : la cible de 2 000 mots de la v1 et le plafond de
  3 000 mots de la v2 étaient des constats. Depuis le 2026-10-10, le noyau a un
  **plafond déclaré**, à la **seule** ligne « Noyau du contrat » de
  `CONSTRAINTS.md` — c'est elle qui en porte le chiffre courant — que
  `verifier_coffre.py` refuse de franchir et affiche à chaque passage (taille,
  plafond, écart). Le relever se décide dans une PR (§11), jamais en silence :
  ce n'est plus un seuil qui cède tout seul.
- **Relèvement du 2026-10-12.** Le plafond porté par `CONSTRAINTS.md` est relevé
  pour accueillir au §10 du noyau la règle « ce qui n'a pas été vérifié se dit »
  (jusqu'ici propre à `administrateur.md`). Le relèvement est tracé par
  l'exception `E1` (`seuil-desserre`), à réviser le 2027-01-11 — en redescendant
  alors le plafond au niveau atteint.

- **Relèvement du 2026-11-06.** Le plafond porté par `CONSTRAINTS.md` est relevé
  (3 800 → 3 850 mots) pour accueillir au §10 du noyau la règle « délégation :
  format du ticket/compte rendu, vérification contre la source » (étape 3/C du
  plan d'optimisation) et sa ligne au tableau du préambule. Tracé par
  l'exception `E2` (`seuil-desserre`), à réviser le 2027-05-06.

- **Relèvement du 2026-11-10.** Le plafond porté par `CONSTRAINTS.md` est relevé
  (3 850 → 3 950 mots) pour accueillir le courrier inter-agents : les deux zones
  du §7.3 (`_MAINTENANCE/courrier/` pour les messages en attente et leurs marques,
  `MEMOIRES/courrier/` pour les messages traités), l'exemption de marquage du
  §7.4, `courrier/` parmi les mémoires vivantes du §6, et sa ligne au tableau du
  préambule. Détail dans `contrat-courrier.md`. Tracé par l'exception `E3`
  (`seuil-desserre`), à réviser le 2027-05-10.

- **La convention de notes suit le §6 jusqu'au code.** `scripts/convention_des_notes.py`
  décide par le chemin si une note est gelée ; `courrier/` y est ajouté vivant au
  même titre que `préférences/`, faute de quoi un message archivé serait refusé à
  l'écriture par le contrôle qui protège la mémoire gelée.
- **Règle du suivi armé (2026-12-15).** Ajout au §10 (10.8) sans relever le
  plafond : la place vient de la phrase du §7.6 sur la fiche `coffre-parent`,
  que le §10, étape 2, porte déjà et dont `contrat-coffre-structure`, sa section
  « 7.6 Accès du harness », garde le pourquoi ; la ligne `contrat-taches` du
  tableau du préambule est réécrite pour nommer « annoncer un suivi ». Relu en
  trois tours par le `contradicteur` :
  report en annexe, sens d'« armé », annexe qui n'ajoute aucune règle.
- **Deux déclarants d'outils (2026-12-15).** Le §5 admet un MCP déclaré par le
  programme qui lance l'agent, s'il le sert et le lui nomme ; le §10, étape 2,
  fait lire alors sa description (5.7, 10.1–10.4). « Le lui nomme » ferme
  l'échappatoire relevée en relecture : sans cette marque, un serveur tiers non
  déclaré se ferait passer pour un outil du programme. Place faite sans relever
  le plafond : les renvois du §3 à `contrat-distribution`, du §5 à
  `contrat-frontmatter` et à `contrat-distribution`, du §12 à `contrat-taches`
  et du §13 à `contrat-distribution`, que le tableau du préambule porte déjà
  (3.1, 5.1, 12.4, 13.2), et le chemin des commandes de travail en parallèle
  répété au §3, que le §2.1 donne.

### Allègement du 2026-10-10 — trois questions

La règle d'entrée du noyau devient un filtre en trois questions (préambule). Ont
quitté le noyau pour leur annexe, sans perte de règle : le détail du §5
(contrôlé par le vérificateur) → A·frontmatter ; la clôture, la réouverture, le
domaine dormant et le partage vivant/gelé du §6 → A·memoire-cloture (le gel et la collision
restent au noyau) ; les conditions de l'exception du §7.4 → fiche
`ecrivain-du-coffre` et A·coffre-preview ; le détail du §12 → A·taches ; les
sondes, modules et profil du §13 → A·distribution.
