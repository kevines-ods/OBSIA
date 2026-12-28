"""Les scripts qui écrivent dans le coffre ne suivent aucun lien symbolique :
ils peuvent tourner sous un compte plus puissant que celui qui pose les notes."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
RACINE = Path(__file__).resolve().parent.parent
SKILL = RACINE / "IA" / "skills" / "traitement-des-notes" / "scripts"
sys.path.insert(0, str(RACINE / "scripts"))
sys.path.insert(0, str(SKILL))

import appliquer_convention_parent as AC            # noqa: E402
import convention_des_notes as C                    # noqa: E402
import indexer_coffre_parent as IX                  # noqa: E402


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "liens symboliques : POSIX seulement")
class TestLiensDuCoffre(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.coffre = Path(tmp.name).resolve() / "coffre"
        self.savoirs = self.coffre / "SAVOIRS"
        self.savoirs.mkdir(parents=True)
        (self.coffre / "_MAINTENANCE").mkdir()
        (self.savoirs / "note.md").write_text("# Note\n\nTexte.\n", encoding="utf-8")
        self.ailleurs = self.coffre.parent / "ailleurs.md"
        self.ailleurs.write_text("# Confidentiel\n", encoding="utf-8")

    def lancer(self, script, *arguments):
        # Le délai fait échouer un script bloqué sur un tube nommé.
        return subprocess.run([sys.executable, "-B", str(SKILL / script), *arguments,
                               "--racine", str(self.coffre)], capture_output=True, text=True, timeout=5)

    def test_une_note_liee_n_est_pas_une_note(self):
        (self.savoirs / "piege.md").symlink_to(self.ailleurs)
        self.assertEqual(["note.md"], [n.name for n in C.notes_du_dossier(self.savoirs)])

    def test_un_index_lie_n_est_pas_ecrit(self):
        (self.coffre / "_MAINTENANCE" / "index-savoirs.md").symlink_to(self.ailleurs)
        r = self.lancer("indexer_coffre_parent.py", "--appliquer")
        self.assertEqual("# Confidentiel\n", self.ailleurs.read_text(encoding="utf-8"))
        self.assertEqual(1, r.returncode)
        self.assertIn("index-savoirs.md", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_l_indexeur_ecrit_un_index_ordinaire(self):
        r = self.lancer("indexer_coffre_parent.py", "--appliquer")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("note.md", (self.coffre / "_MAINTENANCE" / "index-savoirs.md").read_text(encoding="utf-8"))

    def test_une_note_echangee_contre_un_lien_n_est_pas_ecrite(self):
        """L'échange se fait entre la lecture des notes et leur écriture."""
        note = self.savoirs / "note.md"
        lire = AC.analyser

        def echanger(*args):
            info = lire(*args)
            note.unlink()
            note.symlink_to(self.ailleurs)
            return info

        AC.analyser = echanger
        self.addCleanup(setattr, AC, "analyser", lire)
        avant = sys.argv
        self.addCleanup(setattr, sys, "argv", avant)
        sys.argv = ["x", "--appliquer", "--racine", str(self.coffre)]
        self.assertEqual(1, AC.main())
        self.assertEqual("# Confidentiel\n", self.ailleurs.read_text(encoding="utf-8"))

    def test_une_note_echangee_avant_sa_lecture_n_est_pas_lue(self):
        """L'échange se fait entre le parcours et la lecture."""
        note = self.savoirs / "note.md"
        lister = AC.notes_du_dossier

        def echanger(*a, **k):
            notes = lister(*a, **k)
            note.unlink()
            note.symlink_to(self.ailleurs)
            return notes

        AC.notes_du_dossier = echanger
        self.addCleanup(setattr, AC, "notes_du_dossier", lister)
        self.addCleanup(setattr, sys, "argv", sys.argv)
        sys.argv = ["x", "--racine", str(self.coffre)]
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            AC.main()
        self.assertIn("illisible, ignorée", sortie.getvalue())

    def indexer(self):
        self.addCleanup(setattr, sys, "argv", sys.argv)
        sys.argv = ["x", "--appliquer", "--racine", str(self.coffre)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return IX.main()

    def test_l_indexeur_ne_lit_pas_une_note_echangee_apres_le_parcours(self):
        note, lister = self.savoirs / "note.md", IX.notes_du_dossier

        def echanger(*a, **k):
            notes = lister(*a, **k)
            note.unlink()
            note.symlink_to(self.ailleurs)
            return notes

        IX.notes_du_dossier = echanger
        self.addCleanup(setattr, IX, "notes_du_dossier", lister)
        self.assertEqual(1, self.indexer())
        self.assertEqual([], list((self.coffre / "_MAINTENANCE").iterdir()))

    def test_l_indexeur_n_ecrit_pas_un_index_echange_apres_sa_lecture(self):
        index, ouvrir = self.coffre / "_MAINTENANCE" / "index-savoirs.md", IX.ouvrir_sans_lien
        index.write_text("ancien\n", encoding="utf-8")

        def echanger(chemin, *a, **k):
            f = ouvrir(chemin, *a, **k)
            if Path(chemin) == index and not k.get("ecrire"):
                index.unlink()
                index.symlink_to(self.ailleurs)
            return f

        IX.ouvrir_sans_lien = echanger
        self.addCleanup(setattr, IX, "ouvrir_sans_lien", ouvrir)
        self.assertEqual(1, self.indexer())
        self.assertTrue(index.is_symlink())
        self.assertEqual("# Confidentiel\n", self.ailleurs.read_text(encoding="utf-8"))

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")
    def test_un_dossier_ferme_ne_vide_pas_l_index_en_silence(self):
        """Fermé, ou lisible sans pouvoir être traversé : les notes seraient perdues."""
        ferme = self.savoirs / "ferme"
        ferme.mkdir()
        (ferme / "cachee.md").write_text("# Cachée\n", encoding="utf-8")
        self.addCleanup(ferme.chmod, 0o700)
        self.assertEqual(0, self.lancer("indexer_coffre_parent.py", "--appliquer").returncode)
        index = self.coffre / "_MAINTENANCE" / "index-savoirs.md"
        avant = index.read_text(encoding="utf-8")
        self.assertIn("cachee.md", avant)
        for mode in (0, 0o400):
            with self.subTest(mode=oct(mode)):
                ferme.chmod(mode)
                r = self.lancer("indexer_coffre_parent.py", "--appliquer")
                self.assertEqual(1, r.returncode)
                self.assertIn("SAVOIRS/ferme", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertEqual(avant, index.read_text(encoding="utf-8"))
                r = self.lancer("appliquer_convention_parent.py")
                self.assertEqual(0, r.returncode)
                self.assertIn("SAVOIRS/ferme", r.stderr)
                self.assertIn("note.md", r.stdout)

    def test_un_nom_ou_un_index_mal_encode_n_arrete_ni_ne_vide_rien(self):
        try:
            os.close(os.open(os.fsencode(self.savoirs) + b"/caf\xe9.md", os.O_CREAT | os.O_WRONLY, 0o600))
        except OSError:
            self.skipTest("ce système refuse les noms mal encodés")
        index = self.coffre / "_MAINTENANCE" / "index-savoirs.md"
        index.write_bytes(b"caf\xe9\n")
        for script in ("indexer_coffre_parent.py", "appliquer_convention_parent.py"):
            r = self.lancer(script, "--appliquer")
            self.assertEqual(0, r.returncode, r.stderr)
        dit = index.read_text(encoding="utf-8")
        self.assertIn("caf\\udce9.md", dit)
        self.assertIn("note.md", dit)

    def test_un_tube_nomme_ne_bloque_pas_l_indexeur(self):
        os.mkfifo(self.savoirs / "tube.md")
        self.assertEqual(0, self.lancer("indexer_coffre_parent.py", "--appliquer").returncode)
        os.mkfifo(self.coffre / "_MAINTENANCE" / "index-projets.md")
        (self.coffre / "PROJETS").mkdir()
        self.assertEqual(1, self.lancer("indexer_coffre_parent.py", "--appliquer").returncode)

    def test_un_lien_ecarte_se_dit(self):
        (self.savoirs / "piege.md").symlink_to(self.ailleurs)
        (self.savoirs / "dossier").symlink_to(self.coffre.parent)
        dit = self.lancer("indexer_coffre_parent.py").stderr
        self.assertIn("SAVOIRS/piege.md", dit)
        self.assertIn("SAVOIRS/dossier", dit)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")
    def test_l_indexeur_nomme_la_note_fermee(self):
        note = self.savoirs / "note.md"
        note.chmod(0)
        r = self.lancer("indexer_coffre_parent.py", "--appliquer")
        self.assertEqual(1, r.returncode)
        self.assertIn("SAVOIRS/note.md", r.stderr)

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root écrit partout")
    def test_un_index_non_inscriptible_se_dit_sans_trace(self):
        index = self.coffre / "_MAINTENANCE" / "index-savoirs.md"
        index.write_text("ancien\n", encoding="utf-8")
        index.chmod(0o400)
        r = self.lancer("indexer_coffre_parent.py", "--appliquer")
        self.assertEqual(1, r.returncode)
        self.assertIn("index-savoirs.md", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "liens symboliques : POSIX seulement")
class TestOuvrirSansLien(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.coffre = self.base / "coffre"
        (self.coffre / "SAVOIRS").mkdir(parents=True)

    def ecrire(self, chemin, texte="neuf"):
        C.ecrire_sans_lien(chemin, self.coffre, texte)

    def test_une_zone_liee_reste_servie(self):
        """L'utilisateur peut ranger une zone ailleurs : lui seul tient la racine."""
        (self.base / "disque").mkdir()
        (self.coffre / "PROJETS").symlink_to(self.base / "disque")
        self.ecrire(self.coffre / "PROJETS" / "n.md")
        self.assertEqual("neuf", (self.base / "disque" / "n.md").read_text(encoding="utf-8"))

    def test_un_fichier_a_la_racine(self):
        self.ecrire(self.coffre / "n.md")
        self.assertEqual("neuf", (self.coffre / "n.md").read_text(encoding="utf-8"))
        (self.coffre / "l.md").symlink_to(self.coffre / "n.md")
        with self.assertRaises(OSError):
            self.ecrire(self.coffre / "l.md", "autre")

    def test_une_zone_qui_commence_par_deux_points_est_dans_le_coffre(self):
        (self.base / "dehors").mkdir()
        (self.coffre / "..zone").mkdir()
        (self.coffre / "..zone" / "lien").symlink_to(self.base / "dehors")
        self.ecrire(self.coffre / "..zone" / "n.md")
        with self.assertRaises(OSError):
            self.ecrire(self.coffre / "..zone" / "lien" / "n.md")
        with self.assertRaises(OSError):
            self.ecrire(self.base / "dehors" / "n.md")

    def test_ecrire_remplace_tout_le_contenu(self):
        self.ecrire(self.coffre / "SAVOIRS" / "n.md", "un texte assez long")
        self.ecrire(self.coffre / "SAVOIRS" / "n.md", "court")
        self.assertEqual("court", (self.coffre / "SAVOIRS" / "n.md").read_text(encoding="utf-8"))

    def test_un_lien_dur_n_est_pas_ecrit(self):
        source = self.coffre / "gelee.md"
        source.write_text("gelée", encoding="utf-8")
        os.link(source, self.coffre / "SAVOIRS" / "appat.md")
        with self.assertRaises(OSError):
            self.ecrire(self.coffre / "SAVOIRS" / "appat.md")
        self.assertEqual("gelée", source.read_text(encoding="utf-8"))

    def test_une_ecriture_qui_echoue_laisse_l_ancien_contenu(self):
        note = self.coffre / "SAVOIRS" / "n.md"
        self.ecrire(note, "ancien")
        with mock.patch.object(C.os, "fsync", side_effect=OSError(28, "disque plein")):
            with self.assertRaises(OSError):
                self.ecrire(note)
        with self.assertRaises(UnicodeEncodeError):
            self.ecrire(note, "caf\udce9")
        self.assertEqual("ancien", note.read_text(encoding="utf-8"))
        self.assertEqual(["n.md"], os.listdir(note.parent))

    def test_les_droits_d_une_note_fermee_sont_gardes(self):
        note = self.coffre / "SAVOIRS" / "n.md"
        self.ecrire(note, "ancien")
        note.chmod(0o600)
        self.ecrire(note)
        self.assertEqual(0o600, note.stat().st_mode & 0o777)
        self.assertEqual("neuf", note.read_text(encoding="utf-8"))

    def test_un_temporaire_echange_ne_remplace_pas_la_note(self):
        note = self.coffre / "SAVOIRS" / "n.md"
        self.ecrire(note, "ancien")
        temporaire = note.with_name(".n.md.obsia-tmp")
        fsync = os.fsync

        def echanger(fichier):
            fsync(fichier)
            temporaire.unlink()
            temporaire.symlink_to(self.base)

        with mock.patch.object(C.os, "fsync", echanger):
            with self.assertRaises(OSError):
                self.ecrire(note)
        self.assertFalse(note.is_symlink())
        self.assertEqual("ancien", note.read_text(encoding="utf-8"))

    def test_un_dossier_disparu_pendant_le_parcours_n_est_pas_ferme(self):
        lot = self.coffre / "SAVOIRS" / "lot"
        lot.mkdir()
        acces = os.access

        def disparaitre(chemin, mode):
            if str(chemin) == str(lot):
                lot.rmdir()
            return acces(chemin, mode)

        with mock.patch.object(C.os, "access", disparaitre):
            self.assertEqual([], C.notes_du_dossier(self.coffre / "SAVOIRS"))

    def test_deux_noms_mal_encodes_restent_distincts(self):
        self.assertNotEqual(C.en_utf8("caf\udce9"), C.en_utf8("caf\udcff"))

    def test_le_refus_nomme_le_chemin_et_ne_perd_aucun_descripteur(self):
        (self.coffre / "SAVOIRS" / "l.md").symlink_to(self.base)
        os.mkfifo(self.coffre / "SAVOIRS" / "tube.md")
        avant = len(os.listdir("/proc/self/fd")) if os.path.isdir("/proc/self/fd") else 0
        profond = self.coffre / "SAVOIRS" / "a" / "b"
        profond.mkdir(parents=True)
        self.ecrire(profond / "n.md")
        with self.assertRaises(OSError):
            C.ouvrir_sans_lien(profond / "absent.md", self.coffre)
        for nom in ("l.md", "tube.md", "absent.md"):
            with self.assertRaises(OSError) as refus:
                C.ouvrir_sans_lien(self.coffre / "SAVOIRS" / nom, self.coffre)
            self.assertIn("SAVOIRS/" + nom, str(refus.exception))
        if avant:
            self.assertEqual(avant, len(os.listdir("/proc/self/fd")))


if __name__ == "__main__":
    unittest.main()
