# HISTORIQUE

Ce fichier recueille ce qui a été décidé puis dépassé. Il n'a **aucune valeur
normative** : les règles en vigueur vivent dans
`IA/system/VAULT-CONTRACT.md`, qui fait foi. L'intention d'origine,
elle aussi non normative, est conservée dans
`IA/system/prompt-fondateur.md`.

Il existe pour une seule raison : éviter qu'un agent relisant le dépôt
reconstruise ce qui a été écarté.

---

## Les dossiers du coffre n'ont plus de préfixe (29 novembre 2026)

Les dossiers du coffre parent `0-PROJETS`, `0-PERSONNELS`, `0-DOCUMENTS`,
`0-MEMOIRES`, `0-SAVOIRS` et `0-EN-VRAC` sont renommés `PROJETS`, `PERSONNELS`,
`DOCUMENTS`, `MEMOIRES`, `SAVOIRS` et `EN-VRAC` — sans préfixe.
`_MAINTENANCE/` garde son tiret bas, qui le laisse en tête du tri.

Le préfixe `0-` datait d'un usage personnel : placer ces dossiers en tête du
gestionnaire de fichiers. Il n'a aucun sens pour une personne qui installe
OBSIA, et la publication d'OBSIA-UI (chantier « all-in-one ») l'a rendu gênant.

Le code reconnaît, le temps de la migration, les trois noms d'une même zone —
`…/` (canonique), `0-…/` et `-…/` — puis les anciens disparaîtront une fois la
migration du chantier `renommage-dossiers` finie (au plus tard le 2026-12-31).

### Ce qu'il ne faut pas reconstruire

- **Ne pas réintroduire `0-PROJETS`, `0-PERSONNELS`, `0-DOCUMENTS`,
  `0-MEMOIRES`, `0-SAVOIRS` ni `0-EN-VRAC`** ailleurs que dans l'historique et
  dans les alias de bascule (`ALIAS_DES_ZONES`, `MARQUEURS_COFFRE`, …) : ce sont
  des noms périmés.
- **Ne pas réintroduire non plus `-PROJETS`, `-PERSONNELS`, …** : les noms à
  tiret seul sont l'étape précédente, déjà périmée.

---

## La structure du coffre parent a changé (8 septembre 2026)

L'utilisateur a réorganisé son coffre parent. Les noms `0-PROJETS`,
`1-CONCEPTS`, `2-RESSOURCES` et `0-EN VRAC`, qui figuraient dans le §7 du
contrat et dans cette page, ne décrivent plus rien de réel.

La structure en vigueur est désormais : `OBSIA/` (le dépôt, versionné, cloné à
la racine du coffre), `_maintenance/`, `PROJETS/`, `DOCUMENTS/`,
`PERSONNELS/`, `SAVOIRS/` et `EN-VRAC/`. La règle complète est au §7 de
`IA/system/VAULT-CONTRACT.md`, qui fait foi.

> **Correction du 14 septembre 2026.** Les noms ci-dessus sont faux, et le
> sont depuis cette entrée : les dossiers réels s'appellent `-PROJETS/`,
> `-DOCUMENTS/`, `-PERSONNELS/`, `-SAVOIRS/` et `-EN-VRAC/`. Seul le préfixe
> **numérique** est tombé lors de la réorganisation ; le tiret est resté.
> L'entrée a été écrite d'après la description du changement, pas d'après le
> dossier — et rien ne pouvait le détecter, le coffre parent étant hors du
> dépôt. Le §7 du contrat porte désormais les noms réels.

### Ce qu'il ne faut pas reconstruire

- **Ne pas réintroduire `0-PROJETS`, `1-CONCEPTS`, `2-RESSOURCES` ni
  `0-EN VRAC`** ailleurs que dans l'historique : ce sont des noms périmés. Le
  tiret seul, lui, est bien le nom réel — cf. la correction ci-dessus.
- La zone de dépôt s'appelle désormais `EN-VRAC/`, et la traçabilité des
  écritures du coffre parent vit dans `_maintenance/` (previews et registre
  des notes traitées) — sans Git, la trace remplace le patch.
- Le dépôt OBSIA est cloné à la racine du coffre parent ; il n'est plus rangé
  sous `PROJETS/`. Il gagnera à terme le statut d'infrastructure principale,
  sans changement d'emplacement pour le coffre.

---

## `obsia_vault/` a disparu : la racine du dépôt est le coffre (31 août 2026)

Le coffre a longtemps vécu dans un sous-dossier `obsia_vault/`. Ce niveau
n'avait plus de raison d'être une fois l'interface partie : le dossier du dépôt
cloné fournit déjà l'encapsulation recherchée. Le chemin réel était
`coffre-parent/OBSIA/obsia_vault/IA/…` — deux dossiers pour une seule frontière.

`IA/`, `mémoire/`, `brouillon/` et `scripts/` vivent désormais à la racine.

### Ce qu'il ne faut pas reconstruire

- **Ne pas recréer `obsia_vault/`.** La racine du dépôt *est* le coffre. Un
  chemin qui commence par `obsia_vault/` dans un fichier est une survivance à
  corriger, pas une convention à suivre.
- La distinction coffre / coffre parent, elle, **reste valable** : `OBSIA/` se
  clone dans un coffre Obsidian préexistant et non versionné, dont les
  rétroliens portent au-delà du dépôt (cf. `VAULT-CONTRACT.md` §6). C'est ce
  coffre-là, et lui seul, qu'on appelle désormais « parent ».
- Le `.gitignore` du sous-dossier a été fusionné dans celui de la racine ; ses
  motifs `target/`, `node_modules/` et `dist/` y ont été dé-ancrés pour rester
  actifs à toute profondeur.

---

## Le dépôt n'est plus un monorepo (30 août 2026)

OBSIA a d'abord réuni sous une même racine Git le coffre et l'interface
graphique qui le consommait. Ce n'est plus le cas.

Le coffre est désormais **seul et autonome**. Il ne nomme aucune interface,
aucun langage, aucun outil de construction : il décrit *quoi* faire, et
n'importe quel harness — Claude Code, OpenCode, Aider, Goose, ou une interface
dédiée — fournit *avec quoi*.

L'interface a été transférée dans un dépôt distinct, avec son historique
complet ; rien n'a été perdu. Ce dépôt n'est **pas nommé ici** : le coffre ne
crée aucun lien vers une interface, fût-ce la sienne. Un lien est un
attachement, et OBSIA n'en veut aucun.

### Ce qui a disparu du coffre avec ce changement

- Le **périmètre spécial** qui réservait une base de code extérieure à l'agent
  `assistant`. Le contrat traite désormais toute intervention hors du coffre de
  façon générique (`VAULT-CONTRACT.md` §3), sans nommer de projet ni imposer
  d'outillage.
- La description de l'interface (fenêtre à trois zones, sélecteur de
  fournisseur, modification de l'UI par le chat). Cette ambition reste valable,
  mais elle n'appartient plus à ce dépôt.
- Trois documents du coffre — `RUNTIME.md`, `VAULT.md`, `README.md` — qui
  décrivaient le système à travers son interface et redisaient, parfois en se
  contredisant, ce que le contrat énonce déjà. Deux règles qu'eux seuls
  portaient ont été reprises dans le contrat : **sources et citations** (§8) et
  **log des sessions** (§9).

### Esquisse d'architecture d'interface (ancien `RUNTIME.md` de la racine)

Un `RUNTIME.md` vivait à la racine, distinct de celui du coffre — d'où des
ouvertures du mauvais fichier. Son contenu propre décrivait l'architecture
d'un backend d'interface : modules de fenêtrage, d'état, d'IPC et de sandbox.

Il n'est pas reproduit ici. Il nommait un cadre applicatif précis, et le
coffre ne nomme aucun outil d'interface — pas même pour mémoire. L'historique
Git le conserve pour qui voudrait le relire.

### Dossiers du coffre parent (ancien `VAULT.md` de la racine)

Même situation : un `VAULT.md` de racine, doublon de celui du coffre, dont le
seul contenu propre était la nomenclature du **coffre Obsidian parent** — celui
qui contient le dépôt et qui n'est pas versionné :

> ### Dossiers
> - `0-PROJETS`: Projets en cours
> - `1-CONCEPTS`: Idées et prototypes
> - `2-RESSOURCES`: Documentation et ressources externes

Le périmètre de lecture de ce coffre parent a été tranché le 2026-09-03
(cf. `VAULT-CONTRACT.md` §7) : les agents peuvent le lire, mais n'y écrivent
que dans `0-EN VRAC/`. Le confinement à la racine du dépôt, qui valait par
défaut jusque-là, est levé.

---

## Un agent qui n'a jamais existé

Une confusion récurrente a fait croire que le skill `obsidian-manager` avait été
renommé en agent. Aucun fichier correspondant n'a jamais existé dans
`IA/agents/` : `obsidian-manager` est un **skill**, utilisé par l'agent
`assistant`.

Le nom qu'on lui prêtait n'est plus écrit nulle part dans le coffre — pas même
ici. Le citer, fût-ce pour le démentir, le maintient en vie : c'est ce qui
l'avait fait survivre à plusieurs corrections. La règle est désormais au §1 du
contrat : **seul `assistant` peut être nommé**, et
`scripts/verifier_coffre.py` refuse tout autre nom d'agent.

C'est ce qu'établit `VAULT-CONTRACT.md` §1, qui fait foi.

---

## Le projet « système d'exploitation »

Écarté. OBSIA est un **système d'orchestration agentic** (le coffre la décrit,
il ne l'exécute pas — cf. 2 octobre 2026, ci-dessous), jamais un système
d'exploitation. Toute formulation en ce sens est une erreur à corriger.

---

## Les équipes d'agents appartiennent au harness (2 octobre 2026)

L'intention d'origine annonçait, dans `IA/system/prompt-fondateur.md`, « des
chats avec un agent spécifique mais aussi avec des équipes d'agents ». Le dépôt
s'est construit sans jamais écrire cette partie : il déclare des agents, leurs
rôles, leurs skills et leurs bornes, et laisse à chaque harness le soin de les
faire travailler ensemble. Le choix a donc été fait en le faisant ; il est
désormais écrit.

La composition d'une équipe — qui la mène, dans quel ordre, qui relit qui — reste
au **harness**. Le coffre fournit ce qu'un harness a besoin de lire pour la
composer, et les règles de coexistence de plusieurs agents sur un même dépôt
vivent dans `IA/system/travail-en-parallele.md` (le §2.1 du contrat mis en
commandes).

L'accroche de `README.md` et de `README.fr.md` disait « système d'orchestration
d'agents » : un lecteur pouvait y comprendre qu'OBSIA fait tourner les équipes.
Elle a été reformulée. L'entrée « système d'exploitation » ci-dessus reste vraie
en son sens : le coffre **décrit** l'orchestration — qui fait quoi, dans quel
ordre, avec quelles bornes — il ne l'exécute pas.

### Ce qu'il ne faut pas reconstruire

- **Un ordonnanceur dans le cœur** : ni format d'équipe, ni chef déclaré, ni
  exécuteur. Un protocole que seul un harness peut honorer n'orchestre rien ; un
  exécuteur livré par OBSIA serait un harness de plus, et la reprise cesserait
  d'être indépendante du harness (P4 de la vision).
- **« Système d'orchestration » comme description publique du dépôt** : le coffre
  décrit *quoi* faire, le harness fournit *avec quoi*.
- Rien à défaire du reste : les rôles, les skills et les bornes des agents
  **restent** dans le coffre. C'est ce qui permet à n'importe quel harness de
  composer une équipe, et ce qui revient intact quand on change de harness.
