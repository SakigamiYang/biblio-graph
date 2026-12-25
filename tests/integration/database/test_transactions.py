import pytest

from sqlalchemy import select, func
from sqlalchemy.exc import DBAPIError

from biblio_graph.infrastructure.database.tables import (
    authors,
    works,
    editions,
)

pytestmark = pytest.mark.database


def test_transaction_rollback(db_engine):
    key = "/authors/OL900000010A"

    with db_engine.connect() as connection:
        transaction = connection.begin()

        try:
            connection.execute(
                authors.insert().values(
                    open_library_key=key,
                    name="Rollback Author",
                )
            )

            count = connection.execute(
                select(func.count())
                .select_from(authors)
                .where(
                    authors.c.open_library_key == key
                )
            ).scalar_one()

            assert count == 1

        finally:
            transaction.rollback()

    with db_engine.connect() as connection:
        count = connection.execute(
            select(func.count())
            .select_from(authors)
            .where(
                authors.c.open_library_key == key
            )
        ).scalar_one()

        assert count == 0


def test_uncommitted_data_is_not_visible(db_engine):
    key = "/authors/OL900000011A"

    with db_engine.connect() as writer:
        transaction = writer.begin()

        try:
            writer.execute(
                authors.insert().values(
                    open_library_key=key,
                    name="Uncommitted Author",
                )
            )

            with db_engine.connect() as observer:
                count = observer.execute(
                    select(func.count())
                    .select_from(authors)
                    .where(
                        authors.c.open_library_key == key
                    )
                ).scalar_one()

                assert count == 0

        finally:
            transaction.rollback()


def test_savepoint_rollback(
        db_connection,
        sample_author,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    open_library_key="/authors/OL900000001A",
                    name="Duplicate Author",
                )
            )

    assert error.value.orig.sqlstate == "23505"

    existing = db_connection.execute(
        select(authors.c.id)
        .where(authors.c.id == sample_author)
    ).scalar_one()

    assert existing == sample_author


def test_atomicity_on_constraint_failure(db_engine):
    work_key = "/works/OL900000012W"

    with pytest.raises(DBAPIError) as error:
        with db_engine.begin() as connection:
            work_id = connection.execute(
                works.insert()
                .values(
                    open_library_key=work_key,
                    title="Atomicity Test Work",
                )
                .returning(works.c.id)
            ).scalar_one()

            connection.execute(
                editions.insert().values(
                    open_library_key="/books/OL900000012M",
                    work_id=work_id,
                    title="Invalid Edition",
                    page_count=-1,
                )
            )

    assert error.value.orig.sqlstate == "23514"

    with db_engine.connect() as connection:
        count = connection.execute(
            select(func.count())
            .select_from(works)
            .where(
                works.c.open_library_key == work_key
            )
        ).scalar_one()

        assert count == 0
