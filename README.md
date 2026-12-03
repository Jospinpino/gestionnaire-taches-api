# API de gestion des tâches

API REST développée avec **Flask** pour gérer des tâches. Les données sont stockées dans une base **SQLite** locale et accessibles au format JSON, avec validation des entrées et tests unitaires.

## Fonctionnalités

- Création, consultation, modification et suppression de tâches
- Filtrage des tâches par statut
- Statistiques : nombre de tâches par statut
- Validation des données (titre obligatoire, priorité et statut contrôlés)
- Réponses d'erreur en JSON (codes 400 et 404)
- Tests unitaires avec `unittest`

## Technologies

- Python 3
- Flask 3
- SQLite
- unittest

## Structure du projet

```
gestionnaire-taches-api/
├── app.py            # Application Flask et points d'accès de l'API
├── test_app.py       # Tests unitaires
├── requirements.txt  # Dépendances
└── README.md
```

## Installation

```bash
git clone https://github.com/Jospinpino/gestionnaire-taches-api.git
cd gestionnaire-taches-api
pip install -r requirements.txt
```

## Démarrer le serveur

```bash
python app.py
```

L'API est disponible à l'adresse `http://localhost:5000`. La base de données est créée automatiquement au premier lancement.

## Exécuter les tests

```bash
python -m unittest test_app.py -v
```

## Points d'accès disponibles

| Méthode | Adresse | Description |
|---|---|---|
| GET | `/api/sante` | Vérifie que l'API fonctionne |
| GET | `/api/taches` | Liste les tâches (filtre facultatif `?statut=a_faire\|en_cours\|terminee`) |
| GET | `/api/taches/<id>` | Récupère une tâche |
| GET | `/api/taches/statistiques` | Fournit le nombre de tâches par statut |
| POST | `/api/taches` | Crée une tâche (`titre` obligatoire, `priorite` et `statut` facultatifs) |
| PATCH | `/api/taches/<id>` | Modifie une tâche |
| DELETE | `/api/taches/<id>` | Supprime une tâche |

Les champs d'une tâche sont `id`, `titre`, `priorite`, `statut` et `cree_le`. Les réponses d'erreur utilisent le champ `erreur`.

**Valeurs acceptées**

- Statuts : `a_faire`, `en_cours`, `terminee`
- Priorités : `basse`, `moyenne`, `haute`

**Codes de réponse** : `200` succès, `201` création, `204` suppression, `400` données invalides, `404` tâche introuvable.

## Exemple de création

```bash
curl -X POST http://localhost:5000/api/taches \
  -H "Content-Type: application/json" \
  -d '{"titre": "Préparer la démonstration", "priorite": "haute", "statut": "a_faire"}'
```

Sous PowerShell :

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/taches `
  -ContentType "application/json" `
  -Body '{"titre": "Préparer la démonstration", "priorite": "haute", "statut": "a_faire"}'
```

## Auteur

**Jospin FALETI**, étudiant en Génie Logiciel à l'IFRI (Université d'Abomey-Calavi, Bénin)
[LinkedIn](https://linkedin.com/in/jospin-faleti-9a6a0124a) · [Portfolio](https://jospinpino.github.io/jospin-portfolio)