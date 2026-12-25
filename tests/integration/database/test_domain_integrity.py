import pytest

from sqlalchemy.exc import DBAPIError

from biblio_graph.infrastructure.database.tables import (
    authors,
    works,
    editions,
    languages,
    edition_isbns,
    work_authors,
)

pytestmark = pytest.mark.database


@pytest.mark.parametrize(
    "invalid_key",
    [
        "OL123A",
        "/authors/123",
        "/works/OL123W",
        "/authors/OL123W",
        "",
    ],
)
def test_invalid_author_key(
        db_connection,
        invalid_key,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    open_library_key=invalid_key,
                    name="Invalid Key Author",
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "invalid_name",
    ["", " ", "   ", "\t", "\n"],
)
def test_blank_author_name(
        db_connection,
        invalid_name,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    open_library_key="/authors/OL900000002A",
                    name=invalid_name,
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "entity_type",
    ["person", "org", "event", None],
)
def test_valid_author_entity_type(
        db_connection,
        entity_type,
):
    author_id = db_connection.execute(
        authors.insert()
        .values(
            open_library_key="/authors/OL900000003A",
            name="Valid Author",
            entity_type=entity_type,
        )
        .returning(authors.c.id)
    ).scalar_one()

    assert author_id is not None


def test_invalid_author_entity_type(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                authors.insert().values(
                    open_library_key="/authors/OL900000004A",
                    name="Invalid Author",
                    entity_type="unknown",
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "page_count",
    [0, -1, -100],
)
def test_invalid_page_count(
        db_connection,
        sample_work,
        page_count,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                editions.insert().values(
                    open_library_key="/books/OL900000002M",
                    work_id=sample_work,
                    title="Invalid Edition",
                    page_count=page_count,
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "page_count",
    [1, 100, 1000, None],
)
def test_valid_page_count(
        db_connection,
        sample_work,
        page_count,
):
    edition_id = db_connection.execute(
        editions.insert()
        .values(
            open_library_key="/books/OL900000003M",
            work_id=sample_work,
            title="Valid Edition",
            page_count=page_count,
        )
        .returning(editions.c.id)
    ).scalar_one()

    assert edition_id is not None


@pytest.mark.parametrize(
    "language_code",
    ["en", "ENG", "english", "123", ""],
)
def test_invalid_language_code(
        db_connection,
        language_code,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                languages.insert().values(
                    language_code=language_code,
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "isbn",
    [
        "123",
        "978-0-306-40615-7",
        "ABCDEFGHIJ",
        "030640615x",
    ],
)
def test_invalid_isbn_format(
        db_connection,
        sample_edition,
        isbn,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                edition_isbns.insert().values(
                    edition_id=sample_edition,
                    isbn=isbn,
                )
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize(
    "isbn",
    ["0306406152", "9780306406157", "080442957X"],
)
def test_valid_isbn_format(
        db_connection,
        sample_edition,
        isbn,
):
    inserted_isbn = db_connection.execute(
        edition_isbns.insert()
        .values(
            edition_id=sample_edition,
            isbn=isbn,
        )
        .returning(edition_isbns.c.isbn)
    ).scalar_one()

    assert inserted_isbn == isbn


@pytest.mark.parametrize(
    "position",
    [0, -1, -100],
)
def test_invalid_author_position(
        db_connection,
        sample_work,
        sample_author,
        position,
):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                work_authors.insert().values(
                    work_id=sample_work,
                    author_id=sample_author,
                    position=position,
                )
            )

    assert error.value.orig.sqlstate == "23514"


def test_blank_work_title(db_connection):
    with pytest.raises(DBAPIError) as error:
        with db_connection.begin_nested():
            db_connection.execute(
                works.insert().values(
                    open_library_key="/works/OL900000005W",
                    title="   ",
                )
            )

    assert error.value.orig.sqlstate == "23514"
