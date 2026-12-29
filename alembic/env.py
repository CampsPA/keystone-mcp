from logging.config import fileConfig
from sqlalchemy import create_engine
from alembic import context
from app.config import settings
from app.database import Base
# Add models for migration 
from app.jobs.model import Schedule, Delivery,Inspection,WarrantyClaim
from app.core.model import QbToken
from app.orders.model import PoTracking, Receipt



config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

    target_metadata = Base.metadata


    def run_migrations_offline() -> None:
        url = (
            f"postgresql://{settings.database_username}:{settings.database_password}@{settings.database_hostname}:{settings.database_port}/{settings.database_name}")
        context.configure(
            url=url, target_metadata=target_metadata,
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
        )
        with context.begin_transaction():
            context.run_migrations()

    def run_migration_online() -> None:
        url = (
            f"postgresql://{settings.database_username}:{settings.database_password}@{settings.database_hostname}:{settings.database_port}/{settings.database_name}")
        connectable = create_engine(url)
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata
            )
            with context.begin_transaction():
                context.run_migrations()
         


    if context.is_offline_mode():
        run_migrations_offline()
    else:
        run_migration_online()
