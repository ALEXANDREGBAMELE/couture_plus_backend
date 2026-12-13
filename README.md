# Atelier+ API

## Lancer avec Docker

Copier `.env.example` vers `.env`, puis créer deux secrets aléatoires différents
d'au moins 32 caractères pour `JWT_SECRET` et `ORDER_SYNC_TOKEN`. Lancer ensuite
le backend depuis ce dossier.

```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

L'API écoute sur `http://localhost:8000`. Vérifier `/health` et ouvrir `/docs`.
La base SQLite est conservée dans le volume Docker `atelierplus_data` lors des
redémarrages et reconstructions. Pour arrêter le service, lancer
`docker compose down`. Supprimer le volume avec `docker compose down -v`
efface définitivement la base sauvegardée.

## Démarrage local sans Docker

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Connexion Expo

Configurer `EXPO_PUBLIC_API_URL` et `EXPO_PUBLIC_ORDER_SYNC_TOKEN` dans le `.env`
du frontend. Le jeton doit correspondre à `ORDER_SYNC_TOKEN` du backend.
Pour le web local, utiliser `http://localhost:8000`. Pour l'émulateur Android,
utiliser `http://10.0.2.2:8000`. Pour un téléphone sur le même réseau, utiliser
l'adresse IP locale du PC. Redémarrer Expo après modification du `.env`.

La synchronisation des commandes démarre à l'ouverture de l'application,
au retour du réseau et au retour au premier plan, puis réessaie périodiquement.
SQLite sur le téléphone reste utilisable hors ligne.

## Migrations du schéma (Alembic)

Le schéma est géré par Alembic (dossier `alembic/`). L'API applique les
migrations au démarrage (`app/db_migrations.py`) ; `/ready` ne répond qu'une
fois la base à jour. Une base créée avant Alembic est mise au niveau du schéma
de départ (`0001_baseline`) puis marquée, sans perte de données. Les scripts du
dossier `migrations/` sont historiques : ils servent uniquement à cette mise à
niveau.

Après avoir modifié un modèle :

```bash
alembic revision --autogenerate -m "description du changement"
# relire le fichier créé dans alembic/versions/, puis :
alembic upgrade head
```

Le test `tests/test_migrations.py` échoue si un modèle change sans migration.

## Tests et CI

```bash
pip install -r requirements-dev.txt
ruff check app tests alembic
pytest -q                      # base SQLite temporaire
TEST_DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/base_vide pytest -q
```

GitHub Actions (`.github/workflows/ci.yml`) lance le lint et les tests sur
SQLite et PostgreSQL 16, et construit l'image Docker, à chaque push sur `main`
et pour chaque pull request.
# Administration and user support

Set `SUPERADMIN_EMAILS` in the deployment environment to a comma-separated list
of trusted account emails. Those accounts receive the `superadmin` role on their
next successful sign-in. Never accept a role from public registration data.
Superadmins can list accounts, change account roles, and manage support tickets
through the `/admin` API. Keep at least one superadmin account active.

Authenticated users can submit and review their own requests at
`/support/tickets`. Ticket access is scoped to the authenticated account.

The API applies the role-column upgrade at startup. Migration
`003_roles_and_support.sql` is also provided for managed database deployments.
