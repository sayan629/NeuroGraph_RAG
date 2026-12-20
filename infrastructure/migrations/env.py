from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

from app.core.config import Settings
from app.models import dataset_imports  # noqa: F401
from app.models.documents import metadata

database_url = Settings().database_url
if database_url is None:
    raise RuntimeError("DATABASE_URL is required for Alembic")
url = make_url(database_url.get_secret_value())

if context.is_offline_mode():
    context.configure(url=url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
