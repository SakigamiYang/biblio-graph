import pytest

from biblio_graph.catalog.domain.entities import Work
from biblio_graph.catalog.domain.value_objects import (
    AuthorId,
    WorkId,
)


def test_work_id_equality():
    assert WorkId("/works/OL100W") == WorkId("/works/OL100W")


def test_invalid_work_id():
    with pytest.raises(ValueError):
        WorkId("/authors/OL100A")


def test_work_with_author():
    author_id = AuthorId("/authors/OL100A")

    work = Work(
        id=WorkId("/works/OL100W"),
        title="Example Work",
        author_ids=(author_id,),
    )

    assert work.author_ids == (author_id,)


def test_work_without_author():
    work = Work(
        id=WorkId("/works/OL100W"),
        title="Example Work",
    )

    assert work.author_ids == ()


def test_invalid_author_reference():
    with pytest.raises(ValueError):
        Work(
            id=WorkId("/works/OL100W"),
            title="Example Work",
            author_ids=(WorkId("/works/OL200W"),),
        )


def test_work_identity():
    a = Work(
        id=WorkId("/works/OL100W"),
        title="Title A",
    )

    b = Work(
        id=WorkId("/works/OL100W"),
        title="Title B",
    )

    assert a == b


def test_empty_work_title():
    with pytest.raises(ValueError):
        Work(
            id=WorkId("/works/OL100W"),
            title="",
        )
