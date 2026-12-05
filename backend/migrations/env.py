import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = None


def database_url() -> URL:
    # build the connection details Alembic uses to reach PostgreSQL
    return URL.create(
        # use PostgreSQL with Psycopg
        "postgresql+psycopg",
        # read the database name, username, and password from docker compose
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="db",
        database=os.environ["POSTGRES_DB"],
    )


def run_migrations_offline() -> None:
    # prepare SQL migrations without opening a real database connection
    context.configure(
        url=database_url().render_as_string(hide_password=False),
        target_metadata=target_metadata,
        # put values directly into generated SQL rather than using parameters
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # connect to PostgreSQL and apply migration files to the real database 
    engine = create_engine(database_url(), pool_pre_ping=True)
    try:
        # open a database connection for this Alembic command
        with engine.connect() as connection:
            # give the live connection to Alembic so it knows where to run SQL
            context.configure(connection=connection, target_metadata=target_metadata)
            # apply each migration safely as a transaction
            with context.begin_transaction():
                context.run_migrations()
    finally:
        # close connections even if a migration fails so the container does not leak them
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
