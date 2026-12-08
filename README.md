# Tweeter

## Project overview

Tweeter is a text-based social app with a shared Home Feed. Users can publish short tweets, reply, like, retweet, and follow other accounts. The feed shows original tweets and retweets from everyone, newest activity first. The demo runs as Arthur Nguyen.

## Dependencies and required software

Install Docker Desktop, or Docker Engine with the Docker Compose v2 plugin. Run `docker compose version` to check that Compose is available. The containers supply the application dependencies.

| Service | Software |
| --- | --- |
| Frontend | Node.js 24, Svelte, shadcn-svelte, and Vite |
| API | Python 3.13, FastAPI, Uvicorn, and Psycopg |
| Database | PostgreSQL 18, with schema migrations run by Alembic in the API container |

## Set up and run

Clone or download the [Tweeter repository](https://github.com/jask1m/tweeter), then open a terminal in the directory containing `compose.yaml`. With Docker running and ports 5173 and 8000 available, start the app with one command.

```sh
docker compose up --build -d --wait
```

Open [Tweeter](http://localhost:5173) or explore the endpoints in the [FastAPI docs](http://localhost:8000/docs). On first startup, the API applies the migrations and seeds 15 original tweets, five each from Arthur Nguyen, Maya Chen, and Jordan Patel.

Try retweeting Maya’s tweet, opening its comments, and adding a reply. The original and retweet share the same counts. Following someone changes their button in People and leaves the global feed intact.

Stop the app with `docker compose down`. Run the startup command again to resume with the same data. The `postgres_data` volume preserves activity across restarts, and startup seeds only when the users table is empty.

## Database connection

Compose supplies the database settings automatically. The API and Alembic connect to `db:5432` on the internal Compose network using `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` from the shared environment block in [compose.yaml](compose.yaml). For the default local setup, the database and user are both named `tweeter`. The browser connects through the API.

To verify the API can query PostgreSQL, open the [database health endpoint](http://localhost:8000/health/db). A healthy connection returns `{"result":1}`. To run SQL directly, open the PostgreSQL client inside the database container.

```sh
docker compose exec db psql -U tweeter -d tweeter
```

At the `psql` prompt, run `SELECT COUNT(*) FROM tweets;` to count original tweets. A fresh demo returns 15. Enter `\q` to exit.

## Development

The Svelte frontend uses shadcn-svelte and Vite. Source changes under `frontend/src` reload in the browser. The browser calls `/api` on the frontend origin and Vite forwards those requests to FastAPI. Rebuild after changing frontend dependencies or backend code.

```sh
docker compose exec frontend npm run check
docker compose exec frontend npm run build
docker compose exec api alembic current
```

For schema changes, add an Alembic revision under `backend/migrations/versions/`. The API uses Psycopg and handwritten SQL. Alembic uses SQLAlchemy Core for migrations. If an existing database has tables created manually, reconcile its schema with the migration history before startup.
