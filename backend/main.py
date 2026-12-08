from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from db import DbConnection
from demo import DEMO_USER_ID

app = FastAPI(title="Tweeter API")


class TweetInput(BaseModel):
    body: str


def validate_tweet_body(body: str) -> None:
    if not body.strip() or len(body) > 500:
        raise HTTPException(status_code=422, detail="Tweet body must be 1 to 500 characters")


@app.get("/health")
def health():
    return {"status": "ok"}


# verify connection to db
@app.get("/health/db")
def database_health(db: DbConnection) -> dict[str, int]:
    row = db.execute("SELECT 1").fetchone()
    return {"result": row[0]}


@app.get("/users")
def list_users(db: DbConnection) -> list[dict[str, int | str | bool]]:
    # get user ids and names, with the demo user first
    rows = db.execute(
        """
        SELECT
            users.user_id,
            users.name,
            EXISTS (
                SELECT 1
                FROM follows
                WHERE follows.follower_id = %s
                  AND follows.followee_id = users.user_id
            ) AS is_following
        FROM users
        ORDER BY (users.user_id = %s) DESC, users.user_id
        """,
        (DEMO_USER_ID, DEMO_USER_ID),
    ).fetchall()
    return [
        {"user_id": row[0], "name": row[1], "is_following": row[2]}
        for row in rows
    ]


@app.post("/tweets", status_code=201)
def create_tweet(tweet: TweetInput, db: DbConnection) -> dict[str, int | str]:
    validate_tweet_body(tweet.body)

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


@app.put("/tweets/{tweet_id}", status_code=204)
def edit_tweet(tweet_id: int, tweet: TweetInput, db: DbConnection) -> None:
    validate_tweet_body(tweet.body)
    updated = db.execute(
        "UPDATE tweets SET body = %s WHERE tweet_id = %s AND user_id = %s",
        (tweet.body, tweet_id, DEMO_USER_ID),
    )
    if updated.rowcount == 0:
        if db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Tweet not found")
        raise HTTPException(status_code=403, detail="You can only edit your own tweets")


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


@app.put("/users/{user_id}/follow", status_code=204)
def follow_user(user_id: int, db: DbConnection) -> None:
    # do not let a user follow themselves
    if user_id == DEMO_USER_ID:
        raise HTTPException(status_code=422, detail="You cannot follow yourself")

    # make sure the user exists before following them
    row = db.execute("SELECT 1 FROM users WHERE user_id = %s", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")

    # only add the follow if it is not already there
    db.execute(
        """
        INSERT INTO follows (follower_id, followee_id)
        VALUES (%s, %s)
        ON CONFLICT (follower_id, followee_id) DO NOTHING
        """,
        (DEMO_USER_ID, user_id),
    )


@app.delete("/users/{user_id}/follow", status_code=204)
def unfollow_user(user_id: int, db: DbConnection) -> None:
    # make sure the user exists before unfollowing them
    row = db.execute("SELECT 1 FROM users WHERE user_id = %s", (user_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="User not found")

    db.execute(
        "DELETE FROM follows WHERE follower_id = %s AND followee_id = %s",
        (DEMO_USER_ID, user_id),
    )


@app.put("/tweets/{tweet_id}/like", status_code=204)
def like_tweet(tweet_id: int, db: DbConnection) -> None:
    # make sure the tweet exists before liking it
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # only add the like if it is not already there
    db.execute(
        """
        INSERT INTO likes (user_id, tweet_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, tweet_id) DO NOTHING
        """,
        (DEMO_USER_ID, tweet_id),
    )


@app.delete("/tweets/{tweet_id}/like", status_code=204)
def unlike_tweet(tweet_id: int, db: DbConnection) -> None:
    # make sure the tweet exists before removing the like
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    db.execute(
        "DELETE FROM likes WHERE user_id = %s AND tweet_id = %s",
        (DEMO_USER_ID, tweet_id),
    )


@app.put("/tweets/{tweet_id}/retweet", status_code=204)
def retweet(tweet_id: int, db: DbConnection) -> None:
    # make sure the original tweet exists before sharing it
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # only add the retweet if it is not already there
    db.execute(
        """
        INSERT INTO retweets (user_id, tweet_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, tweet_id) DO NOTHING
        """,
        (DEMO_USER_ID, tweet_id),
    )


@app.delete("/tweets/{tweet_id}/retweet", status_code=204)
def undo_retweet(tweet_id: int, db: DbConnection) -> None:
    # make sure the tweet exists before removing the retweet
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    db.execute(
        "DELETE FROM retweets WHERE user_id = %s AND tweet_id = %s",
        (DEMO_USER_ID, tweet_id),
    )


@app.post("/tweets/{tweet_id}/comments", status_code=201)
def create_comment(
    tweet_id: int, comment: TweetInput, db: DbConnection
) -> dict[str, int | str]:
    # do not allow empty comments or comments longer than 500 characters
    if not comment.body.strip() or len(comment.body) > 500:
        raise HTTPException(status_code=422, detail="Comment body must be 1 to 500 characters")

    # make sure the tweet exists before adding a comment
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # save the comment as the demo user
    row = db.execute(
        """
        INSERT INTO comments (tweet_id, user_id, body)
        VALUES (%s, %s, %s)
        RETURNING comment_id, tweet_id, user_id, body, created_at
        """,
        (tweet_id, DEMO_USER_ID, comment.body),
    ).fetchone()
    return {
        "comment_id": row[0],
        "tweet_id": row[1],
        "user_id": row[2],
        "body": row[3],
        "created_at": row[4].isoformat(),
    }


@app.get("/tweets/{tweet_id}/comments")
def list_comments(tweet_id: int, db: DbConnection) -> list[dict[str, int | str]]:
    # return 404 only when the tweet does not exist
    row = db.execute("SELECT 1 FROM tweets WHERE tweet_id = %s", (tweet_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # get comments from oldest to newest
    rows = db.execute(
        """
        SELECT comments.comment_id, users.name, comments.body, comments.created_at
        FROM comments
        JOIN users ON users.user_id = comments.user_id
        WHERE comments.tweet_id = %s
        ORDER BY comments.created_at, comments.comment_id
        """,
        (tweet_id,),
    ).fetchall()
    return [
        {
            "comment_id": row[0],
            "author": row[1],
            "body": row[2],
            "created_at": row[3].isoformat(),
        }
        for row in rows
    ]


@app.get("/feed")
def get_feed(db: DbConnection) -> list[dict[str, int | str | bool | None]]:
    # combine normal tweets and retweets into one feed
    rows = db.execute(
        """
        WITH feed_items AS (
            SELECT
                'tweet'::text AS activity_type,
                tweets.tweet_id,
                tweets.user_id AS author_id,
                authors.name AS author,
                tweets.body,
                tweets.created_at AS activity_at,
                NULL::integer AS retweeted_by_id,
                NULL::varchar(80) AS retweeted_by,
                NULL::timestamp with time zone AS retweeted_at
            FROM tweets
            JOIN users AS authors ON authors.user_id = tweets.user_id

            UNION ALL

            SELECT
                'retweet'::text AS activity_type,
                tweets.tweet_id,
                tweets.user_id AS author_id,
                authors.name AS author,
                tweets.body,
                retweets.created_at AS activity_at,
                retweets.user_id AS retweeted_by_id,
                sharers.name AS retweeted_by,
                retweets.created_at AS retweeted_at
            FROM retweets
            JOIN tweets ON tweets.tweet_id = retweets.tweet_id
            JOIN users AS authors ON authors.user_id = tweets.user_id
            JOIN users AS sharers ON sharers.user_id = retweets.user_id
        )
        SELECT
            feed_items.*,
            (SELECT COUNT(*) FROM likes WHERE likes.tweet_id = feed_items.tweet_id) AS like_count,
            (SELECT COUNT(*) FROM comments WHERE comments.tweet_id = feed_items.tweet_id) AS comment_count,
            (SELECT COUNT(*) FROM retweets WHERE retweets.tweet_id = feed_items.tweet_id) AS retweet_count,
            EXISTS (
                SELECT 1 FROM likes
                WHERE likes.tweet_id = feed_items.tweet_id AND likes.user_id = %s
            ) AS has_liked,
            EXISTS (
                SELECT 1 FROM retweets
                WHERE retweets.tweet_id = feed_items.tweet_id AND retweets.user_id = %s
            ) AS has_retweeted
        FROM feed_items
        ORDER BY feed_items.activity_at DESC, feed_items.tweet_id DESC
        """,
        (DEMO_USER_ID, DEMO_USER_ID),
    ).fetchall()
    return [
        {
            "activity_type": row[0],
            "tweet_id": row[1],
            "author_id": row[2],
            "author": row[3],
            "body": row[4],
            "activity_at": row[5].isoformat(),
            "retweeted_by_id": row[6],
            "retweeted_by": row[7],
            "retweeted_at": row[8].isoformat() if row[8] is not None else None,
            "like_count": row[9],
            "comment_count": row[10],
            "retweet_count": row[11],
            "has_liked": row[12],
            "has_retweeted": row[13],
        }
        for row in rows
    ]
