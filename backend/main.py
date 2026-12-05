from fastapi import FastAPI

from db import DbConnection

app = FastAPI(title="Tweeter API")


@app.get("/health")
def health():
    return {"status": "ok"}


# verify connection to db
@app.get("/health/db")
def database_health(db: DbConnection) -> dict[str, int]:
    row = db.execute("SELECT 1").fetchone()
    return {"result": row[0]}
