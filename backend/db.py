import os
from collections.abc import Iterator
from typing import Annotated

import psycopg
from fastapi import Depends, HTTPException


def get_db() -> Iterator[psycopg.Connection]:
    try:
        with psycopg.connect(
            host="db",
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=3,
        ) as connection:
            yield connection
    except psycopg.OperationalError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc


DbConnection = Annotated[psycopg.Connection, Depends(get_db, scope="function")]
