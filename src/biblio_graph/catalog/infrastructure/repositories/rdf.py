from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from .rdf_mapping import (
    BG,
    key_to_iri,
    read_required_text,
    RdfEditionMapper,
)
from ...domain.entities import Author, Edition
from ...domain.value_objects import AuthorId, WorkId

BG = Namespace("https://z-yang.org/ontology/library#")


class RdfAuthorRepository:

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def get(self, author_id: AuthorId) -> Author | None:

        author_iri = BG[author_id.value.rsplit("/", 1)[-1]]

        if (author_iri, RDF.type, BG.Author) not in self._graph:
            return None

        key = self._get_literal(
            author_iri,
            BG.hasOpenLibraryKey,
        )

        if key != author_id.value:
            raise ValueError("Author key does not match RDF identity")

        name = self._get_literal(author_iri, BG.hasName)

        if name is None:
            raise ValueError(f"Missing author name: {author_id}")

        return Author(
            id=author_id,
            name=name,
            birth_date=self._get_literal(
                author_iri, BG.hasBirthDate
            ),
            death_date=self._get_literal(
                author_iri, BG.hasDeathDate
            ),
        )

    def _get_literal(
            self,
            subject: URIRef,
            predicate: URIRef,
    ) -> str | None:

        value = self._graph.value(
            subject=subject,
            predicate=predicate,
            any=False,
        )

        if value is None:
            return None

        if not isinstance(value, Literal):
            raise ValueError(f"Expected RDF literal: {predicate}")

        return str(value)


class RdfWorkRepository:

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def exists(self, work_id: WorkId) -> bool:

        node = key_to_iri(work_id.value)

        if (node, RDF.type, BG.Work) not in self._graph:
            return False

        key = read_required_text(
            self._graph,
            node,
            BG.hasOpenLibraryKey,
        )

        if key != work_id.value:
            raise ValueError("Work key does not match RDF identity")

        return True


class RdfEditionRepository:

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._mapper = RdfEditionMapper(graph)

    def find_by_work_id(
            self,
            work_id: WorkId,
    ) -> tuple[Edition, ...]:
        work_node = key_to_iri(work_id.value)

        edition_nodes = set(
            self._graph.subjects(
                BG.editionOf,
                work_node,
            )
        )

        return tuple(
            self._mapper.to_entity(node)
            for node in sorted(
                edition_nodes,
                key=str,
            )
        )
