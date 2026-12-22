import pytest
from rdflib import Graph, Literal
from rdflib.namespace import RDF

from biblio_graph.catalog.domain.entities import Author
from biblio_graph.catalog.domain.repositories import AuthorRepository
from biblio_graph.catalog.domain.value_objects import AuthorId
from biblio_graph.catalog.infrastructure.repositories.memory import (
    MemoryAuthorRepository,
)
from biblio_graph.catalog.infrastructure.repositories.rdf import (
    BG,
    RdfAuthorRepository,
)


@pytest.fixture(params=["memory", "rdf"])
def repository(request) -> AuthorRepository:
    author_id = AuthorId("/authors/OL100A")

    if request.param == "memory":
        return MemoryAuthorRepository([
            Author(
                id=author_id,
                name="Example Author",
                birth_date="1775",
            )
        ])

    graph = Graph()

    graph.add((BG.OL100A, RDF.type, BG.Author))

    graph.add((
        BG.OL100A,
        BG.hasOpenLibraryKey,
        Literal(author_id.value),
    ))

    graph.add((
        BG.OL100A,
        BG.hasName,
        Literal("Example Author"),
    ))

    graph.add((
        BG.OL100A,
        BG.hasBirthDate,
        Literal("1775"),
    ))

    return RdfAuthorRepository(graph)


def test_get_existing_author(repository):
    author = repository.get(
        AuthorId("/authors/OL100A")
    )

    assert author is not None
    assert author.id == AuthorId("/authors/OL100A")
    assert author.name == "Example Author"
    assert author.birth_date == "1775"
    assert author.death_date is None


def test_get_nonexistent_author(repository):
    author = repository.get(
        AuthorId("/authors/OL999A")
    )

    assert author is None


def test_rdf_author_missing_name():
    graph = Graph()

    graph.add((BG.OL100A, RDF.type, BG.Author))

    graph.add((
        BG.OL100A,
        BG.hasOpenLibraryKey,
        Literal("/authors/OL100A"),
    ))

    repository = RdfAuthorRepository(graph)

    with pytest.raises(ValueError, match="Missing author name"):
        repository.get(AuthorId("/authors/OL100A"))
