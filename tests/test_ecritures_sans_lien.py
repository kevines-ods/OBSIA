#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L'écrivain du coffre ne suit aucun lien, et ne se trompe pas en silence.

Il tourne sous un compte plus puissant que celui des agents qui écrivent les
notes : un lien posé là ne doit rien lui faire lire, écrire ni effacer ailleurs.
"""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
RACINE = Path(__file__).resolve().parent.parent
for dossier in (RACINE, RACINE / "tests", RACINE / "scripts"):
    if str(dossier) not in sys.path:
        sys.path.insert(0, str(dossier))

from test_gestes_des_notes import BaseDesNotes, note   # noqa: E402

import convention_des_notes as CONVENTION              # noqa: E402
import serveur.carte_legale as CARTE                   # noqa: E402
import serveur.ecrivain as ECRIVAIN                    # noqa: E402
import serveur.gestes_des_notes as GESTES              # noqa: E402
import serveur.mcp_ecrivain as MCP                     # noqa: E402
import serveur.socle_ecriture as SOCLE                 # noqa: E402

CONFIDENTIEL = "---\nkind: note\n---\n\nConfidentiel.\n"
NON_ROOT = unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root lit tout")


@unittest.skipUnless(hasattr(os, "O_NOFOLLOW"), "liens symboliques : POSIX seulement")
class BaseDesLiens(BaseDesNotes):
    def setUp(self):
        super().setUp()
        self.dehors = Path(self.coffre).parent / ("dehors-%s" % Path(self.coffre).name)
        self.dehors.mkdir()
        self.addCleanup(self.vider_dehors)
        self.prive = self.dehors / "prive.md"
        self.prive.write_text(CONFIDENTIEL, encoding="utf-8")

    def vider_dehors(self):
        for racine, dossiers, fichiers in os.walk(self.dehors, topdown=False):
            for nom in fichiers:
                os.unlink(os.path.join(racine, nom))
            for nom in dossiers:
                os.rmdir(os.path.join(racine, nom))
        self.dehors.rmdir()

    def intact(self):
        self.assertEqual(["prive.md"], sorted(p.name for p in self.dehors.iterdir()))
        self.assertEqual(CONFIDENTIEL, self.prive.read_text(encoding="utf-8"))

    def completer(self, source, texte):
        return GESTES.completer_une_note(self.coffre, auteur=self.AUTEUR, source=source,
                                         texte=texte, date=self.DATE)

    def ranger(self, source, zone):
        return GESTES.ranger_une_note(self.coffre, auteur=self.AUTEUR, source=source,
                                      zone=zone, date=self.DATE)

    def refuse(self, acte, nomme=None):
        self.assertIsNotNone(acte.refus)
        self.assertIsNone(acte.commit)
        self.assertNotIn("Confidentiel", str(acte))
        self.assertNotIn(str(self.coffre), acte.refus)      # la réponse va au modèle (§13)
        if nomme:
            self.assertIn(nomme, acte.refus)


class TestLiensDejaPoses(BaseDesLiens):
    def test_une_note_liee_dans_le_coffre_n_est_pas_completee(self):
        self.poser_note("DOCUMENTS/bail.md", CONFIDENTIEL)
        (self.coffre / "EN-VRAC/a.md").symlink_to("../DOCUMENTS/bail.md")
        tete = self.tete()
        self.refuse(self.completer("EN-VRAC/a.md", CONFIDENTIEL + "\nAjout.\n"), "EN-VRAC/a.md")
        self.assertEqual(CONFIDENTIEL, self.lire("DOCUMENTS/bail.md"))
        self.assertTrue((self.coffre / "EN-VRAC/a.md").is_symlink())
        self.assertEqual(tete, self.tete())

    def test_une_note_sous_un_dossier_lie_n_est_pas_completee(self):
        self.poser_note("DOCUMENTS/bail.md", CONFIDENTIEL)
        (self.coffre / "EN-VRAC/lot").symlink_to("../DOCUMENTS")
        self.refuse(self.completer("EN-VRAC/lot/bail.md", CONFIDENTIEL + "\nAjout.\n"),
                    "EN-VRAC/lot/bail.md")
        self.assertEqual(CONFIDENTIEL, self.lire("DOCUMENTS/bail.md"))

    def test_une_note_liee_n_est_pas_rangee(self):
        self.poser_note("DOCUMENTS/bail.md", CONFIDENTIEL)
        (self.coffre / "EN-VRAC/a.md").symlink_to("../DOCUMENTS/bail.md")
        self.refuse(self.ranger("EN-VRAC/a.md", "SAVOIRS"), "EN-VRAC/a.md")
        self.assertFalse((self.coffre / "SAVOIRS/a.md").exists())

    def test_on_ne_range_pas_sous_un_dossier_lie(self):
        self.poser_note("EN-VRAC/a.md", note())
        (self.coffre / "SAVOIRS/lot").symlink_to(self.dehors)
        self.refuse(self.ranger("EN-VRAC/a.md", "SAVOIRS/lot"), "SAVOIRS/lot")
        self.intact()
        self.assertTrue((self.coffre / "EN-VRAC/a.md").is_file())

    def test_un_apercu_lie_n_est_ni_lu_ni_ecrit(self):
        self.poser_note("EN-VRAC/a.md", note())
        copie = GESTES._chemin_de_l_apercu(self.DATE, "a.md", "EN-VRAC")
        (self.coffre / copie).symlink_to(self.prive)
        self.refuse(self.completer("EN-VRAC/a.md", note() + "\nAjout.\n"), copie)
        self.intact()
        self.assertEqual(note(), self.lire("EN-VRAC/a.md"))

    def test_un_carnet_ne_s_ecrit_pas_sous_un_projet_lie(self):
        (self.coffre / "PROJETS").mkdir(exist_ok=True)
        (self.coffre / "PROJETS/essai").symlink_to(self.dehors)
        acte = ECRIVAIN.ecrire_un_carnet(self.coffre, auteur=self.AUTEUR, projet="essai",
                                         sujet="un sujet", corps="Un corps.\n", date=self.DATE)
        self.refuse(acte, "dossier lié : `PROJETS/essai`")
        self.intact()

    def test_une_zone_liee_n_est_pas_legale(self):
        (self.coffre / "SAVOIRS/lot").symlink_to(self.dehors)
        (self.coffre / "SAVOIRS/vrai").mkdir()
        self.assertFalse(CARTE.zone_legale(self.coffre, "SAVOIRS/lot", auteur=self.AUTEUR))
        self.assertFalse(CARTE.zone_legale(self.coffre, "SAVOIRS/lot/x", auteur=self.AUTEUR))
        self.assertTrue(CARTE.zone_legale(self.coffre, "SAVOIRS/vrai", auteur=self.AUTEUR))

    def test_un_temporaire_lie_n_est_pas_suivi(self):
        self.poser_note("EN-VRAC/a.md", note())
        (self.coffre / "EN-VRAC/.a.md.obsia-tmp").symlink_to(self.prive)
        acte = self.completer("EN-VRAC/a.md", note() + "\nAjout.\n")
        self.assertIsNone(acte.refus, acte.refus)
        self.intact()
        self.assertEqual(note() + "\nAjout.\n", self.lire("EN-VRAC/a.md"))
        self.assertFalse((self.coffre / "EN-VRAC/a.md").is_symlink())


class TestLiensPosesPendantLActe(BaseDesLiens):
    """L'échange se fait après les contrôles : seule l'ouverture protège encore."""

    def echanger(self, relatif):
        dossier = self.coffre / relatif
        dossier.rename(dossier.with_name(dossier.name + "-vrai"))
        dossier.symlink_to(self.dehors)

    def test_un_dossier_echange_avant_la_pose_ne_mene_pas_dehors(self):
        self.poser_note("SAVOIRS/lot/a.md", note())
        ecrire = GESTES._ecrire

        def echanger_puis_ecrire(*args):
            if not (self.coffre / "SAVOIRS/lot").is_symlink():
                self.echanger("SAVOIRS/lot")
            return ecrire(*args)

        with mock.patch.object(GESTES, "_ecrire", echanger_puis_ecrire):
            self.refuse(self.completer("SAVOIRS/lot/a.md", note() + "\nAjout.\n"))
        self.intact()

    def test_la_source_d_un_rangement_echangee_n_efface_rien_dehors(self):
        (self.dehors / "a.md").write_text("à garder\n", encoding="utf-8")
        self.poser_note("EN-VRAC/lot/a.md", note())
        ecrire = GESTES._ecrire

        def ecrire_puis_echanger(coffre, chemin, texte):
            ecrire(coffre, chemin, texte)
            if chemin.startswith("SAVOIRS/"):
                self.echanger("EN-VRAC/lot")

        with mock.patch.object(GESTES, "_ecrire", ecrire_puis_echanger):
            self.refuse(self.ranger("EN-VRAC/lot/a.md", "SAVOIRS"), "laissé tel quel")
        self.assertEqual("à garder\n", (self.dehors / "a.md").read_text(encoding="utf-8"))
        self.assertFalse((self.coffre / "SAVOIRS/a.md").exists())

    def test_defaire_n_efface_ni_note_ni_dossier_dehors(self):
        (self.dehors / "a.md").write_text("pose", encoding="utf-8")
        (self.dehors / "vide").mkdir()
        (self.coffre / "SAVOIRS/lot").symlink_to(self.dehors)
        chemins = ("SAVOIRS/lot/a.md", "SAVOIRS/lot/vide/b.md")
        laisses = SOCLE._defaire(self.coffre, dict.fromkeys(chemins),
                                 dict.fromkeys(chemins, "pose"))
        self.assertTrue((self.dehors / "a.md").is_file())
        self.assertTrue((self.dehors / "vide").is_dir())
        self.assertEqual(chemins, laisses)

    def test_un_temporaire_pose_juste_avant_sa_creation_est_refuse(self):
        self.poser_note("SAVOIRS/a.md", note())
        retirer = os.unlink

        def retirer_puis_pieger(chemin, **options):
            try:
                retirer(chemin, **options)
            finally:
                if str(chemin).endswith("obsia-tmp") and not self.pieges:
                    self.pieges.append(chemin)
                    (self.coffre / "SAVOIRS/.a.md.obsia-tmp").symlink_to(self.prive)

        self.pieges = []
        with mock.patch.object(SOCLE.os, "unlink", retirer_puis_pieger):
            with self.assertRaises(FileExistsError):
                SOCLE._poser(self.coffre, "SAVOIRS/a.md", b"pose")
        self.intact()
        self.assertEqual(note(), self.lire("SAVOIRS/a.md"))

    def test_defaire_dit_ce_qu_il_n_a_pas_pu_remettre(self):
        self.poser_note("SAVOIRS/a.md", "pose")
        self.poser_note("SAVOIRS/b.md", "pose")
        chemins = ("SAVOIRS/a.md", "SAVOIRS/b.md")
        poser = SOCLE._poser

        def en_panne(coffre, chemin, donnees):
            if chemin.endswith("a.md"):
                raise OSError(28, "disque plein")
            poser(coffre, chemin, donnees)

        with mock.patch.object(SOCLE, "_poser", en_panne):
            laisses = SOCLE._defaire(self.coffre, dict.fromkeys(chemins, b"avant"),
                                     dict.fromkeys(chemins, "pose"))
        self.assertEqual(("SAVOIRS/a.md",), laisses)
        self.assertEqual("avant", self.lire("SAVOIRS/b.md"))

    def test_une_note_echangee_avant_le_commit_est_refusee(self):
        self.poser_note("SAVOIRS/a.md", note())
        texte = note() + "\nAjout.\n"
        (self.dehors / "a.md").write_text(texte, encoding="utf-8")
        (self.coffre / "SAVOIRS/a.md").unlink()
        (self.coffre / "SAVOIRS/a.md").symlink_to(self.dehors / "a.md")
        motif = SOCLE._reverifier_tete_et_empreintes(self.coffre, self.tete(),
                                                     {"SAVOIRS/a.md": texte})
        self.assertIn("SAVOIRS/a.md", motif or "")


    def test_un_temporaire_echange_ne_perd_pas_la_note(self):
        self.poser_note("EN-VRAC/a.md", note())
        temporaire = self.coffre / "EN-VRAC/.a.md.obsia-tmp"
        fsync = os.fsync

        def echanger(fichier):
            fsync(fichier)
            if temporaire.is_file():
                temporaire.unlink()
                temporaire.symlink_to(self.prive)

        with mock.patch.object(CONVENTION.os, "fsync", echanger):
            self.refuse(self.completer("EN-VRAC/a.md", note() + "\nAjout.\n"), "échangé")
        self.intact()
        self.assertEqual(note(), self.lire("EN-VRAC/a.md"))


class TestDossiersFermes(BaseDesLiens):
    """Le nom d'une note est unique dans tout le coffre (§6) : un dossier qu'on ne
    lit pas peut en cacher une, le contrôle ne vaut plus rien."""

    def fermer(self, relatif):
        dossier = self.coffre / relatif
        dossier.mkdir(parents=True, exist_ok=True)
        dossier.chmod(0)
        self.addCleanup(dossier.chmod, 0o700)

    def servir(self, geste, **arguments):
        with mock.patch.dict(os.environ, {"OBSIA_COFFRE": str(Path(self.coffre).resolve())}):
            return getattr(MCP, geste)(arguments)

    @NON_ROOT
    def test_aucun_geste_ne_se_juge_sur_un_inventaire_incomplet(self):
        self.poser_note("EN-VRAC/a.md", note())
        self.fermer("SAVOIRS/clos")
        tete = self.tete()
        self.refuse(self.completer("EN-VRAC/a.md", note() + "\nAjout.\n"), "SAVOIRS/clos")
        self.refuse(self.ranger("EN-VRAC/a.md", "SAVOIRS"), "SAVOIRS/clos")
        self.assertEqual(tete, self.tete())
        self.assertEqual(note(), self.lire("EN-VRAC/a.md"))

    @NON_ROOT
    def test_l_inventaire_servi_dit_le_dossier_ferme(self):
        self.fermer("SAVOIRS/clos")
        dit, en_erreur = self.servir("notes_du_coffre")
        self.assertTrue(en_erreur)
        self.assertIn("SAVOIRS/clos", dit)
        self.assertNotIn(str(self.coffre), dit)

    @NON_ROOT
    def test_un_carnet_sous_un_dossier_ferme_est_refuse(self):
        self.fermer("PROJETS")
        acte = ECRIVAIN.ecrire_un_carnet(self.coffre, auteur=self.AUTEUR, projet="essai",
                                         sujet="un sujet", corps="Un corps.\n", date=self.DATE)
        self.refuse(acte, "PROJETS")

    @NON_ROOT
    def test_un_dossier_ferme_n_est_pas_un_depot_et_ne_leve_pas(self):
        self.fermer("SAVOIRS/clos")
        self.assertFalse(CONVENTION.est_depot_imbrique(self.coffre / "SAVOIRS/clos"))

    def test_un_nom_mal_encode_n_arrete_pas_le_serveur(self):
        nom = os.fsencode(self.coffre / "SAVOIRS") + b"/caf\xe9.md"
        try:
            os.close(os.open(nom, os.O_CREAT | os.O_WRONLY, 0o600))
        except OSError:
            self.skipTest("ce système refuse les noms mal encodés")
        tampon = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        coffre = str(Path(self.coffre).resolve())
        with redirect_stdout(tampon), mock.patch.dict(os.environ, {"OBSIA_COFFRE": coffre}):
            MCP.traiter({"id": 1, "method": "tools/call", "params": {"name": "notes_du_coffre"}})
        rendu = json.loads(tampon.buffer.getvalue())["result"]
        self.assertFalse(rendu["isError"])
        self.assertIn("caf\\udce9.md", rendu["content"][0]["text"])


class TestLeCheminDeLaMachine(BaseDesLiens):
    """Un refus part au modèle : il ne dit pas où vit le coffre (§13)."""

    def servir_un_ajout(self):
        self.poser_note("EN-VRAC/a.md", note())
        tampon = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
        coffre = str(Path(self.coffre).resolve())
        demande = {"id": 1, "method": "tools/call", "params": {
            "name": "completer_une_note",
            "arguments": {"auteur": self.AUTEUR, "source": "EN-VRAC/a.md",
                          "texte": note() + "\nAjout.\n", "date": self.DATE}}}
        with redirect_stdout(tampon), mock.patch.dict(os.environ, {"OBSIA_COFFRE": coffre}):
            MCP.traiter(demande)
        rendu = json.loads(tampon.buffer.getvalue())["result"]
        self.assertTrue(rendu["isError"])
        self.assertNotIn(coffre, rendu["content"][0]["text"])
        return rendu["content"][0]["text"]

    def test_un_verrou_vide(self):
        (self.coffre / ".git" / SOCLE.VERROU).touch()
        self.assertIn("(.git/%s)" % SOCLE.VERROU, self.servir_un_ajout())

    def test_une_garde_qui_ne_s_ouvre_pas(self):
        garde = self.coffre / ".git" / SOCLE.GARDE
        garde.unlink(missing_ok=True)
        garde.mkdir()
        self.assertIn("EISDIR", self.servir_un_ajout())
        verrou = SOCLE.Verrou(self.coffre / ".git")
        self.assertFalse(verrou.__enter__())
        self.assertNotIn(str(self.coffre), verrou.motif)

    def test_un_message_du_crochet(self):
        crochet = self.coffre / ".git/hooks/pre-commit"
        crochet.parent.mkdir(exist_ok=True)
        crochet.write_text('#!/bin/sh\necho "refus dans $(pwd -P)/EN-VRAC/a.md" >&2\nexit 1\n',
                           encoding="utf-8")
        crochet.chmod(0o755)
        self.assertIn("refus dans EN-VRAC/a.md", self.servir_un_ajout())


if __name__ == "__main__":
    unittest.main()
