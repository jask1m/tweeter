# Tweeter

With Docker Desktop running, start Tweeter from the project root:

```sh
docker compose up --build
```

Open [Tweeter](http://localhost:5173) or [the FastAPI docs](http://localhost:8000/docs).
Compose waits for PostgreSQL, applies Alembic migrations, and seeds a fresh database before starting the frontend. A new demo has one tweet each from Arthur Nguyen, Maya Chen, and Jordan Patel. All actions use Arthur’s account.

Try retweeting Maya’s tweet, opening its comments, and adding a reply. The original and retweet share the same counts. Following someone changes their button in People and leaves the global feed intact.

Stop with Ctrl+C or `docker compose down`. Run the startup command again to resume with the same data. The PostgreSQL volume preserves posts, comments, follows, and deletions. Automatic startup seeds only when there are no user records.

## Development

The Svelte frontend uses shadcn-svelte and Vite. Source changes under `frontend/src` reload in the browser. The browser calls `/api` on the frontend origin and Vite forwards those requests to FastAPI. Rebuild after changing frontend dependencies or backend code.

```sh
docker compose exec frontend npm run check
docker compose exec frontend npm run build
docker compose exec api alembic current
```

For schema changes, add an Alembic revision under `backend/migrations/versions/`. The API uses Psycopg and handwritten SQL. Alembic uses SQLAlchemy Core for migrations. If an existing database has tables created manually, reconcile its schema with the migration history before startup.
