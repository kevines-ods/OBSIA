#!/usr/bin/env python3
"""Publication hebdomadaire, sans modèle — la procédure de `publier.py`, enchaînée.

La tâche de publication passait par un agent ; or tous les garde-fous vivent
dans `publier.py` (refus, contrôle de fuite), et le seul jugement de l'agent
était de lire si l'aperçu était propre. Ce script le lit lui-même et enchaîne
les étapes de `IA/system/installation-et-publication.md` :

1. met à jour le dépôt privé et publie depuis un **worktree détaché** sur sa
   branche par défaut distante — jamais l'arbre principal, jamais `/tmp` ;
2. exige la liste locale des noms interdits, sans jamais l'afficher ;
3. lance l'**aperçu** ; s'il signale la moindre trouvaille ou le moindre
   avertissement, **il s'arrête sans rien écrire** et le dit ;
4. sinon `--appliquer --commit`, pousse sur `publication/AAAA-MM-JJ` et ouvre
   une pull request dont le texte est d'abord relu par `--controler-texte`.

La fusion reste un geste humain : c'est la fenêtre de validation. Le résultat
part, si `OBSIA_NTFY_URL` est posée, en une notification sans détail de
fichier. Sans `--appliquer`, il s'arrête après l'aperçu (épreuve).

Codes : 0 publié ou rien à publier ; 2 arrêt voulu (aperçu non propre,
liste absente) ; 1 panne.
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
import urllib.request

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: La liste que `publier.py` lit — même variable, même défaut (relecture #293).
LISTE_NOMS = os.path.expanduser(os.environ.get("OBSIA_NOMS_INTERDITS", "~/.config/obsia/noms-interdits"))


class Arret(Exception):
    """Un arrêt voulu : la procédure refuse d'aller plus loin."""


class Panne(Exception):
    """Une étape qui échoue. `etape` part en notification (jamais de chemin,
    jamais d'argument, relecture #293) ; `detail` reste dans la sortie locale."""

    def __init__(self, etape: str, detail: str):
        super().__init__(etape)
        self.etape, self.detail = etape, detail


def lancer(argv, cwd=None, entree=None, ok=(0,), etape="commande"):
    res = subprocess.run(argv, cwd=cwd, input=entree, capture_output=True, text=True)
    if res.returncode not in ok:
        raise Panne(etape, f"{' '.join(argv[:3])}… : code {res.returncode}\n"
                    + (res.stderr or res.stdout)[-800:])
    return res


def notifier(titre: str, texte: str) -> None:
    url = os.environ.get("OBSIA_NTFY_URL", "")
    if not url:
        return
    try:
        demande = urllib.request.Request(url, data=texte.encode("utf-8"), method="POST",
                                         headers={"Title": titre.encode("utf-8").decode("latin-1", "replace")})
        urllib.request.urlopen(demande, timeout=10).close()
    except Exception:  # noqa: BLE001 — URL mal formée comprise
        pass  # la notification ne fait jamais échouer la publication


def texte_de_pr(source_court: str, publies: str) -> tuple[str, str]:
    date = datetime.date.today().isoformat()
    titre = f"Publication du {date}"
    corps = (f"## Publication du {date}\n\n"
             f"Synchronisation du dépôt public depuis le dépôt privé (`{source_court}`), "
             "faite par la tâche hebdomadaire, sans modèle.\n\n"
             f"- {publies}\n"
             "- Contrôle de fuite : aucune trouvaille ; cohérence du coffre exporté : vérifiée.\n\n"
             "La fusion reste à faire après vérification verte.\n")
    return titre, corps


def publier(depot: str, cible: str, depot_public: str, appliquer: bool) -> str:
    if not (os.path.isfile(LISTE_NOMS) and os.path.getsize(LISTE_NOMS) > 0):
        raise Arret("la liste locale des noms interdits manque ou est vide")
    lancer(["git", "-C", depot, "fetch", "-q", "origin"], etape="mise à jour du dépôt privé")
    lancer(["git", "-C", cible, "fetch", "-q", "origin"], etape="mise à jour du clone public")
    lancer(["git", "-C", cible, "checkout", "-q", "--detach", "origin/main"], etape="mise à jour du clone public")
    # Le dossier des worktrees de la machine (`travail-en-parallele.md`),
    # jamais le coffre, jamais `/tmp`.
    racine = os.path.realpath(os.path.expanduser(os.environ.get("OBSIA_WORKTREES", "~/obsia-worktrees")))
    if racine == "/tmp" or racine.startswith("/tmp/"):
        raise Arret("le dossier des worktrees ne peut pas être sous /tmp")
    arbre = os.path.join(racine, f"obsia-publication-{datetime.date.today().isoformat()}")
    os.makedirs(racine, exist_ok=True)
    if os.path.exists(arbre):
        lancer(["git", "-C", depot, "worktree", "remove", "--force", arbre], ok=(0, 128))
    lancer(["git", "-C", depot, "worktree", "add", "-q", "--detach", arbre, "origin/main"],
           etape="worktree de publication")
    try:
        publier_py = [sys.executable, os.path.join(arbre, "scripts", "publier.py"), "--cible", cible]
        apercu = lancer(publier_py, cwd=arbre, ok=(0, 1), etape="aperçu")
        sortie = apercu.stdout + apercu.stderr
        # Propre = code 0, « Aucune trouvaille », et une liste de noms
        # réellement lue (relecture #293 : une liste de commentaires ou de
        # noms trop courts laissait passer « Aucune trouvaille »).
        if (apercu.returncode != 0 or "Aucune trouvaille sur" not in sortie
                or "absente ou vide" in sortie):
            raise Arret("l'aperçu n'est pas propre (trouvaille, avertissement, refus ou liste "
                        "des noms non lue) — rien n'est écrit ; relancer l'aperçu à la main")
        publies = next((l.strip() for l in sortie.splitlines() if "Fichiers publiés" in l),
                       "fichiers publiés : voir l'aperçu")
        if not appliquer:
            return f"aperçu propre ({publies}) — épreuve, rien écrit"
        source = lancer(["git", "-C", arbre, "rev-parse", "--short", "HEAD"], etape="aperçu").stdout.strip()
        titre, corps = texte_de_pr(source, publies)
        # Le texte de la PR se relit **avant** toute écriture et toute
        # poussée (relecture #293) : un refus ne laisse rien derrière lui.
        lancer(publier_py[:2] + ["--controler-texte"], cwd=arbre, entree=f"{titre}\n{corps}",
               etape="contrôle du texte de la PR")
        ecrit = lancer(publier_py + ["--appliquer", "--commit", "--depot-public", depot_public],
                       cwd=arbre, etape="écriture")
        if "Aucun changement" in ecrit.stdout:
            return "rien à publier : le public était déjà à jour"
        branche = f"publication/{datetime.date.today().isoformat()}"
        lancer(["git", "-C", cible, "push", "-q", "origin", f"HEAD:refs/heads/{branche}"],
               etape="poussée de la branche de publication")
        try:
            pr = lancer(["gh", "pr", "create", "-R", depot_public, "--base", "main",
                         "--head", branche, "--title", titre, "--body", corps],
                        etape="ouverture de la PR")
        except Panne as exc:
            raise Panne(f"ouverture de la PR — la branche {branche} est poussée sans PR : "
                        "ouvrir la PR à la main, ou supprimer la branche avant de relancer",
                        exc.detail) from exc
        return pr.stdout.strip().splitlines()[-1]
    finally:
        lancer(["git", "-C", depot, "worktree", "remove", "--force", arbre], ok=(0, 128))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--depot", default=ICI, help="clone du dépôt privé (défaut : celui-ci)")
    ap.add_argument("--cible", required=True, help="clone local du dépôt public")
    ap.add_argument("--depot-public", required=True, help="PROPRIÉTAIRE/NOM du dépôt public")
    ap.add_argument("--appliquer", action="store_true", help="publier ; sans lui, aperçu seulement")
    args = ap.parse_args()
    try:
        resultat = publier(os.path.abspath(args.depot), os.path.abspath(args.cible),
                           args.depot_public, args.appliquer)
    except Arret as exc:
        print(f"Arrêt : {exc}.")
        notifier("OBSIA — publication arrêtée", str(exc))
        return 2
    except Panne as exc:
        print(f"Panne à l'étape « {exc.etape} » :\n{exc.detail}")
        notifier("OBSIA — publication en panne", f"étape : {exc.etape}")
        return 1
    except OSError as exc:
        print(f"Panne : {exc}")
        notifier("OBSIA — publication en panne", "erreur du système (voir le journal local)")
        return 1
    print(resultat)
    notifier("OBSIA — publication", resultat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
