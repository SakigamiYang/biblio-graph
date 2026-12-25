import pytest

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from biblio_graph.infrastructure.database.tables import (
    metadata,
)

pytestmark = pytest.mark.database


def test_reader_identity(reader_engine):
    with reader_engine.connect() as connection:
        username = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        assert username == "biblio_reader"


def test_reader_default_read_only(reader_engine):
    with reader_engine.connect() as connection:
        read_only = connection.execute(
            text("SHOW transaction_read_only")
        ).scalar_one()

        assert read_only == "on"


@pytest.mark.parametrize(
    "table_name",
    sorted(
        table.name
        for table in metadata.tables.values()
    ),
)
def test_reader_table_privileges(
        reader_engine,
        table_name,
):
    with reader_engine.connect() as connection:
        for privilege in [
            "SELECT",
            "INSERT",
            "UPDATE",
            "DELETE",
            "TRUNCATE",
            "REFERENCES",
            "TRIGGER",
        ]:
            allowed = connection.execute(
                text("""
                    SELECT has_table_privilege(
                        current_user,
                        :table_name,
                        :privilege
                    )
                """),
                {
                    "table_name": f"catalog.{table_name}",
                    "privilege": privilege,
                },
            ).scalar_one()

            assert allowed == (privilege == "SELECT")


def test_reader_schema_privileges(reader_engine):
    with reader_engine.connect() as connection:
        usage = connection.execute(
            text("""
                SELECT has_schema_privilege(
                    current_user,
                    'catalog',
                    'USAGE'
                )
            """)
        ).scalar_one()

        create = connection.execute(
            text("""
                SELECT has_schema_privilege(
                    current_user,
                    'catalog',
                    'CREATE'
                )
            """)
        ).scalar_one()

        assert usage is True
        assert create is False


@pytest.mark.parametrize(
    "table_name",
    sorted(
        table.name
        for table in metadata.tables.values()
    ),
)
def test_reader_can_query_tables(
        reader_engine,
        table_name,
):
    table = metadata.tables[f"catalog.{table_name}"]

    with reader_engine.connect() as connection:
        connection.execute(
            table.select().limit(1)
        ).all()


@pytest.mark.parametrize(
    "statement",
    [
        """
        INSERT INTO catalog.authors (
            open_library_key,
            name
        )
        VALUES (
            '/authors/OL999999999A',
            'Unauthorized Author'
        )
        """,
        """
        UPDATE catalog.authors
        SET name = 'Unauthorized'
        WHERE FALSE
        """,
        """
        DELETE FROM catalog.authors
        WHERE FALSE
        """,
        """
        TRUNCATE catalog.authors
        """,
        """
        CREATE TABLE catalog.unauthorized_table (
            id INTEGER
        )
        """,
    ],
)
def test_reader_cannot_modify_catalog(
        reader_engine,
        statement,
):
    with reader_engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(
                text("SET TRANSACTION READ WRITE")
            )

            with pytest.raises(DBAPIError) as error:
                connection.execute(text(statement))

            assert error.value.orig.sqlstate == "42501"

        finally:
            transaction.rollback()
