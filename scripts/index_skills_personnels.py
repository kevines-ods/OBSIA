#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Régénère l'index du registre privé des skills (§7.3) : `sommaire-des-skills.md`,
posé dans ce registre, qui liste les skills personnels par agent.

Le rattachement va du skill à l'agent (champ `agents:`, `contrat-frontmatter`) :
la fiche d'agent ne nomme pas ses skills personnels, et c'est cet index qui les
rend visibles. Il est **généré** — jamais édité à la main (§11) — et vit dans
le coffre parent, jamais dans le dépôt produit.

Usage :
    python3 scripts/index_skills_personnels.py
    python3 scripts/index_skills_personnels.py --verifier   # n'écrit rien, sort 1 si périmé
    python3 scripts/index_skills_personnels.py --coffre DOSSIER

Sans registre, ne fait rien et sort 0.
"""

import argparse
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from generer_prompt import RACINE_DEFAUT, lire_frontmatter

NOM_INDEX = "sommaire-des-skills.md"
MARQUE_INDEX = "Généré par `scripts/index_skills_personnels.py`"
EXEMPTS = ("sommaire.md", NOM_INDEX)


def coffre_par_defaut(racine: Path = RACINE_DEFAUT) -> Path:
    """Le coffre parent, y compris depuis un worktree lié."""
    try:
        from publier import depot_reel
        return depot_reel(racine).parent
    except (RuntimeError, OSError, ImportError):
        return racine.parent


def skills_du_registre(dossier: Path) -> list[dict]:
    """Les skills lisibles du registre, à plat, hors fichiers générés."""
    skills = []
    for chemin in sorted(dossier.glob("*.md")):
        if chemin.name in EXEMPTS:
            continue
        fm = lire_frontmatter(chemin)
        if fm and fm.get("kind") == "skill" and fm.get("name"):
            skills.append(fm)
    return skills


def rendre_index(skills: list[dict]) -> str:
    par_agent: dict[str, list[dict]] = {}
    for s in skills:
        agents = s.get("agents") if isinstance(s.get("agents"), list) else []
        for agent in agents:
            par_agent.setdefault(str(agent), []).append(s)
    L = ["# Skills personnels — index par agent", "",
         "> %s depuis les frontmatters du registre, qui font foi. "
         "Ne pas éditer à la main (§11)." % MARQUE_INDEX, ""]
    if not par_agent:
        L += ["Aucun skill personnel rattaché à un agent.", ""]
    for agent in sorted(par_agent):
        L += ["## %s" % agent, ""]
        for s in sorted(par_agent[agent], key=lambda s: s["name"]):
            marque = " [lecture seule]" if s.get("read_only") is True else ""
            L.append("- [[%s]]%s — %s" % (s["name"], marque,
                                          s.get("description", "(sans description)")))
        L.append("")
    L += ["Un skill personnel se lit ici, dans ce registre, avant d'être appliqué ;",
          "il ne recopie ni n'assouplit aucune règle du contrat.", ""]
    return "\n".join(L)


def etat_index(dossier: Path) -> tuple[str, bool]:
    """(contenu attendu, à jour ?) pour le registre `dossier`."""
    attendu = rendre_index(skills_du_registre(dossier))
    chemin = dossier / NOM_INDEX
    try:
        actuel = chemin.read_text(encoding="utf-8") if chemin.is_file() else None
    except (OSError, UnicodeDecodeError):
        actuel = None                    # illisible : périmé, à régénérer
    return attendu, actuel == attendu


def main(argv=None) -> int:
    from verif_catalogue import dossier_skills_coffre
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--verifier", action="store_true",
                    help="n'écrit rien ; sort 1 si l'index est absent ou périmé")
    ap.add_argument("--coffre", type=Path, default=None)
    args = ap.parse_args(argv)

    dossier = dossier_skills_coffre(args.coffre or coffre_par_defaut())
    if dossier is None:
        print("Aucun registre de skills personnels : rien à indexer.")
        return 0
    attendu, a_jour = etat_index(dossier)
    if a_jour:
        print("Index des skills personnels à jour.")
        return 0
    if args.verifier:
        print("Index des skills personnels périmé — relancer "
              "scripts/index_skills_personnels.py", file=sys.stderr)
        return 1
    (dossier / NOM_INDEX).write_text(attendu, encoding="utf-8")
    print("Écrit : %s" % NOM_INDEX)
    return 0


if __name__ == "__main__":
    sys.exit(main())
