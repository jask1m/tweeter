import argparse
import os

import psycopg

from demo import DEMO_USER_ID


# fixed ids keep the demo users the same each time
USERS = [
    (DEMO_USER_ID, "Arthur Nguyen", "arthur@example.com", 20, "United States"),
    (2, "Maya Chen", "maya@example.com", 22, "United States"),
    (3, "Jordan Patel", "jordan@example.com", 21, "Canada"),
]

# sample tweets for the demo users
TWEETS = [
    (DEMO_USER_ID, "Welcome to Tweeter! This is my first post."),
    (2, "Building a database-backed app is starting to click."),
    (3, "Looking forward to seeing this project grow."),
    (DEMO_USER_ID, "test1"),
    (2, "abc"),
    (3, "def"),
    (DEMO_USER_ID, "test2"),
    (2, "Good Morning"),
    (3, "Hello World"),
    (DEMO_USER_ID, "ghi"),
    (2, "jkl"),
    (3, "Database"),
    (DEMO_USER_ID, "Docker"),
    (2, "I hope this works"),
    (3, "mno"),
]


def main(*, if_empty: bool = False) -> None:
    with psycopg.connect(
        host="db",
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    ) as connection:
        with connection.cursor() as cursor:
            # Serialize startup and manual seeds so both see the last committed seed.
            cursor.execute("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE")
            if if_empty and cursor.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                print("Existing accounts found. Keeping saved demo activity.")
                return

            for user in USERS:
                # only add the user if it is not already there
                cursor.execute(
                    """
                    INSERT INTO users (user_id, name, contact, age, country)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (user_id) DO NOTHING
                    """,
                    user,
                )

            # make future user ids start after the demo users
            cursor.execute(
                """
                SELECT setval(
                    pg_get_serial_sequence('users', 'user_id'),
                    (SELECT MAX(user_id) FROM users)
                )
                """
            )

            for user_id, body in TWEETS:
                # only add each sample tweet once
                cursor.execute(
                    """
                    INSERT INTO tweets (user_id, body)
                    SELECT %s, %s
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM tweets
                        WHERE user_id = %s AND body = %s
                    )
                    """,
                    (user_id, body, user_id, body),
                )

    print("Demo users and sample tweets are ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--if-empty", action="store_true", help="Seed only a fresh database")
    main(if_empty=parser.parse_args().if_empty)
