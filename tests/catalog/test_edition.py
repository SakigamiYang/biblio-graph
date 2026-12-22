import pytest

from biblio_graph.catalog.domain.entities import Edition
from biblio_graph.catalog.domain.value_objects import (
    AuthorId,
    EditionId,
    PageCount,
    WorkId,
)


def test_invalid_edition_id():
    with pytest.raises(ValueError):
        EditionId("/works/OL100W")


def test_valid_page_count():
    assert PageCount(8).value == 8


@pytest.mark.parametrize("value", [0, -1, 8.5, True])
def test_invalid_page_count(value):
    with pytest.raises(ValueError):
        PageCount(value)


def test_edition_with_work():
    edition = Edition(
        id=EditionId("/books/OL100M"),
        title="Example Edition",
        work_id=WorkId("/works/OL100W"),
        page_count=PageCount(100),
    )

    assert edition.work_id == WorkId("/works/OL100W")
    assert edition.page_count == PageCount(100)


def test_edition_without_work():
    with pytest.raises(ValueError):
        Edition(
            id=EditionId("/books/OL100M"),
            title="Example Edition",
            work_id=None,
        )


def test_invalid_work_reference():
    with pytest.raises(ValueError):
        Edition(
            id=EditionId("/books/OL100M"),
            title="Example Edition",
            work_id=AuthorId("/authors/OL100A"),
        )


def test_unknown_page_count():
    edition = Edition(
        id=EditionId("/books/OL100M"),
        title="Example Edition",
        work_id=WorkId("/works/OL100W"),
    )

    assert edition.page_count is None


def test_edition_identity():
    a = Edition(
        id=EditionId("/books/OL100M"),
        title="Title A",
        work_id=WorkId("/works/OL100W"),
    )

    b = Edition(
        id=EditionId("/books/OL100M"),
        title="Title B",
        work_id=WorkId("/works/OL100W"),
    )

    assert a == b
