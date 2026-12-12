---
schema: 1
kind: skill
name: json-canvas
description: Écrire ou modifier un canevas Obsidian (fichier `.canvas`, JSON Canvas) — carte mentale, tableau de cadrage, carte de notes reliées, posés dans l'espace et réarrangeables à la main. À charger dès qu'on parle de canevas, de Canvas ou de tableau blanc dans le coffre. Pour un schéma figé à insérer dans une note ou une PR, c'est `mermaid` (module `diagrammes`), ou à défaut un bloc ```mermaid écrit à la main.
module: coffre-obsidian
type: outil
read_only: false
---

# Skill — Canevas Obsidian (JSON Canvas)

Un canevas est un fichier JSON (`.canvas`) qu'Obsidian affiche comme un
tableau blanc : des nœuds (texte, note du coffre, URL, groupe) posés en
coordonnées, reliés par des arêtes. L'utilisateur peut ensuite les déplacer à
la main — c'est ce qui le distingue de `mermaid`, dont le schéma se régénère
mais ne se manipule pas.

> **Adaptation.** Syntaxe reprise de `obsidianmd/obsidian-skills`,
> `plugins/obsidian/skills/json-canvas/SKILL.md` (commit `9c9560a`), licence
> MIT — Copyright (c) 2026 Steph Ango (@kepano). Traduite et condensée ; le
> script de vérification et ce qui touche au coffre sont propres à OBSIA.

## Avant d'écrire — où va le canevas

Un canevas est une note comme une autre pour le contrat : mêmes zones, même
preview (`../../system/VAULT-CONTRACT.md` §7.3, §7.4).

- **Où** : avec ce qu'il représente — `PROJETS/<projet>/documents/` pour une
  carte de projet ou de cadrage, `EN-VRAC/` si la destination n'est pas
  tranchée. Jamais dans `OBSIA/` (§7.3.1).
- **Nom** : il dit le sujet et reste unique dans tout le coffre parent (§6).
- **Nœuds `file`** : le chemin part de la racine du coffre parent
  (`PROJETS/obsia/obsia — résumé.md`). Un nœud vers une note absente est un
  lien mort (§7.5) : vérifier chaque cible avec `obsidian-manager` avant de
  l'écrire, et ne jamais viser une note d'`EN-VRAC/`, cible instable (§7.7).
- **Modifier un canevas existant** dont on n'est pas l'auteur, dans `PROJETS/`
  ou `DOCUMENTS/`, c'est modifier une note existante : non (§7.3). Le
  bâtisseur tient en revanche ceux qu'il a créés pour son projet.

## La structure

```json
{
  "nodes": [
    {"id": "6f0ad84f44ce9c17", "type": "text", "x": 0, "y": 0,
     "width": 300, "height": 120, "text": "# Besoin\n\nCe que l'outil doit faire."},
    {"id": "a1b2c3d4e5f67890", "type": "file", "x": 400, "y": 0,
     "width": 400, "height": 300, "file": "PROJETS/obsia/obsia — résumé.md"}
  ],
  "edges": [
    {"id": "0123456789abcdef", "fromNode": "6f0ad84f44ce9c17", "fromSide": "right",
     "toNode": "a1b2c3d4e5f67890", "toSide": "left", "label": "détaillé dans"}
  ]
}
```

L'ordre de `nodes` fait l'empilement : le premier est dessous. Un groupe se
place donc **avant** les nœuds qu'il contient.

## Nœuds

Communs à tous : `id`, `type`, `x`, `y`, `width`, `height` (entiers),
`color` facultatif.

| `type` | Champ obligatoire | Facultatif |
| --- | --- | --- |
| `text` | `text` (Markdown) | — |
| `file` | `file` (chemin depuis la racine) | `subpath` (`#Titre` ou bloc) |
| `link` | `url` | — |
| `group` | — | `label`, `background`, `backgroundStyle` (`cover`, `ratio`, `repeat`) |

## Arêtes

`id`, `fromNode`, `toNode` obligatoires. Facultatifs : `fromSide`, `toSide`
(`top`, `right`, `bottom`, `left`), `fromEnd` (défaut `none`), `toEnd` (défaut
`arrow`) — `none` ou `arrow` —, `color`, `label`.

## Couleurs, identifiants, mise en page

- **Couleur** : `"1"` rouge, `"2"` orange, `"3"` jaune, `"4"` vert, `"5"`
  cyan, `"6"` violet, ou `"#RRGGBB"`.
- **Identifiant** : 16 caractères hexadécimaux minuscules, uniques **entre
  nœuds et arêtes confondus** — `secrets.token_hex(8)`.
- **Coordonnées** : coin haut-gauche, `x` vers la droite, `y` vers le bas,
  négatifs permis. 50 à 100 px entre nœuds, 20 à 50 px de marge dans un
  groupe, multiples de 20.
- **Tailles** : petit texte 250 × 100, moyen 400 × 200, grand 500 × 400 ;
  aperçu de note 400 × 300 ; lien 300 × 150.

## Écrire le JSON

**Le produire avec un sérialiseur** (`json.dump(…, ensure_ascii=False,
indent=2)`), jamais par concaténation : c'est lui qui échappe les `"` du texte
et des chemins et écrit les retours à la ligne en `\n`. Écrit à la main, un
`\\n` s'affiche tel quel dans Obsidian, et un `"` non échappé casse tout le
fichier.

Pour un canevas qui part de zéro, quatre modèles complets (carte simple,
tableau de projet à groupes, canevas de recherche, organigramme) :
`references/json-canvas-exemples.md`.

## Vérifier avant de rendre

```bash
python3 IA/skills/json-canvas/scripts/verifier_canvas.py "<chemin>.canvas"
```

Le script refuse : JSON illisible, identifiant en double, arête vers un nœud
absent, champ obligatoire manquant, type, côté, bout ou couleur invalide,
`\n` littéral dans un texte. Il ne vérifie pas que les notes visées existent :
c'est fait avant, avec `obsidian-manager`. Le rendu, enfin, ne se voit que
dans Obsidian — le dire, ne pas l'affirmer.

## Rationalisations

| Ce qu'on se dit | La réalité |
| --- | --- |
| « je tape le JSON directement, c'est court » | un seul `"` dans un texte et Obsidian n'ouvre plus rien ; le sérialiseur ne se trompe pas |
| « la note visée existe sûrement » | un nœud `file` vers une note absente est un lien mort, invisible jusqu'à l'ouverture |
| « un canevas fera un joli schéma pour la PR » | une PR ne l'affiche pas ; c'est `mermaid` (module `diagrammes`) ou, sans ce module, un bloc ```mermaid écrit à la main |
| « le script est vert, donc c'est lisible » | valide n'est pas lisible : regarder l'espacement, et laisser l'utilisateur juger dans Obsidian |
