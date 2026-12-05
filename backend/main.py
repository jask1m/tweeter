from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from db import DbConnection
from demo import DEMO_USER_ID

app = FastAPI(title="Tweeter API")


class TweetInput(BaseModel):
    body: str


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


@app.post("/tweets", status_code=201)
def create_tweet(tweet: TweetInput, db: DbConnection) -> dict[str, int | str]:
    # do not allow empty tweets or tweets longer than 500 characters
    if not tweet.body.strip() or len(tweet.body) > 500:
        raise HTTPException(status_code=422, detail="Tweet body must be 1 to 500 characters")

    # save the new tweet as the demo user
    row = db.execute(
        """
        INSERT INTO tweets (user_id, body)
        VALUES (%s, %s)
        RETURNING tweet_id, user_id, body, created_at
        """,
        (DEMO_USER_ID, tweet.body),
    ).fetchone()
    return {
        "tweet_id": row[0],
        "user_id": row[1],
        "body": row[2],
        "created_at": row[3].isoformat(),
    }


@app.delete("/tweets/{tweet_id}", status_code=204)
def delete_tweet(tweet_id: int, db: DbConnection) -> None:
    # find the tweet first so we can give the right error message
    row = db.execute(
        "SELECT user_id FROM tweets WHERE tweet_id = %s", (tweet_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")
    if row[0] != DEMO_USER_ID:
        raise HTTPException(status_code=403, detail="You can only delete your own tweets")

    db.execute("DELETE FROM tweets WHERE tweet_id = %s", (tweet_id,))
