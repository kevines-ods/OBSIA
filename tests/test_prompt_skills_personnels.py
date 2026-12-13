"""Le prompt renvoie à l'index des skills personnels (§7.3) seulement quand
le coffre le porte, sans chemin de machine, et jamais en mode embarqué."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generer_prompt as GP              # noqa: E402

AGENTS = [{"name": "batisseur", "description": "Construit.", "skills": ["recherche"]}]
SKILLS = [{"name": "recherche", "description": "Cherche."}]


class TestPromptSkillsPersonnels(unittest.TestCase):

    def test_sans_registre_aucune_mention(self):
        prompt = GP.construire_prompt(AGENTS, SKILLS)
        self.assertNotIn("sommaire-des-skills.md", prompt)

    def test_avec_registre_l_index_est_nomme_sans_chemin_absolu(self):
        prompt = GP.construire_prompt(AGENTS, SKILLS, skills_personnels=True)
        self.assertIn("sommaire-des-skills.md", prompt)
        self.assertEqual(GP.chemins_absolus(prompt), [])

    def test_le_prompt_compact_y_renvoie_si_le_registre_existe(self):
        with mock.patch.object(GP, "registre_skills_personnels", return_value=True):
            prompt = GP.prompt_compact(GP.RACINE_DEFAUT, "batisseur", "cadrage")
        self.assertIn("sommaire-des-skills.md", prompt)

    def test_le_prompt_embarque_n_y_renvoie_jamais(self):
        with mock.patch.object(GP, "registre_skills_personnels", return_value=True):
            prompt = GP.prompt_embarque(GP.RACINE_DEFAUT, "depanneur-accompagne")
        self.assertNotIn("sommaire-des-skills.md", prompt)


if __name__ == "__main__":
    unittest.main()
