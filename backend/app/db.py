import sqlite3
from pathlib import Path

from sqlalchemy import URL, Engine, create_engine, event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

REVISION = "0010"


def database_engine(path: Path) -> Engine:
    engine = create_engine(
        URL.create("sqlite", database=str(path)),
        connect_args={"timeout": 3, "check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def configure(connection: sqlite3.Connection, _: object) -> None:
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


def ready(engine: Engine) -> bool:
    try:
        with Session(engine) as session, session.begin():
            return bool(
                session.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == REVISION
            )
    except SQLAlchemyError:
        return False
