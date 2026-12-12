#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lecture du catalogue de modules et du profil d'installation.

Le coffre est un **catalogue** : tout y est déclaré, rien n'oblige à tout
retenir. Un module (`IA/system/modules/<nom>.md`) regroupe des agents, des
skills, des MCP et des tâches qui n'ont de sens qu'ensemble. Le profil
d'installation (`obsia.local.yml`, non versionné) dit lesquels sont retenus
sur *cette* machine.

Sans profil, tout est actif : c'est l'état du dépôt de distribution, et c'est
ce que la CI vérifie. Le §13 du contrat fait foi.

Bibliothèque standard uniquement — le coffre ne doit dépendre d'aucune
installation pour être vérifiable.
"""

import os
import shutil
import socket
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from convention_des_notes import lire_yaml_simple
from generer_prompt import (RACINE_DEFAUT, collecter, fichiers_declaratifs,
                            lire_frontmatter)

NOM_PROFIL = "obsia.local.yml"
SCHEMA = 1

#: Les genres déclaratifs et où ils vivent, dans l'ordre où on les traite.
GENRES = (
    ("agent", "IA/agents"),
    ("skill", "IA/skills"),
    ("mcp", "IA/MCP"),
    ("tâche", "IA/tâches"),
)


#: Gabarits des fichiers propres à l'instance. Ils vivent ici parce que
#: l'installeur (mode copie) et le publieur (miroir public) doivent écrire
#: exactement les mêmes : deux copies divergeraient à la première correction.
GABARIT_PROFIL_UTILISATEUR = """# Profil utilisateur

Faits durables sur la personne qui utilise ce coffre. Cette note évite de
redemander à chaque session ce qui a déjà été dit. Elle n'est pas datée : elle
est **mise à jour sur place** quand un fait change, pas dupliquée.

## Statut
🟡 Vide — à remplir au fil des premières sessions.

---

## Poste de travail

À compléter : distribution, gestionnaire de paquets, environnement de bureau.
Le profil d'installation en contient déjà une partie.

## Rapport au code

À compléter : ce que l'utilisateur attend qu'on lui explique, et ce qu'il sait
déjà.

## Valeurs

À compléter.

## Coffre Obsidian

À compléter si le dépôt est cloné dans un coffre parent (§7 du contrat).

## Infrastructure

À compléter. Jamais d'adresse IP, de nom d'hôte interne ni d'identifiant.

---

## Ce qui n'entre jamais dans cette note

Adresse de courriel, mots de passe, jetons, clés, adresses IP privées, noms
d'hôtes internes.
"""

GABARIT_SESSION_LOG = """# session-log/ — archives

Ce dossier est **archivé** : on n'y écrit plus. Les carnets (§6) le
remplacent comme trace des séances ; les notes antérieures à cette règle
restent lisibles pour l'historique et ne se réécrivent pas — un récit ne se
corrige pas après coup (§11). Les règles sont au §9 de `../VAULT-CONTRACT.md`,
qui fait foi.

Ce dossier est vide à l'installation : les logs décrivent le travail d'une
personne sur sa machine, pas le coffre.
"""


GABARIT_MEMOIRES = """# MEMOIRES/ — une mémoire vivante, une mémoire gelée

Ce dossier en porte deux, et il faut les distinguer :

- **`préférences/`, `<nom-agent>/expériences/` et `courrier/`** — la mémoire des
  agents. Elle **vit** : une préférence qui change se corrige sur place, une leçon
  se révise, comme le profil de `PERSONNELS/`. `préférences/` est posé par
  l'installation, même vide ; `<nom-agent>/expériences/` naît à la première leçon ;
  `courrier/` reçoit les messages archivés, **à plat et rien de plus profond** :
  `<AAAA-MM-JJ>-<agent>-<sujet>.md`. Un chantier ne vit pas là.
- **`<projet>/<chantier>/`** — les chantiers clos. À la clôture, le **dossier
  entier** du chantier quitte `PROJETS/` pour venir ici, tel quel : le résumé
  devient un bilan avec une section « État », les carnets passent
  `statut: clos`, les documents suivent. Ces dossiers-là sont **gelés** : plus
  rien n'y est modifié, jamais, et le durable a été distillé avant vers
  `SAVOIRS/`, `MEMOIRES/préférences/` ou `MEMOIRES/<nom-agent>/expériences/`.
  Rouvrir un chantier le ramène dans `PROJETS/`, sans copie laissée derrière.

Un nom de premier niveau ici est donc : `préférences`, `courrier`, le nom d'un
agent, ou un projet gelé. **Un projet ne peut s'appeler ni `préférences`, ni
`courrier`, ni le nom d'un agent** — la collision rendrait la mémoire des agents
indistinguable d'un chantier gelé, et le contrôle la refuse.

Les règles sont au §6 de `OBSIA/IA/system/VAULT-CONTRACT.md`, qui fait foi.
"""


def sous_un_lien(depart: Path, chemin: Path) -> Path | None:
    """Le premier maillon de `chemin`, sous `depart`, qui est un lien symbolique.

    Un lien ne se suit ni en lecture ni en écriture : écrire au travers, c'est
    écrire ailleurs que dans le coffre qu'on croit remplir. Les deux scripts
    d'installation s'en servent avant chaque geste.
    """
    courant = depart
    for morceau in chemin.relative_to(depart).parts:
        courant = courant / morceau
        if courant.is_symlink():
            return courant
    return None


def nom_machine() -> str:
    """Le nom de cette machine, tel qu'il s'écrit dans `obsia.local.yml` (§7.1).

    Écrit à l'installation, relu par le pre-commit du dépôt de données : les deux
    passent par ici, sinon le refus « ce n'est pas l'écrivain » tomberait sur la
    machine qui l'est.
    """
    return socket.gethostname() or os.environ.get("HOSTNAME", "")


def designation(chemin: Path, base: Path) -> str:
    """Nomme un chemin pour un humain : relatif à `base` quand il y est, absolu sinon."""
    try:
        return str(chemin.relative_to(base))
    except ValueError:
        return str(chemin)


def ecrire_gabarits_dinstance(racine: Path) -> None:
    """Pose dans le dépôt les fichiers que le contrat exige.

    Reste ici ce qui appartient au produit : le README de `session-log/`, qui
    dit à quoi la zone archivée sert. Le gabarit de profil n'est plus un fichier
    du dépôt — la mémoire est sortie (§7.1) : c'est `ecrire_memoire_du_coffre`
    qui le pose, dans le coffre parent.

    Rien n'est écrasé : une réinstallation ne doit pas emporter le travail de qui
    utilise déjà le coffre. C'est leur absence qui déclenche l'écriture. Rien
    n'est écrit non plus à travers un lien : le gabarit atterrirait ailleurs.
    """
    # La bascule est faite : `session-log/` a quitté le dépôt pour
    # `MEMOIRES/obsia/session-log/` (§11). Le recréer ici ferait échouer
    # `verifier_coffre.py` passé le 2026-12-31 : il n'y a plus rien à poser.
    return


def ancien_profil_rempli(coffre: Path, produit: Path | None = None) -> Path | None:
    """Un profil d'avant la migration, et **rempli**.

    Quatre emplacements possibles : le dépôt produit (`mémoire/`), puis le coffre
    sous ses trois générations — `PERSONNELS/` (canonique), `0-PERSONNELS/` et
    `-PERSONNELS/`. Un profil identique au gabarit vide ne compte pas : il n'y a
    rien à préserver. Un lien symbolique est ignoré — on ne lit pas au travers
    (§13).
    """
    candidats = [coffre / nom / "profil-utilisateur.md"
                 for nom in ("PERSONNELS", "0-PERSONNELS", "-PERSONNELS")]
    if produit is not None:
        candidats.insert(0, produit / "mémoire/profil-utilisateur.md")
    for chemin in candidats:
        if chemin.is_symlink() or not chemin.is_file():
            continue
        try:
            texte = chemin.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return chemin
        if texte.strip() != GABARIT_PROFIL_UTILISATEUR.strip():
            return chemin
    return None

def _tete_de_memoire(coffre: Path, canonique: str) -> str:
    """La génération réellement présente d'une zone de mémoire (§6).

    On écrit dans la génération **vivante** — `PERSONNELS/`, `0-PERSONNELS/` ou
    `-PERSONNELS/` selon ce qui existe — au lieu de poser un `PERSONNELS/` neuf à
    côté d'un `0-PERSONNELS/` encore rempli (bascule `renommage-dossiers`). S'il
    n'existe rien, on rend le nom canonique : l'installeur pose la structure neuve.
    """
    for nom in (canonique, "0-" + canonique, "-" + canonique):
        if (coffre / nom).is_dir():
            return nom
    return canonique


def ecrire_memoire_du_coffre(coffre: Path, produit: Path | None = None) -> list[str]:
    """Prépare la mémoire d'un coffre parent : `PERSONNELS/` et `MEMOIRES/`.

    Un coffre tiers n'a pas forcément la structure de mémoire du §6 : l'installeur
    la pose — le profil en gabarit, le README qui dit ce que `MEMOIRES/` garde,
    `MEMOIRES/préférences/`, où la première préférence viendra se ranger, et
    `MEMOIRES/courrier/`, l'archive des messages traités. La boîte du courrier,
    elle, vit dans `_MAINTENANCE/courrier/` (annexe `contrat-courrier.md`) et se
    pose à part, par `poser_la_boite_du_courrier` : ce dossier-là est un marqueur
    de coffre, il attend que le coffre existe.
    Comme `ecrire_gabarits_dinstance`, **rien n'est écrasé** — une réinstallation
    ne doit pas emporter ce qui a déjà été écrit — et rien ne s'écrit à travers un
    lien symbolique.

    **Jamais de profil vide devant un ancien profil rempli.** Tant que la
    migration n'a pas déplacé le profil d'avant (`mémoire/profil-utilisateur.md`
    dans le dépôt produit, ou `PERSONNELS/…`, `0-PERSONNELS/…`, `-PERSONNELS/…`
    dans le coffre), poser un gabarit vide à côté le masquerait : le texte rendu
    n'est plus lu nulle part. On préfère refuser et le dire. La liste rendue
    porte les refus, que l'appelant affiche.
    """
    refus = []
    ancien = ancien_profil_rempli(coffre, produit)
    personnels = _tete_de_memoire(coffre, "PERSONNELS")
    memoires = _tete_de_memoire(coffre, "MEMOIRES")
    for relatif, gabarit in (("%s/profil-utilisateur.md" % personnels,
                              GABARIT_PROFIL_UTILISATEUR),
                             ("%s/README.md" % memoires, GABARIT_MEMOIRES)):
        chemin = coffre / relatif
        if chemin.is_file() or sous_un_lien(coffre, chemin) is not None:
            continue
        if relatif.endswith("profil-utilisateur.md") and ancien is not None:
            refus.append(
                "profil non créé : un profil rempli existe déjà en %s. La migration "
                "le déplacera vers PERSONNELS/profil-utilisateur.md ; poser un "
                "gabarit vide ici le masquerait." % designation(ancien, coffre))
            continue
        try:
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(gabarit, encoding="utf-8")
        except OSError as echec:
            # Un coffre en lecture seule n'est pas une raison d'échouer : on le
            # dit, et l'installeur continue ce qu'il a à faire ailleurs.
            refus.append("non écrit : %s (%s)." % (relatif, echec.strerror or echec))

    # Les dossiers vides que le contrat donne pour posés : `préférences/` tant
    # que rien n'a été préféré, et `courrier/`, qui reçoit les messages traités.
    refus.extend(_poser_dossier_vide(coffre, coffre / memoires / "préférences"))
    refus.extend(_poser_dossier_vide(coffre, coffre / memoires / "courrier"))
    return refus


def poser_la_boite_du_courrier(coffre: Path) -> list[str]:
    """Pose `_MAINTENANCE/courrier/`, la boîte du courrier inter-agents (§7.3).

    Un dossier vide, jamais réécrit : l'agent qui dépose son premier message le
    trouve déjà là, au lieu d'avoir à ouvrir une zone du coffre qu'il n'a pas le
    droit d'inventer.

    À appeler **seulement dans un coffre reconnu**, et de préférence après la
    mémoire : `_MAINTENANCE/` est un marqueur de coffre, l'ouvrir sous un dossier
    qui n'en porte aucun le ferait passer pour un coffre, et l'installation
    suivante y poserait un dépôt de données. C'est à l'appelant de vérifier —
    `est_un_coffre_parent` vit dans `commun`, que ce module ne peut pas importer.
    """
    return _poser_dossier_vide(coffre, coffre / "_MAINTENANCE" / "courrier")


def _poser_dossier_vide(coffre: Path, dossier: Path) -> list[str]:
    """Crée un dossier vide que le contrat donne pour posé, sans rien écraser."""
    if dossier.is_dir() or sous_un_lien(coffre, dossier) is not None:
        return []
    try:
        dossier.mkdir(parents=True, exist_ok=True)
    except OSError as echec:
        return ["non créé : %s/ (%s)."
                % (dossier.relative_to(coffre).as_posix(),
                   echec.strerror or echec)]
    return []


# ------------------------------------------------------------ YAML minimal

# ------------------------------------------------------------------ modules

def dossier_modules(racine: Path = RACINE_DEFAUT) -> Path:
    return racine / "IA" / "system" / "modules"


def normaliser_requiert(valeur) -> list[str]:
    """Normalise `requiert` en liste de chaînes, sans jamais lever.

    Le frontmatter accepte deux écritures : liste à tirets (`requiert:\\n  - noyau`,
    → ``list``) ou scalaire en ligne (`requiert: noyau`, → ``str``). Une valeur
    inattendue (`requiert: true`, entier, ``None``) donne ``[]`` plutôt qu'un
    ``TypeError`` ou une liste de caractères.
    """
    if isinstance(valeur, str):
        return [valeur]
    if not isinstance(valeur, (list, tuple)):
        return []
    return [v for v in valeur if isinstance(v, str)]


def lire_modules(racine: Path = RACINE_DEFAUT) -> list[dict]:
    """Les modules du catalogue, triés : le noyau d'abord, puis par nom."""
    dossier = dossier_modules(racine)
    if not dossier.is_dir():
        return []

    modules = []
    for chemin in sorted(dossier.glob("*.md")):
        fm = lire_frontmatter(chemin)
        if fm and fm.get("kind") == "module":
            fm["_fichier"] = chemin.name
            # Normalisé à la source (T1.6-N2) : `requiert: noyau` en scalaire
            # itérerait ses caractères dans resoudre_dependances ; toutes les
            # lectrices de lire_modules reçoivent une liste de chaînes.
            fm["requiert"] = normaliser_requiert(fm.get("requiert"))
            fm.setdefault("sondes", [])
            modules.append(fm)

    return sorted(modules, key=lambda m: (not m.get("essentiel"), m["name"]))


def essentiels(modules: list[dict]) -> set[str]:
    return {m["name"] for m in modules if m.get("essentiel")}


def resoudre_dependances(modules: list[dict], retenus) -> set[str]:
    """Ferme la sélection sur `requiert`, et y ajoute toujours les essentiels.

    Un module retenu dont une dépendance manque produirait un coffre qui
    référence des fichiers absents. Plutôt que de refuser, on complète : c'est
    ce que « requiert » veut dire.
    """
    par_nom = {m["name"]: m for m in modules}
    resolu = set(retenus) | essentiels(modules)

    change = True
    while change:
        change = False
        for nom in list(resolu):
            for besoin in par_nom.get(nom, {}).get("requiert", []):
                if besoin not in resolu and besoin in par_nom:
                    resolu.add(besoin)
                    change = True

    return resolu


# ------------------------------------------------------------- appartenance

def appartenance(racine: Path = RACINE_DEFAUT) -> dict[tuple[str, str], str]:
    """(genre, nom) → module déclaré, pour tout le catalogue."""
    carte = {}
    for genre, sous in GENRES:
        for fm in collecter(racine / sous, genre):
            if fm.get("module"):
                carte[(genre, fm["name"])] = fm["module"]
    return carte


def fichiers_du_module(racine: Path, nom_module: str) -> list[Path]:
    """Tous les fichiers déclaratifs d'un module, chemins relatifs à la racine.

    Pour un skill en forme dossier, c'est le dossier entier qui appartient au
    module : `references/`, `scripts/` et `assets/` ne se séparent pas de leur
    point d'entrée.
    """
    trouves = []
    for _genre, sous in GENRES:
        dossier = racine / sous
        for chemin in fichiers_declaratifs(dossier):
            fm = lire_frontmatter(chemin)
            if not fm or fm.get("module") != nom_module:
                continue
            # forme dossier : le dossier entier, pas seulement le point d'entrée
            cible = chemin.parent if chemin.parent != dossier else chemin
            trouves.append(cible.relative_to(racine))
    return sorted(set(trouves))


# -------------------------------------------------------------------- profil

def chemin_profil(racine: Path = RACINE_DEFAUT) -> Path:
    return racine / NOM_PROFIL


def lire_profil(racine: Path = RACINE_DEFAUT) -> dict | None:
    """Le profil d'installation, ou None s'il n'y en a pas.

    Pas de profil = catalogue complet. C'est l'état du dépôt de distribution,
    et l'état sous lequel la CI vérifie le coffre.
    """
    chemin = chemin_profil(racine)
    if not chemin.is_file():
        return None
    profil = lire_yaml_simple(chemin.read_text(encoding="utf-8"))
    profil.setdefault("modules", [])
    return profil


def modules_inconnus(modules: list[dict], retenus) -> set[str]:
    """Les noms cités qui ne sont pas au catalogue."""
    return set(retenus) - {m["name"] for m in modules if m.get("name")}


def signaler_modules_inconnus(modules: list[dict], retenus,
                              source: str = NOM_PROFIL) -> set[str]:
    """Signale sur stderr les noms cités absents du catalogue (§13).

    Un nom inconnu ne désigne rien : la sélection reste ce qu'elle est, et ce
    n'est pas une erreur — un profil peut citer un module qu'une version
    ultérieure apportera. Mais faute de ce signal, un profil fautif reste
    muet, et rien ne dit pourquoi le coffre installé est plus maigre que
    prévu. Le catalogue connu est rappelé pour qu'on puisse corriger sans
    relire l'index.
    """
    inconnus = modules_inconnus(modules, retenus)
    if inconnus:
        connus = sorted(m["name"] for m in modules if m.get("name"))
        print("Modules inconnus dans %s : %s — sans effet (catalogue : %s)"
              % (source, ", ".join(sorted(inconnus)), ", ".join(connus)),
              file=sys.stderr)
    return inconnus


def modules_actifs(racine: Path = RACINE_DEFAUT) -> set[str] | None:
    """Les modules retenus, ou None quand tout l'est (absence de profil)."""
    profil = lire_profil(racine)
    if profil is None:
        return None
    modules = lire_modules(racine)
    signaler_modules_inconnus(modules, profil.get("modules", []))
    return resoudre_dependances(modules, profil.get("modules", []))


def ecrire_profil(racine: Path, actifs, systeme: dict, mode: str,
                  coffre_parent: str | None = None,
                  coffre_distant: str | None = None) -> Path:
    """Écrit `obsia.local.yml`. Non versionné : il décrit cette machine-ci.

    `coffre_distant`, quand il est déjà déclaré, est repris tel quel : le
    réinstaller ne doit pas l'effacer (§7.1)."""
    modules = lire_modules(racine)
    ordre = [m["name"] for m in modules if m["name"] in actifs]

    L = [
        "# obsia.local.yml — profil d'installation OBSIA.",
        "#",
        "# Écrit par scripts/installer.py, relisible et modifiable à la main.",
        "# NON VERSIONNÉ : il décrit cette machine, pas le coffre (§13).",
        "# Le rejouer après modification : python3 scripts/installer.py --rejouer",
        "",
        "schema: %d" % SCHEMA,
        "mode: %s" % mode,
    ]
    if coffre_parent:
        L.append("coffre_parent: %s" % coffre_parent)
    machine = nom_machine()
    if machine:
        # L'écrivain du dépôt de données du coffre (§7.1). L'installeur l'écrit
        # ici, sur la machine concernée et hors de tout dépôt versionné : c'est
        # ce qui autorise son pre-commit, et rien d'autre.
        L.append("ecrivain: %s" % machine)
    L += [""]
    if coffre_distant:
        L.append("coffre_distant: %s" % coffre_distant)
    else:
        L += [
            "# Décommenter pour faire pousser le dépôt de données du coffre vers un",
            "# distant (§7.1) ; l'installeur l'enregistre alors comme `origin`, et ne",
            "# pousse jamais lui-même.",
            "# coffre_distant: ssh://nas/volume/coffre.git",
        ]
    for cle in ("distribution", "gestionnaire_paquets", "conteneurs", "init"):
        if systeme.get(cle):
            L.append("%s: %s" % (cle, systeme[cle]))
    L += ["", "modules:"]
    L += ["  - %s" % nom for nom in ordre]
    L.append("")

    chemin = chemin_profil(racine)
    chemin.write_text("\n".join(L), encoding="utf-8")
    return chemin


# -------------------------------------------------------------------- sondes

def _os_release() -> dict:
    donnees = {}
    chemin = Path("/etc/os-release")
    if not chemin.is_file():
        return donnees
    for ligne in chemin.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in ligne:
            cle, _, valeur = ligne.partition("=")
            donnees[cle.strip()] = valeur.strip().strip("\"'")
    return donnees


def evaluer_sonde(sonde: str, racine: Path) -> bool:
    """Évalue une sonde déclarative. Ne lit que le système, n'écrit jamais.

    Quatre formes, et pas une de plus — une sonde qui exécuterait du code
    arbitraire ferait d'un fichier du catalogue un vecteur d'exécution :

        commande:<nom>      le binaire est dans le PATH
        fichier:<chemin>    le chemin existe (`~` développé)
        distribution:<id>   ID ou ID_LIKE de /etc/os-release
        parent:<nom>        le dossier existe à côté du dépôt (coffre parent)

    Aucune n'ouvre le réseau : l'installeur ne doit rien émettre.
    """
    genre, _, valeur = sonde.partition(":")
    valeur = valeur.strip()

    if genre == "commande":
        return shutil.which(valeur) is not None
    if genre == "fichier":
        return Path(valeur).expanduser().exists()
    if genre == "distribution":
        rel = _os_release()
        ids = [rel.get("ID", "")] + rel.get("ID_LIKE", "").split()
        return valeur in [i for i in ids if i]
    if genre == "parent":
        return (racine.parent / valeur).exists()

    return False


def sonder(module: dict, racine: Path) -> bool | None:
    """True / False si le module a des sondes, None s'il n'en déclare aucune.

    None n'est pas « non » : c'est « la machine ne peut pas répondre ». La
    distinction compte, parce que l'installeur propose un défaut différent
    dans les deux cas.
    """
    sondes = module.get("sondes") or []
    if not sondes:
        return None
    return any(evaluer_sonde(s, racine) for s in sondes)


GESTIONNAIRES = (("pacman", "pacman"), ("apt", "apt"), ("dnf", "dnf"),
                 ("zypper", "zypper"), ("apk", "apk"), ("emerge", "portage"))

#: Ce qui trahit un coffre — un coffre de travail, ou la cible d'une publication.
#: Source **unique** : `publier.py` et `verifier_coffre.py` l'importent, si bien
#: qu'un marqueur oublié ici ne l'est plus nulle part. Chaque zone y figure sous
#: ses générations successives — `…` (canonique), `0-…` (depuis la bascule, §7.1)
#: et `-…` (pour les coffres qui ne l'ont pas finie) ; `MEMOIRES` n'a pas de forme
#: à tiret : avant la bascule, la mémoire vivait dans `mémoire/` du dépôt. Les
#: anciens noms disparaissent à la fin du chantier `renommage-dossiers`.
#: `.obsidian` et `_MAINTENANCE` sont l'entourage du coffre, `Mon coffre` en est
#: le nom d'écriture (§7.1).
MARQUEURS_COFFRE = (".obsidian", "_MAINTENANCE", "Mon coffre",
                    "SAVOIRS", "EN-VRAC", "DOCUMENTS", "PROJETS",
                    "MEMOIRES", "PERSONNELS",
                    "0-SAVOIRS", "0-EN-VRAC", "0-DOCUMENTS", "0-PROJETS",
                    "0-MEMOIRES", "0-PERSONNELS",
                    "-SAVOIRS", "-EN-VRAC", "-DOCUMENTS", "-PROJETS",
                    "-PERSONNELS")

#: Les marqueurs assez forts pour qu'un **seul** d'entre eux trahisse un coffre.
MARQUEURS_FORTS = (".obsidian", "_MAINTENANCE", "Mon coffre")

#: Les noms de zone **canoniques** — trop ordinaires pour qu'un seul suffise.
NOMS_DE_ZONE = frozenset(("SAVOIRS", "EN-VRAC", "DOCUMENTS", "PROJETS",
                          "MEMOIRES", "PERSONNELS"))

def porte_les_marques_de_coffre(chemin: Path) -> bool:
    """Vrai si `chemin` est assez marqué pour être un coffre (§7.1).

    Un marqueur fort (`.obsidian/`, `_MAINTENANCE/`, `Mon coffre/`) ou un ancien
    nom (`0-…`, `-…`) suffit : il est propre à OBSIA, un dossier ordinaire n'en
    porte pas. Les noms canoniques (`PROJETS/`, `SAVOIRS/`…) sont trop banals
    pour qu'un seul prouve un coffre — il en faut alors **deux** zones distinctes.
    """
    if not chemin.is_dir():
        return False
    try:
        noms = set(os.listdir(chemin))
    except OSError:
        return False
    marques = noms & set(MARQUEURS_COFFRE)
    if not marques:
        return False
    if marques & set(MARQUEURS_FORTS):
        return True
    if any(m.startswith(("0-", "-")) for m in marques):
        return True
    return len(marques & NOMS_DE_ZONE) >= 2


def porte_du_contenu(dossier: Path) -> bool:
    """Vrai si `dossier` porte autre chose que des fichiers système.

    Un dossier « vide » peut garder un `.DS_Store` (macOS), un `Thumbs.db` ou
    un `desktop.ini` (Windows) posé par l'explorateur : le compter vivant
    masquerait la génération suivante (`MEMOIRES/` vide au profit de
    `0-MEMOIRES/` vivant, par exemple). On ignore les entrées invisibles
    (`.*`) et ces deux-là.
    """
    for entree in dossier.iterdir():
        if entree.name.startswith(".") or entree.name in ("Thumbs.db", "desktop.ini"):
            continue
        return True
    return False


def detecter_systeme(racine: Path = RACINE_DEFAUT) -> dict:
    """Ce que la machine dit d'elle-même. Lecture seule, sans réseau."""
    rel = _os_release()
    systeme = {
        "distribution": rel.get("ID") or "inconnue",
        "nom_distribution": rel.get("PRETTY_NAME") or rel.get("NAME") or "inconnue",
        "gestionnaire_paquets": next(
            (nom for binaire, nom in GESTIONNAIRES if shutil.which(binaire)), ""),
        "conteneurs": next(
            (b for b in ("docker", "podman") if shutil.which(b)), ""),
        "init": "systemd" if Path("/run/systemd/system").is_dir() else "",
        "coffre_parent": "",
    }

    parent = racine.parent
    if porte_les_marques_de_coffre(parent):
        systeme["coffre_parent"] = parent.name

    return systeme
