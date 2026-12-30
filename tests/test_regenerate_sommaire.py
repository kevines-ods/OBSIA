"""Le générateur de sommaires lit une note sans prendre son frontmatter pour du texte."""

import contextlib
import io
import os
import signal
import sys
import tempfile
import unittest
from unittest import mock
import unittest.mock
from pathlib import Path

sys.dont_write_bytecode = True          # ne pas semer de __pycache__ dans le dépôt
SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))        # `scripts/` n'est pas un paquet
CONVENTION = (Path(__file__).resolve().parent.parent
              / "IA" / "skills" / "traitement-des-notes" / "scripts")
sys.path.insert(0, str(CONVENTION))     # ni le dossier d'un skill

import regenerate_sommaire as RS                    # noqa: E402
import appliquer_convention_parent as AC            # noqa: E402


class TestFrontmatter(unittest.TestCase):
    def lire(self, texte):
        with tempfile.TemporaryDirectory() as d:
            chemin = Path(d) / "2026-10-02-projet-sujet.md"
            chemin.write_text(texte, encoding="utf-8")
            with unittest.mock.patch.object(RS, "COFFRE", d):
                return RS.lire_note(str(chemin))

    def test_le_frontmatter_n_entre_pas_dans_le_resume(self):
        note = self.lire("---\nagent: assistant\nprojet: projet\nstatut: clos\n---\n\n"
                         "# Titre\n\nLe vrai chapeau de la note, en prose.\n")
        self.assertNotIn("agent:", note["resume"])
        self.assertIn("vrai chapeau", note["resume"])

    def test_le_statut_du_frontmatter_fait_foi(self):
        note = self.lire("---\nagent: assistant\nprojet: projet\nstatut: clos\n---\n\n"
                         "# Titre\n\n## Statut\n🟡 En attente — piste ouverte.\n")
        self.assertEqual(note["statut"], "clos")

    def test_sans_frontmatter_le_statut_du_corps_reste_lu(self):
        note = self.lire("# Titre\n\nChapeau.\n\n## Statut\n🟢 Livré et fusionné.\n")
        self.assertIn("Livré", note["statut"])


class TestZonesDEcriture(unittest.TestCase):
    """Où les sommaires se sèment — et surtout où ils ne se sèment pas (§2)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.racine = base / "OBSIA"
        self.coffre = base
        self.racine.mkdir()
        self._avant = (RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE)
        self.addCleanup(self._restaurer)
        RS.RACINE = str(self.racine)
        RS.COFFRE = str(self.coffre)
        RS.ANCIENNE_MEMOIRE = str(self.racine / "mémoire")

    def _restaurer(self):
        RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE = self._avant

    def dossier(self, relatif):
        chemin = self.coffre / relatif
        chemin.mkdir(parents=True, exist_ok=True)
        return chemin

    def test_les_projets_et_les_chantiers_geles_portent_des_sommaires(self):
        self.dossier("PROJETS")
        self.dossier("MEMOIRES")
        self.assertEqual([str(self.coffre / "MEMOIRES"), str(self.coffre / "PROJETS")],
                         RS.racines_de_memoire())

    def test_les_autres_zones_n_en_portent_pas(self):
        for nom in ("SAVOIRS", "DOCUMENTS", "PERSONNELS", "EN-VRAC",
                    "-PROJETS", "-SAVOIRS", "-EN-VRAC", "0-MAINTENANCE"):
            self.dossier(nom)
        self.assertEqual([], RS.racines_de_memoire())

    def test_l_ancienne_memoire_du_produit_est_encore_servie(self):
        """Tant que la bascule dure, ses sommaires existent là (§11)."""
        (self.racine / "mémoire" / "projets").mkdir(parents=True)
        self.assertEqual([str(self.racine / "mémoire")], RS.racines_de_memoire())

    def test_sans_coffre_ni_ancienne_memoire_il_n_y_a_rien_a_resumer(self):
        self.assertEqual([], RS.racines_de_memoire())

    def test_l_ancienne_memoire_du_coffre_parent_n_est_pas_servie(self):
        """`-PROJETS` n'a jamais porté de sommaire : la bascule n'en sème pas."""
        self.dossier("-PROJETS/obsia/allegement")
        self.assertEqual([], RS.racines_de_memoire())

    def test_le_code_d_un_projet_ne_recoit_pas_de_sommaire(self):
        """Le `code/` d'un projet est un dépôt Git distinct (§7.3) : hors mémoire."""
        projet = self.dossier("PROJETS/monprojet")
        (projet / "2026-10-01-monprojet-note.md").write_text(
            "# Note\n\nLe chapeau du projet.\n", encoding="utf-8")
        code = projet / "code"
        (code / ".git").mkdir(parents=True)
        (code / "README.md").write_text("# Code\n\nUn dépôt.\n", encoding="utf-8")

        RS.main([])

        sommaire = (projet / "sommaire.md").read_text(encoding="utf-8")
        self.assertNotIn("code/", sommaire)          # ni sommaire, ni mention
        self.assertFalse((code / "sommaire.md").exists())

    def test_un_depot_git_imbrique_ne_recoit_pas_de_sommaire(self):
        """Tout dossier portant un `.git` (dossier ou fichier) est hors mémoire."""
        gel = self.dossier("MEMOIRES/assistant")
        (gel / "2026-10-01-assistant-note.md").write_text(
            "# Note\n\nLe chapeau du chantier.\n", encoding="utf-8")
        imbrique = gel / "outil"
        (imbrique / ".git").mkdir(parents=True)
        (imbrique / "note.md").write_text("# Note\n\nDans le dépôt.\n", encoding="utf-8")
        fichier = gel / "sous-module"                # `.git` en fichier : worktree
        fichier.mkdir()
        (fichier / ".git").write_text("gitdir: ailleurs\n", encoding="utf-8")
        (fichier / "note.md").write_text("# Note\n\nAussi dans un dépôt.\n", encoding="utf-8")

        RS.main([])

        self.assertTrue((gel / "sommaire.md").is_file())
        self.assertFalse((imbrique / "sommaire.md").exists())
        self.assertFalse((fichier / "sommaire.md").exists())

    def test_la_racine_du_parcours_n_est_jamais_filtree(self):
        """Une racine de mémoire est résumée même si elle porte un `.git`.

        La règle du dépôt imbriqué s'arrête aux dossiers **rencontrés sous** une
        racine : on résume toujours le dossier par lequel on entre — sans quoi
        le coffre, qui est lui-même un dépôt, n'aurait aucun sommaire.
        """
        memoire = self.dossier("MEMOIRES")
        (memoire / ".git").write_text("gitdir: ailleurs\n", encoding="utf-8")
        (memoire / "2026-10-02-agent-note.md").write_text(
            "# Note\n\nLe chapeau de la note.\n", encoding="utf-8")

        RS.main([])

        self.assertTrue((memoire / "sommaire.md").is_file())


class TestLigneDeCommande(unittest.TestCase):
    """`--help` affiche l'usage et n'écrit rien — l'incident du 2026-10-12.

    Le script lisait `sys.argv` à la main : `--help` passait pour une option
    inconnue, était ignoré en silence, et la commande régénérait **tout** le
    coffre, écrasant le travail non commité. Ces tests figent le contraire.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.racine = base / "OBSIA"
        self.coffre = base
        self.racine.mkdir()
        self._avant = (RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE)
        self.addCleanup(self._restaurer)
        RS.RACINE = str(self.racine)
        RS.COFFRE = str(self.coffre)
        RS.ANCIENNE_MEMOIRE = str(self.racine / "mémoire")
        gel = self.coffre / "MEMOIRES" / "assistant"
        gel.mkdir(parents=True)
        (gel / "2026-10-01-assistant-note.md").write_text(
            "# Note\n\nLe chapeau du chantier.\n", encoding="utf-8")
        # Un sommaire volontairement faux : s'il est réécrit, c'est que le
        # script a bel et bien tourné au lieu de rendre la main.
        self.sommaire = gel / "sommaire.md"
        self.sommaire.write_text("À RAFRAÎCHIR\n", encoding="utf-8")

    def _restaurer(self):
        RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE = self._avant

    def executer(self, argv):
        """Lance `main(argv)` et rend `(code, sortie, erreurs)`.

        `argparse` rend la main par `SystemExit` (0 pour `--help`, 2 pour un
        argument refusé) ; un lancement normal retourne un entier.
        """
        sortie, erreurs = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreurs):
            try:
                code = RS.main(argv)
            except SystemExit as sortie_forcee:
                code = sortie_forcee.code
        return code, sortie.getvalue(), erreurs.getvalue()

    def test_help_affiche_l_usage_et_ne_touche_aucun_fichier(self):
        code, sortie, _ = self.executer(["--help"])
        self.assertEqual(0, code)
        self.assertIn("usage", sortie.lower())
        self.assertEqual("À RAFRAÎCHIR\n", self.sommaire.read_text(encoding="utf-8"))

    def test_h_court_affiche_l_usage_et_ne_touche_aucun_fichier(self):
        code, sortie, _ = self.executer(["-h"])
        self.assertEqual(0, code)
        self.assertIn("usage", sortie.lower())
        self.assertEqual("À RAFRAÎCHIR\n", self.sommaire.read_text(encoding="utf-8"))

    def test_un_drapeau_inconnu_est_refuse_et_ne_touche_aucun_fichier(self):
        """Une faute de frappe ne doit plus déclencher la régénération."""
        code, _, erreurs = self.executer(["--verfier"])
        self.assertNotEqual(0, code)
        self.assertIn("--verfier", erreurs)
        self.assertEqual("À RAFRAÎCHIR\n", self.sommaire.read_text(encoding="utf-8"))

    def test_sans_option_le_sommaire_est_bien_regenere(self):
        """Témoin : le même décor, sans option, écrit — sinon rien n'est prouvé."""
        code, _, _ = self.executer([])
        self.assertEqual(0, code)
        self.assertNotEqual("À RAFRAÎCHIR\n", self.sommaire.read_text(encoding="utf-8"))


class TestExclusionsPartagees(unittest.TestCase):
    """Les deux marcheurs écartent la même chose, sans module partagé.

    `appliquer_convention_parent.py` (skill `traitement-des-notes`) et
    `regenerate_sommaire.py` appliquent la même règle : ne jamais écrire dans un
    dossier technique, ni dans un autre dépôt. Tant qu'ils ne partagent pas de
    module, ce test empêche les deux de diverger en silence.
    """

    def test_la_meme_liste_de_dossiers_hors_memoire(self):
        self.assertEqual(set(AC.DOSSIERS_HORS_MEMOIRE),
                         set(RS.DOSSIERS_HORS_MEMOIRE))

    def test_les_deux_reconnaissent_un_depot_imbrique(self):
        """Le marqueur `.git` compte en dossier (dépôt) comme en fichier."""
        for forme in ("dossier", "fichier"):
            with tempfile.TemporaryDirectory() as d:
                racine = Path(d)
                marque = racine / ".git"
                if forme == "dossier":
                    marque.mkdir()
                else:
                    marque.write_text("gitdir: ailleurs\n", encoding="utf-8")
                self.assertTrue(AC.est_depot_imbrique(racine), forme)
                self.assertTrue(RS.est_depot_imbrique(racine), forme)



class TestVerification(unittest.TestCase):
    """La forme `--verifier` : elle constate, elle n'écrit jamais.

    Elle était appelée par la CI et la fiche `obsidian-manager` sans qu'aucun
    test ne la nomme — une perte du mode aurait été prise pour un succès.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.racine = base / "OBSIA"
        self.coffre = base
        self.racine.mkdir()
        self._avant = (RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE)
        self.addCleanup(self._restaurer)
        RS.RACINE = str(self.racine)
        RS.COFFRE = str(self.coffre)
        RS.ANCIENNE_MEMOIRE = str(self.racine / "mémoire")
        gel = self.coffre / "MEMOIRES" / "assistant"
        gel.mkdir(parents=True)
        (gel / "2026-10-01-assistant-note.md").write_text(
            "# Note\n\nLe chapeau du chantier.\n", encoding="utf-8")
        self.sommaire = gel / "sommaire.md"

    def _restaurer(self):
        RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE = self._avant

    def lancer(self, argv):
        """Lance `main(argv)` en capturant sa sortie : `(code, erreurs)`."""
        erreurs = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(erreurs):
            code = RS.main(argv)
        return code, erreurs.getvalue()

    def test_verifier_signale_un_sommaire_perime_sans_le_reecrire(self):
        self.sommaire.write_text("À RAFRAÎCHIR\n", encoding="utf-8")

        code, erreurs = self.lancer(["--verifier"])

        self.assertEqual(1, code)
        self.assertIn("  - MEMOIRES/assistant/sommaire.md", erreurs)
        self.assertEqual("À RAFRAÎCHIR\n", self.sommaire.read_text(encoding="utf-8"))

    def test_verifier_ne_signale_rien_quand_tout_est_a_jour(self):
        self.assertEqual(0, self.lancer([])[0])          # écrit une première fois
        a_jour = self.sommaire.read_text(encoding="utf-8")

        code, erreurs = self.lancer(["--verifier"])

        self.assertEqual(0, code)
        # On n'exige pas un `stderr` vide : le script laisse des fichiers
        # ouverts (`open(...).read()`, lignes 133, 338 et 345), et `unittest`
        # promeut alors chaque ResourceWarning sur `stderr`. Constat à part,
        # hors du périmètre de cette PR.
        self.assertNotIn("périmé", erreurs)
        self.assertEqual(a_jour, self.sommaire.read_text(encoding="utf-8"))


class TestConflitsSyncthing(unittest.TestCase):
    """Une copie de conflit de Syncthing n'est pas une note."""

    def test_copie_de_conflit_ignoree(self):
        with tempfile.TemporaryDirectory() as d:
            for nom in ("vraie-note.md", "sommaire.md",
                        "sommaire.sync-conflict-20261007-101010-ABCDEFG.md",
                        "vraie-note.sync-conflict-20261007-101010-ABCDEFG.md"):
                Path(d, nom).write_text("x\n", encoding="utf-8")
            self.assertEqual(RS.notes_de(d), ["vraie-note.md"])


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "liens symboliques : POSIX seulement")
class TestLiensEtNotesFermees(unittest.TestCase):
    """Le script tourne sous un compte plus puissant que celui qui écrit les
    notes : un lien posé là ne doit rien lui faire lire ni écrire ailleurs."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.coffre = Path(tmp.name).resolve() / "coffre"
        self.projet = self.coffre / "PROJETS" / "essai"
        self.projet.mkdir(parents=True)
        (self.projet / "note.md").write_text("# Note\n\nUn chapeau en prose.\n", encoding="utf-8")
        self.ailleurs = self.coffre.parent / "ailleurs.md"
        self.ailleurs.write_text("# Confidentiel\n\nContenu réservé ailleurs.\n", encoding="utf-8")
        avant = (RS.RACINE, RS.COFFRE, RS.ANCIENNE_MEMOIRE)
        self.addCleanup(lambda: (setattr(RS, "RACINE", avant[0]), setattr(RS, "COFFRE", avant[1]),
                                 setattr(RS, "ANCIENNE_MEMOIRE", avant[2])))
        RS.RACINE = str(self.coffre / "OBSIA")
        RS.COFFRE = str(self.coffre)
        RS.ANCIENNE_MEMOIRE = str(self.coffre / "OBSIA" / "mémoire")

    def lancer(self, *arguments):
        sortie, erreurs = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreurs):
            code = RS.main(list(arguments))
        return code, erreurs.getvalue()

    def test_un_sommaire_lie_hors_du_coffre_n_est_pas_ecrit(self):
        avant = self.ailleurs.read_text(encoding="utf-8")
        (self.projet / "sommaire.md").symlink_to(self.ailleurs)
        code, dit = self.lancer()
        self.assertEqual(avant, self.ailleurs.read_text(encoding="utf-8"))
        self.assertEqual(1, code)
        self.assertIn("essai/sommaire.md", dit)

    def test_un_sommaire_lie_dans_le_coffre_n_est_pas_ecrit(self):
        consignes = self.coffre / "AGENTS.md"
        consignes.write_text("consignes\n", encoding="utf-8")
        (self.projet / "sommaire.md").symlink_to("../../AGENTS.md")
        self.assertEqual(1, self.lancer()[0])
        self.assertEqual("consignes\n", consignes.read_text(encoding="utf-8"))

    def test_un_lien_vers_un_fichier_absent_ne_le_cree_pas(self):
        absent = self.coffre.parent / "absent.md"
        (self.projet / "sommaire.md").symlink_to(absent)
        self.assertEqual(1, self.lancer()[0])
        self.assertFalse(absent.exists())

    def test_les_autres_sommaires_s_ecrivent_malgre_un_lien(self):
        (self.projet / "sommaire.md").symlink_to(self.ailleurs)
        self.lancer()
        self.assertTrue((self.coffre / "PROJETS" / "sommaire.md").is_file())

    def test_verifier_signale_un_sommaire_lie(self):
        self.lancer()
        vrai = self.projet / "sommaire.md"
        copie = self.coffre.parent / "copie.md"
        copie.write_text(vrai.read_text(encoding="utf-8"), encoding="utf-8")
        vrai.unlink()
        vrai.symlink_to(copie)
        self.assertEqual(1, self.lancer("--verifier")[0])

    def test_une_note_liee_n_est_pas_lue(self):
        (self.projet / "piege.md").symlink_to(self.ailleurs)
        self.assertEqual(0, self.lancer()[0])
        texte = (self.projet / "sommaire.md").read_text(encoding="utf-8")
        self.assertNotIn("Confidentiel", texte)
        self.assertNotIn("réservé ailleurs", texte)

    def test_un_lien_ecarte_se_dit_une_fois(self):
        (self.projet / "piege.md").symlink_to(self.ailleurs)
        self.assertEqual(1, self.lancer()[1].count("essai/piege.md"))

    def test_un_tube_nomme_a_la_place_du_sommaire_est_refuse(self):
        os.mkfifo(self.projet / "sommaire.md")
        # Une ouverture bloquée est réveillée par l'alarme, et le test échoue.
        def bloque(*_):
            raise AssertionError("ouverture bloquée sur un tube nommé")
        self.addCleanup(signal.signal, signal.SIGALRM, signal.signal(signal.SIGALRM, bloque))
        self.addCleanup(signal.alarm, 0)
        signal.alarm(2)
        self.assertEqual(1, self.lancer()[0])

    def test_un_dossier_lie_n_est_pas_liste(self):
        dehors = self.coffre.parent / "dossier-dehors"
        dehors.mkdir()
        (self.projet / "lien").symlink_to(dehors)
        self.assertEqual(0, self.lancer()[0])
        self.assertNotIn("lien", (self.projet / "sommaire.md").read_text(encoding="utf-8"))

    def test_un_dossier_echange_contre_un_lien_n_est_pas_suivi(self):
        """L'échange se fait entre le parcours et l'écriture."""
        dehors = self.coffre.parent / "dossier-dehors"
        dehors.mkdir()
        rendre = RS.rendre

        def echanger(dossier, cumul):
            texte = rendre(dossier, cumul)
            if dossier == str(self.projet) and not self.projet.is_symlink():
                self.projet.rename(self.coffre / "PROJETS" / "vrai")
                self.projet.symlink_to(dehors)
            return texte

        RS.rendre = echanger
        self.addCleanup(setattr, RS, "rendre", rendre)
        self.assertEqual(1, self.lancer()[0])
        self.assertEqual([], list(dehors.iterdir()))

    def test_une_note_echangee_avant_sa_lecture_n_est_pas_lue(self):
        """L'échange se fait entre la liste des notes et leur lecture."""
        note, lister = self.projet / "echangee.md", RS.notes_de
        note.write_text("# Note\n", encoding="utf-8")

        def echanger(dossier):
            notes = lister(dossier)
            if dossier == str(self.projet) and not note.is_symlink():
                note.unlink()
                note.symlink_to(self.ailleurs)
            return notes

        RS.notes_de = echanger
        self.addCleanup(setattr, RS, "notes_de", lister)
        code, dit = self.lancer()
        self.assertEqual(1, code)
        self.assertIn("echangee.md", dit)
        self.assertEqual([], list(self.coffre.rglob("sommaire.md")))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")
    def test_un_dossier_ferme_arrete_tout_avant_d_ecrire(self):
        ferme = self.projet / "ferme"
        ferme.mkdir()
        (ferme / "cachee.md").write_text("# Cachée\n", encoding="utf-8")
        self.addCleanup(ferme.chmod, 0o700)
        for mode in (0, 0o400):
            for arguments in ((), ("--verifier",)):
                with self.subTest(mode=oct(mode), arguments=arguments):
                    ferme.chmod(mode)
                    code, dit = self.lancer(*arguments)
                    ferme.chmod(0o700)
                    self.assertEqual(1, code)
                    self.assertIn("essai/ferme", dit)
                    self.assertEqual([], list(self.coffre.rglob("sommaire.md")))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")
    def test_un_dossier_ferme_en_cours_de_route_arrete_tout_avant_d_ecrire(self):
        """Fermé après le parcours, ou entre la lecture et le rendu."""
        ferme = self.projet / "zz"
        ferme.mkdir()
        (ferme / "cachee.md").write_text("# Cachée\n", encoding="utf-8")
        self.addCleanup(ferme.chmod, 0o700)
        for couture in ("notes_de", "rendre"):
            for mode in (0, 0o400):
                with self.subTest(couture=couture, mode=oct(mode)):
                    vrai = getattr(RS, couture)

                    def fermer(*args):
                        ferme.chmod(mode)
                        return vrai(*args)

                    try:
                        with mock.patch.object(RS, couture, fermer):
                            code, dit = self.lancer()
                    finally:
                        ferme.chmod(0o700)
                    self.assertEqual(1, code)
                    self.assertIn("essai/zz", dit)
                    self.assertEqual([], list(self.coffre.rglob("sommaire.md")))

    def test_un_nom_mal_encode_ne_vide_pas_le_sommaire(self):
        for relatif in (b"/caf\xe9.md", b"/d\xe9p/n.md"):
            chemin = os.fsencode(self.projet) + relatif
            try:
                os.makedirs(os.path.dirname(chemin), exist_ok=True)
                os.close(os.open(chemin, os.O_CREAT | os.O_WRONLY, 0o600))
            except OSError:
                self.skipTest("ce système refuse les noms mal encodés")
        sortie = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, RS.main([]))
        dit = (self.projet / "sommaire.md").read_text(encoding="utf-8")
        self.assertIn("caf\\udce9.md", dit)
        self.assertIn("note.md", dit)
        self.assertEqual(0, self.lancer("--verifier")[0])

    def test_un_sommaire_mal_encode_est_remplace(self):
        (self.projet / "sommaire.md").write_bytes(b"caf\xe9\n")
        self.assertEqual(0, self.lancer()[0])
        self.assertIn("note.md", (self.projet / "sommaire.md").read_text(encoding="utf-8"))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")
    def test_une_note_fermee_arrete_tout_avant_d_ecrire(self):
        fermee = self.projet / "fermee.md"
        fermee.write_text("# Fermée\n", encoding="utf-8")
        fermee.chmod(0)
        self.addCleanup(fermee.chmod, 0o600)
        for arguments in ((), ("--verifier",)):
            code, dit = self.lancer(*arguments)
            self.assertEqual(1, code)
            self.assertIn("fermee.md", dit)
            self.assertEqual([], list(self.coffre.rglob("sommaire.md")))


if __name__ == "__main__":
    unittest.main()
