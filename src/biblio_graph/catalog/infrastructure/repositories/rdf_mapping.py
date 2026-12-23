from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

from ...domain.entities import Edition
from ...domain.value_objects import (
    EditionId,
    WorkId,
    PageCount,
    PublisherId,
    SubjectId,
    LanguageCode,
)

BG = Namespace("https://z-yang.org/ontology/library#")


def key_to_iri(key: str) -> URIRef:
    return BG[key.rsplit("/", 1)[-1]]


def iri_to_local_id(iri: URIRef) -> str:
    namespace = str(BG)
    value = str(iri)

    if not value.startswith(namespace):
        raise ValueError(f"Unexpected RDF namespace: {iri}")

    local_id = value[len(namespace):]

    if not local_id:
        raise ValueError("Empty RDF local ID")

    return local_id


def read_literal(
        graph: Graph,
        subject: URIRef,
        predicate: URIRef,
) -> Literal | None:
    value = graph.value(
        subject=subject,
        predicate=predicate,
        any=False,
    )

    if value is not None and not isinstance(value, Literal):
        raise ValueError(
            f"Expected literal for {predicate}"
        )

    return value


def read_text(
        graph: Graph,
        subject: URIRef,
        predicate: URIRef,
) -> str | None:
    value = read_literal(graph, subject, predicate)

    if value is None:
        return None

    return str(value)


def read_required_text(
        graph: Graph,
        subject: URIRef,
        predicate: URIRef,
) -> str:
    value = read_text(graph, subject, predicate)

    if value is None:
        raise ValueError(
            f"Missing required property: {predicate}"
        )

    return value


class RdfEditionMapper:

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def to_entity(self, node: URIRef) -> Edition:

        graph = self._graph

        if (node, RDF.type, BG.Edition) not in graph:
            raise ValueError(f"Expected Edition node: {node}")

        edition_id = EditionId(
            read_required_text(
                graph, node, BG.hasOpenLibraryKey
            )
        )

        if key_to_iri(edition_id.value) != node:
            raise ValueError("Edition key does not match RDF identity")

        work_node = graph.value(
            node,
            BG.editionOf,
            any=False,
        )

        if not isinstance(work_node, URIRef):
            raise ValueError("Edition requires a Work reference")

        if (work_node, RDF.type, BG.Work) not in graph:
            raise ValueError("Referenced Work does not exist")

        work_id = WorkId(
            read_required_text(
                graph, work_node, BG.hasOpenLibraryKey
            )
        )

        if key_to_iri(work_id.value) != work_node:
            raise ValueError("Work key does not match RDF identity")

        page_literal = read_literal(
            graph, node, BG.hasPageCount
        )

        page_count = (
            PageCount(page_literal.toPython())
            if page_literal is not None
            else None
        )

        return Edition(
            id=edition_id,
            title=read_required_text(
                graph, node, BG.hasTitle
            ),
            work_id=work_id,
            publish_date=read_text(
                graph, node, BG.hasPublishDate
            ),
            page_count=page_count,
            physical_format=read_text(
                graph, node, BG.hasPhysicalFormat
            ),
            publisher_ids=tuple(
                PublisherId(iri_to_local_id(ref))
                for ref in self._references(
                    node, BG.publishedBy
                )
            ),
            subject_ids=tuple(
                SubjectId(iri_to_local_id(ref))
                for ref in self._references(
                    node, BG.hasSubject
                )
            ),
            language_codes=self._language_codes(
                node, BG.hasLanguage
            ),
            translated_from_language_codes=self._language_codes(
                node, BG.translatedFromLanguage
            ),
        )

    def _references(
            self,
            node: URIRef,
            predicate: URIRef,
    ) -> tuple[URIRef, ...]:

        values = tuple(
            self._graph.objects(node, predicate)
        )

        if not all(
                isinstance(value, URIRef)
                for value in values
        ):
            raise ValueError(
                f"Expected IRI references for {predicate}"
            )

        return tuple(sorted(values, key=str))

    def _language_codes(
            self,
            node: URIRef,
            predicate: URIRef,
    ) -> tuple[LanguageCode, ...]:

        return tuple(
            LanguageCode(
                read_required_text(
                    self._graph,
                    ref,
                    BG.hasLanguageCode,
                )
            )
            for ref in self._references(node, predicate)
        )
