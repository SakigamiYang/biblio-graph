from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory

from biblio_graph.infrastructure.database.tables import (
    metadata,
)

pytestmark = pytest.mark.database

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def get_script_directory():
    config = Config(
        str(PROJECT_ROOT / "alembic.ini")
    )

    return ScriptDirectory.from_config(config)


def test_single_migration_head():
    script = get_script_directory()

    assert len(script.get_heads()) == 1


def test_single_migration_base():
    script = get_script_directory()

    assert len(script.get_bases()) == 1


def test_database_revision_matches_head(
        db_connection,
):
    script = get_script_directory()

    context = MigrationContext.configure(
        db_connection,
        opts={
            "version_table_schema": "migration",
        },
    )

    assert set(context.get_current_heads()) == set(
        script.get_heads()
    )


def test_initial_catalog_revision_exists():
    script = get_script_directory()

    revision = script.get_revision("7c66d34fa533")

    assert revision is not None
    assert revision.down_revision is None


def test_metadata_matches_database(db_connection):
    def include_name(name, type_, parent_names):
        if type_ == "schema":
            return name == "catalog"

        return True

    context = MigrationContext.configure(
        db_connection,
        opts={
            "include_schemas": True,
            "include_name": include_name,
            "version_table_schema": "migration",
            "compare_type": True,
            "compare_server_default": True,
        },
    )

    differences = compare_metadata(
        context,
        metadata,
    )

    assert differences == [], differences
