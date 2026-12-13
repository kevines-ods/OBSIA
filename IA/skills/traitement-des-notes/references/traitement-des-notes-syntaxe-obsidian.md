# traitement-des-notes — syntaxe Obsidian

Ce qu'Obsidian ajoute au Markdown standard, et ce que le coffre en retient. À
lire depuis `../traitement-des-notes.md` avant d'écrire autre chose qu'un
paragraphe, une liste, un tableau ou un tag : lien vers un titre ou un bloc,
inclusion, encadré, propriété. Le Markdown courant est supposé connu.

> Reprise condensée et traduite de `obsidianmd/obsidian-skills`,
> `plugins/obsidian/skills/obsidian-markdown/` (`SKILL.md` et `references/`,
> commit `9c9560a`), licence MIT — Copyright (c) 2026 Steph Ango (@kepano). Les
> règles du coffre sont ajoutées, marquées **Coffre**.

## Liens internes

```markdown
[[Nom de la note]]                 la note
[[Nom de la note|Texte affiché]]   texte au choix
[[Nom de la note#Titre]]           un titre
[[Nom de la note#^id-bloc]]        un bloc
[[#Titre de cette note]]           un titre de la même note
```

- Un lien se résout par le **nom de fichier**, jamais par `aliases` : `[[Alias]]`
  reste mort, écrire `[[Note|Alias]]`.
- Dans un tableau, échapper la barre de l'alias : `[[Note\|Alias]]`. Un tableau
  qui suit un paragraphe sans ligne vide s'affiche en texte brut.
- Un lien externe s'écrit en lien Markdown standard (texte entre crochets, adresse entre parenthèses), jamais en `[[…]]`.
- Un bloc se nomme en fin de paragraphe : `Texte. ^id-bloc`. Pour une liste ou
  une citation, `^id-bloc` sur sa propre ligne, juste après.

**Coffre** : la cible existe et son nom est unique (§7.5) ; jamais une note
d'`EN-VRAC/` comme cible stable (§7.7) ; pas de chemin de dossier dans le lien.

## Inclusions

Un `!` devant un lien insère le contenu :

```markdown
![[Note]]  ![[Note#Titre]]  ![[Note#^id-bloc]]
![[image.png]]  ![[image.png|300]]  ![[image.png|640x480]]
![[document.pdf#page=3]]  ![[document.pdf#height=400]]
![[audio.mp3]]  ![[vue.base]]  ![[vue.base#Nom de la vue]]
![Texte](https://exemple.org/image.png)      image externe
```

**Coffre** : une inclusion est un lien, mêmes règles. Une Base ou un canevas :
skills `obsidian-bases` et `json-canvas`.

## Encadrés (callouts)

```markdown
> [!warning] Titre facultatif
> Contenu.

> [!faq]- Replié par défaut      (+ : déplié, mais repliable)
> Contenu caché.

> [!question] Extérieur
> > [!note] Imbriqué
```

Types et alias : `note` ; `abstract` (`summary`, `tldr`) ; `info` ; `todo` ;
`tip` (`hint`, `important`) ; `success` (`check`, `done`) ; `question`
(`help`, `faq`) ; `warning` (`caution`, `attention`) ; `failure` (`fail`,
`missing`) ; `danger` (`error`) ; `bug` ; `example` ; `quote` (`cite`). Un
type inconnu s'affiche comme `note`.

## Propriétés (frontmatter)

| Type | Exemple |
| --- | --- |
| texte | `source: https://…` |
| nombre | `note: 4.5` |
| case | `fait: false` |
| date | `date: 2026-12-02` |
| date et heure | `echeance: 2026-12-02T14:30:00` |
| liste | `tags: [concept]`, ou liste YAML |

- Un lien dans une propriété **se met entre guillemets** :
  `lie: "[[Autre note]]"` — sans eux, YAML lit une liste imbriquée.
- Propriétés propres à Obsidian : `tags`, `aliases` (noms proposés à la
  saisie d'un lien, qui ne le résolvent pas), `cssclasses`.

**Coffre** : le frontmatter d'une note suit la section « Vocabulaire et
format » de `../traitement-des-notes.md` (`type`, `tags`, `source`,
`description`) ; pas de `title`, le nom de fichier en tient lieu.

## Tags

`#tag`, `#parent/enfant` : lettres, chiffres, `_`, `-`, `/` ; au moins un
caractère non numérique (`#1984` n'est pas un tag) ; une espace le termine.

**Coffre** : un tag écrit dans le texte compte autant qu'un tag du
frontmatter — même vocabulaire contrôlé (`tags-du-coffre-parent.md`), même
interdit hors liste.

## Le reste

```markdown
%%commentaire invisible en lecture%%   (aussi sur plusieurs lignes)
==surligné==   ==🟢surligné en couleur==   (🔴 🟠 🟡 🟢 🔵 🟣, Obsidian 1.14.1+)
$e^{i\pi}+1=0$   et   $$ … $$ en bloc  (LaTeX)
Note[^1].   [^1]: Texte.   En ligne.^[Note en ligne.]
- [ ] à faire   - [x] fait
```

Un bloc ```mermaid s'affiche en schéma ; `class Nœud internal-link;` fait
d'un nœud un lien vers la note du même nom.

**Coffre** : un `%%commentaire%%` reste dans le fichier et dans Git — il cache
à la lecture, il ne protège rien. Aucun secret, même commenté (§4).
