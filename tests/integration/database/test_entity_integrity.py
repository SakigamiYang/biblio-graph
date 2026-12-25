import pytest

from sqlalchemy.exc import DBAPIError

from biblio_graph.infrastructure.database.tables import (
    authors,
    works,
)

pytestmark = pytest.mark.database


def test_generated_identity(db_connection, sample_author):
    assert isinstance(sample_author, int)
    assert sample_author > 0


def test_duplicate_author_key(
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

    assert (
            error.value.orig.diag.constraint_name
            == "uq_authors_open_library_key"
    )


def test_duplicate_work_key(
        db_connection,
        sample_work,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                works.insert().values(
                    open_library_key="/works/OL900000001W",
                    title="Duplicate Work",
                )
            )

    assert error.value.orig.sqlstate == "23505"


def test_author_name_is_required(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    open_library_key="/authors/OL900000002A",
                    name=None,
                )
            )

    assert error.value.orig.sqlstate == "23502"


def test_work_title_is_required(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                works.insert().values(
                    open_library_key="/works/OL900000002W",
                    title=None,
                )
            )

    assert error.value.orig.sqlstate == "23502"


def test_explicit_identity_is_rejected(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    id=999999999,
                    open_library_key="/authors/OL900000003A",
                    name="Explicit Identity Author",
                )
            )

    assert error.value.orig.sqlstate == "428C9"
