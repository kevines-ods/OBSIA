#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vérifie un ou plusieurs fichiers `.canvas` (JSON Canvas 1.0) avant de les rendre.

Contrôle ce qu'Obsidian ne signale pas toujours : JSON lisible, identifiants
uniques entre nœuds et arêtes, arêtes qui pointent vers un nœud existant,
champs obligatoires par type, valeurs énumérées, couleurs, et le piège du
`\\n` littéral dans un texte. Ne vérifie pas qu'un nœud `file` vise une note
existante : c'est le travail d'`obsidian-manager`, qui connaît le coffre.

Usage : python3 verifier_canvas.py <fichier.canvas> [...]
Code de retour : 0 si tout est valide, 1 sinon.
"""
import json
import re
import sys

TYPES = {"text": "text", "file": "file", "link": "url", "group": None}
COTES = {"top", "right", "bottom", "left"}
BOUTS = {"none", "arrow"}
COULEUR = re.compile(r'^([1-6]|#[0-9A-Fa-f]{6})$')


def verifier(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            donnees = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        return [f"illisible : {e}"]
    erreurs, vus = [], set()
    noeuds = donnees.get("nodes", [])
    aretes = donnees.get("edges", [])

    def identifiant(objet, genre):
        i = objet.get("id")
        if not i:
            erreurs.append(f"{genre} sans id")
        elif i in vus:
            erreurs.append(f"id en double : {i}")
        vus.add(i)
        c = objet.get("color")
        if c is not None and not COULEUR.match(str(c)):
            erreurs.append(f"{i} : couleur invalide {c!r}")
        return i

    ids_noeuds = set()
    for n in noeuds:
        i = identifiant(n, "nœud")
        ids_noeuds.add(i)
        t = n.get("type")
        if t not in TYPES:
            erreurs.append(f"{i} : type inconnu {t!r}")
            continue
        for champ in ("x", "y", "width", "height"):
            if not isinstance(n.get(champ), int):
                erreurs.append(f"{i} : {champ} manquant ou non entier")
        requis = TYPES[t]
        if requis and not n.get(requis):
            erreurs.append(f"{i} : nœud {t} sans « {requis} »")
        if t == "text" and "\\n" in n.get("text", ""):
            erreurs.append(f"{i} : « \\n » littéral dans le texte — Obsidian l'affiche tel quel")
    for a in aretes:
        i = identifiant(a, "arête")
        for bout in ("fromNode", "toNode"):
            if a.get(bout) not in ids_noeuds:
                erreurs.append(f"{i} : {bout} vise un nœud absent ({a.get(bout)!r})")
        for cote in ("fromSide", "toSide"):
            if cote in a and a[cote] not in COTES:
                erreurs.append(f"{i} : {cote} invalide {a[cote]!r}")
        for fin in ("fromEnd", "toEnd"):
            if fin in a and a[fin] not in BOUTS:
                erreurs.append(f"{i} : {fin} invalide {a[fin]!r}")
    return erreurs


def main(chemins):
    if not chemins:
        print(__doc__.strip().splitlines()[-2])
        return 1
    echec = False
    for chemin in chemins:
        erreurs = verifier(chemin)
        echec |= bool(erreurs)
        print(f"{chemin} : {'valide' if not erreurs else f'{len(erreurs)} erreur(s)'}")
        for e in erreurs:
            print(f"  − {e}")
    return 1 if echec else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
