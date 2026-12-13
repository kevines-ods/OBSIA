# routage-attendu.md — Le bon skill sort-il devant ?

La `description` d'un skill est le **seul** élément toujours présent en
contexte : c'est elle, et elle seule, qui décide qu'un skill se charge. Ce
registre la met à l'épreuve. Chaque ligne est une demande écrite comme
l'utilisateur la formulerait vraiment — pas une reprise de la description,
ce qui reviendrait à truquer l'épreuve.

`scripts/evaluer_routage.py` lit ce tableau, classe les skills par
proximité lexicale, et sort en erreur si le skill attendu n'arrive pas au
rang exigé. Il signale aussi deux descriptions trop semblables.

**Un échec veut dire : corriger la `description` du skill.** Pas ce
registre, et pas le script. Si une demande réaliste ne trouve pas son
skill, c'est un vrai défaut — le skill ne se déclenchera pas davantage en
conversation.

La mesure est **lexicale**, pas sémantique : elle ne comprend rien. Elle
attrape les deux pannes qui dominent — un mot que l'utilisateur emploie et
que la description n'a pas, et une description trop large qui passe devant
la bonne. Le reste lui échappe, et c'est assumé.

## Le tableau

Quatre colonnes : la demande · le skill qui doit répondre · le rang qu'il ne
doit pas dépasser · un skill qui ne doit pas le devancer (`—` s'il n'y a pas
de confusion à craindre).

Un rang de `1` se réserve à la demande signature d'un skill. `3` suffit
partout ailleurs : en conversation, l'agent lit les trois premières
descriptions et tranche.

| Demande | Skill attendu | Rang au plus | Ne doit pas devancer |
|---|---|---|---|
| « j'ai une idée d'application mais elle est encore floue » | interrogation-du-besoin | 3 | — |
| « utilise l'outil que j'ai rangé dans mon dossier d'outils pour cette analyse » | outil-a-la-demande | 3 | — |
| « analyse ce dépôt GitHub et range-le comme outil, avec sa fiche » | rangement-d-outil | 3 | — |
| « avant de commencer, regarde ce que j'ai déjà essayé de construire » | inventaire-de-lexistant | 3 | — |
| « mène l'équipe d'agents sur cette demande : plan, puis un membre par tour » | orchestration-equipe | 3 | — |
| « écris-moi le document qui fige ce qu'on veut construire » | cadrage-produit | 3 | — |
| « quel langage et quelle base de données pour ce projet ? » | choix-de-la-stack | 3 | — |
| « il faut choisir les couleurs et la typographie de l'interface » | systeme-de-design | 3 | — |
| « découpe le projet en étapes livrables une par une » | plan-de-livraison | 3 | — |
| « c'est juste un petit script d'un seul fichier, pas besoin de tout le cadrage » | voie-rapide | 3 | — |
| « je reprends une application que je n'ai pas écrite, aide-moi à comprendre comment elle marche » | reprise-dun-projet | 3 | inventaire-de-lexistant |
| « avant de toucher à ce vieux code sans tests, fige ce qu'il fait aujourd'hui » | tests-de-caracterisation | 3 | tests-dabord |
| « ce module est devenu illisible, restructure-le sans rien casser » | refactoring-sur | 3 | — |
| « mets à jour les dépendances et passe à la nouvelle version du framework » | montee-de-version | 3 | — |
| « liste ce qui a vieilli dans le code et ce qu'il faudrait nettoyer en priorité » | dette-technique | 3 | — |
| « il faut ajouter une colonne à la base sans perdre les données » | migration-de-donnees | 3 | — |
| « le README est faux, plus personne n'arrive à installer le projet » | documentation-du-projet | 3 | — |
| « vérifie s'il y a des failles de sécurité ou des mots de passe dans tout le projet » | audit-de-securite | 3 | revue-de-code |
| « prépare le dépôt : licence, gitignore, readme » | amorcage-du-projet | 3 | — |
| « je veux un niveau de qualité écrit, que l'agent ne puisse pas contourner » | plancher-qualite | 3 | — |
| « attaque la première tranche du plan » | construction-dune-tranche | 3 | — |
| « écris le test avant le code » | tests-dabord | 2 | — |
| « vérifie dans la documentation officielle avant d'écrire ce code » | verification-aux-sources | 3 | — |
| « ouvre la page dans un navigateur et montre-moi ce qu'elle affiche » | test-navigateur | 3 | — |
| « ça plante quand je clique sur enregistrer, trouve pourquoi » | investigation-de-bug | 3 | — |
| « commit, pousse et ouvre la pull request » | livraison-git | 2 | — |
| « déploie le service et rends-le joignable par son nom de domaine » | mise-en-ligne | 2 | — |
| « le service répond en direct mais pas par son domaine » | traefik | 2 | mise-en-ligne |
| « le conteneur redémarre en boucle » | conteneurs-docker | 3 | traefik |
| « est-ce que mes sauvegardes se restaurent vraiment ? » | sauvegardes | 2 | — |
| « le disque est plein et un service est tombé, constate l'état » | diagnostic-linux | 3 | — |
| « redémarre le service et libère de la place » | remediation-linux | 3 | — |
| « mon imprimante ne marche plus, tu peux me dépanner ? je ne suis pas très technique » (la personne aidée) | depannage-accompagne | 3 | diagnostic-linux |
| « sur mon serveur, un service Linux est en échec, constate l'état avant de toucher à quoi que ce soit » | diagnostic-linux | 3 | depannage-accompagne |
| « retrouve la note où j'avais décidé ça » | obsidian-manager | 3 | — |
| « où est-ce que je dois chercher cette information ? » | recherche | 3 | — |
| « fais-moi un schéma de l'enchaînement » | mermaid | 2 | — |
| « extrais le tableau de ce pdf » | pdf | 2 | — |
| « mets à jour ce fichier excel » | bureautique | 2 | — |
| « range les notes brutes que j'ai déposées » | traitement-des-notes | 3 | — |
| « cette action doit se répéter tous les lundis matin » | cron | 3 | — |
| « fais le point sur la santé du coffre, les notes orphelines » | cartographie-du-coffre | 3 | — |
| « configure les serveurs MCP pour le harness que j'ai installé » | configuration-mcp | 2 | — |
| « les MCP sont déclarés dans le coffre mais aucun ne répond » | configuration-mcp | 3 | — |
| « on clôt la séance, écris ce qui a été décidé » | cloture-de-session | 3 | — |
| « je veux écrire un nouveau skill pour le coffre » | createur-de-skill | 3 | — |
| « relis ce diff et dis-moi ce qui cloche avant que je fusionne » | revue-de-code | 3 | — |
| « cette décision d'architecture me paraît risquée, cherche ce qui la ferait tomber » | relecture-adverse | 3 | — |
| « aide-moi à fixer la finalité de mon projet et où il pourrait aller » | extrapolation-des-finalites | 3 | — |
| « est-ce que ce changement va dans le sens de la finalité du projet ? » | controle-de-cap | 3 | revue-de-code |
| « combien de ressources restent sur l'hôte de virtualisation ? » | proxmox | 3 | — |
| « crée-moi un nouveau conteneur LXC et fais-le démarrer tout seul avec l'hôte » | administration-proxmox | 3 | — |
| « je n'ai reçu aucune alerte Telegram alors que la sauvegarde n'a pas tourné » | surveillance-et-alertes | 3 | — |
| « optimise mon poste CachyOS pour le jeu » | optimisation-cachyos | 2 | — |
| « les photos du téléphone arrivent en double dans Nextcloud » | nextcloud-aio | 3 | — |
| « Home Assistant ne répond plus, et je n'arrive pas à m'y connecter en SSH » | home-assistant-os | 3 | — |
| « on refait la même erreur alors qu'une note la documente déjà » | compilation-des-lecons | 3 | — |
| « fais redescendre les leçons de la mémoire dans les skills » | compilation-des-lecons | 3 | createur-de-skill |
| « file ce résumé au petit modèle local, pas besoin de lui donner tout le contexte » | delegation-locale | 3 | — |
| « délègue le tri de ces notes au modèle local » | delegation-locale | 3 | traitement-des-notes |

## Une attente qui a été corrigée, et pourquoi

La demande « déploie le service et rends-le joignable par son nom de
domaine » exigeait d'abord que `mise-en-ligne` **devance** `traefik`. Cette
attente était fausse, et la corriger n'est pas un renoncement :

- « nom de domaine » et « joignable » sont le vocabulaire **signature** de
  `traefik` — c'est par ces mots qu'on décrit un service derrière un proxy ;
- pour que `mise-en-ligne` les emporte, il faudrait charger sa description du
  vocabulaire de `traefik`, ce qui **dégraderait** le cas inverse : « le
  service répond en direct mais pas par son domaine », où `traefik` doit
  gagner, et gagne aujourd'hui largement ;
- les deux descriptions disent explicitement quand prendre l'autre. Les voir
  toutes deux dans les deux premiers rangs est le bon résultat : l'agent lit,
  et tranche.

Ce qui reste exigé est réel et vérifiable : `mise-en-ligne` dans les **deux
premiers** rangs. Le vrai défaut trouvé par le script était son rang 6 —
« déployer » manquait à sa description.

La règle générale : on corrige une attente quand elle demande l'impossible à
une mesure lexicale, jamais quand elle a simplement trouvé un défaut. La
distinction se juge en regardant le cas symétrique.

## Collisions admises

Deux skills peuvent légitimement se ressembler quand ils forment une paire
assumée — constater puis agir, ou deux couches d'un même symptôme. Ces
exemptions vivent **dans le script**, jamais dans le frontmatter d'un skill :
un skill qui se déclare lui-même dispensé du contrôle annule le contrôle.
Chacune y porte sa raison.

## Ajouter une demande

Quand un skill naît, lui écrire au moins une ligne ici. Quand une demande
réelle a mal été routée en conversation, l'ajouter telle qu'elle a été
formulée : c'est la meilleure source de cas, parce qu'elle n'est pas
imaginée.
