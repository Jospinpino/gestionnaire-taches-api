

import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class TestsFluxTachesAPI(unittest.TestCase):
    def setUp(self):
        self.dossier_temporaire = tempfile.TemporaryDirectory()
        self.chemin_base = Path(self.dossier_temporaire.name) / "test.db"
        application = create_app(db_path=self.chemin_base)
        application.config.update(TESTING=True)
        self.client = application.test_client()

    def tearDown(self):
        self.dossier_temporaire.cleanup()

    def test_verifier_etat_de_sante(self):
        reponse = self.client.get("/api/sante")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.get_json(), {"etat": "operationnel"})

    def test_liste_des_taches_vide(self):
        reponse = self.client.get("/api/taches")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.get_json(), [])

    def test_creation_d_une_tache_exige_un_titre(self):
        reponse = self.client.post("/api/taches", json={"priorite": "haute"})
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(reponse.get_json()["erreur"], "Le titre est obligatoire")

    def test_creation_d_une_tache_refuse_une_priorite_invalide(self):
        reponse = self.client.post(
            "/api/taches", json={"titre": "Essai", "priorite": "urgente"}
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(reponse.get_json()["erreur"], "Priorité invalide : urgente")

    def test_creer_et_recuperer_une_tache(self):
        reponse = self.client.post(
            "/api/taches",
            json={
                "titre": "Rédiger les tests",
                "priorite": "haute",
                "statut": "a_faire",
            },
        )
        self.assertEqual(reponse.status_code, 201)
        tache_creee = reponse.get_json()
        self.assertEqual(tache_creee["titre"], "Rédiger les tests")
        self.assertEqual(tache_creee["priorite"], "haute")
        self.assertEqual(tache_creee["statut"], "a_faire")
        self.assertIn("cree_le", tache_creee)

        reponse = self.client.get(f"/api/taches/{tache_creee['id']}")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.get_json()["titre"], "Rédiger les tests")

    def test_recuperer_une_tache_absente_renvoie_404(self):
        reponse = self.client.get("/api/taches/9999")
        self.assertEqual(reponse.status_code, 404)
        self.assertEqual(reponse.get_json()["erreur"], "Tâche introuvable")

    def test_modifier_le_statut_d_une_tache(self):
        tache_creee = self.client.post(
            "/api/taches", json={"titre": "Livrer la fonctionnalité"}
        ).get_json()
        reponse = self.client.patch(
            f"/api/taches/{tache_creee['id']}", json={"statut": "en_cours"}
        )
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.get_json()["statut"], "en_cours")

    def test_modifier_une_tache_refuse_un_statut_invalide(self):
        tache_creee = self.client.post(
            "/api/taches", json={"titre": "Livrer la fonctionnalité"}
        ).get_json()
        reponse = self.client.patch(
            f"/api/taches/{tache_creee['id']}", json={"statut": "bloquee"}
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(reponse.get_json()["erreur"], "Statut invalide : bloquee")

    def test_supprimer_une_tache(self):
        tache_creee = self.client.post(
            "/api/taches", json={"titre": "Tâche temporaire"}
        ).get_json()
        reponse = self.client.delete(f"/api/taches/{tache_creee['id']}")
        self.assertEqual(reponse.status_code, 204)
        reponse = self.client.get(f"/api/taches/{tache_creee['id']}")
        self.assertEqual(reponse.status_code, 404)

    def test_route_des_statistiques(self):
        self.client.post("/api/taches", json={"titre": "Tâche A"})
        self.client.post(
            "/api/taches", json={"titre": "Tâche B", "statut": "terminee"}
        )
        reponse = self.client.get("/api/taches/statistiques")
        statistiques = reponse.get_json()
        self.assertEqual(statistiques["total"], 2)
        self.assertEqual(statistiques["terminee"], 1)
        self.assertEqual(statistiques["a_faire"], 1)
        self.assertEqual(statistiques["en_cours"], 0)

    def test_filtrer_les_taches_par_statut(self):
        self.client.post(
            "/api/taches", json={"titre": "Tâche A", "statut": "en_cours"}
        )
        self.client.post(
            "/api/taches", json={"titre": "Tâche B", "statut": "terminee"}
        )
        reponse = self.client.get("/api/taches?statut=en_cours")
        resultats = reponse.get_json()
        self.assertEqual(len(resultats), 1)
        self.assertEqual(resultats[0]["titre"], "Tâche A")

    def test_filtre_refuse_un_statut_invalide(self):
        reponse = self.client.get("/api/taches?statut=inconnu")
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(
            reponse.get_json()["erreur"], "Filtre de statut invalide : inconnu"
        )

    def test_ancienne_base_est_migree_en_conservant_ses_donnees(self):
        chemin_ancienne_base = Path(self.dossier_temporaire.name) / "ancienne.db"
        connexion = sqlite3.connect(chemin_ancienne_base)
        try:
            connexion.execute(
                """
                CREATE TABLE tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'medium',
                    status TEXT NOT NULL DEFAULT 'todo',
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            curseur = connexion.execute(
                "INSERT INTO tasks (title, priority, status) VALUES (?, ?, ?)",
                ("Tâche existante", "high", "done"),
            )
            connexion.commit()
            identifiant_tache = curseur.lastrowid
        finally:
            connexion.close()

        application = create_app(db_path=chemin_ancienne_base)
        client = application.test_client()
        reponse = client.get(f"/api/taches/{identifiant_tache}")
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.get_json()["priorite"], "haute")
        self.assertEqual(reponse.get_json()["statut"], "terminee")

        connexion = sqlite3.connect(chemin_ancienne_base)
        try:
            tables = {
                ligne[0]
                for ligne in connexion.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            self.assertIn("taches", tables)
            self.assertNotIn("tasks", tables)
            colonnes = connexion.execute("PRAGMA table_info(taches)").fetchall()
            self.assertEqual(
                [colonne[1] for colonne in colonnes],
                ["id", "titre", "priorite", "statut", "cree_le"],
            )
            valeurs_par_defaut = {
                colonne[1]: colonne[4] for colonne in colonnes
            }
            self.assertEqual(valeurs_par_defaut["priorite"], "'moyenne'")
            self.assertEqual(valeurs_par_defaut["statut"], "'a_faire'")
            tache_stockee = connexion.execute(
                "SELECT titre, priorite, statut FROM taches WHERE id = ?",
                (identifiant_tache,),
            ).fetchone()
            self.assertEqual(
                tache_stockee, ("Tâche existante", "haute", "terminee")
            )
        finally:
            connexion.close()


if __name__ == "__main__":
    unittest.main()
