#!/usr/bin/env python3
"""La relecture adverse a-t-elle eu lieu ?

Le §5 de `IA/skills/livraison-git.md` veut qu'un diff se soumette par pull
request, et que la relecture du diff appartienne à l'agent `contradicteur`, en
lecture seule et **dans une session neuve**. Le modèle de PR en porte la trace :
une ligne « Relecture : » pour le lien ou le résumé des constats, et une case
« Relu par le contradicteur ».

Ce script lit la description d'une PR sur l'entrée standard et sort en 1 tant
que la case n'est pas cochée, ou que la ligne « Relecture : » ne nomme pas le
second tour par la mention « contre-relecture faite », ou « aucun correctif » quand le
premier tour n'en a demandé aucun (2026-11-26 — cocher après le seul premier
tour passait au vert). C'est un signal faible : il vérifie qu'une déclaration
du second tour est écrite, pas qu'elle est vraie. C'est un **signal**, pas un verrou : rien ici
n'empêche la fusion. Cocher la case éteint le voyant, et l'événement `edited`
relance le contrôle.

Une case reste une case : `- [x]`, `* [x]`, `+ [x]`, `1. [x]` et la phrase en
gras comptent toutes. Le contrôle refuse une relecture absente, pas une mise en
forme — mais la phrase, elle, doit venir **juste après** la case. La précéder
(« Case « … » », « Relecture : … ») ne compte pas : sans cet ancrage, le voyant
s'allumerait sur n'importe quelle prose du corps qui cite la tournure.

    printf '%s\\n' "$DESCRIPTION_DE_LA_PR" | python3 scripts/verifier_relecture.py

La description arrive par l'entrée standard, jamais par la ligne de commande :
une description suffirait à s'y injecter une commande.
"""

import re
import sys

# La phrase s'écrit ici une seule fois : le motif la lit, les tests aussi.
PHRASE = "Relu par le contradicteur"

# La ligne que le modèle demande d'écrire, case cochée — écrite à partir de
# `PHRASE`, donc jamais en désaccord avec le motif. Le message d'échec la montre
# telle quelle : celui qui a coché une ligne qui *cite* la phrase, mais pas à
# l'endroit que le contrôle lit, doit voir d'un coup d'œil ce qu'on attend.
LIGNE_ATTENDUE = "- [x] %s" % PHRASE

# La puce d'une case n'est pas toujours un tiret : Markdown accepte `*` et `+`,
# et une liste ordonnée écrit `1.` ou `1)`. Toutes comptent — un contrôle qui
# refuse une forme valide rend un faux rouge, et un voyant qui crie à tort
# cesse d'être lu.
PUCE = r"(?:[-*+]|\d+[.)])"

# La phrase peut être mise en gras dans la case : `- [x] **Relu par …**`.
GRAS = r"\*{0,2}"

# La case du modèle s'écrit `- [ ] Relu par le contradicteur` ; cochée, elle
# devient `- [x]`. On accepte les deux casses, l'indentation, et une suite après
# la phrase — « (voir #12) » ne doit pas faire échouer le contrôle. Le script lit
# du texte, pas du Markdown : la même ligne recopiée dans un bloc de code
# compterait aussi. C'est un signal, pas une authentification.
CASE_COCHEE = re.compile(
    r"^[ \t]*%s[ \t]*\[[xX]\][ \t]*%s%s" % (PUCE, GRAS, re.escape(PHRASE)),
    re.MULTILINE | re.IGNORECASE)

# Ce qu'on affiche tant que la case n'est pas cochée : la ligne attendue mot
# pour mot, puis le geste à faire et le rappel que le voyant rouge n'est pas une
# porte fermée. La première ligne sert aussi d'annotation dans l'onglet
# « Checks », souvent la seule chose qu'on regarde : elle doit donc porter la
# ligne à écrire, pas seulement nommer la phrase.
INVITATION = """\
La case de relecture n'est pas cochée. Ligne attendue : {ligne}

La phrase attendue (« {phrase} ») doit venir **juste après** la case ; la
précéder ne compte pas, même si elle y figure : « Case « … » », « Relecture : … »
et consorts ne déclarent rien. Ce qui la suit, en revanche, est libre
(« — 0 bloquant », « (voir #12) »).

Faire relire le diff par l'agent contradicteur, en session neuve (§5 de
IA/skills/livraison-git.md) ; renseigner la ligne « Relecture : » — lien ou
résumé des constats ; puis cocher la case : le contrôle repasse au vert.

C'est un signal, pas un verrou : la fusion reste possible."""


# La ligne « Relecture : » du modèle, hors commentaire HTML (le gabarit y met
# son aide). Elle doit nommer le second tour, ou dire qu'il n'y en avait pas.
# La ligne peut être en gras ou en puce, et son résumé en puces juste dessous :
# seules ces puces la prolongent, jamais la prose qui suivrait.
LIGNE_RELECTURE = re.compile(
    r"^[ \t]*(?:[-*+][ \t]+)?\*{0,2}Relecture[ \t]*:\*{0,2}(.*(?:\n[ \t]*(?:[-*+]|\d+[.)])[ \t]+.*)*)",
    re.MULTILINE | re.IGNORECASE)
COMMENTAIRE = re.compile(r"<!--.*?(-->|$)", re.DOTALL)
# Une mention explicite et positive, rien d'autre (2026-11-26, après deux
# tours de relecture adverse : deviner une négation dans une phrase libre
# faisait des faux verts puis des faux rouges). C'est un signal faible : il
# vérifie que la déclaration est écrite, pas qu'elle est vraie.
SECOND_TOUR = re.compile(r"contre-relecture\s+faite|aucun\s+correctif", re.IGNORECASE)

INVITATION_LIGNE = """La ligne « Relecture : » ne nomme pas le second tour.

Elle résume les deux tours (§5 de IA/skills/livraison-git.md) : les constats
et le sort de chacun, puis l'une de ces deux mentions, mot pour mot, hors
commentaire : « contre-relecture faite », ou « aucun correctif » quand le
premier tour n'en a demandé aucun. Une autre tournure ne compte pas.

C'est un signal, pas un verrou : la fusion reste possible."""


def case_cochee(texte: str) -> bool:
    """La description de la PR porte-t-elle la case cochée ?"""
    return CASE_COCHEE.search(texte or "") is not None


def ligne_renseignee(texte: str) -> bool:
    """La ligne « Relecture : » nomme-t-elle le second tour, sans le nier ?
    Les commentaires HTML s'ôtent du corps entier d'abord : une déclaration
    laissée en commentaire au-dessus de la ligne vivante ne compte pas."""
    texte = (texte or "").replace("\r\n", "\n")
    for m in LIGNE_RELECTURE.finditer(COMMENTAIRE.sub("", texte)):
        if SECOND_TOUR.search(m.group(1)):
            return True
    return False


def relecture_declaree(texte: str) -> bool:
    """Case cochée, et ligne « Relecture : » qui nomme le second tour."""
    return case_cochee(texte) and ligne_renseignee(texte)


def main() -> int:
    texte = sys.stdin.read()
    if relecture_declaree(texte):
        print("Relecture adverse déclarée.")
        return 0
    if case_cochee(texte):
        print(INVITATION_LIGNE)
        print("::error title=Relecture adverse incomplète::%s"
              % INVITATION_LIGNE.splitlines()[0])
        return 1
    constat = INVITATION.format(ligne=LIGNE_ATTENDUE, phrase=PHRASE)
    print(constat)
    # L'annotation se lit dans l'onglet « Checks » sans ouvrir le journal.
    print("::error title=Relecture adverse manquante::%s"
          % constat.splitlines()[0])
    return 1


if __name__ == "__main__":
    sys.exit(main())
