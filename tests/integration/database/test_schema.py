import pytest

from sqlalchemy import inspect, text

from biblio_graph.infrastructure.database.tables import (
    metadata,
)

pytestmark = pytest.mark.database

EXPECTED_TABLES = {
    "authors",
    "works",
    "editions",
    "publishers",
    "subjects",
    "languages",
    "work_authors",
    "edition_authors",
    "work_subjects",
    "edition_subjects",
    "edition_publishers",
    "edition_languages",
    "edition_source_languages",
    "edition_isbns",
}


def test_catalog_tables(db_connection):
    inspector = inspect(db_connection)

    actual = set(
        inspector.get_table_names(schema="catalog")
    )

    assert actual == EXPECTED_TABLES


@pytest.mark.parametrize(
    "table_name",
    sorted(EXPECTED_TABLES),
)
def test_table_columns(db_connection, table_name):
    inspector = inspect(db_connection)

    table = metadata.tables[f"catalog.{table_name}"]

    expected = {
        column.name
        for column in table.columns
    }

    actual = {
        column["name"]
        for column in inspector.get_columns(
            table_name,
            schema="catalog",
        )
    }

    assert actual == expected


@pytest.mark.parametrize(
    "table_name",
    sorted(EXPECTED_TABLES),
)
def test_column_definitions(db_connection, table_name):
    inspector = inspect(db_connection)

    table = metadata.tables[f"catalog.{table_name}"]

    reflected = {
        column["name"]: column
        for column in inspector.get_columns(
            table_name,
            schema="catalog",
        )
    }

    dialect = db_connection.dialect

    for column in table.columns:
        actual = reflected[column.name]

        assert actual["nullable"] == column.nullable

        assert (
                actual["type"].compile(dialect=dialect)
                == column.type.compile(dialect=dialect)
        )


@pytest.mark.parametrize(
    "table_name",
    sorted(EXPECTED_TABLES),
)
def test_primary_keys(db_connection, table_name):
    inspector = inspect(db_connection)

    table = metadata.tables[f"catalog.{table_name}"]

    expected = [
        column.name
        for column in table.primary_key.columns
    ]

    actual = inspector.get_pk_constraint(
        table_name,
        schema="catalog",
    )

    assert actual["constrained_columns"] == expected


def test_constraint_counts(db_connection):
    result = db_connection.execute(
        text("""
            SELECT contype, COUNT(*) AS count
            FROM pg_catalog.pg_constraint
            WHERE connamespace =
                'catalog'::regnamespace
              AND contype IN ('p', 'u', 'f', 'c')
            GROUP BY contype
        """)
    )

    actual = {
        row.contype: row.count
        for row in result
    }

    assert actual == {
        "p": 14,
        "u": 5,
        "f": 16,
        "c": 16,
    }


def test_identity_columns(db_connection):
    result = db_connection.execute(
        text("""
            SELECT
                table_name,
                column_name,
                identity_generation
            FROM information_schema.columns
            WHERE table_schema = 'catalog'
              AND is_identity = 'YES'
        """)
    )

    actual = {
        tuple(row)
        for row in result
    }

    expected = {
        ("authors", "id", "ALWAYS"),
        ("works", "id", "ALWAYS"),
        ("editions", "id", "ALWAYS"),
        ("publishers", "id", "ALWAYS"),
        ("subjects", "id", "ALWAYS"),
    }

    assert actual == expected


def test_index_count(db_connection):
    count = db_connection.execute(
        text("""
            SELECT COUNT(*)
            FROM pg_indexes
            WHERE schemaname = 'catalog'
        """)
    ).scalar_one()

    assert count == 28


def test_indexes_are_valid(db_connection):
    invalid_count = db_connection.execute(
        text("""
            SELECT COUNT(*)
            FROM pg_index AS ix
            JOIN pg_class AS t
                ON t.oid = ix.indrelid
            JOIN pg_namespace AS n
                ON n.oid = t.relnamespace
            WHERE n.nspname = 'catalog'
              AND (
                  NOT ix.indisvalid
                  OR NOT ix.indisready
              )
        """)
    ).scalar_one()

    assert invalid_count == 0


def test_explicit_indexes(db_connection):
    inspector = inspect(db_connection)

    for table in metadata.tables.values():
        actual = {
            index["name"]: index
            for index in inspector.get_indexes(
                table.name,
                schema="catalog",
            )
        }

        for index in table.indexes:
            assert index.name in actual

            reflected = actual[index.name]

            assert reflected["column_names"] == [
                column.name
                for column in index.columns
            ]

            assert reflected["unique"] == index.unique
