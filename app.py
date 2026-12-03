import sqlite3
from pathlib import Path

from flask import Flask, g, jsonify, request

CHEMIN_BASE = Path(__file__).parent / "taskflow.db"
STATUTS_VALIDES = {"a_faire", "en_cours", "terminee"}
PRIORITES_VALIDES = {"basse", "moyenne", "haute"}


def obtenir_base():
    if "db" not in g:
        g.db = sqlite3.connect(CHEMIN_BASE)
        g.db.row_factory = sqlite3.Row
    return g.db


def initialiser_base():
    connexion = sqlite3.connect(CHEMIN_BASE)
    try:
        connexion.execute("BEGIN")
        tables = {
            ligne[0]
            for ligne in connexion.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        if "taches" not in tables:
            connexion.execute(
                """
                CREATE TABLE taches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    titre TEXT NOT NULL,
                    priorite TEXT NOT NULL DEFAULT 'moyenne',
                    statut TEXT NOT NULL DEFAULT 'a_faire',
                    cree_le TEXT NOT NULL DEFAULT (datetime('now'))
                )
                """
            )
            if "tasks" in tables:
                connexion.execute(
                    """
                    INSERT INTO taches (id, titre, priorite, statut, cree_le)
                    SELECT
                        id,
                        title,
                        CASE priority
                            WHEN 'low' THEN 'basse'
                            WHEN 'medium' THEN 'moyenne'
                            WHEN 'high' THEN 'haute'
                            ELSE priority
                        END,
                        CASE status
                            WHEN 'todo' THEN 'a_faire'
                            WHEN 'doing' THEN 'en_cours'
                            WHEN 'done' THEN 'terminee'
                            ELSE status
                        END,
                        created_at
                    FROM tasks
                    """
                )
                connexion.execute("DROP TABLE tasks")

        connexion.commit()
    except Exception:
        connexion.rollback()
        raise
    finally:
        connexion.close()


def create_app(db_path=None):
    app = Flask(__name__)

    global CHEMIN_BASE
    if db_path:
        CHEMIN_BASE = Path(db_path)

    initialiser_base()

    @app.teardown_appcontext
    def fermer_base(exception=None):
        base = g.pop("db", None)
        if base is not None:
            base.close()

    def convertir_tache_en_dict(ligne):
        return {
            "id": ligne["id"],
            "titre": ligne["titre"],
            "priorite": ligne["priorite"],
            "statut": ligne["statut"],
            "cree_le": ligne["cree_le"],
        }

    @app.get("/api/taches")
    def lister_taches():
        statut = request.args.get("statut")
        base = obtenir_base()
        if statut:
            if statut not in STATUTS_VALIDES:
                return jsonify({"erreur": f"Filtre de statut invalide : {statut}"}), 400
            lignes = base.execute(
                "SELECT * FROM taches WHERE statut = ? ORDER BY id DESC", (statut,)
            ).fetchall()
        else:
            lignes = base.execute("SELECT * FROM taches ORDER BY id DESC").fetchall()
        return jsonify([convertir_tache_en_dict(ligne) for ligne in lignes])

    @app.get("/api/taches/statistiques")
    def statistiques_taches():
        base = obtenir_base()
        lignes = base.execute(
            "SELECT statut, COUNT(*) as nombre FROM taches GROUP BY statut"
        ).fetchall()
        statistiques = {statut: 0 for statut in STATUTS_VALIDES}
        for ligne in lignes:
            statistiques[ligne["statut"]] = ligne["nombre"]
        statistiques["total"] = sum(statistiques.values())
        return jsonify(statistiques)

    @app.get("/api/taches/<int:identifiant_tache>")
    def obtenir_tache(identifiant_tache):
        base = obtenir_base()
        ligne = base.execute(
            "SELECT * FROM taches WHERE id = ?", (identifiant_tache,)
        ).fetchone()
        if ligne is None:
            return jsonify({"erreur": "Tâche introuvable"}), 404
        return jsonify(convertir_tache_en_dict(ligne))

    @app.post("/api/taches")
    def creer_tache():
        donnees = request.get_json(silent=True) or {}
        titre = (donnees.get("titre") or "").strip()
        priorite = donnees.get("priorite", "moyenne")
        statut = donnees.get("statut", "a_faire")

        if not titre:
            return jsonify({"erreur": "Le titre est obligatoire"}), 400
        if priorite not in PRIORITES_VALIDES:
            return jsonify({"erreur": f"Priorité invalide : {priorite}"}), 400
        if statut not in STATUTS_VALIDES:
            return jsonify({"erreur": f"Statut invalide : {statut}"}), 400

        base = obtenir_base()
        curseur = base.execute(
            "INSERT INTO taches (titre, priorite, statut) VALUES (?, ?, ?)",
            (titre, priorite, statut),
        )
        base.commit()
        ligne = base.execute(
            "SELECT * FROM taches WHERE id = ?", (curseur.lastrowid,)
        ).fetchone()
        return jsonify(convertir_tache_en_dict(ligne)), 201

    @app.patch("/api/taches/<int:identifiant_tache>")
    def modifier_tache(identifiant_tache):
        base = obtenir_base()
        ligne = base.execute(
            "SELECT * FROM taches WHERE id = ?", (identifiant_tache,)
        ).fetchone()
        if ligne is None:
            return jsonify({"erreur": "Tâche introuvable"}), 404

        donnees = request.get_json(silent=True) or {}
        titre = donnees.get("titre", ligne["titre"])
        priorite = donnees.get("priorite", ligne["priorite"])
        statut = donnees.get("statut", ligne["statut"])

        if priorite not in PRIORITES_VALIDES:
            return jsonify({"erreur": f"Priorité invalide : {priorite}"}), 400
        if statut not in STATUTS_VALIDES:
            return jsonify({"erreur": f"Statut invalide : {statut}"}), 400

        base.execute(
            "UPDATE taches SET titre = ?, priorite = ?, statut = ? WHERE id = ?",
            (titre, priorite, statut, identifiant_tache),
        )
        base.commit()
        ligne = base.execute(
            "SELECT * FROM taches WHERE id = ?", (identifiant_tache,)
        ).fetchone()
        return jsonify(convertir_tache_en_dict(ligne))

    @app.delete("/api/taches/<int:identifiant_tache>")
    def supprimer_tache(identifiant_tache):
        base = obtenir_base()
        ligne = base.execute(
            "SELECT * FROM taches WHERE id = ?", (identifiant_tache,)
        ).fetchone()
        if ligne is None:
            return jsonify({"erreur": "Tâche introuvable"}), 404
        base.execute("DELETE FROM taches WHERE id = ?", (identifiant_tache,))
        base.commit()
        return "", 204

    @app.get("/api/sante")
    def etat_de_sante():
        return jsonify({"etat": "operationnel"})

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
