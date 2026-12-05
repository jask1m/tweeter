from fastapi import FastAPI

from db import DbConnection
from demo import DEMO_USER_ID

app = FastAPI(title="Tweeter API")


@app.get("/health")
def health():
    return {"status": "ok"}


# verify connection to db
@app.get("/health/db")
def database_health(db: DbConnection) -> dict[str, int]:
    row = db.execute("SELECT 1").fetchone()
    return {"result": row[0]}


@app.get("/users")
def list_users(db: DbConnection) -> list[dict[str, int | str]]:
    # get user ids and names, with the demo user first
    rows = db.execute(
        """
        SELECT user_id, name
        FROM users
        ORDER BY (user_id = %s) DESC, user_id
        """,
        (DEMO_USER_ID,),
    ).fetchall()
    return [{"user_id": row[0], "name": row[1]} for row in rows]
