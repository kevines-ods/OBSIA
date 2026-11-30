"""publication_automatique : la publication hebdomadaire sans modèle.

Prouve, sans réseau ni dépôt réel (les appels sont remplacés) :
- liste des noms interdits absente → arrêt, rien lancé ;
- aperçu non propre (trouvaille, avertissement, refus) → arrêt **avant**
  toute écriture : `--appliquer` n'est jamais lancé ;
- aperçu propre sans `--appliquer` → épreuve, rien écrit ;
- aperçu propre avec `--appliquer` → écriture, poussée sur une branche
  `publication/…`, texte de PR relu par `--controler-texte`, PR ouverte ;
- rien à publier → ni poussée ni PR ;
- le worktree de publication ne vit ni dans le coffre ni sous /tmp.
"""
import os
import sys
import tempfile
import types
import unittest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "scripts"))
import publication_automatique as pa  # noqa: E402

def simuler(apercu_code=0, apercu_sortie="Fichiers publiés : 3\nAucune trouvaille sur 3 fichier(s)",
            ecrit_sortie="Écrit", liste=True, appliquer=True, worktrees=None, gh_echoue=False):
    appels = []

    def lancer(argv, cwd=None, entree=None, ok=(0,), etape="commande"):
        appels.append((list(argv), entree))
        if gh_echoue and argv[:2] == ["gh", "pr"]:
            raise pa.Panne(etape, "gh : authentification")
        sortie, code = "", 0
        if argv[-2:] == ["--cible", argv[-1]] and "publier.py" in " ".join(argv):
            sortie, code = apercu_sortie, apercu_code
        elif "--appliquer" in argv:
            sortie = ecrit_sortie
        elif argv[:2] == ["gh", "pr"]:
            sortie = "https://exemple.invalid/pr/1"
        elif "rev-parse" in argv:
            sortie = "abc1234"
        return types.SimpleNamespace(returncode=code, stdout=sortie, stderr="")

    dossier = tempfile.mkdtemp(dir=os.path.expanduser("~"), prefix="obsia-wt-essai-")
    liste_nom = os.path.join(dossier, "noms")
    if liste:
        open(liste_nom, "w").write("nom\n")
    pa.LISTE_NOMS, pa.lancer = liste_nom, lancer
    os.environ["OBSIA_WORKTREES"] = worktrees or os.path.join(dossier, "wt")
    try:
        resultat = pa.publier("/depot", "/cible", "proprio/public", appliquer)
    except pa.Arret as exc:
        resultat = "ARRÊT " + str(exc)
    except pa.Panne as exc:
        resultat = "PANNE " + exc.etape
    import shutil
    shutil.rmtree(dossier, ignore_errors=True)
    return resultat, appels


def rang(appels, mot):
    return next((i for i, (a, _) in enumerate(appels) if mot in " ".join(a)), -1)


def a_lance(appels, mot):
    return any(mot in " ".join(a) for a, _ in appels)



class PublicationAutomatique(unittest.TestCase):
    def test_sans_liste_arret_rien_lance(self):
        r, appels = simuler(liste=False)
        self.assertTrue(r.startswith("ARRÊT"), r)
        self.assertEqual(appels, [])

    def test_apercu_non_propre_arret_avant_ecriture(self):
        for code, sortie in ((1, "1 trouvaille(s) bloquante(s)"),
                             (0, "0 trouvaille(s) bloquante(s), 1 avertissement(s)"),
                             (1, "la cible est la source")):
            r, appels = simuler(apercu_code=code, apercu_sortie=sortie)
            self.assertTrue(r.startswith("ARRÊT"), r)
            self.assertFalse(a_lance(appels, "--appliquer"))

    def test_epreuve_sans_appliquer(self):
        r, appels = simuler(appliquer=False)
        self.assertIn("épreuve", r)
        self.assertFalse(a_lance(appels, "--appliquer"))

    def test_apercu_propre_publie_par_branche_et_pr(self):
        r, appels = simuler()
        pousse = [a for a, _ in appels if "push" in a]
        self.assertTrue(a_lance(appels, "--appliquer"))
        self.assertIn("refs/heads/publication/", pousse[0][-1])
        self.assertTrue(r.endswith("/pr/1"), r)
        controle = [e for a, e in appels if "--controler-texte" in a]
        self.assertTrue(controle and controle[0].startswith("Publication du"))

    def test_rien_a_publier(self):
        r, appels = simuler(ecrit_sortie="Aucun changement — le public était déjà à jour.")
        self.assertIn("rien à publier", r)
        self.assertFalse(a_lance(appels, "push"))
        self.assertFalse(a_lance(appels, "gh pr"))

    def test_worktree_hors_coffre_et_tmp(self):
        _, appels = simuler()
        ajout = [a for a, _ in appels if a[3:5] == ["worktree", "add"]][0]
        chemin = next(m for m in ajout if "obsia-publication-" in m)
        self.assertTrue(chemin.startswith(os.path.expanduser("~")))
        self.assertFalse(chemin.startswith("/tmp"))


class RelectureDe293(unittest.TestCase):
    def test_liste_non_lue_par_publier_arret(self):
        r, appels = simuler(apercu_sortie="Liste locale des noms interdits absente ou vide\n"
                                          "Aucune trouvaille sur 3 fichier(s)")
        self.assertTrue(r.startswith("ARRÊT"), r)
        self.assertFalse(a_lance(appels, "--appliquer"))

    def test_code_non_nul_meme_avec_aucune_trouvaille(self):
        r, appels = simuler(apercu_code=1)
        self.assertTrue(r.startswith("ARRÊT"), r)
        self.assertFalse(a_lance(appels, "--appliquer"))

    def test_worktrees_sous_tmp_arret(self):
        r, appels = simuler(worktrees="/tmp/obsia-essai")
        self.assertTrue(r.startswith("ARRÊT"), r)
        self.assertFalse(a_lance(appels, "worktree add"))

    def test_texte_controle_avant_ecriture_et_poussee(self):
        _, appels = simuler()
        texte = rang(appels, "--controler-texte")
        self.assertGreaterEqual(texte, 0)
        self.assertLess(texte, rang(appels, "--appliquer"))
        self.assertLess(texte, rang(appels, " push "))

    def test_depot_public_transmis_a_l_ecriture(self):
        _, appels = simuler()
        ecriture = next(a for a, _ in appels if "--appliquer" in a)
        self.assertIn("--depot-public", ecriture)

    def test_gh_echoue_branche_orpheline_dite(self):
        r, _ = simuler(gh_echoue=True)
        self.assertTrue(r.startswith("PANNE") and "sans PR" in r, r)

    def test_worktree_retire_apres_arret_et_panne(self):
        for options in ({"apercu_code": 1}, {"gh_echoue": True}):
            _, appels = simuler(**options)
            self.assertTrue(a_lance(appels, "worktree remove"), options)

    def test_notification_sans_chemin(self):
        envoyes = []
        pa.notifier = lambda titre, texte: envoyes.append(texte)
        try:
            raise pa.Panne("mise à jour du dépôt privé", "git -C /home/qui/depot… : code 1")
        except pa.Panne as exc:
            pa.notifier("panne", f"étape : {exc.etape}")
        self.assertTrue(envoyes and "/home" not in envoyes[0])


if __name__ == "__main__":
    unittest.main()
