import pytest

from biblio_graph.catalog.domain.entities import Author
from biblio_graph.catalog.domain.value_objects import AuthorId


def test_author_id_value_equality():
    assert AuthorId("/authors/OL100A") == AuthorId(
        "/authors/OL100A"
    )


@pytest.mark.parametrize(
    "value",
    [
        "/works/OL100W",
        "OL100A",
        "/authors/123",
        "",
    ],
)
def test_invalid_author_id(value):
    with pytest.raises(ValueError):
        AuthorId(value)


def test_same_identity_different_names():
    a = Author(
        id=AuthorId("/authors/OL100A"),
        name="Jane Austen",
    )

    b = Author(
        id=AuthorId("/authors/OL100A"),
        name="J. Austen",
    )

    assert a == b


def test_different_identity_same_name():
    a = Author(
        id=AuthorId("/authors/OL100A"),
        name="John Smith",
    )

    b = Author(
        id=AuthorId("/authors/OL200A"),
        name="John Smith",
    )

    assert a != b


def test_empty_author_name():
    with pytest.raises(ValueError):
        Author(
            id=AuthorId("/authors/OL100A"),
            name="",
        )
