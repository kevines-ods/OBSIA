"""Routage : les skills du registre privé du coffre (§7.3) entrent dans la
matrice de collisions, sans jamais toucher `routage-attendu.md`."""

import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest import mock
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import evaluer_routage as ER             # noqa: E402

SKILL = """---
schema: 1
kind: skill
name: %s
description: %s
read_only: true
module: personnel
type: outil
agents:
  - batisseur
---
"""


class TestRoutageSkillsCoffre(unittest.TestCase):

    def setUp(self):
        self.coffre = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.coffre))

    def poser(self, nom, description, projets="PROJETS"):
        dossier = self.coffre / projets / "skills-personnels"
        dossier.mkdir(parents=True, exist_ok=True)
        (dossier / ("%s.md" % nom)).write_text(SKILL % (nom, description),
                                                encoding="utf-8")

    def test_sans_registre_rien(self):
        self.assertEqual(ER.skills_du_coffre(self.coffre), [])

    def test_les_skills_prives_sont_lus_et_marques(self):
        self.poser("mon-geste", "Range mes recettes de cuisine.")
        prives = ER.skills_du_coffre(self.coffre)
        self.assertEqual([s["name"] for s in prives], ["mon-geste"])
        self.assertTrue(prives[0]["_prive"])

    def test_un_skill_prive_qui_recouvre_un_public_est_une_collision(self):
        texte = "Cherche une information sur le web et cite ses sources."
        self.poser("ma-recherche", texte)
        skills = [{"name": "recherche", "description": texte}]
        skills += ER.skills_du_coffre(self.coffre)
        sacs, idf = ER.construire_index(skills)
        heurts = ER.collisions(sacs, idf, ER.SEUIL_COLLISION)
        self.assertEqual([frozenset((a, b)) for a, b, _, _ in heurts],
                         [frozenset(("ma-recherche", "recherche"))])


    def lancer(self, prives):
        sortie, erreurs = StringIO(), StringIO()
        with mock.patch.object(ER, "skills_du_coffre", return_value=prives), \
                mock.patch.object(sys, "argv", ["evaluer_routage.py"]), \
                redirect_stdout(sortie), redirect_stderr(erreurs):
            code = ER.main()
        return code, sortie.getvalue() + erreurs.getvalue()

    def test_un_skill_prive_large_ne_casse_pas_les_attentes_de_rang(self):
        # Mots de tout le registre, mais rien d'assez proche d'une seule
        # description pour une collision : le rang du produit reste intact.
        large = {"name": "fourre-tout", "_prive": True,
                 "description": "recherche web notes code serveur sauvegarde "
                                "docker diagramme pdf tableur carnet"}
        code, texte = self.lancer([large])
        self.assertEqual(code, 0, texte)
        self.assertIn("1 skill(s) personnel(s)", texte)

    def test_un_nom_prive_pris_au_depot_est_une_collision(self):
        code, texte = self.lancer([{"name": "recherche", "_prive": True,
                                    "description": "Autre chose."}])
        self.assertEqual(code, 1)
        self.assertIn("skill personnel du coffre", texte)


if __name__ == "__main__":
    unittest.main()
