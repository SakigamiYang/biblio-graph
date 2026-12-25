import pytest

from sqlalchemy import create_engine, text

from biblio_graph.infrastructure.database.config import (
    get_database_url,
)
from biblio_graph.infrastructure.database.tables import (
    authors,
    works,
    editions,
)


@pytest.fixture(scope="session")
def db_engine():
    engine = create_engine(
        get_database_url(
            migration=True,
            testing=True,
        )
    )

    try:
        with engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            if database_name != "biblio_graph_test":
                raise RuntimeError(
                    "Connected to an unsafe database."
                )

        yield engine

    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def reader_engine():
    engine = create_engine(
        get_database_url(testing=True)
    )

    try:
        yield engine

    finally:
        engine.dispose()


@pytest.fixture
def db_connection(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()

        try:
            yield connection

        finally:
            if transaction.is_active:
                transaction.rollback()


@pytest.fixture
def sample_author(db_connection):
    return db_connection.execute(
        authors.insert()
        .values(
            open_library_key="/authors/OL900000001A",
            name="Test Author",
            entity_type="person",
        )
        .returning(authors.c.id)
    ).scalar_one()


@pytest.fixture
def sample_work(db_connection):
    return db_connection.execute(
        works.insert()
        .values(
            open_library_key="/works/OL900000001W",
            title="Test Work",
        )
        .returning(works.c.id)
    ).scalar_one()


@pytest.fixture
def sample_edition(db_connection, sample_work):
    return db_connection.execute(
        editions.insert()
        .values(
            open_library_key="/books/OL900000001M",
            work_id=sample_work,
            title="Test Edition",
            page_count=300,
        )
        .returning(editions.c.id)
    ).scalar_one()
