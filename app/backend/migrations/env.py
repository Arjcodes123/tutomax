"""Alembic environment (S2-16). Owner: Abdul Rehman Javaid.

The URL comes from the Alembic config when a caller sets it (tests), else from TUTOMAX_DATABASE_URL via the app
settings. Offline mode (`upgrade head --sql`) prints the SQL for that database without connecting to it.
"""
from logging.config import fileConfig

from alembic import context

import app.models  # noqa: F401  (registers tables)
from app.core.config import database_url, get_settings
from app.db.base import Base
from app.db.session import make_engine

config = context.config
if config.config_file_name is not None and not config.attributes.get("quiet"):
    fileConfig(config.config_file_name, disable_existing_loggers=False)

url = database_url(config.get_main_option("sqlalchemy.url") or get_settings().database_url)
options = {"target_metadata": Base.metadata, "compare_type": True,
           # SQLite cannot ALTER most things: batch mode copies the table instead.
           "render_as_batch": url.startswith("sqlite")}

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, dialect_opts={"paramstyle": "named"}, **options)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(url)
    if url.startswith("sqlite"):
        # A table copy in batch mode must not trigger foreign key actions; this connection is only for migrating.
        from sqlalchemy import event

        @event.listens_for(engine, "connect")
        def _fk_off(dbapi_conn, _):
            dbapi_conn.execute("PRAGMA foreign_keys=OFF")
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, **options)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
