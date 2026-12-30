#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Régénère les sommaire.md des dossiers de mémoire qui en portent.

Un sommaire.md est la couche de résumé d'un dossier : il doit permettre de
décider si une note mérite d'être ouverte, SANS l'ouvrir. Il porte donc, pour
chaque entrée, un statut et un résumé extraits de la note elle-même — jamais
saisis à la main (cf. VAULT-CONTRACT.md §2).

Les sommaires ne se sèment pas partout (§2). Trois emplacements en portent, et
trois seulement : les **projets** du coffre parent (`PROJETS/`) et ses
**chantiers gelés** (`MEMOIRES/`), plus — le temps de la bascule (§11) — le
dossier `mémoire/` qui vit encore dans le dépôt produit et où les sommaires
existent aujourd'hui. Ailleurs — `SAVOIRS/`, `DOCUMENTS/`,
`PERSONNELS/`, `EN-VRAC/` et leurs anciens noms `-…/` — on n'en écrit
pas : ces zones se parcourent par leur nom, un sommaire y serait du bruit à
tenir à jour, et il ne décrirait rien de plus.

Sans coffre parent (un clone de la CI, par exemple), le script le dit et sort
proprement : la CI du produit ne doit pas dépendre d'une mémoire qu'elle n'a
pas.

Rien n'est inventé ni résumé par un modèle : tout est prélevé dans les notes.
Un dossier parent reprend les chiffres de ses enfants, de bas en haut.

Aucun lien symbolique n'est suivi : une note ou un dossier lié est ignoré, un
`sommaire.md` lié est refusé et le script sort 1. Une note que ce compte ne peut
pas lire arrête tout avant la première écriture.

À exécuter AVANT tout commit, pour garder un diff Git fiable.

Usage :
    python3 scripts/regenerate_sommaire.py
    python3 scripts/regenerate_sommaire.py --verifier   # n'écrit rien, sort 1 si périmé
    python3 scripts/regenerate_sommaire.py --help       # affiche l'usage, n'écrit rien
"""

import argparse
import os
import re
import stat
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from convention_des_notes import (  # noqa: E402  (après l'insertion de sys.path)
    DOSSIERS_HORS_MEMOIRE, dossier_hors_memoire, avertir_lien, ecrire_sans_lien, en_utf8,
    est_depot_imbrique, ouvrir_sans_lien, parcourir, partie_hors_memoire)

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
#: Le coffre parent : le dossier qui contient ce dépôt, et donc la mémoire.
COFFRE = os.path.dirname(RACINE)
#: L'ancienne mémoire, encore dans le dépôt produit : la bascule ne l'a pas
#: encore déplacée (§11). C'est là que les sommaires existent aujourd'hui, et
#: on continue de les y tenir jusqu'à la migration.
ANCIENNE_MEMOIRE = os.path.join(RACINE, "mémoire")
#: Les zones du coffre parent qui portent des sommaires (§2) : les projets, et
#: les chantiers gelés — sous leur nom canonique et l'ancien `0-…` (§7.1).
#: Aucune autre — voir l'en-tête.
ZONES_SOMMAIRE = ("PROJETS", "MEMOIRES", "0-PROJETS", "0-MEMOIRES")

LARGEUR_RESUME = 120          # caractères, coupés sur un mot
DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})")

# Sections où chercher un résumé, par ordre de préférence. Au-delà, on prend
# la première section venue.
SECTIONS_PREFEREES = ("statut", "objectif", "résumé", "resume", "synthèse ia", "synthese ia")


# ------------------------------------------------------------------- ouverture

class NoteFermee(Exception):
    """Une note que ce compte ne peut pas lire."""


# ------------------------------------------------------------------ extraction

def est_prose(ligne: str) -> bool:
    """Vrai si la ligne peut servir de résumé.

    Écarte titres, tableaux, clôtures de bloc, filets, et dessins ASCII —
    plusieurs notes du coffre commencent par un schéma en caractères de
    encadrement, qui ne résume rien.
    """
    nu = ligne.strip()
    if not nu or nu.startswith(("#", "|", "```", "---", "===", ">")):
        return False
    if nu.lstrip("─│┌┐└┘├┤┬┴┼╭╮╰╯ ") == "":
        return False
    return len(re.findall(r"[^\W\d_]", nu)) >= 3      # au moins 3 lettres


def nettoyer(ligne: str) -> str:
    """Retire la décoration Markdown qui n'apporte rien dans une cellule."""
    nu = ligne.strip()
    nu = re.sub(r"^[-*+]\s+", "", nu)                 # puce de liste
    nu = re.sub(r"^\d+\.\s+", "", nu)                 # puce numérotée
    nu = re.sub(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]", r"\1", nu)   # rétrolien
    nu = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", nu)  # lien Markdown
    nu = re.sub(r"\*\*|__", "", nu)                    # gras : ne survit pas à la coupe
    nu = nu.replace("|", "\\|")                       # ne pas casser le tableau
    return nu.strip()


def tronquer(texte: str, largeur: int = LARGEUR_RESUME) -> str:
    if len(texte) <= largeur:
        return texte
    coupe = texte[:largeur].rsplit(" ", 1)[0].rstrip(" ,;:—-")
    if coupe.count("`") % 2:          # ne pas laisser un ` ouvert par la coupe
        coupe += "`"
    return coupe + "…"


def decouper_sections(lignes):
    """Renvoie (préambule, [(titre_minuscule, [lignes]), …]).

    Le contenu des blocs de code est écarté d'emblée : il n'y a jamais de
    résumé à y prendre.
    """
    preambule, sections = [], []
    courante, dans_code = None, False

    for ligne in lignes:
        if ligne.strip().startswith("```"):
            dans_code = not dans_code
            continue
        if dans_code:
            continue
        if ligne.startswith("## "):
            courante = (ligne[3:].strip().lower(), [])
            sections.append(courante)
        elif ligne.startswith("# "):
            continue                                  # le H1 est traité à part
        elif courante is None:
            preambule.append(ligne)
        else:
            courante[1].append(ligne)

    return preambule, sections


def lire_note(chemin: str) -> dict:
    """Extrait d'une note son titre, sa date, son statut et son résumé."""
    nom = os.path.basename(chemin)
    try:
        with ouvrir_sans_lien(chemin, COFFRE) as f:
            lignes = f.read().splitlines()
    except OSError as err:
        # Un « — » à sa place réécrirait le sommaire selon le compte qui lance.
        raise NoteFermee("%s (%s)" % (os.path.relpath(chemin, COFFRE), err.strerror or err)) from err
    except UnicodeDecodeError as err:
        print("  ! illisible : %s (%s)" % (nom, err), file=sys.stderr)
        return {"nom": nom, "date": "", "titre": nom, "statut": "—", "resume": "—"}
    m = DATE.match(nom)
    date = m.group(1) if m else ""

    titre = nom
    for ligne in lignes:
        if ligne.startswith("# "):
            titre = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[—–-]\s*", "", ligne[2:].strip())
            break

    # Le frontmatter n'est pas du texte : on l'écarte, et son `statut:` (§6,
    # carnets) fait foi sur une ligne de statut écrite dans le corps.
    statut_fm = ""
    if lignes and lignes[0].strip() == "---":
        for i, ligne in enumerate(lignes[1:], 1):
            if ligne.strip() == "---":
                for l in lignes[1:i]:
                    if l.startswith("statut:"):
                        statut_fm = l.split(":", 1)[1].strip()
                lignes = lignes[i + 1:]
                break

    preambule, sections = decouper_sections(lignes)
    par_titre = dict(sections)

    statut = statut_fm or "—"
    for ligne in ([] if statut_fm else par_titre.get("statut", [])):
        if est_prose(ligne):
            statut = tronquer(nettoyer(ligne), 60)
            break

    # Résumé : le préambule d'abord — c'est le chapeau de la note quand il
    # existe — puis les sections préférées, puis la première section utile.
    vus = {"statut"} if statut != "—" else set()
    candidats = [preambule]
    candidats += [par_titre[t] for t in SECTIONS_PREFEREES if t in par_titre and t not in vus]
    candidats += [corps for titre_s, corps in sections if titre_s not in vus]

    resume = "—"
    for corps in candidats:
        prose = [nettoyer(l) for l in corps if est_prose(l)]
        if prose:
            resume = tronquer(" ".join(prose))
            break

    return {"nom": nom, "date": date, "titre": titre, "statut": statut, "resume": resume}


# -------------------------------------------------------------------- collecte

def racines_de_memoire():
    """Les dossiers de mémoire qui portent des sommaires.

    L'ancienne mémoire du dépôt produit tant qu'elle est là (§11), puis les
    projets et les chantiers gelés du coffre parent. Vide si rien n'existe :
    un clone de la CI n'a pas de mémoire, et n'en invente pas.
    """
    racines = []
    if os.path.isdir(ANCIENNE_MEMOIRE):
        racines.append(ANCIENNE_MEMOIRE)
    for nom in ZONES_SOMMAIRE:
        chemin = os.path.join(COFFRE, nom)
        if os.path.isdir(chemin):
            racines.append(chemin)
    return sorted(racines)


# La frontière de mémoire vient de `convention_des_notes` : l'applicateur,
# l'indexeur et ce script en partagent une seule définition. Le parcours passe
# par `dossier_hors_memoire` ; `DOSSIERS_HORS_MEMOIRE` et `est_depot_imbrique`
# restent exposés à la surface du module, où `tests/test_regenerate_sommaire.py`
# les lit pour vérifier que les marcheurs ne divergent pas.


#: Les copies de conflit de Syncthing (`<nom>.sync-conflict-<date>-<id>.md`) ne
#: sont pas des notes : les compter faisait se lister un sommaire lui-même.
CONFLIT_SYNCTHING = ".sync-conflict-"


def _nature(dossier: str, nom: str) -> int:
    """Le type d'une entrée, sans suivre de lien ; 0 si elle vient de disparaître.

    ``isfile`` et ``isdir`` rendent faux sur un dossier qu'on ne peut pas traverser :
    ses notes sortiraient du sommaire sans un mot. Ici, l'``OSError`` remonte.
    """
    try:
        return stat.S_IFMT(os.lstat(os.path.join(dossier, nom)).st_mode)
    except FileNotFoundError:
        return 0


def notes_de(dossier: str):
    return sorted(f for f in os.listdir(dossier)
                  if f.endswith(".md") and f != "sommaire.md"
                  and CONFLIT_SYNCTHING not in f
                  and _nature(dossier, f) == stat.S_IFREG)


def sous_dossiers_de(dossier: str):
    return sorted(d for d in os.listdir(dossier)
                  if not d.startswith(".") and _nature(dossier, d) == stat.S_IFDIR
                  and not dossier_hors_memoire(os.path.join(dossier, d)))


def agreger(dossier: str, cumul: dict) -> dict:
    """Chiffres d'un dossier, enfants compris. `cumul` porte les résultats déjà
    calculés pour les sous-dossiers — d'où le parcours de bas en haut."""
    total = len(notes_de(dossier))
    dates = [n["date"] for n in (cumul[dossier]["notes"] if dossier in cumul else []) if n["date"]]
    recente = cumul[dossier]["recente"] if dossier in cumul else None

    for sd in sous_dossiers_de(dossier):
        chemin = os.path.join(dossier, sd)
        if chemin in cumul:
            total += cumul[chemin]["total"]
            dates += cumul[chemin]["dates"]
            autre = cumul[chemin]["recente"]
            if autre and (recente is None or autre["date"] > recente["date"]):
                recente = autre

    return {"total": total, "dates": sorted(dates), "recente": recente}


def phrase_couverture(infos: dict, nb_dossiers: int) -> str:
    """Ligne factuelle en tête de sommaire : ce que le dossier couvre.

    Volontairement descriptive et non sémantique — elle est dérivée, donc
    exacte. Aucun modèle n'intervient.
    """
    if not infos["total"]:
        return "Aucune note." if not nb_dossiers else "%d sous-dossier%s, aucune note." % (
            nb_dossiers, "s" if nb_dossiers > 1 else "")

    morceaux = []
    if nb_dossiers:
        morceaux.append("%d sous-dossier%s" % (nb_dossiers, "s" if nb_dossiers > 1 else ""))
    morceaux.append("%d note%s" % (infos["total"], "s" if infos["total"] > 1 else ""))

    phrase = ", ".join(morceaux)
    dates = infos["dates"]
    if dates:
        phrase += (", du %s au %s" % (dates[0], dates[-1])) if dates[0] != dates[-1] \
                  else (", le %s" % dates[0])
    return phrase + "."


# ---------------------------------------------------------------------- rendu

def rendre(dossier: str, cumul: dict) -> str:
    rel = os.path.relpath(dossier, COFFRE)
    nom = os.path.basename(dossier)
    dossiers = sous_dossiers_de(dossier)
    notes = cumul[dossier]["notes"]

    L = ["# Sommaire — %s" % nom, ""]
    L += ["> Généré par `scripts/regenerate_sommaire.py` depuis le contenu des notes.",
          "> Ne pas éditer à la main (cf. `VAULT-CONTRACT.md` §2).", ""]
    L += [phrase_couverture(agreger(dossier, cumul), len(dossiers)), ""]

    if dossiers:
        L += ["## Sous-dossiers", "",
              "| Dossier | Notes | Entrée représentative |", "|---|---|---|"]
        for d in dossiers:
            infos = cumul.get(os.path.join(dossier, d))
            if not infos:
                L.append("| [%s](%s/) | — | — |" % (d, d))
                continue
            r = infos["recente"]
            derniere = "%s — %s" % (r["date"], r["titre"]) if r and r["date"] else \
                       (r["titre"] if r else "—")
            L.append("| [%s](%s/) | %d | %s |" % (d, d, infos["total"], derniere))
        L.append("")

    if notes:
        L += ["## Notes", "", "| Note | Statut | Résumé |", "|---|---|---|"]
        for n in notes:
            L.append("| [%s](%s) | %s | %s |" % (n["titre"], n["nom"], n["statut"], n["resume"]))
        L.append("")

    L += ["> Chemin dans le coffre : `%s/`" % rel, ""]
    return "\n".join(L)


# ----------------------------------------------------------------------- main

def analyser_arguments(argv=None):
    """Lit la ligne de commande.

    Un analyseur explicite plutôt qu'une lecture à la main de `sys.argv` : un
    drapeau inconnu doit être refusé, jamais ignoré en silence. Sans lui,
    `--help` — ou une simple faute de frappe — passait pour une absence
    d'option et le script régénérait tout le coffre (incident du 2026-10-12).
    """
    analyseur = argparse.ArgumentParser(
        description="Régénère les sommaire.md des dossiers de mémoire (§2). "
                    "Sans option, il écrit les sommaires du coffre.")
    analyseur.add_argument(
        "--verifier", action="store_true",
        help="n'écrit rien et sort 1 si un sommaire est périmé, 0 sinon")
    return analyseur.parse_args(argv)


def rendre_tout(racines) -> list:
    """Les ``(chemin, texte)`` de tous les sommaires, sans rien écrire."""
    dossiers = []
    for racine_memoire in racines:
        for chemin, sous, fichiers in parcourir(racine_memoire):
            for nom in sorted(sous + [f for f in fichiers if f.endswith(".md") and f != "sommaire.md"]):
                if os.path.islink(os.path.join(chemin, nom)):
                    avertir_lien(os.path.relpath(os.path.join(chemin, nom), COFFRE))
            sous[:] = [d for d in sous
                       if not partie_hors_memoire(d)
                       and not dossier_hors_memoire(os.path.join(chemin, d))]
            dossiers.append(chemin)

    # Bas vers le haut : un parent lit les chiffres déjà calculés de ses enfants.
    cumul = {}
    for chemin in sorted(dossiers, key=lambda p: p.count(os.sep), reverse=True):
        notes = [lire_note(os.path.join(chemin, f)) for f in notes_de(chemin)]
        datees = [n for n in notes if n["date"]]
        # À défaut de note datée (profil, préférences, expériences), la première
        # note tient lieu de représentant : le dossier reste décrit.
        representant = max(datees, key=lambda n: n["date"]) if datees else (notes[0] if notes else None)
        cumul[chemin] = {"notes": notes, "recente": representant}
        cumul[chemin].update(agreger(chemin, cumul))

    return [(os.path.join(chemin, "sommaire.md"), en_utf8(rendre(chemin, cumul)))
            for chemin in sorted(dossiers)
            if cumul[chemin]["notes"] or sous_dossiers_de(chemin)]   # vide : pas de sommaire


def main(argv=None) -> int:
    options = analyser_arguments(argv)
    verifier = options.verifier
    racines = racines_de_memoire()
    if not racines:
        print("Aucun dossier à sommaire — ni %s, ni %s dans %s : rien à résumer."
              % ("/".join(ZONES_SOMMAIRE), os.path.relpath(ANCIENNE_MEMOIRE, RACINE),
                 COFFRE))
        return 0

    # Tout est lu et rendu avant la première écriture : un refus n'en laisse aucune.
    try:
        rendus = rendre_tout(racines)
    except (NoteFermee, OSError) as err:
        print("Arrêt, rien n'est écrit — lecture refusée : %s" % err, file=sys.stderr)
        return 1

    perimes, refuses, ecrits = [], [], 0
    for cible, neuf in rendus:
        rel = en_utf8(os.path.relpath(cible, COFFRE))
        try:
            ancien = None
            if os.path.lexists(cible):
                with ouvrir_sans_lien(cible, COFFRE, errors="replace") as f:
                    ancien = f.read()
            if ancien == neuf:
                continue
            if verifier:
                perimes.append(rel)
                continue
            ecrire_sans_lien(cible, COFFRE, neuf)
        except OSError as err:
            print("  ! refusé : %s (%s)" % (rel, err.strerror or err),
                  file=sys.stderr)
            refuses.append(rel)
            continue
        print("  %s %s" % ("~" if ancien is not None else "+", rel))
        ecrits += 1

    if verifier:
        if perimes:
            print("Sommaires périmés (%d) :" % len(perimes), file=sys.stderr)
            for p in perimes:
                print("  - %s" % p, file=sys.stderr)
            print("Lancer : python3 scripts/regenerate_sommaire.py", file=sys.stderr)
            return 1
        if refuses:
            return 1
        print("Sommaires à jour.")
        return 0

    print("Fait. (%d sommaire.md écrits, %d refusés)" % (ecrits, len(refuses)) if refuses
          else "Fait. (%d sommaire.md écrits)" % ecrits)
    return 1 if refuses else 0


if __name__ == "__main__":
    sys.exit(main())
