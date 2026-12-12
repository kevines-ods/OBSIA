---
schema: 1
kind: skill
name: obsidian-bases
description: Écrire ou modifier une Base Obsidian (fichier `.base` ou bloc ```base dans une note) — vue en table, cartes, liste ou kanban sur les notes du coffre parent, avec filtres, formules et totaux. À charger dès qu'on parle de Base, de tableau de bord, de vue en table ou de kanban sur des notes. Ne sert pas à chercher une note : c'est `obsidian-manager`.
module: coffre-obsidian
type: outil
read_only: false
---

# Skill — Bases Obsidian

Une Base est un fichier YAML (`.base`) qu'Obsidian affiche comme une vue
de base de données sur les notes : il **ne copie aucune note**, il les filtre et
les présente. C'est la bonne réponse à « montre-moi tous mes … » quand la vue
doit rester à jour toute seule.

> **Adaptation.** Syntaxe reprise de `obsidianmd/obsidian-skills`,
> `plugins/obsidian/skills/obsidian-bases/SKILL.md` (commit `9c9560a`), licence
> MIT — Copyright (c) 2026 Steph Ango (@kepano). Traduite et condensée ; ce qui
> touche au coffre vient du contrat.

## Avant d'écrire — où va la Base

Une Base est une note comme une autre pour le contrat : mêmes zones, même
preview (`../../system/VAULT-CONTRACT.md` §7.3, §7.4).

- **Où** : là où vit ce qu'elle montre — `PROJETS/<projet>/documents/` pour
  un projet, `_MAINTENANCE/` pour un tableau d'entretien (carnets en cours,
  `EN-VRAC/` à traiter), `EN-VRAC/` si la destination n'est pas tranchée.
  Jamais dans `OBSIA/` : une Base décrit des données, pas le produit (§7.3.1).
- **Nom** : il dit le sujet et reste unique dans tout le coffre parent (§6) —
  `carnets-en-cours.base`, pas `vue.base`.
- **Bloc ou fichier** : un bloc ```base dans une note qu'on a le droit de
  tenir (un carnet, un ` — résumé`) évite un fichier de plus ; un `.base` se
  justifie quand plusieurs notes l'embarquent (`![[carnets-en-cours.base]]`).
- **Champs filtrés** : ceux qui existent vraiment dans le coffre. Vérifier
  avec `obsidian-manager` avant de filtrer : un filtre sur un champ absent
  rend une vue vide, sans erreur. Les tags viennent de
  `../../system/tags-du-coffre-parent.md`, jamais d'ailleurs.

Une Base ne fait que lire, sauf un cas : **glisser une carte de kanban réécrit
la propriété de la note**, et grouper par `file.folder` la **déplace**. Ne pas
proposer de kanban sur `PROJETS/`, `DOCUMENTS/` ou `PERSONNELS/`, où une note
ne se modifie ni ne se déplace hors des cas du §7.3 ; un `groupBy` sur
`file.folder` en kanban, jamais.

## Le schéma

```yaml
filters:                 # pour toutes les vues ; une chaîne, ou un objet
  and:                   # à UNE seule clé : and, or ou not
    - 'statut == "en cours"'
    - not:
        - 'file.inFolder("MEMOIRES")'
formulas:
  age: '(today() - date(date)).days'
properties:              # note.<prop> obligatoire ici, sinon ignoré
  note.statut:
    displayName: Statut
  formula.age:
    displayName: "Jours"
summaries:
  moyenne: 'values.mean().round(1)'
views:
  - type: table          # table | cards | list | kanban | map
    name: "Carnets en cours"
    limit: 50
    groupBy: { property: projet, direction: ASC }
    sort:
      - { property: date, direction: DESC }
    filters: 'agent == "batisseur"'   # filtre propre à la vue
    order: [file.name, projet, agent, formula.age]
    summaries: { formula.age: Average }
```

Exemple réel : ce qui précède liste les carnets `statut: en cours`, champs
qu'un carnet porte (`agent`, `projet`, `statut`, `date` — forme dans
`contrat-memoire-carnets`).

## Filtres

Opérateurs : `==`, `!=`, `>`, `<`, `>=`, `<=`, `&&`, `||`, `!`. Fonctions de
fichier les plus utiles : `file.hasTag("x")`, `file.inFolder("Dossier")`,
`file.hasLink("Note")`. `and`, `or` et `not` s'emboîtent.

## Propriétés

- **De la note** : le frontmatter, `statut` ou `note.statut` — préfixe
  facultatif dans `order`, `filters`, `groupBy`, `sort`, **obligatoire** dans la
  section `properties:`.
- **Du fichier** : `file.name`, `file.basename`, `file.path`, `file.folder`,
  `file.ext`, `file.size`, `file.ctime`, `file.mtime`, `file.tags`,
  `file.links`, `file.embeds`. Éviter `file.backlinks` et `file.properties` :
  lents et non rafraîchis — inverser la recherche avec `file.links`.
- **Calculées** : `formula.<nom>`, chacune définie dans `formulas`.
- **`this`** : la Base elle-même ; embarquée, la note qui l'embarque — d'où
  les vues par note (`file.hasLink(this.file)`).

## Formules

| Fonction | Rôle |
| --- | --- |
| `date("2026-12-02")` | texte → date |
| `now()`, `today()` | maintenant, aujourd'hui à 00:00 |
| `if(cond, oui, non?)` | condition |
| `duration("7d")` | texte → durée |
| `link(chemin, texte?)`, `file(chemin)` | lien, objet fichier |

Le reste (texte, nombre, liste, date, regex) : lire
`references/obsidian-bases-fonctions.md`.

Deux pièges qui reviennent :

- **Une différence de dates est une durée, pas un nombre** : prendre
  `.days` (ou `.hours`…) avant tout calcul — `(today() - date(date)).days.round(0)`,
  jamais `(…).round(0)`.
- **Un champ peut manquer** : le garder par `if()` —
  `'if(date, (today() - date(date)).days, "")'`.

Arithmétique de dates : `today() + "7d"`, unités `y M w d h m s`.

## Vues

- **table** : `order` dit les colonnes, `summaries` les totaux.
- **cards** : `order` ; une propriété image sert de couverture.
- **list** : `order`.
- **kanban** (Obsidian 1.14+) : `groupBy` obligatoire ; `groupOrder` choisit
  les colonnes et leur ordre (`null` = sans valeur). Voir l'avertissement plus
  haut.
- **map** : demande latitude, longitude et un plugin communautaire — hors
  usage ici.

`sort` : une liste de `{property, direction}` ; `ASC`/`DESC` en
**majuscules**, sinon ignoré sans erreur.

Totaux prédéfinis : `Average`, `Min`, `Max`, `Sum`, `Range`, `Median`,
`Stddev` (nombres) ; `Earliest`, `Latest` (dates) ; `Checked`, `Unchecked`
(booléens) ; `Empty`, `Filled`, `Unique` (tout).

## Embarquer

`![[carnets-en-cours.base]]`, ou une vue : `![[carnets-en-cours.base#Carnets en cours]]`.
Ou un bloc ```base directement dans la note.

## Vérifier avant de rendre

1. Le YAML se lit : `python3 -c 'import sys,yaml; yaml.safe_load(open(sys.argv[1]))' <fichier>`
   (pour un bloc, l'extraire d'abord).
2. Chaque `formula.X` cité a son entrée dans `formulas`.
3. Guillemets : formule contenant des `"` → entourée de `'…'` ; toute chaîne
   avec `: { } [ ] , & * # ? | - < > = % @ !` → entre guillemets.
4. `displayName: ""` ne cache rien — mettre un vrai nom.
5. Le rendu ne se voit qu'**dans Obsidian** : le dire à l'utilisateur, ne pas
   affirmer que la vue s'affiche sans l'avoir vue. Une Base qui ne s'ouvre pas
   comme Base : le plugin cœur « Bases » est désactivé.

## Rationalisations

| Ce qu'on se dit | La réalité |
| --- | --- |
| « je filtre sur `status`, c'est le nom habituel » | le coffre écrit `statut` ; un champ absent donne une vue vide sans erreur — vérifier avant |
| « un kanban, c'est plus visuel » | glisser une carte réécrit la note : interdit là où la note ne se modifie pas |
| « je génère la liste en Markdown, c'est plus simple » | une liste recopiée vieillit ; la Base reste à jour |
| « le YAML est valide, donc ça marche » | valide n'est pas affiché : seul Obsidian le montre |
