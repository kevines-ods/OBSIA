# impact-des-skills.md — Ce qu'une leçon a réellement changé

Une leçon écrite dans `MEMOIRES/<nom-agent>/expériences/` ne change rien par
elle-même. Tant qu'elle n'est pas **compilée** dans le skill que l'agent lit
pour agir, elle reste une note que personne ne rouvre au bon moment.

Ce registre est le chaînon manquant : il dit, pour chaque leçon, quel skill
elle a modifié, ce qui a été vérifié, et si le changement tient toujours.
Sans lui, deux pannes silencieuses — une leçon vraie qui ne sert jamais, et
une modification de skill dont plus personne ne sait pourquoi elle est là.

## Les deux couches, et pourquoi elles ne se rétractent pas ensemble

| Couche | Où | Ce qu'elle porte | Peut-on l'annuler ? |
| --- | --- | --- | --- |
| la leçon | `MEMOIRES/<nom-agent>/expériences/` | le récit : le symptôme, la cause, comment on l'a su | **non**, jamais |
| le skill | `IA/skills/` | la règle compilée : quoi faire, sans le récit | **oui**, par `git revert` |

L'asymétrie est le cœur du dispositif. Une leçon reste vraie même quand la
façon de l'appliquer était mauvaise : annuler la modification d'un skill
n'autorise pas à effacer la note qui l'a motivée — sinon on réapprend la même
chose au prochain échec, et le registre perd sa raison d'être.

Corollaire : le skill porte **la règle**, la note garde **l'histoire**. Une
leçon recopiée telle quelle dans un skill l'alourdit sans le rendre plus
actionnable, et les deux divergent à la première correction.

## Le tableau

Sept colonnes. `Revue` est la date à laquelle on confirme le changement ou on
l'annule : une modification que rien n'a confirmée depuis n'est pas acquise.

| Date | Leçon | Skill touché | Ce qui a changé | Vérifié par | Statut | Revue |
|---|---|---|---|---|---|---|
| 2026-09-13 | `rendu-mermaid-en-conteneur` | `mermaid` | le prérequis n'est plus « la commande est installée » (`-h`) mais « elle arrive au bout » : rendu jetable à lancer, et configuration Puppeteer `-p` si la machine n'a pas de session graphique | rendu rejoué en conteneur : échec sans les options (`zygote_host_impl_linux.cc`, « Running as root without --no-sandbox »), SVG produit avec | confirmé | — |
| 2026-09-26 | `delegation-sur-note-courte` | `delegation-locale` | quatrième critère au test « déléguer ou non » : vérifier doit coûter nettement moins que faire soi-même ; « résumer une note courte déjà lue » passe côté « non », et l'exemple de consigne devient une extraction JSON vérifiable mécaniquement | cas réel du jour : résumé délégué d'une note de `-SAVOIRS/`, 21 s d'appel, deux puces sur trois réécrites, relecture intégrale de la source nécessaire | appliqué | 2026-10-26 |
| 2026-10-01 | `un-nom-dinfrastructure-nentre-pas-dans-le-depot` | `cron` | une tâche et son script nomment des **rôles**, jamais des machines : nom d'hôte, IP privée, VMID nommé, domaine interne et nom de dépôt privé sortent du dépôt, et ce qui doit désigner une machine précise est lu dans `~/.config/obsia/` ; ajout d'une table de rationalisations qui désarme « le contrôle de publication est vert » | la tâche et son script relus après correction : la liste des noms de l'inventaire ne renvoie plus rien sur `IA/`, `scripts/` et `tests/` | proposé | 2026-11-01 |
| 2026-10-02 | `pr-empilee-fusionnee-apres-sa-base` | `travail-en-parallele` (document de procédure, pas un skill) | règle « jamais une PR sur la branche d'une autre PR » : attendre la fusion, reprendre sur `origin/main` ; à défaut, vérifier après fusion que le contenu est dans `main` | deuxième occurrence le 2026-10-02 (#87 partie dans la branche de #85), alors que la note existait déjà | proposé | 2026-11-02 |
| 2026-10-02 | `voie-rapide-du-batisseur` (décision de l'utilisateur, pas une leçon) | `inventaire-de-lexistant` | l'étape 5 dit aussi **quelle voie s'applique** — parcours complet ou voie rapide pour un petit outil — en donnant la réponse des quatre tests d'entrée : deux se constatent (exposition, secret), deux s'affirment (« rien à préserver », l'ordre de grandeur) et se revérifient à une séance ultérieure | à confirmer par le premier petit outil construit en voie rapide | proposé | 2026-11-02 |
| 2026-10-02 | `voie-rapide-du-batisseur` (décision de l'utilisateur, pas une leçon) | `plan-de-livraison` | en voie rapide, il n'y a rien à découper : une fiche courte remplace `docs/PLAN.md`, et le skill ne se charge pas | à confirmer par le premier petit outil construit en voie rapide | proposé | 2026-11-02 |
| 2026-10-02 | `voie-rapide-du-batisseur` (décision de l'utilisateur, pas une leçon) | `interrogation-du-besoin` | en voie rapide, le plancher de huit questions ne s'applique pas : **une seule** question, la plus tranchante, avec sa recommandation et le coût de l'autre choix ; la reformulation de cinq lignes et son silence valent toujours | à confirmer par le premier petit outil construit en voie rapide | proposé | 2026-11-02 |
| 2026-10-02 | `voie-rapide-du-batisseur` (décision de l'utilisateur, pas une leçon) | `amorcage-du-projet` | en voie rapide, l'amorçage se réduit au dépôt, à sa licence, au `.gitignore` et à la commande de vérification : ni `.env.example` ni CI sans besoin réel, et pas de documents de cadrage — le premier commit ne porte que ce squelette | à confirmer par le premier petit outil construit en voie rapide | proposé | 2026-11-02 |
| 2026-10-02 | `un-chantier-clos-se-coiffe-dun-bilan` | `cloture-de-session` | le bilan de clôture a désormais une forme fixe : `statut: clos`, bandeau « Chantier de [[<projet> — résumé\|<projet>]], clos le <date>. », `## État` **juste après le bandeau** (résultat, ce qui reste, ce qui rouvrirait), `description:` réécrite pour dire l'issue ; la règle manquait, le gabarit ne vivait que dans la note de l'administrateur | `non rejoué` — défaut de mise en forme, constaté en relecture, non reproductible par un routage ; gabarit relu sur trois notes closes d'un chantier réel | proposé | 2026-11-02 |
| 2026-10-07 | `cases-non-cochees-perdues-a-la-cloture` | `cloture-de-session` | avant de geler un chantier, chaque case non terminée des listes de travail du dossier — résumé ou carnet — reçoit une destination **vivante** : piste du résumé du projet, chantier à part, ou abandon annoncé à l'utilisateur ; geler en silence ne compte pas pour une fin | `non rejoué` — compilée après une seule occurrence (le 2026-10-07, huit cases non cochées d'un chantier clos prêtes à partir au gel) et à la demande de l'utilisateur ; à confirmer à la prochaine clôture de chantier | proposé | 2026-11-07 |
| 2026-10-09 | `une-pr-hors-du-modele-perd-la-case-de-relecture` | `livraison-git` | le §5 dit désormais de construire le corps de la PR **à partir du modèle du dépôt** (`.github/pull_request_template.md`) et de garder la case « Relu par le contradicteur » **présente et vide** tant que la relecture n'est pas faite ; l'ancienne phrase prescrivait un corps écrit à la main, ce qui faisait disparaître la case : il ne restait alors rien à cocher (le voyant s'allume dès le premier envoi) | `non rejoué` — règle de tenue de PR, non reproductible par un routage ; coût constaté sur deux PR (#143 et #144 parties sans la case, l'utilisateur n'avait rien à cocher) | proposé | 2026-11-09 |
| 2026-10-14 | `personne-nest-designe-pour-cocher-la-case` (constat d'incident, pas une leçon) | `livraison-git` | le §5 **nomme enfin l'auteur du geste** — l'auteur de la PR, le lead, ou l'utilisateur, jamais le relecteur (lecture seule) — et tire le corollaire de la limite n°1 : une PR qui corrige le message du contrôle ne s'observe pas sur elle-même tant qu'elle n'est pas fusionnée, le script jugeant depuis la base ; il faut la fusionner, l'effet se voit ensuite | `non rejoué` — règle de tenue de PR, non reproductible par un routage ; coût constaté sur trois PR (#181 d'abord cochée avec un libellé recomposé — rouge jusqu'à l'ajout de la ligne canonique, fusionnée avec le contrôle vert ; #182 et #183 laissées vides, personne n'étant désigné pour cocher). Le lien entre la ligne prescrite et le motif qui l'accepte est tenu par un test (PR #182, ouverte au 2026-10-14) | proposé | 2026-11-14 |
| 2026-10-15 | `un-seuil-a-plusieurs-nombres-echappe-au-garde` (constat du contradicteur, pas une leçon) | `plancher-qualite` | `analyser_seuils` **refuse d'apparier** deux lignes de seuil qui ne portent pas **autant de nombres** : quand une ligne en gagne ou en perd un, il rend `seuil-modifie` (direction indéterminée) au lieu de comparer position par position et d'abandonner le nombre resté sans vis-à-vis. « `≥ 87 %` » devenu « `≥ 87 lignes, et ≥ 80 %` » traversait le garde **sans un mot**. Le refus ne peut qu'**ajouter** des constats : à nombre égal, la comparaison est exactement celle d'avant. La piste qu'on m'avait suggérée — ne garder que les nombres introduits par un comparateur — a été **écartée après vérification** : « **100 %** couverts » est un seuil sans opérateur, la descendre à 90 % aurait filé ; un test le gèle désormais | `non rejoué` — défaut de logique, non reproductible par un routage ; **cinq critères neufs** dans `tests/test_garde_plancher.py`, dont **trois tombent sur le garde d'`origin/main`** (vérifié en remettant la version de la base : 3 échecs, puis 37 verts sur la version corrigée), et les **1107** tests du dépôt passent. Le garde de la base juge la PR qui le corrige : l'effet ne s'observe qu'après la fusion | proposé | 2026-11-15 |
| 2026-11-09 | `une-reproduction-dans-dautres-droits-ne-condamne-pas-la-machine` | `diagnostic-linux` | sixième règle du skill : constater **avec les droits de la cible**, jamais avec les siens — un outil lancé sans les privilèges qu'il suppose échoue pour cette raison et son message se lit comme un défaut de la machine (`dnf` sans root rend `Signing key not found` sur une clé intacte) ; à défaut de pouvoir reproduire là où ça compte, le dire et donner la commande à lancer | `non rejoué` — règle de constat, non reproductible par un routage ; coût constaté le jour même : un faux diagnostic de clé cassée annoncé à l'utilisateur, qui a lancé la commande en root — `Metadata cache created`, aucune clé à réimporter | proposé | 2026-12-09 |
| 2026-12-04 | `un-codeur-peut-defaire-le-travail-fusionne-entre-temps` | `plan-de-livraison`, `construction-dune-tranche` | chaque tranche porte un **Statut** et un bloc **Hors périmètre** ; une découverte se note dans « Découvertes » du compte rendu, sans arrêter ni élargir ; avant de rendre, `git diff --stat` contre la branche par défaut, et tout fichier hors tranche se rétablit ou se justifie (idées reprises de BMAD-METHOD) | `non rejoué` — une occurrence (tranche 2b d'OBSIA-UI : cinq fichiers hors tranche remis à une version périmée, sans mention) ; à confirmer à la prochaine tranche déléguée | proposé | 2027-01-04 |
| 2026-12-04 | veille open-code-review et Claude Ship (pas une leçon) | `revue-de-code`, `dette-technique` | gravité **préexistant** (ne bloque pas, va à `docs/DETTE.md`) ; chaque constat est revérifié contre le code avant d'être rendu, **confirmé** ou **plausible** | `non rejoué` — à confirmer à la prochaine revue | proposé | 2027-01-04 |
| 2026-12-04 | veille BMAD-METHOD et Claude Ship (pas une leçon) | `construction-dune-tranche`, `revue-de-code`, `livraison-git` | une tranche n'est confiée au codeur que complète (chaque bloc du gabarit de `plan-de-livraison` rempli, statut `prête`) ; profondeur de revue rapide / standard / profonde selon le risque, la profonde sans écarter d'entrée touchée ; après le push, suivi borné de la CI (journal lu, deux essais, reprise sur la branche par défaut, jamais de fusion) | `non rejoué` — à confirmer à la prochaine tranche déléguée et à la prochaine PR | proposé | 2027-01-04 |
| 2026-12-14 | outil `surveiller_ci` et sa relecture adverse (pas une leçon) | `livraison-git` | au §4, avec le module `surveillance-ci`, l'outil suit la tête poussée et le verdict réveille la conversation ; un contrôle `n'a pas tourné` ne compte pas parmi les deux essais et se remonte à l'utilisateur ; sans le module, sur refus, sans verdict, avec des contrôles hors GitHub Actions, ou à une reprise sans le verdict attendu, l'agent suit la CI lui-même | `non rejoué` — l'outil n'est pas encore servi par l'interface ; à confirmer à la première PR qu'il suit ; sans objet depuis le 2026-12-15 : l'outil et son module sont retirés du dépôt avant d'avoir servi (ligne suivante) | annulé | 2027-01-14 |
| 2026-12-15 | `un-suivi-ne-s-annonce-qu-une-fois-arme` | `livraison-git` | au §4, rendre la main avant le verdict suppose un réveil armé (contrat §10) sur la tête poussée, réarmé après un nouveau push, sa couverture lue dans sa description ; sans réveil, pour un contrôle qu'il ne couvre pas, sur refus, sans retour, ou à une reprise sans le verdict attendu, l'agent suit la CI lui-même ; le passage sur le module `surveillance-ci` et l'outil `surveiller_ci`, retirés du dépôt (l'interface déclare désormais ses propres outils), disparaît — il remplace celui de la ligne du 2026-12-14 | `non rejoué` — la leçon vient d'une seule nuit d'attente ; à confirmer à la prochaine PR suivie par un réveil armé | proposé | 2027-01-15 |
| 2026-12-25 | `acces-selon-le-role` (décision de l'utilisateur, pas une leçon) | `configuration-mcp` | l'appel qui vérifie un serveur revient à un agent qui le déclare ; pour les autres, le skill liste l'appel et le dit « non vérifié », puisque l'assistant ne porte plus `git-hub` | `non rejoué` — défaut trouvé en relecture, avant tout incident ; à confirmer au premier usage | proposé | 2027-01-25 |
| 2026-12-25 | `acces-selon-le-role` (décision de l'utilisateur, pas une leçon) | `createur-de-skill` | promotion d'un skill personnel : un agent sans accès au dépôt distant prépare le patch et le remet à un agent qui l'a, ou à l'utilisateur | `non rejoué` — défaut trouvé en relecture, avant tout incident ; à confirmer au premier usage | proposé | 2027-01-25 |
| 2026-12-25 | `acces-selon-le-role` (décision de l'utilisateur, pas une leçon) | `traitement-des-notes` | ses deux scripts ne suivent plus aucun lien symbolique, en lecture comme en écriture, refusent un tube nommé et un fichier à plusieurs liens durs, nomment ce qu'ils écartent ; l'indexeur s'arrête et sort 1 sur tout refus et sur un dossier fermé, l'applicateur signale et ignore ce qu'il ne peut pas lire et ne sort 1 que sur une écriture refusée | `non rejoué` — défaut trouvé en préparant des agents sous un compte séparé, avant tout incident ; à confirmer à la première revue des notes | proposé | 2027-01-25 |
| 2026-12-26 | `acces-selon-le-role` (décision de l'utilisateur, pas une leçon) | `traitement-des-notes` | un nom de fichier mal encodé n'arrête plus ses deux scripts, et ne vide plus l'index qui le cite : il s'y écrit avec un code, et son lien ne mène à rien ; un index mal encodé est remplacé ; une écriture qui échoue laisse la note ou l'index d'avant, au lieu de les vider | `non rejoué` — défaut trouvé en relecture, avant tout incident ; à confirmer à la première revue des notes | proposé | 2027-01-26 |

## Statuts

| Statut | Ce qu'il veut dire |
| --- | --- |
| `proposé` | la modification est écrite mais pas fusionnée |
| `appliqué` | fusionnée, en attente de confirmation par un cas réel |
| `confirmé` | un cas réel a montré que le skill modifié fait mieux |
| `annulé` | `git revert` — la ligne reste, avec la raison en clair |
| `sans objet` | aucun skill n'était en cause ; la leçon reste, rien ne bouge |

Une ligne ne se supprime jamais. Un changement annulé qu'on efface est un
changement qu'on refera.

Et la trace n'est plus une habitude : toute PR qui touche `IA/skills/` ajoute
sa ligne ici, et le workflow « Registre des leçons » le vérifie sur le *diff*
lui-même — une colonne « Vérifié par » vide, un « non rejoué » sans son
pourquoi, refusent la PR. Un signal, pas un verrou : la qualité de la preuve
reste une affaire de relecture humaine.

## Qui lit la colonne « Revue »

Une date de revue que personne ne relit ne vaut rien : sans lecteur, tout
resterait indéfiniment `appliqué`. La tâche `IA/tâches/revue-mensuelle-des-lecons.md` la lit, le 1er de chaque
mois — elle statue sur les échues, `appliqué` **et `proposé`**, avant de
compiler quoi que ce soit de nouveau : confirmer, annuler, statuer le sort réel
d'une proposition, ou repousser une seule fois avec la raison écrite.

Elle est instanciée chez l'exécutant local depuis le 2026-11-01 (timer
`obsia-revue-mensuelle-des-lecons.timer`), première passe faite à cette date.

## Ce que ce registre ne prouve pas

Il trace, il ne mesure pas. Il n'existe ici ni jeu de validation tenu à
l'écart, ni exécution répétée qui dirait si un skill modifié fait mieux :
la confirmation est humaine, au cas par cas, et c'est ce que dit la colonne
`Revue`.

Le seul contrôle automatique porte sur le **déclenchement** — la description
suffit-elle à charger le bon skill — et vit dans
`IA/system/routage-attendu.md`. Le corps d'un skill, lui, n'est vérifié par
personne : ne pas confondre « le vérificateur est vert » et « la modification
était bonne ».

## Origine

Ce dispositif reprend la partie transposable de WikiSkill (Google Research,
arXiv:2608.27454) : la séparation entre une base de connaissances qui ne se
rétracte jamais et des skills qui, eux, s'annulent. Ce qui n'est **pas**
repris, faute de jeu d'évaluation : la validation automatique d'une
modification de skill et son annulation automatique en cas de régression.
