# tweeter

## Run with Docker Compose

Start Docker Desktop. Open a terminal in the project root and run:

```sh
docker compose up -d
```

To verify, run:

```sh
docker compose ps
```

## Create the application tables

After the API and database are running, build the latest API image and run the
checked-in Alembic migration:

```sh
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api alembic current
docker compose exec db psql -U tweeter -d tweeter -c '\\dt'
```

The tables should be `users`, `tweets`, `comments`, `follows`, `likes`, and
`retweets` (plus Alembic's version tracking table). Running `upgrade head`
again is safe: Alembic applies each revision only once. This first migration
creates tables; issue #2 will add sample data.

For a new schema change, add a new revision under
`backend/migrations/versions/`; do not edit an applied revision. The API still
uses Psycopg with handwritten SQL. Alembic uses SQLAlchemy Core only for schema
migrations, not an ORM for application data access.

The migration assumes an empty application schema. If you already created
these tables manually, reconcile the existing database before upgrading;
do not reset a volume containing data you need.

To stop and restart:

```sh
docker compose down
```
