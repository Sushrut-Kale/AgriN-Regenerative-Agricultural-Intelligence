from alembic import context

from backend.app.database.db import engine

if context.is_offline_mode():
    raise RuntimeError("The AgriN baseline requires a live database to inspect legacy columns.")

with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
