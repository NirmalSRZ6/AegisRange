from alembic import context

from app.config import Settings
from app.db import database_engine

path = Settings().database
path.parent.mkdir(parents=True, exist_ok=True)
engine = database_engine(path)
try:
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA journal_mode=WAL")
        connection.commit()
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()
