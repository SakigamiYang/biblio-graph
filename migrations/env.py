from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from biblio_graph.infrastructure.database.config import (
    get_database_url,
)
from biblio_graph.infrastructure.database.tables import metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

x_arguments = context.get_x_argument(
    as_dictionary=True
)

testing = (
        x_arguments.get("environment") == "test"
)

target_metadata = metadata

if not target_metadata.tables:
    raise RuntimeError(
        "No database tables registered in SQLAlchemy metadata."
    )


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name == "catalog"

    return True


def run_migrations_offline() -> None:
    context.configure(
        url=get_database_url(
            migration=True,
            testing=testing,
        ),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_name=include_name,
        version_table_schema="migration",
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        get_database_url(
            migration=True,
            testing=testing,
        ),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_schemas=True,
            include_name=include_name,
            version_table_schema="migration",
            compare_type=True,
            compare_server_default=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
