import pytest

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError

from biblio_graph.infrastructure.database.tables import (
    authors,
    works,
    editions,
    work_authors,
    edition_isbns,
)

pytestmark = pytest.mark.database


def test_valid_edition_work_relationship(
        db_connection,
        sample_work,
        sample_edition,
):
    actual_work_id = db_connection.execute(
        select(editions.c.work_id)
        .where(editions.c.id == sample_edition)
    ).scalar_one()

    assert actual_work_id == sample_work


def test_edition_requires_existing_work(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                editions.insert().values(
                    open_library_key="/books/OL900000004M",
                    work_id=-1,
                    title="Orphan Edition",
                )
            )

    assert error.value.orig.sqlstate == "23503"


def test_edition_requires_work_id(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                editions.insert().values(
                    open_library_key="/books/OL900000005M",
                    work_id=None,
                    title="Edition Without Work",
                )
            )

    assert error.value.orig.sqlstate == "23502"


def test_referenced_work_cannot_be_deleted(
        db_connection,
        sample_work,
        sample_edition,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                works.delete().where(
                    works.c.id == sample_work
                )
            )

    assert error.value.orig.sqlstate == "23001"

    assert (
            error.value.orig.diag.constraint_name
            == "fk_editions_work_id"
    )


def test_work_author_relationship(
        db_connection,
        sample_work,
        sample_author,
):
    db_connection.execute(
        work_authors.insert().values(
            work_id=sample_work,
            author_id=sample_author,
            position=1,
        )
    )

    author_id = db_connection.execute(
        select(work_authors.c.author_id)
        .where(
            work_authors.c.work_id == sample_work
        )
    ).scalar_one()

    assert author_id == sample_author


def test_referenced_author_cannot_be_deleted(
        db_connection,
        sample_work,
        sample_author,
):
    db_connection.execute(
        work_authors.insert().values(
            work_id=sample_work,
            author_id=sample_author,
            position=1,
        )
    )

    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.delete().where(
                    authors.c.id == sample_author
                )
            )

    assert error.value.orig.sqlstate == "23001"

    assert (
            error.value.orig.diag.constraint_name
            == "fk_work_authors_author_id"
    )


def test_duplicate_author_position(
        db_connection,
        sample_work,
        sample_author,
):
    values = {
        "work_id": sample_work,
        "author_id": sample_author,
        "position": 1,
    }

    db_connection.execute(
        work_authors.insert().values(**values)
    )

    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                work_authors.insert().values(**values)
            )

    assert error.value.orig.sqlstate == "23505"


def test_same_author_at_different_positions(
        db_connection,
        sample_work,
        sample_author,
):
    db_connection.execute(
        work_authors.insert(),
        [
            {
                "work_id": sample_work,
                "author_id": sample_author,
                "position": 1,
            },
            {
                "work_id": sample_work,
                "author_id": sample_author,
                "position": 2,
            },
        ],
    )

    positions = db_connection.execute(
        select(work_authors.c.position)
        .where(
            work_authors.c.work_id == sample_work
        )
        .order_by(work_authors.c.position)
    ).scalars().all()

    assert positions == [1, 2]


def test_isbn_is_not_globally_unique(
        db_connection,
        sample_work,
        sample_edition,
):
    second_edition = db_connection.execute(
        editions.insert()
        .values(
            open_library_key="/books/OL900000006M",
            work_id=sample_work,
            title="Second Edition",
        )
        .returning(editions.c.id)
    ).scalar_one()

    db_connection.execute(
        edition_isbns.insert(),
        [
            {
                "edition_id": sample_edition,
                "isbn": "9780306406157",
            },
            {
                "edition_id": second_edition,
                "isbn": "9780306406157",
            },
        ],
    )

    matched = db_connection.execute(
        select(edition_isbns.c.edition_id)
        .where(
            edition_isbns.c.isbn == "9780306406157"
        )
    ).scalars().all()

    assert set(matched) == {
        sample_edition,
        second_edition,
    }
