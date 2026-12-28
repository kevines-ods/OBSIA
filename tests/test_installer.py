"""`installer.py --appliquer` et l'AGENTS.md qu'il pose à côté du coffre.

Les harness lisent le fichier de consignes du dépôt dans lequel ils s'ouvrent
(une fiche par harness dans `IA/system/adaptateurs-harness/`). Le coffre n'étant
pas ce dépôt, le fichier se pose chez le parent — hors dépôt, donc hors
publication, et porteur d'un marqueur qui dit à qui il appartient.

Le coffre de test n'a pas de `scripts/` : `regenerer()` s'arrête alors
proprement, et ces tests ne jugent que l'AGENTS.md. Le seul endroit où une
cible en reçoit un est `TestRegenerationSansLien` — parce que la régénération
est justement ce qu'on y juge.
"""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True          # ne pas semer de __pycache__ dans le dépôt
SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import installer as INS                 # noqa: E402
import modules as MOD                   # noqa: E402
#: Le motif et le repère du §4 vivent dans le générateur, pas ici :
#: `verifier_coffre.py` s'en sert pour contrôler le prompt réel du catalogue, et
#: deux copies finiraient par diverger.
from generer_prompt import chemins_absolus, charte_de_concision, regle_des_secrets, regle_ecriture  # noqa: E402

GENERATEUR = SCRIPTS / "generer_prompt.py"
INSTALLATEUR = SCRIPTS / "installer.py"
MARQUEUR = "généré par OBSIA/scripts/installer.py"


class BaseInstalleur(unittest.TestCase):
    """Un coffre temporaire, et un dossier parent à lui, pour y poser AGENTS.md."""

    def setUp(self):
        self.parent = Path(tempfile.mkdtemp(prefix="obsia-test-install-"))
        self.addCleanup(shutil.rmtree, self.parent, ignore_errors=True)
        self.racine = self.parent / "OBSIA"
        self.racine.mkdir()

        self.ecrire("IA/system/modules/noyau.md",
                    "---\nschema: 1\nkind: module\nname: noyau\n"
                    "description: Le socle.\nessentiel: true\n---\n\nCorps.\n")
        self.ecrire("IA/system/modules/construction.md",
                    "---\nschema: 1\nkind: module\nname: construction\n"
                    "description: Bâtir.\nessentiel: false\n"
                    "requiert:\n  - noyau\n---\n\nCorps.\n")
        self.ecrire("IA/agents/agent-verif.md",
                    "---\nschema: 1\nkind: agent\nname: agent-verif\n"
                    "description: Un agent.\nread_only: true\n"
                    "module: construction\nskills:\n  - a-verifie\n---\n\nCorps.\n")
        self.ecrire("IA/skills/a-verifie.md",
                    "---\nschema: 1\nkind: skill\nname: a-verifie\n"
                    "description: Un skill.\nread_only: false\n"
                    "module: construction\ntype: core\n---\n\nCorps.\n")

    def ecrire(self, relatif: str, contenu: str) -> Path:
        chemin = self.racine / relatif
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(contenu, encoding="utf-8")
        return chemin

    def profil(self, modules: str = "construction",
               mode: str = "en-place") -> Path:
        return self.ecrire("obsia.local.yml",
                           "schema: 1\nmode: %s\nmodules:\n  - %s\n"
                           % (mode, modules))

    def agents_md(self, coffre: Path | None = None) -> Path:
        return (coffre or self.racine).parent / "AGENTS.md"

    def lancer(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-B", str(INSTALLATEUR), "--racine", str(self.racine),
             *arguments],
            capture_output=True, text=True, check=False)

    def prompt_de_reference(self, coffre: Path | None = None) -> str:
        """La sortie de `generer_prompt.py -o` : la référence du contenu."""
        coffre = coffre or self.racine
        sortie = self.parent / "reference.txt"
        resultat = subprocess.run(
            [sys.executable, "-B", str(GENERATEUR), "--racine", str(coffre),
             "-o", str(sortie)],
            capture_output=True, text=True, check=False)
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        return sortie.read_text(encoding="utf-8")

    def cible(self) -> Path:
        """La cible d'une installation en copie : un coffre à côté du dépôt."""
        return self.parent / "chez-moi" / "OBSIA"

    def nettoyer_le_travail(self) -> None:
        """Efface l'arbre de travail de la cible — le parent de `cible()`, où vit la mémoire.

        Écrit ici et pas dans la boucle qui s'en sert : c'est ce qui fait suivre
        le nettoyage quand un cas déplace `cible()`. Un chemin recopié à côté,
        lui, se contente de ne rien effacer — `ignore_errors=True` — et l'erreur
        tombe deux cas plus loin, dans un `mkdir`.
        """
        shutil.rmtree(self.cible().parent, ignore_errors=True)

    def corps(self, chemin: Path) -> str:
        """L'AGENTS.md sans sa première ligne de marqueur ni la ligne vide."""
        lignes = chemin.read_text(encoding="utf-8").splitlines(keepends=True)
        return "".join(lignes[2:])


class TestModeAgentsSeul(BaseInstalleur):
    """`--agents` rafraîchit l'`AGENTS.md` du coffre parent, et rien d'autre.

    C'est ce que le crochet `post-merge` demande après une fusion qui touche le
    §4 : rejouer l'installation entière réécrirait les fiches d'agents et de
    skills qu'aucune fusion n'a touchées.
    """

    def coffre(self) -> Path:
        """Le parent doit porter un marqueur de coffre (§7.1)."""
        (self.parent / ".obsidian").mkdir(exist_ok=True)
        return self.parent

    def test_agents_ne_touche_que_l_agents_md(self):
        self.profil()
        self.coffre()
        avant = set(self.parent.rglob("*"))

        resultat = self.lancer("--agents")

        self.assertEqual(0, resultat.returncode, resultat.stderr)
        nouveaux = set(self.parent.rglob("*")) - avant
        self.assertEqual({"AGENTS.md"},
                         {str(p.relative_to(self.parent)) for p in nouveaux},
                         "seul l'AGENTS.md du coffre est écrit")
        self.assertTrue(avant <= set(self.parent.rglob("*")),
                        "rien ne doit disparaître")

    def test_agents_se_tait_sans_coffre_parent(self):
        """Sans marqueur de coffre, rien à rafraîchir et rien à casser."""
        self.profil()
        avant = set(self.parent.rglob("*"))

        resultat = self.lancer("--agents")

        self.assertEqual(0, resultat.returncode, resultat.stderr)
        self.assertEqual(avant, set(self.parent.rglob("*")))
        self.assertIn("Pas de coffre parent", resultat.stderr)


class TestEnTeteNommeLeCoffrePasLeDepot(BaseInstalleur):
    """Le fichier posé chez le parent annonce le coffre, pas le dépôt (§7.1).

    L'`AGENTS.md` vit à la racine du coffre parent, côte à côte avec la mémoire ;
    le dépôt OBSIA n'est que l'outil. Un en-tête qui donnait le dépôt comme
    « racine du coffre » a fait écrire `SAVOIRS/` dedans, sous Goose et
    DeepSeek Harness.

    Les deux racines sont désignées **sans aucun chemin** : il est synchronisé
    (Syncthing) entre des postes où le coffre n'a ni le même chemin ni le même
    nom. Un chemin absolu y serait faux partout ailleurs.

    Le repère est le sous-dossier `OBSIA/`, pas « le dossier qui contient ce
    fichier » : le texte se pose aussi ailleurs qu'à la racine du coffre, chez un
    harness qui l'annexe faute de fichier à lire.
    """

    def test_le_fichier_pose_nomme_le_coffre_et_le_depot(self):
        self.profil()

        resultat = self.lancer("--appliquer")

        self.assertEqual(0, resultat.returncode, resultat.stderr)
        contenu = self.agents_md().read_text(encoding="utf-8")
        self.assertIn("Coffre (la mémoire) : le dossier qui contient le "
                      "sous-dossier OBSIA/ — celui de l'AGENTS.md d'OBSIA.\n",
                      contenu)
        self.assertIn("Dépôt OBSIA (agents, skills, contrat) : "
                      "son sous-dossier OBSIA/.\n", contenu)
        # Le dépôt n'est pas « la racine du coffre » : c'est l'erreur qui a fait
        # écrire `SAVOIRS/` dedans, sous Goose et DeepSeek Harness.
        self.assertNotIn("Racine du coffre", contenu)

    def test_le_fichier_pose_ne_porte_aucun_chemin_absolu(self):
        """Ni le chemin du coffre, ni celui du dépôt, ni aucun autre."""
        self.profil()

        self.lancer("--appliquer")

        contenu = self.agents_md().read_text(encoding="utf-8")
        trouves = chemins_absolus(contenu)
        self.assertEqual([], trouves, "chemins absolus dans le fichier : %s" % trouves)
        self.assertNotIn(str(self.parent), contenu)
        self.assertNotIn(str(self.racine), contenu)

class TestEcritureAgentsMd(BaseInstalleur):
    """--appliquer écrit AGENTS.md à côté du coffre, avec le bon contenu."""

    def test_le_fichier_est_cree_a_cote_du_coffre(self):
        self.profil()

        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue(self.agents_md().is_file())
        self.assertIn("créé", resultat.stdout)

    def test_le_fichier_n_est_pas_dans_le_coffre(self):
        """Il ne doit pas pouvoir partir à la publication (publier.py, §13.4)."""
        self.profil()

        self.lancer("--appliquer")

        self.assertFalse((self.racine / "AGENTS.md").exists())

    def test_le_marqueur_ouvre_le_fichier(self):
        self.profil()

        self.lancer("--appliquer")

        premiere = self.agents_md().read_text(encoding="utf-8").splitlines()[0]
        self.assertIn(MARQUEUR, premiere)
        self.assertIn("ne pas éditer", premiere)
        self.assertIn("installer.py --appliquer", premiere)

    def test_le_corps_est_le_prompt_du_coffre(self):
        self.profil()

        self.lancer("--appliquer")

        self.assertEqual(self.corps(self.agents_md()),
                         self.prompt_de_reference())

    def test_le_contenu_suit_le_profil(self):
        """Même réduction que le prompt système : les modules écartés sortent."""
        self.ecrire("IA/agents/agent-hors-profil.md",
                    "---\nschema: 1\nkind: agent\nname: agent-hors-profil\n"
                    "description: Ailleurs.\nread_only: true\n"
                    "module: ailleurs\n---\n\nCorps.\n")
        self.profil(modules="construction")

        self.lancer("--appliquer")

        texte = self.agents_md().read_text(encoding="utf-8")
        self.assertIn("agent-verif", texte)
        self.assertNotIn("agent-hors-profil", texte)

    def test_l_etape_0_engendree_reprend_celle_du_contrat(self):
        """N1 : l'étape 0 de l'`AGENTS.md` et celle du §10 disent la même chose.

        Et elle borne son champ : elle vaut pour qui écrit, dans l'arbre
        principal et les worktrees ; un agent `read_only: true` n'a pas de
        carnet et la saute. L'index, lui, marque les agents en lecture seule
        comme les skills.
        """
        def etape_0(texte):
            bloc = re.search(r"^0\. Au démarrage.*?(?=\n1\. |\Z)", texte,
                             re.MULTILINE | re.DOTALL).group(0)
            return " ".join(bloc.replace("**", "").split())

        self.ecrire("IA/agents/agent-ecrit.md",
                    "---\nschema: 1\nkind: agent\nname: agent-ecrit\n"
                    "description: Un agent qui écrit.\nread_only: false\n"
                    "module: construction\n---\n\nCorps.\n")
        self.profil()
        self.lancer("--appliquer")

        texte = self.agents_md().read_text(encoding="utf-8")
        contrat = (SCRIPTS.parent / "IA" / "system"
                   / "VAULT-CONTRACT.md").read_text(encoding="utf-8")
        # Le passage est long, il se replie : on compare mot à mot, pas ligne
        # à ligne.
        self.assertEqual(etape_0(contrat), etape_0(texte))

        normalise = " ".join(texte.replace("**", "").split())
        self.assertIn("dans l'arbre principal et dans chaque worktree lié",
                      normalise)
        self.assertIn("Un agent `read_only: true` n'a pas de carnet : il saute "
                      "cette étape.", normalise)
        self.assertIn("**agent-verif** [lecture seule]", texte)
        self.assertIn("**agent-ecrit** —", texte)

    def test_la_methode_renvoie_au_noyau_et_pas_aux_annexes(self):
        """N3 : le noyau se lit en entier, une annexe seulement avant son acte.

        Le contrat est découpé en un noyau (`IA/system/VAULT-CONTRACT.md`) et
        des annexes (`IA/system/contrat/`) : la méthode doit dire lequel des
        deux se lit à l'entrée — sinon « lire le contrat en entier » se lit
        comme la somme des deux, ce qui coûte plus qu'avant le découpage.
        """
        self.profil()
        self.lancer("--appliquer")
        texte = self.agents_md().read_text(encoding="utf-8")

        methode = re.search(r"^## Méthode\n(.*?)(?=\n## |\Z)", texte,
                            re.MULTILINE | re.DOTALL).group(1)
        self.assertIn("Lis en entier le noyau `IA/system/VAULT-CONTRACT.md`",
                      methode)
        self.assertIn("`IA/system/contrat/`", methode)
        self.assertIn("avant l'acte", methode)

        # Le prompt cite les fichiers, il n'en recopie aucune ligne — sauf ses
        # deux copies volontaires : l'étape 0 du §10 et la règle des secrets du
        # §4, toutes deux reprises mot pour mot (les deux tests voisins tiennent
        # chacune égale à sa source). Ce qui entrerait par une annexe entrerait
        # sans qu'on le voie.
        racine = SCRIPTS.parent / "IA" / "system"
        dossier = racine / "contrat"
        annexes = sorted(a for a in dossier.glob("*.md")
                         if a.name != "registre.md")
        self.assertTrue(annexes, "aucune annexe trouvée : rien n'est prouvé")
        self.assertEqual(len(annexes), 12, "le nombre d'annexes a changé")

        def sans_les_copies(texte):
            coupe, n = re.subn(r"^0\. Au démarrage.*?(?=\n1\. |\n## |\Z)", "",
                               texte, flags=re.MULTILINE | re.DOTALL)
            self.assertEqual(n, 1, "étape 0 du §10 introuvable")
            # L'étape 0 porte la clause de transition — trois emplacements à
            # essayer, une date de fin — et se replie sur huit lignes : elle est
            # longue à dessein. Ce qui est contrôlé ici, c'est que la coupe
            # n'emporte pas une section entière avec elle.
            self.assertLess(len(texte) - len(coupe), 800,
                            "la coupe de l'étape 0 a emporté trop de texte")
            regle = regle_des_secrets(SCRIPTS.parent)
            self.assertTrue(regle.strip(),
                            "la règle des secrets du §4 n'est plus repérable : "
                            "le test voisin dit pourquoi cela compte")
            coupe = coupe.replace(regle, "")
            charter = charte_de_concision(SCRIPTS.parent)
            self.assertTrue(charter.strip(),
                            "la charte de concision du §10 n'est plus repérable : "
                            "même mécanique que la règle des secrets")
            coupe = coupe.replace(charter, "")
            ecriture = regle_ecriture(SCRIPTS.parent)
            self.assertTrue(ecriture.strip(),
                            "la règle d'écriture du §2 n'est plus repérable : "
                            "même mécanique que la règle des secrets")
            return coupe.replace(ecriture, "")

        sources = [sans_les_copies((racine / "VAULT-CONTRACT.md")
                                   .read_text(encoding="utf-8")),
                   *(annexe.read_text(encoding="utf-8") for annexe in annexes)]
        recopiees = [ligne.strip()
                     for source in sources
                     for ligne in source.splitlines()
                     if len(ligne.strip()) > 40 and ligne.strip() in texte]
        self.assertEqual(recopiees, [])

    def test_le_fichier_se_termine_par_un_saut_de_ligne(self):
        self.profil()

        self.lancer("--appliquer")

        self.assertTrue(self.agents_md().read_text(encoding="utf-8").endswith("\n"))

    def test_l_agents_md_pose_porte_la_regle_des_secrets_du_contrat(self):
        """Le constat de la phase 2 : l'agent n'ouvre pas le contrat pour ce cas,
        donc la règle du §4 doit être **dans** l'`AGENTS.md`. Elle en vient : le
        générateur l'extrait entre ses repères, il ne la recopie pas en dur (§5).
        Le repère est un commentaire du contrat : il ne se pose pas, et le
        contrat lui-même ne se recopie pas autour.
        """
        self.ecrire("IA/system/VAULT-CONTRACT.md",
                    "## 4. Exécution de code\n\n"
                    "<!-- regle-secrets: debut -->\n"
                    "- Les secrets ne sortent jamais du coffre.\n"
                    "- Un secret ne se recopie jamais : on le désigne par son nom.\n"
                    "<!-- regle-secrets: fin -->\n")
        self.profil()

        self.lancer("--appliquer")

        texte = self.agents_md().read_text(encoding="utf-8")
        self.assertIn("- Les secrets ne sortent jamais du coffre.", texte)
        self.assertIn("- Un secret ne se recopie jamais : on le désigne par son nom.",
                      texte)
        self.assertNotIn("regle-secrets", texte, "le repère ne se pose pas")
        self.assertNotIn("## 4. Exécution de code", texte,
                         "seule la règle se pose, pas le contrat autour")
        self.assertEqual([], chemins_absolus(texte))

    def test_l_agents_md_extrait_la_charte_de_concision_du_noyau(self):
        """Même constat que la règle des secrets, pour la charte du §10 : elle
        doit être **dans** l'`AGENTS.md` engendré, extraite entre ses repères
        du noyau — pas recopiée en dur (§5), pas déduite du prompt.
        """
        self.ecrire("IA/system/VAULT-CONTRACT.md",
                    "## 10. Méthode d'exécution\n\n"
                    "<!-- charte-concision: debut -->\n"
                    "Écrire le résultat, pas le chemin.\n"
                    "<!-- charte-concision: fin -->\n")
        self.profil()

        self.lancer("--appliquer")

        texte = self.agents_md().read_text(encoding="utf-8")
        self.assertIn("Écrire le résultat, pas le chemin.", texte)
        self.assertNotIn("charte-concision", texte, "le repère ne se pose pas")
        self.assertNotIn("## 10. Méthode d'exécution", texte,
                         "seule la charte se pose, pas le contrat autour")
        self.assertEqual([], chemins_absolus(texte))

    def test_l_agents_md_extrait_la_regle_d_ecriture_du_noyau(self):
        """Même constat que la règle des secrets, pour l'écriture du §2 : un
        agent qui n'ouvre jamais le contrat écrit de toute façon — la règle
        (où écrire, le preview, les générés) doit être **dans** l'`AGENTS.md`
        engendré, extraite entre ses repères du noyau, pas recopiée (§5).
        """
        self.ecrire("IA/system/VAULT-CONTRACT.md",
                    "## 2. Écriture dans le coffre\n\n"
                    "<!-- regle-ecriture: debut -->\n"
                    "- Écrire dans le coffre n'est pas libre.\n"
                    "<!-- regle-ecriture: fin -->\n")
        self.profil()

        self.lancer("--appliquer")

        texte = self.agents_md().read_text(encoding="utf-8")
        self.assertIn("- Écrire dans le coffre n'est pas libre.", texte)
        self.assertNotIn("regle-ecriture", texte, "le repère ne se pose pas")
        self.assertNotIn("## 2. Écriture dans le coffre", texte,
                         "seule la règle se pose, pas le contrat autour")
        self.assertEqual([], chemins_absolus(texte))

    def test_le_vrai_contrat_arme_la_regle_d_ecriture_et_elle_reste_courte(self):
        """Sans les repères dans le §2 du vrai contrat, la règle quitterait
        tous les `AGENTS.md` engendrés sans que rien ne le dise — même garde
        que pour les secrets et la charte. Elle liste les zones de §7.3 :
        c'est ce qu'un modèle qui ne lit pas le noyau porterait à voix, le
        restant (§7.3, §7.4) dépendant d'une lecture que l'incident a vu
        sauter. Et elle reste courte : le noyau a un plafond de mots (§11).
        """
        regle = regle_ecriture(SCRIPTS.parent)

        self.assertTrue(regle.strip(),
                        "le §2 du contrat ne porte plus les repères de la règle d'écriture")
        self.assertIn("EN-VRAC/", regle)
        self.assertIn("_MAINTENANCE/", regle)
        self.assertEqual([], chemins_absolus(regle))
        self.assertLess(len(regle.encode()), 900,
                        "la règle d'écriture s'allonge : le noyau tient en 4016 mots")

    def test_le_vrai_contrat_arme_la_charte_et_elle_reste_courte(self):
        """Sans le repère dans le §10 du vrai contrat, la charte quitterait
        tous les `AGENTS.md` engendrés sans que rien ne le dise — même garde
        que pour la règle des secrets. Et elle reste courte : le noyau a un
        plafond de mots (§11), et l'`AGENTS.md` approche du plafond Codex.
        """
        charter = charte_de_concision(SCRIPTS.parent)

        self.assertTrue(charter.strip(),
                        "le §10 du contrat ne porte plus le repère de la charte")
        self.assertIn("Écrire le résultat", charter)
        self.assertEqual([], chemins_absolus(charter))
        self.assertLess(len(charter.encode()), 1200,
                        "la charte s'allonge : à trimer, pas à relever")

    def test_le_vrai_contrat_arme_le_repere_et_la_regle_reste_courte(self):
        """Sans le repère dans le §4 du vrai contrat, la règle disparaîtrait de
        tous les `AGENTS.md` engendrés sans que rien ne le dise. Et l'`AGENTS.md`
        est déjà à 80 % du plafond Codex : la règle doit rester courte.

        La règle se mesure par `regle_des_secrets`, seule qui connaisse le repère
        : le générateur et `sans_les_copies` l'appellent aussi, donc une seule
        tolérance sur la forme du repère — pas de seconde expression qui
        accepterait ce que la première refuse.
        """
        regle = regle_des_secrets(SCRIPTS.parent)

        # La fonction rend "" quand les repères disparaissent du §4 : sans ce
        # garde, la règle quitterait tous les prompts sans qu'aucun test ne le dise.
        self.assertTrue(regle.strip(), "le §4 du contrat ne porte plus ses repères")
        self.assertIn("Un secret ne se recopie", regle)
        self.assertEqual([], chemins_absolus(regle))
        self.assertLess(len(regle.encode()), 600,
                        "la règle s'allonge : l'AGENTS.md approche du plafond Codex")


class TestApercuSansAppliquer(BaseInstalleur):
    """Sans --appliquer, l'aperçu annonce AGENTS.md et n'écrit rien."""

    def test_l_apercu_annonce_la_creation(self):
        self.profil()

        resultat = self.lancer()

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("AGENTS.md", resultat.stdout)
        self.assertIn("créé", resultat.stdout)
        self.assertFalse(self.agents_md().exists())

    def test_l_apercu_annonce_la_regeneration(self):
        self.profil()
        self.agents_md().write_text(
            "%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS, encoding="utf-8")

        resultat = self.lancer()

        self.assertIn("régénéré", resultat.stdout)
        self.assertEqual(self.agents_md().read_text(encoding="utf-8"),
                         "%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS)

    def test_l_apercu_annonce_qu_il_sera_saute(self):
        self.profil()
        self.agents_md().write_text("écrit à la main\n", encoding="utf-8")

        resultat = self.lancer()

        self.assertIn("sauté", resultat.stdout)
        self.assertEqual(self.agents_md().read_text(encoding="utf-8"),
                         "écrit à la main\n")

    def test_l_apercu_annonce_le_chemin(self):
        self.profil()

        resultat = self.lancer()

        self.assertIn(str(self.agents_md()), resultat.stdout)


class TestFichierEtranger(BaseInstalleur):
    """Un AGENTS.md sans le marqueur n'est jamais écrasé."""

    def test_un_fichier_sans_marqueur_est_laisse_intact(self):
        """Un AGENTS.md sans le marqueur n'est jamais écrasé, et sauter n'est
        pas une erreur : le code de retour reste 0 et la sortie le dit."""
        self.profil()
        self.agents_md().write_text("# Mes consignes à moi\n", encoding="utf-8")

        resultat = self.lancer("--appliquer")

        self.assertEqual(self.agents_md().read_text(encoding="utf-8"),
                         "# Mes consignes à moi\n")
        self.assertIn("AGENTS.md", resultat.stderr)
        self.assertIn("marqueur", resultat.stderr)
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("Installation terminée", resultat.stdout)

    def test_le_marqueur_est_reconnu_meme_entoure(self):
        """Le marqueur se reconnaît seul, après une ligne vide, après un BOM.

        Les trois écritures viennent du même geste : un fichier posé par une
        version antérieure, puis retouché à la main. Le BOM est le cas du
        bloc-notes Windows, l'ancien libellé celui d'avant le renommage des
        scripts — aucun ne doit empêcher la régénération, et aucun ne doit
        laisser survivre le vieux prompt.
        """
        reference = self.prompt_de_reference()
        cas = (
            ("le marqueur seul",
             "%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS),
            ("une ligne vide avant",
             "\n%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS),
            ("un BOM avant",
             "\ufeff%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS),
            ("un ancien libellé",
             "<!-- généré par OBSIA/scripts/installer.py, version antérieure -->"
             "\n\nvieux prompt\n"),
        )
        for libelle, contenu in cas:
            with self.subTest(marqueur=libelle):
                self.profil()
                self.agents_md().write_text(contenu, encoding="utf-8")

                resultat = self.lancer("--appliquer")

                self.assertEqual(resultat.returncode, 0, resultat.stderr)
                self.assertEqual(self.corps(self.agents_md()), reference)
                self.assertNotIn("vieux prompt",
                                 self.agents_md().read_text(encoding="utf-8"))


class TestRegenerationIdempotente(BaseInstalleur):
    def test_deux_installations_donnent_le_meme_fichier(self):
        self.profil()

        self.lancer("--appliquer")
        premier = self.agents_md().read_bytes()
        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertEqual(self.agents_md().read_bytes(), premier)


class TestModeCopie(BaseInstalleur):
    """En copie, AGENTS.md va chez le coffre copié, pas chez la source.

    La cible est placée dans son propre dossier : ailleurs, les deux coffres
    partageraient le même parent et le test ne prouverait rien.
    """

    def cible(self) -> Path:
        return self.parent / "chez-moi" / "OBSIA"

    def test_le_fichier_va_chez_la_copie(self):
        self.profil(mode="copie")

        resultat = self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue(self.agents_md(self.cible()).is_file())
        self.assertFalse(self.agents_md(self.racine).exists())

    def test_le_contenu_est_celui_de_la_copie(self):
        self.profil(mode="copie")

        self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertEqual(self.corps(self.agents_md(self.cible())),
                         self.prompt_de_reference(self.cible()))

    def test_l_apercu_annonce_la_cible_du_fichier(self):
        self.profil(mode="copie")

        resultat = self.lancer("--installer", str(self.cible()))

        self.assertIn(str(self.agents_md(self.cible())), resultat.stdout)
        self.assertFalse(self.agents_md(self.cible()).exists())


class TestToutEnModeCopie(BaseInstalleur):
    """`--tout` veut dire « catalogue complet », dans les deux modes.

    En copie, le `--tout` sautait la copie : on demandait le catalogue entier et
    la cible restait vide, pendant que le profil annonçait un état qu'elle
    n'avait pas. Un catalogue complet ne pose pas de profil — c'est le profil
    qui dit « ce coffre est réduit » — mais il se copie entièrement.
    """

    def cible(self) -> Path:
        return self.parent / "chez-moi" / "OBSIA"

    def module_en_plus(self) -> None:
        """Un troisième module, hors du profil : c'est lui qui prouve `--tout`."""
        self.ecrire("IA/system/modules/ailleurs.md",
                    "---\nschema: 1\nkind: module\nname: ailleurs\n"
                    "description: Ailleurs.\nessentiel: false\n"
                    "requiert:\n  - noyau\n---\n\nCorps.\n")
        self.ecrire("IA/agents/agent-ailleurs.md",
                    "---\nschema: 1\nkind: agent\nname: agent-ailleurs\n"
                    "description: Un autre agent.\nread_only: true\n"
                    "module: ailleurs\n---\n\nCorps.\n")

    def test_la_cible_recoit_les_fichiers_de_tous_les_modules(self):
        self.profil(modules="construction", mode="copie")
        self.module_en_plus()

        resultat = self.lancer("--tout", "--appliquer",
                               "--installer", str(self.cible()))

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        for relatif in ("IA/agents/agent-verif.md",
                        "IA/skills/a-verifie.md",
                        "IA/agents/agent-ailleurs.md"):
            self.assertTrue((self.cible() / relatif).is_file(), relatif)

    def test_la_copie_n_emporte_pas_de_profil(self):
        """Catalogue complet : il n'y a rien à rejouer, donc rien à décrire."""
        self.profil(modules="construction", mode="copie")

        self.lancer("--tout", "--appliquer", "--installer", str(self.cible()))

        self.assertFalse((self.cible() / "obsia.local.yml").exists())

    def test_l_apercu_ne_promet_pas_de_profil(self):
        self.profil(modules="construction", mode="copie")

        resultat = self.lancer("--tout", "--installer", str(self.cible()))

        self.assertIn("aucun — catalogue complet", resultat.stdout)
        self.assertFalse(self.cible().exists())

    def test_en_place_le_profil_disparait(self):
        """En place, `--tout` reste ce qu'il était : plus rien à réduire."""
        self.profil(modules="construction")

        resultat = self.lancer("--tout", "--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertFalse((self.racine / "obsia.local.yml").exists())

    def test_la_source_garde_son_profil(self):
        """`--installer` copie : il n'a aucune raison de modifier la source."""
        self.profil(modules="construction", mode="copie")
        avant = (self.racine / "obsia.local.yml").read_text(encoding="utf-8")

        resultat = self.lancer("--tout", "--appliquer",
                               "--installer", str(self.cible()))

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertTrue((self.racine / "obsia.local.yml").is_file(),
                        "la source ne se modifie pas, on ne fait que la lire")
        self.assertEqual((self.racine / "obsia.local.yml").read_text("utf-8"),
                         avant)

    def test_le_profil_de_la_cible_disparait(self):
        """Le profil à supprimer, en copie, c'est celui de la cible."""
        self.profil(modules="construction", mode="copie")
        self.cible().mkdir(parents=True)
        (self.cible() / "obsia.local.yml").write_text(
            "schema: 1\nmode: copie\nmodules:\n  - noyau\n", encoding="utf-8")

        resultat = self.lancer("--tout", "--appliquer",
                               "--installer", str(self.cible()))

        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertFalse((self.cible() / "obsia.local.yml").exists(),
                         "catalogue complet : la cible n'a rien à rejouer")
        self.assertTrue((self.racine / "obsia.local.yml").is_file())


class TestEcritureImpossible(BaseInstalleur):
    """Écrire AGENTS.md ne doit jamais faire tomber l'installation.

    Un dossier à sa place, un lien cassé, un parent refusé : autant de raisons
    d'y renoncer — mais en le disant, et sans changer le code de retour.
    """

    def test_un_dossier_a_la_place_du_fichier_est_saute(self):
        """L'aperçu le dit d'avance, et la pose continue sans écrire dedans."""
        self.profil()
        self.agents_md().mkdir()

        apercu = self.lancer()

        self.assertIn("sauté", apercu.stdout)

        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("AGENTS.md", resultat.stderr)
        self.assertTrue(self.agents_md().is_dir())
        self.assertEqual(list(self.agents_md().iterdir()), [])

    def test_un_lien_casse_est_saute_sans_ecrire_derriere(self):
        """Un lien cassé pointe ailleurs : écrire au travers créerait un fichier
        à l'endroit visé, qui n'a rien à voir avec le coffre."""
        self.profil()
        vise = self.parent / "vise.md"
        self.agents_md().symlink_to(vise)

        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue(self.agents_md().is_symlink())
        self.assertFalse(vise.exists(), "le fichier visé a été créé")
        self.assertIn("AGENTS.md", resultat.stderr)

    def test_un_lien_valide_est_saute_meme_marque(self):
        """Même marqué, un lien n'est pas réécrit : il appartient à qui l'a posé."""
        self.profil()
        cible = self.parent / "ailleurs.md"
        cible.write_text("%s\n\nvieux prompt\n" % INS.MARQUEUR_AGENTS,
                         encoding="utf-8")
        self.agents_md().symlink_to(cible)

        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue(self.agents_md().is_symlink())
        self.assertIn("vieux prompt", cible.read_text(encoding="utf-8"))

    def test_un_parent_en_lecture_seule_est_saute(self):
        """Le dossier où poser AGENTS.md refuse l'écriture : on le dit et on
        continue. Un droit manquant n'est pas une raison d'échouer."""
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignore les droits d'écriture")
        self.profil()
        os.chmod(self.parent, 0o555)
        self.addCleanup(os.chmod, self.parent, 0o755)

        resultat = self.lancer("--appliquer")

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("AGENTS.md", resultat.stderr)
        self.assertFalse(self.agents_md().exists())


class TestMarqueur(BaseInstalleur):
    """Le marqueur décide : reconnu, le fichier est à nous ; sinon, il ne l'est pas."""

    def test_l_avertissement_dit_quoi_faire(self):
        """Un avertissement qui ne dit pas comment s'en défaire ne sert à rien."""
        self.profil()
        self.agents_md().write_text("mes consignes\n", encoding="utf-8")

        resultat = self.lancer("--appliquer")

        self.assertIn("marqueur", resultat.stderr)
        self.assertIn("supprimez", resultat.stderr.lower())


class TestReconnaissanceDuCoffre(BaseInstalleur):
    """§7.1, bascule `renommage-dossiers` : un nom canonique seul ne suffit plus.

    `PROJETS/`, `SAVOIRS/`… sont des noms trop banals pour qu'un seul prouve un
    coffre — il en faut deux, ou un marqueur fort (`_MAINTENANCE/`), ou un ancien
    nom (`0-…`, `-…`).
    """

    def test_un_seul_nom_canonique_ne_marque_pas(self):
        (self.parent / "PROJETS").mkdir()
        self.assertFalse(MOD.porte_les_marques_de_coffre(self.parent))
        self.assertFalse(INS.est_un_coffre_parent(self.parent))

    def test_deux_noms_canoniques_marquent(self):
        (self.parent / "PROJETS").mkdir()
        (self.parent / "SAVOIRS").mkdir()
        self.assertTrue(MOD.porte_les_marques_de_coffre(self.parent))

    def test_un_ancien_nom_marque(self):
        (self.parent / "0-PROJETS").mkdir()
        self.assertTrue(MOD.porte_les_marques_de_coffre(self.parent))

    def test_un_marqueur_fort_marque(self):
        (self.parent / "_MAINTENANCE").mkdir()
        self.assertTrue(MOD.porte_les_marques_de_coffre(self.parent))


class TestLaCopieNeTouchePasALInstance(BaseInstalleur):
    """En mode copie, ce qui appartient au copié lui reste.

    `mémoire/`, `brouillon/` et les journaux de session sont les trois dossiers
    où le travail du copié vit. L'installeur les crée s'ils manquent, avec leur
    README, mais ne les vide jamais : réinstaller ne doit pas effacer.
    """

    def cible(self) -> Path:
        return self.parent / "chez-moi" / "OBSIA"

    def test_la_memoire_du_copie_est_conservee(self):
        self.profil(mode="copie")
        note = self.cible() / "mémoire" / "mes-notes.md"
        note.parent.mkdir(parents=True)
        note.write_text("mon travail\n", encoding="utf-8")

        resultat = self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue(note.is_file(), "la note du copié a été effacée")
        self.assertEqual(note.read_text(encoding="utf-8"), "mon travail\n")

    def test_le_profil_du_copie_est_conserve(self):
        self.profil(mode="copie")
        profil = self.cible() / "mémoire" / "profil-utilisateur.md"
        profil.parent.mkdir(parents=True)
        profil.write_text("je suis le copié\n", encoding="utf-8")

        self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertEqual(profil.read_text(encoding="utf-8"), "je suis le copié\n")

    def test_le_journal_de_la_source_ne_part_pas_chez_le_copie(self):
        self.profil(mode="copie")
        self.ecrire("IA/system/session-log/2026-01-01-ailleurs.md", "mes notes\n")

        self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertFalse((self.cible() / "IA" / "system" / "session-log"
                          / "2026-01-01-ailleurs.md").exists())

    def test_le_journal_du_copie_est_conserve(self):
        self.profil(mode="copie")
        journal = self.cible() / "IA" / "system" / "session-log" / "2026-01-01-moi.md"
        journal.parent.mkdir(parents=True)
        journal.write_text("ma session\n", encoding="utf-8")

        self.lancer("--appliquer", "--installer", str(self.cible()))

        self.assertTrue(journal.is_file(), "le journal du copié a été effacé")

    def test_brouillon_est_cree_avec_son_readme(self):
        self.profil(mode="copie")
        self.ecrire("brouillon/README.md", "# Brouillon\n")

        self.lancer("--appliquer", "--installer", str(self.cible()))

        lireme = self.cible() / "brouillon" / "README.md"
        self.assertTrue(lireme.is_file(), "brouillon/ est créé sans son README")
        self.assertEqual(lireme.read_text(encoding="utf-8"), "# Brouillon\n")

    def test_l_apercu_dit_conserve(self):
        self.profil(mode="copie")
        note = self.cible() / "brouillon" / "mes-notes.md"
        note.parent.mkdir(parents=True)
        note.write_text("mon travail\n", encoding="utf-8")
        # La mémoire se lit à côté du dépôt, pas dedans (§7.1).
        profil = self.cible().parent / "PERSONNELS" / "profil-utilisateur.md"
        profil.parent.mkdir(parents=True)
        profil.write_text("Nom : moi\n", encoding="utf-8")

        resultat = self.lancer("--installer", str(self.cible()))

        self.assertIn("conservé", resultat.stdout)
        self.assertIn("PERSONNELS/profil-utilisateur.md", resultat.stdout)
        self.assertIn("MEMOIRES/README.md", resultat.stdout)


class TestAucunLienSuivi(BaseInstalleur):
    """Un lien symbolique de la cible ne se suit ni en lecture ni en écriture.

    Un `IA` déplacé ailleurs, un `IA/system/session-log` partagé : l'installeur
    écrirait hors du coffre qu'il croit installer. Il le dit, et passe.
    """

    def cible(self) -> Path:
        return self.parent / "chez-moi" / "OBSIA"

    def ailleurs(self) -> Path:
        chemin = self.parent / "ailleurs"
        chemin.mkdir(exist_ok=True)
        return chemin

    def test_la_copie_n_ecrit_pas_a_travers_un_lien(self):
        self.profil(mode="copie")
        cible = self.cible()
        cible.mkdir(parents=True)
        (cible / "IA").symlink_to(self.ailleurs(), target_is_directory=True)

        resultat = self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertEqual(sorted(p.name for p in self.ailleurs().iterdir()), [])
        self.assertIn("lien", resultat.stderr.lower())

    def test_les_dossiers_lies_ne_sont_pas_remplis_ni_reduits(self):
        """Deux dossiers du coffre, un seul geste : aucune écriture à travers un lien.

        `IA/agents` est réécrit par la réduction des agents. `PERSONNELS` est
        le dossier que l'installeur remplit vraiment dans le coffre parent
        depuis le §7.1 — il y dépose `profil-utilisateur.md` puis `MEMOIRES/`.
        Son ancien emplacement, `cible/mémoire`, n'est plus écrit du tout : la
        moitié de ce test qui le visait passait sans rien prouver (mesuré en
        tranche 2, §9.1 du carnet), et c'est pourquoi elle a été réécrite ici.
        Un lien reste un lien dans les deux cas : le dossier visé garde son
        contenu, et le fichier lié garde son texte — un skill absent ne se retire
        pas d'un fichier qui n'est pas à nous.
        """
        self.profil(mode="copie")
        cible = self.cible()
        cible.mkdir(parents=True)
        personnels = self.parent / "personnels-du-copie"
        personnels.mkdir()
        agents = self.parent / "agents-du-copie"
        agents.mkdir()
        (cible.parent / "PERSONNELS").symlink_to(personnels,
                                                   target_is_directory=True)
        (cible / "IA").mkdir(parents=True)
        (cible / "IA" / "agents").symlink_to(agents, target_is_directory=True)
        agent = agents / "agent-verif.md"
        agent.write_text("---\nname: agent-verif\nskills:\n  - absent\n"
                         "---\n\nCorps.\n", encoding="utf-8")

        resultat = self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        # Le lien doit être resté un lien : s'il devenait un vrai dossier,
        # l'écriture irait dans la cible et le dossier visé resterait vide —
        # le test serait vert sur une preuve perdue.
        self.assertTrue((cible.parent / "PERSONNELS").is_symlink())
        self.assertTrue((cible / "IA" / "agents").is_symlink())
        self.assertEqual(sorted(p.name for p in personnels.iterdir()), [],
                         "les personnels liés ont été remplis")
        self.assertIn("absent", agent.read_text(encoding="utf-8"),
                      "l'agent lié a été réduit")

    def test_les_personnels_non_lies_sont_bien_remplis(self):
        """Témoin du test précédent : sans lien, l'installeur écrit bien là.

        Sans ce témoin, un `PERSONNELS` vide ne prouverait rien — il pourrait
        l'être pour n'importe quelle raison, et la moitié liée du test d'au-dessus
        redeviendrait une preuve morte. C'est exactement ce qui était arrivé à
        `cible/mémoire` : aucun contrôle n'y écrivait plus, et le test restait vert.
        """
        self.profil(mode="copie")
        cible = self.cible()

        resultat = self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        profil = cible.parent / "PERSONNELS" / "profil-utilisateur.md"
        self.assertTrue(profil.is_file(),
                        "l'installeur n'écrit pas dans les personnels du coffre")
        self.assertIn("profil", profil.read_text(encoding="utf-8").lower(),
                      "le fichier écrit n'est pas un profil")

    def test_le_journal_lie_n_est_pas_rempli(self):
        self.profil(mode="copie")
        cible = self.cible()
        (cible / "IA" / "system").mkdir(parents=True)
        (cible / "IA" / "system" / "session-log").symlink_to(
            self.ailleurs(), target_is_directory=True)

        self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(sorted(p.name for p in self.ailleurs().iterdir()), [])



class TestRegenerationSansLien(BaseInstalleur):
    """La régénération n'écrit pas à travers un lien de la cible.

    `regenerate_sommaire.py` pose les `sommaire.md` dans la mémoire du coffre
    parent — le dossier qui contient la cible (§7.1) —, `regenerate_index.py`
    les index dans `IA/system/`. Si l'une de ces racines est un lien, ces
    scripts écrivent hors du coffre visé ; le vérificateur, lui, lit des
    fichiers qui ne sont pas au coffre.

    Les coffres des autres tests n'ont pas de `scripts/`, donc rien n'y est
    régénéré. Ici on en pose un, avec trois béquilles qui écrivent exactement
    là où écrivent les vrais générateurs et qui disent la phrase du
    vérificateur — « index et sommaires à jour ».
    """

    def memoire(self) -> Path:
        """La mémoire du coffre cible : à côté du dépôt, pas dedans (§7.1)."""
        return self.cible().parent / "SAVOIRS"

    def ailleurs(self) -> Path:
        chemin = self.parent / "ailleurs"
        chemin.mkdir(exist_ok=True)
        return chemin

    def poser_les_generateurs(self) -> None:
        """Trois béquilles : elles écrivent et parlent comme les vrais scripts."""
        scripts = self.cible() / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        (scripts / "regenerate_sommaire.py").write_text(
            "from pathlib import Path\n"
            "racine = Path(__file__).resolve().parent.parent\n"
            "cible = racine.parent / 'SAVOIRS' / 'sommaire.md'\n"
            "cible.parent.mkdir(parents=True, exist_ok=True)\n"
            "cible.write_text('sommaire\\n', encoding='utf-8')\n", encoding="utf-8")
        (scripts / "regenerate_index.py").write_text(
            "from pathlib import Path\n"
            "racine = Path(__file__).resolve().parent.parent\n"
            "index = racine / 'IA' / 'system' / 'agents-index.md'\n"
            "index.parent.mkdir(parents=True, exist_ok=True)\n"
            "index.write_text('index\\n', encoding='utf-8')\n", encoding="utf-8")
        (scripts / "verifier_coffre.py").write_text(
            "print('1 fichier, 1 tâche, index et sommaires à jour.')\n",
            encoding="utf-8")

    def test_les_bequilles_servent_quand_rien_n_est_lie(self):
        """Sans lien, la régénération va bien jusqu'au bout : la preuve est là.

        Sans ce test, les autres passeraient même si les béquilles n'étaient
        jamais lancées.
        """
        self.profil(mode="copie")
        cible = self.cible()
        cible.mkdir(parents=True)
        self.memoire().mkdir(parents=True)
        self.poser_les_generateurs()

        resultat = self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertTrue((self.memoire() / "sommaire.md").is_file())
        self.assertTrue((cible / "IA" / "system" / "agents-index.md").is_file())
        self.assertIn("index et sommaires à jour", resultat.stdout)

    def test_un_lien_quel_qu_il_soit_arrete_la_regeneration(self):
        """Où que le lien soit posé, la régénération n'écrit pas à travers lui.

        Quatre places essayées : `SAVOIRS/`, `IA/`, `IA/system` — plus profond
        que les deux racines, ce qui suffisait à passer — et un fichier lié.
        `regenerate_index.py` écrit sous `IA/system/` : ne regarder que les deux
        racines laissait donc le troisième partir hors de la cible sans un mot.
        Chaque cas repart d'une cible neuve : sans cela, le lien du précédent
        resterait en place et le refus viendrait de lui.
        """
        lien = self.ailleurs()
        cas = (
            ("la mémoire liée", "memoire"),
            ("l'IA liée", "ia"),
            ("un lien imbriqué dans l'IA", "imbrique"),
            ("un fichier lié dans la mémoire", "fichier"),
        )
        for libelle, forme in cas:
            with self.subTest(lien=libelle):
                self.nettoyer_le_travail()
                shutil.rmtree(lien, ignore_errors=True)
                lien.mkdir()
                self.profil(mode="copie")
                cible = self.cible()
                if forme == "memoire":
                    cible.mkdir(parents=True)
                    self.memoire().symlink_to(lien, target_is_directory=True)
                elif forme == "ia":
                    cible.mkdir(parents=True)
                    (cible / "IA").symlink_to(lien, target_is_directory=True)
                elif forme == "imbrique":
                    (cible / "IA").mkdir(parents=True)
                    (cible / "IA" / "system").symlink_to(
                        lien, target_is_directory=True)
                else:
                    self.memoire().mkdir(parents=True)
                    (self.memoire() / "sommaire.md").symlink_to(
                        lien / "sommaire.md")
                self.poser_les_generateurs()

                resultat = self.lancer("--appliquer", "--installer", str(cible))

                self.assertEqual(resultat.returncode, 0, resultat.stderr)
                self.assertEqual(sorted(p.name for p in lien.iterdir()), [],
                                 "la régénération a écrit à travers le lien")
                self.assertIn("lien", resultat.stderr.lower())
                self.assertNotIn("index et sommaires à jour",
                                 resultat.stdout + resultat.stderr)
                self.assertIn("sans régénération", resultat.stdout)


    def test_un_lien_hors_memoire_n_arrete_pas_la_regeneration(self):
        """Un lien sous `code/` ou un dossier caché ne bloque pas la régénération.

        Aucun générateur ne descend dans un dossier hors mémoire (§7.3,
        `convention_des_notes.dossier_hors_memoire`) : le `.venv` d'un projet,
        avec ses `lib64 -> lib`, ne peut pas faire écrire hors du coffre. Le
        refuser bloquait toute installation d'un coffre qui porte du code.
        Un lien dans la mémoire **parcourue**, lui, arrête toujours (test voisin).
        """
        lien = self.ailleurs()
        lien.mkdir(exist_ok=True)
        self.profil(mode="copie")
        cible = self.cible()
        cible.mkdir(parents=True)
        venv = self.memoire() / "projet" / "code" / ".venv"
        venv.mkdir(parents=True)
        (venv / "lib64").symlink_to(lien, target_is_directory=True)
        cache = self.memoire() / ".obsidian"
        cache.mkdir(parents=True)
        (cache / "lie").symlink_to(lien, target_is_directory=True)
        self.poser_les_generateurs()

        resultat = self.lancer("--appliquer", "--installer", str(cible))

        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("index et sommaires à jour", resultat.stdout)
        self.assertEqual(sorted(p.name for p in lien.iterdir()), [],
                         "la régénération a écrit à travers le lien")


class TestLeNettoyageSuitLaCible(BaseInstalleur):
    """Le nettoyage entre deux cas suit `cible()`, pas un chemin qui lui ressemble.

    Il était écrit `self.parent / "chez-moi"`, à côté d'un `cible()` qui renvoie
    `self.parent / "chez-moi" / "OBSIA"` : les deux chemins se ressemblaient, et
    rien ne les tenait ensemble. Que `cible()` déménage, et le nettoyage devient
    un `rmtree` qui ne fait rien — il est en `ignore_errors=True` —, les cas se
    marchent dessus, et l'erreur tombe loin de sa cause : un `FileExistsError`
    dans un `mkdir`, pas un nettoyage qui rate.

    D'où une cible déplacée exprès : ce test ne prouve pas que le chemin est
    juste, il prouve qu'il **suit** la cible.
    """

    def cible(self) -> Path:
        return self.parent / "autre" / "OBSIA"

    def test_le_travail_de_la_cible_est_efface(self):
        self.cible().mkdir(parents=True)
        (self.cible() / "reste.txt").write_text("x", encoding="utf-8")

        self.nettoyer_le_travail()

        self.assertFalse(self.cible().exists())
        self.assertFalse(self.cible().parent.exists())


class TestExclusionObsidian(BaseInstalleur):
    """`installer.py` exclut le `code/` des projets des Fichiers exclus d'Obsidian.

    Le motif est écrit en regex entre barres obliques (§7.3) ; l'ancien motif à
    joker `PROJETS/*/code`, non documenté, est retiré au passage."""

    def app_json(self) -> Path:
        return self.parent / ".obsidian" / "app.json"

    def coffre_obsidian(self) -> None:
        """Un coffre parent qui a de quoi exclure : `.obsidian/` et `PROJETS/`."""
        (self.parent / ".obsidian").mkdir()
        (self.parent / "PROJETS").mkdir()

    def test_sans_coffre_obsidian_rien_n_est_ecrit(self):
        (self.parent / "PROJETS").mkdir()
        INS.exclure_code_d_obsidian(self.racine)
        self.assertFalse(self.app_json().exists())

    def test_sans_projets_rien_n_est_ecrit_et_le_dit(self):
        # Rien à exclure : on ne touche pas au réglage d'un autre usage, et on
        # prévient qu'il faudra relancer l'installeur après le premier projet.
        (self.parent / ".obsidian").mkdir()
        sortie = StringIO()
        with redirect_stdout(sortie):
            INS.exclure_code_d_obsidian(self.racine)
        self.assertFalse(self.app_json().exists())
        self.assertIn("pas de PROJETS/ (ni 0-PROJETS/, ni -PROJETS/) : "
                      "exclusion Obsidian non posée",
                      sortie.getvalue())

    def test_un_fichier_neuf_nait_en_0600(self):
        self.coffre_obsidian()
        INS.exclure_code_d_obsidian(self.racine)
        mode = stat.S_IMODE(os.stat(self.app_json()).st_mode)
        self.assertEqual(0o600, mode)

    def test_le_mode_existant_est_preserve(self):
        self.coffre_obsidian()
        self.app_json().write_text('{"userIgnoreFilters": []}\n', encoding="utf-8")
        os.chmod(self.app_json(), 0o644)
        INS.exclure_code_d_obsidian(self.racine)
        self.assertEqual(0o644, stat.S_IMODE(os.stat(self.app_json()).st_mode))

    def test_le_motif_vise_le_code_des_projets_et_rien_d_autre(self):
        # Obsidian délimite ses motifs par des barres obliques : on compile le
        # corps pour vérifier ce que le motif attrape vraiment.
        corps = INS.MOTIF_CODE_OBSIDIAN[1:-1]
        motif = re.compile(corps)
        for chemin in ("PROJETS/mon-projet/code/",
                       "PROJETS/mon-projet/code/src/main.py"):
            self.assertIsNotNone(motif.search(chemin), chemin)
        for chemin in ("PROJETS/mon-projet/",
                       "PROJETS/mon-projet/docs/code/x.md",
                       "PROJETS/code/",
                       "notes/PROJETS/mon-projet/code/x.py"):
            self.assertIsNone(motif.search(chemin), chemin)

    def test_le_motif_est_ajoute_sans_ecraser(self):
        self.coffre_obsidian()
        self.app_json().write_text('{"userIgnoreFilters": ["autre"]}\n',
                                   encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        donnees = json.loads(self.app_json().read_text(encoding="utf-8"))
        self.assertIn(INS.MOTIF_CODE_OBSIDIAN, donnees["userIgnoreFilters"])
        self.assertIn("autre", donnees["userIgnoreFilters"])

    def test_deja_present_ne_reecrit_pas(self):
        self.coffre_obsidian()
        self.app_json().write_text(
            json.dumps({"userIgnoreFilters": [INS.MOTIF_CODE_OBSIDIAN]}) + "\n",
            encoding="utf-8")
        avant = self.app_json().read_text(encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        self.assertEqual(avant, self.app_json().read_text(encoding="utf-8"))

    def test_l_ancien_motif_a_joker_est_retire(self):
        self.coffre_obsidian()
        self.app_json().write_text(
            json.dumps({"userIgnoreFilters": [INS.MOTIF_CODE_OBSIDIAN_ANCIEN,
                                              "autre"]}) + "\n",
            encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        donnees = json.loads(self.app_json().read_text(encoding="utf-8"))
        self.assertNotIn(INS.MOTIF_CODE_OBSIDIAN_ANCIEN,
                         donnees["userIgnoreFilters"])
        self.assertIn(INS.MOTIF_CODE_OBSIDIAN, donnees["userIgnoreFilters"])
        self.assertIn("autre", donnees["userIgnoreFilters"])

    def test_deux_passages_laissent_le_meme_fichier(self):
        self.coffre_obsidian()
        INS.exclure_code_d_obsidian(self.racine)
        apres_un = self.app_json().read_text(encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        self.assertEqual(apres_un, self.app_json().read_text(encoding="utf-8"))

    def test_l_ecriture_ne_laisse_pas_de_temporaire(self):
        self.coffre_obsidian()
        INS.exclure_code_d_obsidian(self.racine)
        restes = [f.name for f in (self.parent / ".obsidian").iterdir()
                  if f.name != "app.json"]
        self.assertEqual([], restes,
                         "l'écriture atomique doit nettoyer son temporaire")

    def test_un_user_ignore_filters_d_un_autre_type_n_est_pas_touche(self):
        self.coffre_obsidian()
        avant = '{"userIgnoreFilters": "pas une liste"}\n'
        self.app_json().write_text(avant, encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        self.assertEqual(avant, self.app_json().read_text(encoding="utf-8"))

    def test_un_lien_symbolique_sur_app_json_n_est_pas_suivi(self):
        self.coffre_obsidian()
        cible = self.parent / "ailleurs.json"
        cible.write_text('{"userIgnoreFilters": []}\n', encoding="utf-8")
        os.symlink(cible, self.app_json())
        INS.exclure_code_d_obsidian(self.racine)
        self.assertTrue(self.app_json().is_symlink())
        self.assertEqual('{"userIgnoreFilters": []}\n',
                         cible.read_text(encoding="utf-8"))

    def test_config_illisible_laissee_telle_quelle(self):
        self.coffre_obsidian()
        self.app_json().write_text("{pas du json", encoding="utf-8")
        INS.exclure_code_d_obsidian(self.racine)
        self.assertEqual("{pas du json", self.app_json().read_text(encoding="utf-8"))


GABARITS_DEPOT = (Path(__file__).resolve().parent.parent
                  / "IA" / "system" / "depot-de-donnees")
LISTE_BLANCHE = (GABARITS_DEPOT / "gitignore-coffre").read_text(encoding="utf-8")


def git(ou, *arguments):
    return subprocess.run(["git", "-C", str(ou), *arguments],
                          capture_output=True, text=True)


class TestDepotDeDonnees(BaseInstalleur):
    """§7.1 : l'installeur outille le dépôt de données du coffre parent — sa
    liste blanche (jamais écrasée), son `git init`, son distant, ses crochets.

    Le coffre parent, ici, est le dossier qui contient le dépôt produit.
    """

    def marquer_le_coffre(self):
        """Un coffre parent reconnaissable : un marqueur fort suffit (§7.1).

        `_MAINTENANCE/` est propre à OBSIA — un simple `PROJETS/` est trop
        banal pour prouver un coffre à lui seul (un marqueur de zone ne suffit
        qu'à deux).
        """
        (self.parent / "_MAINTENANCE").mkdir(parents=True, exist_ok=True)

    def outiller_le_produit(self):
        """Le produit porte ses gabarits, comme le dépôt versionné les publie."""
        for nom in ("gitignore-coffre", "pre-commit", "post-commit", "post-rewrite"):
            self.ecrire("IA/system/depot-de-donnees/" + nom,
                        (GABARITS_DEPOT / nom).read_text(encoding="utf-8"))

    def profil_avec_distant(self, url="ssh://nas/volume/coffre.git"):
        self.ecrire("obsia.local.yml",
                    "schema: 1\nmode: en-place\nmodules:\n  - construction\n"
                    "coffre_distant: %s\n" % url)

    def test_le_depot_de_donnees_est_initialise(self):
        """La liste blanche posée depuis le gabarit, et le dépôt initialisé."""
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()
        resultat = self.lancer("--appliquer")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertEqual(LISTE_BLANCHE,
                         (self.parent / ".gitignore").read_text(encoding="utf-8"))
        self.assertIn("liste blanche", resultat.stdout)
        self.assertTrue((self.parent / ".git").is_dir())

    def test_la_liste_blanche_n_est_jamais_ecrasee(self):
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()
        (self.parent / ".gitignore").write_text("# à moi\n", encoding="utf-8")
        resultat = self.lancer("--appliquer")
        self.assertEqual("# à moi\n",
                         (self.parent / ".gitignore").read_text(encoding="utf-8"))
        self.assertIn("reste tel quel", resultat.stderr)

    def test_les_crochets_sont_poses_et_actives(self):
        """Les crochets d'un seul geste : posés, exécutables, armés, sans gabarit.

        `pre-commit` mène à `avant-commit`, qui porte le refus de secret : le
        gabarit ne fait que l'armer, le corps du garde vit dans le dépôt produit
        et suit ses mises à jour. `post-rewrite` est la poussée unique de fin de
        rebase (§7.1). Aucun ne garde son `@PRODUIT@` : ce serait un crochet qui
        ne trouverait rien.
        """
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()
        self.lancer("--appliquer")

        for nom in ("pre-commit", "post-rewrite"):
            with self.subTest(crochet=nom):
                crochet = self.parent / ".githooks" / nom
                self.assertTrue(crochet.is_file(), nom)
                self.assertTrue(os.access(crochet, os.X_OK),
                                "un crochet doit être exécutable")
                self.assertNotIn("@PRODUIT@",
                                 crochet.read_text(encoding="utf-8"), nom)

        texte = (self.parent / ".githooks" / "pre-commit").read_text(encoding="utf-8")
        self.assertIn('outils="$racine/OBSIA"', texte)
        self.assertIn("avant-commit", texte)
        self.assertIn("forme de secret", texte)
        self.assertEqual(".githooks",
                         git(self.parent, "config", "core.hooksPath").stdout.strip())
        self.assertIn("apres-rewrite",
                      (self.parent / ".githooks" / "post-rewrite").read_text(encoding="utf-8"))

    def test_le_distant_declare_devient_origin_sans_jamais_pousser(self):
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil_avec_distant()
        self.lancer("--appliquer")
        self.assertEqual("ssh://nas/volume/coffre.git",
                         git(self.parent, "remote", "get-url", "origin").stdout.strip())
        # L'installeur n'enregistre que l'adresse : aucun commit n'est fait.
        self.assertNotEqual(0, git(self.parent, "rev-parse", "--verify", "HEAD").returncode)

    def test_le_distant_declare_survit_a_une_reinstallation(self):
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil_avec_distant()
        self.lancer("--appliquer")
        self.lancer("--appliquer")
        self.assertIn("coffre_distant: ssh://nas/volume/coffre.git",
                      (self.racine / "obsia.local.yml").read_text(encoding="utf-8"))

    def test_un_profil_rempli_n_est_pas_ecrase_par_le_gabarit(self):
        """§7.1 : un profil rempli quelque part fait refuser la pose du gabarit."""
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()
        ancien = self.parent / "-PERSONNELS" / "profil-utilisateur.md"
        ancien.parent.mkdir(parents=True, exist_ok=True)
        ancien.write_text("---\nschema: 1\n---\n\nQuelqu'un, et ce qu'il aime.\n",
                          encoding="utf-8")
        # La génération `0-PERSONNELS/` existe déjà, vide : c'est elle qui
        # devient la tête d'écriture. Le gabarit ne doit pas la remplir en
        # masquant le profil rempli de `-PERSONNELS/`.
        (self.parent / "0-PERSONNELS").mkdir(parents=True, exist_ok=True)
        resultat = self.lancer("--appliquer")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertFalse((self.parent / "PERSONNELS" / "profil-utilisateur.md").exists())
        self.assertIn("migration", resultat.stderr)
        self.assertIn("Quelqu'un, et ce qu'il aime.",
                      ancien.read_text(encoding="utf-8"))

    def test_un_coffre_0_personnels_n_est_pas_dedouble(self):
        """La tête d'écriture suit la génération vivante : `0-PERSONNELS/` rempli
        ne doit pas voir naître un `PERSONNELS/` ni un `MEMOIRES/` à côté.

        C'est le trou qu'a ouvert la bascule : avant, la cible d'écriture *était*
        la génération vivante ; après, écrire en dur `PERSONNELS/` aurait dédoublé
        le coffre au premier `--appliquer`.
        """
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()
        (self.parent / "0-PERSONNELS").mkdir(parents=True, exist_ok=True)
        (self.parent / "0-PERSONNELS" / "profil-utilisateur.md").write_text(
            "---\nschema: 1\n---\n\nQuelqu'un, et ce qu'il aime.\n",
            encoding="utf-8")
        (self.parent / "0-MEMOIRES").mkdir(parents=True, exist_ok=True)
        resultat = self.lancer("--appliquer")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertFalse((self.parent / "PERSONNELS").exists())
        self.assertFalse((self.parent / "MEMOIRES").exists())
        self.assertIn("Quelqu'un, et ce qu'il aime.",
                      (self.parent / "0-PERSONNELS" / "profil-utilisateur.md")
                      .read_text(encoding="utf-8"))

    def test_l_apercu_ne_promet_pas_plus_que_la_boite(self):
        """L'aperçu dit la condition : la boîte suit le coffre, pas l'horaire.

        Sur un dossier neutre, annoncer « créé » tout court promettrait une boîte
        que la mémoire peut ne pas rendre (si elle est refusée, rien ne fait du
        dossier un coffre). L'aperçu le dit en clair, au lieu de la promettre.
        """
        self.outiller_le_produit()
        self.profil()

        resultat = self.lancer("--appliquer")

        lignes = [ligne for ligne in resultat.stdout.splitlines()
                  if "_MAINTENANCE/courrier/" in ligne]
        self.assertEqual(1, len(lignes), resultat.stdout)
        self.assertIn("créé", lignes[0])
        self.assertIn("si ce passage en fait un coffre", lignes[0],
                      "dossier neutre : l'aperçu doit dire la condition")

    def test_l_apercu_ne_pose_plus_de_condition_dans_un_coffre(self):
        """Coffre déjà reconnu : la boîte n'est plus conditionnelle, l'aperçu non plus."""
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()

        resultat = self.lancer("--appliquer")

        lignes = [ligne for ligne in resultat.stdout.splitlines()
                  if "_MAINTENANCE/courrier/" in ligne]
        self.assertEqual(1, len(lignes), resultat.stdout)
        self.assertIn("créé", lignes[0])
        self.assertNotIn("si ce passage", lignes[0])

    def test_sans_marqueur_de_coffre_rien_n_est_outille(self):
        self.outiller_le_produit()
        self.profil()
        resultat = self.lancer("--appliquer")
        self.assertIn("pas de coffre parent reconnu", resultat.stdout)
        self.assertFalse((self.parent / ".git").exists())
        self.assertFalse((self.parent / ".gitignore").exists())
        self.assertFalse((self.parent / ".githooks").exists())

    def test_le_readme_de_la_memoire_dit_les_deux_memoires(self):
        """§6 : `MEMOIRES/` n'est pas qu'une archive, et son README le dit.

        `préférences/` et `expériences/` sont posés même vides : chapitre gelé
        et README vont ensemble, sans quoi la mémoire gelée n'aurait pas de
        place pour nommer ses morceaux.
        """
        self.marquer_le_coffre()
        self.outiller_le_produit()
        self.profil()

        self.lancer("--appliquer")

        lireme = (self.parent / "MEMOIRES" / "README.md").read_text(encoding="utf-8")
        self.assertIn("préférences/", lireme)
        self.assertIn("expériences/", lireme)
        self.assertIn("gelé", lireme)
        self.assertIn("ne peut s'appeler", lireme)
        self.assertTrue((self.parent / "MEMOIRES" / "préférences").is_dir())

    def test_la_boite_du_courrier_nait_au_premier_passage(self):
        """Le parcours documenté : un dossier vide, un seul `--appliquer`.

        Aucun marqueur avant ce passage — la reconnaissance faite au début ne voit
        rien. Mais ce passage écrit `PERSONNELS/` et `MEMOIRES/`, qui en sont :
        le dossier est un coffre à la sortie. La boîte doit donc être là sans
        attendre un deuxième passage, sinon le premier envoi d'un agent tombe sur
        une zone absente. C'est le résidu qu'a trouvé le contrôle de cap, et ce
        test le tient : il ne marque rien avant de lancer.
        """
        self.outiller_le_produit()
        self.profil()
        self.assertFalse((self.parent / "_MAINTENANCE").exists(),
                         "le dossier de test ne doit porter aucun marqueur")

        resultat = self.lancer("--appliquer")

        self.assertEqual(0, resultat.returncode, resultat.stderr)
        boite = self.parent / "_MAINTENANCE" / "courrier"
        archive = self.parent / "MEMOIRES" / "courrier"
        self.assertTrue(boite.is_dir(), "la boîte manque au premier passage")
        self.assertTrue(archive.is_dir(), "l'archive manque au premier passage")
        self.assertEqual([], sorted(boite.iterdir()), "la boîte naît vide")
        self.assertEqual([], sorted(archive.iterdir()), "l'archive naît vide")

    def test_sans_memoire_pas_de_boite(self):
        """La moitié négative : la boîte ne précède pas la mémoire.

        La mémoire est ce qui fait d'un dossier neutre un coffre — `PERSONNELS/`
        et `MEMOIRES/` sont des marqueurs. Si elle est refusée, rien ne l'a fait
        entrer dans la catégorie, et `_MAINTENANCE/` n'a aucune raison d'être
        ouverte.

        Ce cas ne se fabrique pas tout seul sur un disque : quand la mémoire
        échoue vraiment, soit le dossier est fermé à l'écriture — et la boîte
        échouerait pour la même raison —, soit le dossier porte déjà un marqueur
        qui l'a fait reconnaître. Le refus est donc posé à la main, ce qui isole
        exactement ce qu'on juge : la garde, seule.
        """
        produit = self.parent / "OBSIA"
        (produit / "mémoire").mkdir(parents=True, exist_ok=True)
        self.assertFalse(INS.est_un_coffre_parent(self.parent),
                         "le dossier de test doit rester neutre")
        refus = ["non écrit : PERSONNELS/profil-utilisateur.md (Read-only file system)."]

        with mock.patch.object(MOD, "ecrire_memoire_du_coffre", return_value=refus):
            INS.preparer_memoire_du_coffre(produit)

        self.assertFalse((self.parent / "MEMOIRES").exists(),
                         "la mémoire a été jouée comme refusée : rien ne doit être posé")
        self.assertFalse((self.parent / "_MAINTENANCE").exists(),
                         "aucun marqueur de coffre ne doit avoir été ouvert")

    def test_une_reinstallation_ne_touche_pas_au_courrier(self):
        """Idempotent : ce que la boîte contient reste intact, octet pour octet."""
        self.outiller_le_produit()
        self.profil()
        self.lancer("--appliquer")

        message = (self.parent / "_MAINTENANCE" / "courrier"
                   / "2026-11-11-0120-assistant--batisseur--un-mot.md")
        message.write_text("Un mot.\n", encoding="utf-8")
        archive = (self.parent / "MEMOIRES" / "courrier"
                   / "2026-11-11--un-mot.md")
        archive.write_text("Un mot rangé.\n", encoding="utf-8")

        resultat = self.lancer("--appliquer")

        self.assertEqual(0, resultat.returncode, resultat.stderr)
        self.assertEqual("Un mot.\n", message.read_text(encoding="utf-8"))
        self.assertEqual("Un mot rangé.\n", archive.read_text(encoding="utf-8"))


class TestDossierPersonnel(BaseInstalleur):
    """Un clone posé directement dans le dossier personnel n'en fait pas un coffre."""

    def test_refus_sans_rien_ecrire(self):
        env = dict(os.environ, HOME=str(self.parent))
        resultat = subprocess.run(
            [sys.executable, "-B", str(INSTALLATEUR), "--racine", str(self.racine),
             "--appliquer", "--tout"],
            capture_output=True, text=True, check=False, env=env)
        self.assertEqual(1, resultat.returncode, resultat.stdout)
        self.assertIn("Rien n'a été écrit", resultat.stderr)
        for nom in ("PERSONNELS", "MEMOIRES", ".git", "AGENTS.md"):
            self.assertFalse((self.parent / nom).exists(), nom)
        self.assertFalse((self.racine / "obsia.local.yml").exists())

    def test_refus_en_copie_sans_creer_la_cible(self):
        env = dict(os.environ, HOME=str(self.parent))
        cible = self.parent / "OBSIA-copie"
        resultat = subprocess.run(
            [sys.executable, "-B", str(INSTALLATEUR), "--racine", str(self.racine),
             "--installer", str(cible), "--appliquer", "--tout"],
            capture_output=True, text=True, check=False, env=env)
        self.assertEqual(1, resultat.returncode, resultat.stdout)
        self.assertIn("--installer", resultat.stderr)
        self.assertFalse(cible.exists())
        self.assertFalse((self.parent / "AGENTS.md").exists())

    def test_detection(self):
        ancien = os.environ.get("HOME")
        self.addCleanup(os.environ.__setitem__, "HOME", ancien or "")
        os.environ["HOME"] = str(self.parent)
        self.assertTrue(INS.parent_est_le_dossier_personnel(self.racine))
        os.environ["HOME"] = str(self.racine)
        self.assertFalse(INS.parent_est_le_dossier_personnel(self.racine))


class TestReadmeMemoiresSuitLeContrat(unittest.TestCase):
    """Le README posé dans `MEMOIRES/` de **chaque** coffre neuf dit §6, pas son inverse.

    C'est le premier texte que lit un agent dans un coffre neuf : s'il ignore
    `courrier/`, l'agent range un message sous un nom de projet, et le contrôle
    le refuse — ou pire, il croit permis ce que le contrat interdit.
    """

    def setUp(self):
        self.texte = MOD.GABARIT_MEMOIRES

    def test_il_nomme_les_trois_memoires_vivantes(self):
        for nom in ("`préférences/`", "`<nom-agent>/expériences/`", "`courrier/`"):
            self.assertIn(nom, self.texte,
                          "le README ne nomme pas %s parmi les mémoires vivantes" % nom)

    def test_il_dit_que_le_courrier_ne_contient_que_des_messages(self):
        self.assertIn("`<AAAA-MM-JJ>-<agent>-<sujet>.md`", self.texte)
        self.assertIn("à plat", self.texte)
        self.assertIn("Un chantier ne vit pas là", self.texte)

    def test_il_refuse_le_nom_courrier_a_un_projet(self):
        # §6 + §11 : les trois noms vivants sont réservés, `courrier` compris.
        # La comparaison aplatit les retours à la ligne : un reflow de la phrase
        # ne doit pas faire échouer un test dont la règle n'a pas bougé.
        plat = " ".join(self.texte.split())
        self.assertIn("ni `courrier`", plat,
                      "le README ne cite pas `courrier` parmi les noms qu'un projet ne peut prendre")

    def test_il_ne_dit_ni_deux_memoires_ni_et_rien_d_autre(self):
        # Formules de l'ancien monde : « deux mémoires » ignorait le courrier,
        # « et rien d'autre » fermait une liste devenue fausse.
        self.assertNotIn("deux mémoires", self.texte)
        self.assertNotIn("et rien d'autre", self.texte)

    def test_le_coffre_neuf_recoit_bien_ce_texte(self):
        """Le défaut ne se jouait pas dans la constante mais dans le fichier posé.

        C'est le seul test qui prouve le câblage : ce gabarit-là est celui que
        `ecrire_memoire_du_coffre` écrit dans un coffre neuf.
        """
        with tempfile.TemporaryDirectory() as dossier:
            coffre = Path(dossier)
            refus = MOD.ecrire_memoire_du_coffre(coffre)

            self.assertEqual(refus, [])
            pose = (coffre / "MEMOIRES" / "README.md").read_text(encoding="utf-8")
            self.assertEqual(pose, self.texte)
            self.assertIn("`courrier/`", pose)
            self.assertTrue((coffre / "MEMOIRES" / "préférences").is_dir(),
                            "§6 : `préférences/` est posé même vide")
            self.assertTrue((coffre / "MEMOIRES" / "courrier").is_dir(),
                            "l'archive du courrier est posée même vide")

    def test_la_boite_se_pose_apres_la_memoire(self):
        """`_MAINTENANCE/` est un marqueur : la mémoire seule ne l'ouvre jamais.

        La boîte a sa propre fonction, que l'installeur appelle **après** la
        mémoire — le moment où le dossier est devenu un coffre, même s'il n'en
        portait aucun marqueur au début. Écrire `_MAINTENANCE/` depuis la mémoire
        reviendrait à l'ouvrir sous un dossier qui ne deviendra peut-être jamais un
        coffre, et le passage suivant y poserait un dépôt de données.
        """
        with tempfile.TemporaryDirectory() as dossier:
            coffre = Path(dossier)
            self.assertEqual([], MOD.ecrire_memoire_du_coffre(coffre))
            self.assertTrue((coffre / "MEMOIRES" / "courrier").is_dir(),
                            "l'archive du courrier est posée même vide")
            self.assertFalse((coffre / "_MAINTENANCE").exists(),
                             "aucun marqueur de coffre inventé par la mémoire")

            self.assertEqual([], MOD.poser_la_boite_du_courrier(coffre))
            self.assertTrue((coffre / "_MAINTENANCE" / "courrier").is_dir())
            # Idempotent : repasser ne touche à rien.
            self.assertEqual([], MOD.poser_la_boite_du_courrier(coffre))


class TestSondageJson(BaseInstalleur):
    """Le mode `--sonder --json` : une ligne JSON machine-lisible, rien d'autre."""

    def _json(self, *arguments: str):
        resultat = self.lancer("--sonder", "--json", *arguments)
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        return json.loads(resultat.stdout), resultat.stdout

    def test_une_ligne_json_complete(self):
        """stdout tient en un JSON valide : schema_version, systeme, modules."""
        payload, _ = self._json()
        self.assertEqual(payload["schema_version"], 1)
        self.assertIsInstance(payload["systeme"], dict)
        for cle in ("distribution", "nom_distribution", "gestionnaire_paquets",
                    "conteneurs", "init", "coffre_parent"):
            self.assertIn(cle, payload["systeme"])
        modules = {m["name"]: m for m in payload["modules"]}
        self.assertEqual(set(modules), {"noyau", "construction"})
        for m in modules.values():
            self.assertEqual(set(m),
                             {"name", "essentiel", "requiert", "verdict", "textes"})

    def test_verdict_nul_sans_sonde(self):
        """Un module sans sonde a un verdict `null`, distinct de `false`."""
        payload, _ = self._json()
        modules = {m["name"]: m for m in payload["modules"]}
        self.assertIsNone(modules["noyau"]["verdict"])
        self.assertIsNone(modules["construction"]["verdict"])

    def test_textes_fr_pour_modules_fixtures(self):
        """Clé additive textes.fr : description et question du frontmatter.

        Valeur absente du frontmatter -> chaîne vide, jamais de clé manquante.
        """
        payload, _ = self._json()
        par_nom = {m["name"]: m for m in payload["modules"]}
        for nom, m in par_nom.items():
            self.assertEqual(set(m["textes"]["fr"]),
                             {"description", "question"}, nom)
        self.assertEqual(par_nom["noyau"]["textes"]["fr"]["description"],
                         "Le socle.")
        self.assertEqual(par_nom["noyau"]["textes"]["fr"]["question"], "")
        self.assertEqual(par_nom["construction"]["textes"]["fr"]["description"],
                         "Bâtir.")
        self.assertEqual(par_nom["construction"]["textes"]["fr"]["question"], "")

    def test_textes_fr_chaine_vide_si_absent_du_frontmatter(self):
        self.ecrire("IA/system/modules/vide.md",
                    "---\nschema: 1\nkind: module\nname: vide\n"
                    "essentiel: false\n---\n\nCorps.\n")
        payload, _ = self._json()
        vide = next(m for m in payload["modules"] if m["name"] == "vide")
        self.assertEqual(vide["textes"]["fr"],
                         {"description": "", "question": ""})

    def test_textes_fr_valeur_non_str_vers_chaine_vide(self):
        """Toute valeur non-str du frontmatter (liste vide, entier, booléen)
        devient "" : le formulaire consommateur applique html.escape dessus."""
        self.ecrire("IA/system/modules/etrange.md",
                    "---\nschema: 1\nkind: module\nname: etrange\n"
                    "essentiel: false\ndescription:\nquestion: 123\n"
                    "---\n\nCorps.\n")
        payload, _ = self._json()
        etrange = next(m for m in payload["modules"] if m["name"] == "etrange")
        self.assertEqual(etrange["textes"]["fr"],
                         {"description": "", "question": ""})

    def test_textes_fr_modules_reels_du_repertoire(self):
        """Des modules réels du dépôt : textes.fr égal au frontmatter.

        Le module noyau, sans question, donne une chaîne vide — pas de clé
        absente sous fr.
        """
        for nom in ("noyau.md", "construction.md"):
            source = SCRIPTS.parent / "IA/system/modules" / nom
            self.ecrire("IA/system/modules/" + nom,
                        source.read_text(encoding="utf-8"))
        payload, _ = self._json()
        frontmatter = {m["name"]: m for m in MOD.lire_modules(self.racine)}
        for m in payload["modules"]:
            src = frontmatter[m["name"]]
            self.assertEqual(m["textes"]["fr"]["description"],
                             src.get("description", ""), m["name"])
            self.assertEqual(m["textes"]["fr"]["question"],
                             src.get("question", ""), m["name"])
        noyau = next(m for m in payload["modules"] if m["name"] == "noyau")
        self.assertEqual(noyau["textes"]["fr"]["question"], "")

    def test_textes_en_presents_et_egaux_au_frontmatter(self):
        """textes.en : description_en/question_en du frontmatter, garde non-str."""
        self.ecrire("IA/system/modules/anglais.md",
                    "---\nschema: 1\nkind: module\nname: anglais\n"
                    "essentiel: false\ndescription: Desc FR.\n"
                    "description_en: English description.\n"
                    "question: Question FR ?\nquestion_en: English question?\n"
                    "---\n\nCorps.\n")
        payload, _ = self._json()
        m = next(m for m in payload["modules"] if m["name"] == "anglais")
        self.assertEqual(m["textes"]["en"],
                         {"description": "English description.",
                          "question": "English question?"})

    def test_textes_en_vide_si_absent_ou_non_str(self):
        """Clé absente ou non-str -> "", comme pour le FR."""
        self.ecrire("IA/system/modules/etrange-en.md",
                    "---\nschema: 1\nkind: module\nname: etrange-en\n"
                    "essentiel: false\ndescription_en:\nquestion_en: 42\n"
                    "---\n\nCorps.\n")
        payload, _ = self._json()
        m = next(m for m in payload["modules"] if m["name"] == "etrange-en")
        self.assertEqual(m["textes"]["en"], {"description": "", "question": ""})

    def test_textes_en_modules_reels_du_repertoire(self):
        """Modules réels du dépôt : textes.en égaux aux champs *_en du frontmatter."""
        for nom in ("noyau.md", "construction.md"):
            source = SCRIPTS.parent / "IA/system/modules" / nom
            self.ecrire("IA/system/modules/" + nom,
                        source.read_text(encoding="utf-8"))
        payload, _ = self._json()
        frontmatter = {m["name"]: m for m in MOD.lire_modules(self.racine)}
        for m in payload["modules"]:
            src = frontmatter[m["name"]]
            self.assertEqual(m["textes"]["en"]["description"],
                             src.get("description_en", ""), m["name"])
            self.assertEqual(m["textes"]["en"]["question"],
                             src.get("question_en", ""), m["name"])

    def test_textes_fr_cles_historiques_intactes(self):
        """L'ajout est purement additif : clés historiques inchangées,
        schema_version reste 1, sortie sur une ligne."""
        self.ecrire("IA/system/modules/avec-requis.md",
                    "---\nschema: 1\nkind: module\nname: avec-requis\n"
                    "essentiel: true\nrequiert:\n  - noyau\n"
                    "description: Un requis.\n---\n\nCorps.\n")
        self.ecrire("IA/system/modules/noyau.md",
                    "---\nschema: 1\nkind: module\nname: noyau\n"
                    "essentiel: true\n"
                    "description: Le socle.\n---\n\nCorps.\n")
        payload, brut = self._json()
        self.assertEqual(1, len(brut.strip().splitlines()))
        self.assertEqual(payload["schema_version"], 1)
        par_nom = {m["name"]: m for m in payload["modules"]}
        for m in payload["modules"]:
            self.assertEqual(set(m) - {"textes"},
                             {"name", "essentiel", "requiert", "verdict"})
        self.assertTrue(par_nom["avec-requis"]["essentiel"])
        self.assertEqual(par_nom["avec-requis"]["requiert"], ["noyau"])
        self.assertIn(par_nom["avec-requis"]["verdict"], (True, False, None))

    def test_verdict_true_et_false(self):
        """Une sonde positive rend true, une sonde négative rend false."""
        (self.parent / "present.txt").write_text("ici", encoding="utf-8")
        self.ecrire("IA/system/modules/present.md",
                    "---\nschema: 1\nkind: module\nname: present\n"
                    "description: Présent.\nessentiel: false\n"
                    "sondes:\n  - fichier:%s\n---\n\nCorps.\n"
                    % (self.parent / "present.txt"))
        self.ecrire("IA/system/modules/absent.md",
                    "---\nschema: 1\nkind: module\nname: absent\n"
                    "description: Absent.\nessentiel: false\n"
                    "sondes:\n  - fichier:%s\n---\n\nCorps.\n"
                    % (self.parent / "absent.txt"))
        payload, _ = self._json()
        modules = {m["name"]: m for m in payload["modules"]}
        self.assertIs(modules["present"]["verdict"], True)
        self.assertIs(modules["absent"]["verdict"], False)

    def test_json_exige_sonder_et_paires_interdites(self):
        """`--json` sans `--sonder`, et toute paire interdite : exit ≠ 0, stdout vide."""
        cas = [
            ("--json",),
            ("--sonder", "--appliquer"),
            ("--sonder", "--installer", str(self.cible())),
            ("--sonder", "--agents"),
            ("--sonder", "--modules", "noyau"),
            ("--sonder", "--tout"),
            ("--sonder", "--rejouer"),
            ("--tout", "--modules", "noyau"),
            ("--tout", "--rejouer"),
        ]
        for arguments in cas:
            resultat = self.lancer(*arguments)
            self.assertNotEqual(resultat.returncode, 0,
                                "cas accepté à tort : %s" % (arguments,))
            self.assertEqual(resultat.stdout, "",
                             "stdout non vide pour : %s" % (arguments,))

    def test_entrees_accentuees_echappees(self):
        """ensure_ascii : un nom accentué sort en \\uXXXX, jamais en UTF-8 brut."""
        self.ecrire("IA/system/modules/réseau.md",
                    "---\nschema: 1\nkind: module\nname: réseau\n"
                    "description: Réseau.\nessentiel: false\n---\n\nCorps.\n")
        _, brut = self._json()
        self.assertIn("r\\u00e9seau", brut)
        self.assertNotIn("réseau", brut)

    def test_sonder_json_n_ecrit_rien(self):
        """`--sonder --json` sonde sans rien écrire : pas d'AGENTS.md, pas de profil."""
        resultat = self.lancer("--sonder", "--json")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertFalse(self.agents_md().exists(),
                         "--sonder --json a écrit un AGENTS.md")
        self.assertFalse((self.racine / MOD.NOM_PROFIL).exists(),
                         "--sonder --json a écrit un profil")

    def test_sonder_texte_conserve_le_verdict_humain(self):
        """Le chemin humain `--sonder` (sans --json) garde sa sortie lisible."""
        resultat = self.lancer("--sonder")
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("Verdict des sondes", resultat.stdout)


class TestRegenerationApresUnEchec(BaseInstalleur):
    def test_des_sommaires_en_echec_n_empechent_ni_les_index_ni_le_verificateur(self):
        for script, code in (("regenerate_sommaire", 3), ("regenerate_index", 0),
                             ("verifier_coffre", 0)):
            self.ecrire("scripts/%s.py" % script,
                        "import sys\nprint('passage de %s')\n"
                        "open('%s.vu', 'w').close()\nsys.exit(%d)\n" % (script, script, code))
        with redirect_stdout(StringIO()):
            self.assertEqual(3, INS.regenerer(self.racine))
        self.assertTrue((self.racine / "regenerate_index.vu").is_file())
        self.assertTrue((self.racine / "verifier_coffre.vu").is_file())

    def test_le_premier_code_d_echec_l_emporte_sur_celui_du_verificateur(self):
        for script, code in (("regenerate_sommaire", 0), ("regenerate_index", 3),
                             ("verifier_coffre", 4)):
            self.ecrire("scripts/%s.py" % script, "import sys\nsys.exit(%d)\n" % code)
        with redirect_stdout(StringIO()):
            self.assertEqual(3, INS.regenerer(self.racine))


if __name__ == "__main__":
    unittest.main()
