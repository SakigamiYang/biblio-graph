import pytest
from rdflib import Graph

from biblio_graph.catalog.application.use_cases import (
    GetWorkLanguageCoverage,
)
from biblio_graph.catalog.domain.services import (
    WorkLanguageService,
)
from biblio_graph.catalog.domain.value_objects import (
    WorkId,
    EditionId,
    LanguageCode,
    PageCount,
    PublisherId,
    SubjectId,
)
from biblio_graph.catalog.infrastructure.repositories.rdf import (
    BG,
    RdfWorkRepository,
    RdfEditionRepository,
)

WORK_ID = WorkId("/works/OL100W")


@pytest.fixture
def graph():
    data = """
    @prefix bg: <https://z-yang.org/ontology/library#> .
    @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

    bg:OL100W
        a bg:Work ;
        bg:hasOpenLibraryKey "/works/OL100W" ;
        bg:hasTitle "Example Work" .

    bg:OL1M
        a bg:Edition ;
        bg:hasOpenLibraryKey "/books/OL1M" ;
        bg:hasTitle "English Edition" ;
        bg:editionOf bg:OL100W ;
        bg:hasPageCount "100"^^xsd:positiveInteger ;
        bg:publishedBy bg:publisher_example ;
        bg:hasSubject bg:subject_example ;
        bg:hasLanguage bg:language_eng .

    bg:OL2M
        a bg:Edition ;
        bg:hasOpenLibraryKey "/books/OL2M" ;
        bg:hasTitle "German Edition" ;
        bg:editionOf bg:OL100W ;
        bg:hasLanguage bg:language_ger ;
        bg:translatedFromLanguage bg:language_eng .

    bg:language_eng
        a bg:Language ;
        bg:hasLanguageCode "eng" .

    bg:language_ger
        a bg:Language ;
        bg:hasLanguageCode "ger" .

    bg:publisher_example
        a bg:Publisher ;
        bg:hasPublisherName "Example Publisher" .

    bg:subject_example
        a bg:Subject ;
        bg:hasSubjectName "Example Subject" .
    """

    return Graph().parse(
        data=data,
        format="turtle",
    )


def test_existing_work(graph):
    repository = RdfWorkRepository(graph)

    assert repository.exists(WORK_ID)


def test_nonexistent_work(graph):
    repository = RdfWorkRepository(graph)

    assert not repository.exists(
        WorkId("/works/OL999W")
    )


def test_edition_mapping(graph):
    repository = RdfEditionRepository(graph)

    editions = repository.find_by_work_id(WORK_ID)

    assert len(editions) == 2

    edition = next(
        item for item in editions
        if item.id == EditionId("/books/OL1M")
    )

    assert edition.title == "English Edition"
    assert edition.work_id == WORK_ID
    assert edition.page_count == PageCount(100)

    assert edition.language_codes == (
        LanguageCode("eng"),
    )

    assert edition.publisher_ids == (
        PublisherId("publisher_example"),
    )

    assert edition.subject_ids == (
        SubjectId("subject_example"),
    )


def test_edition_missing_title(graph):
    graph.remove((
        BG.OL1M,
        BG.hasTitle,
        None,
    ))

    repository = RdfEditionRepository(graph)

    with pytest.raises(
            ValueError,
            match="Missing required property",
    ):
        repository.find_by_work_id(WORK_ID)


def test_rdf_application_integration(graph):
    use_case = GetWorkLanguageCoverage(
        work_repository=RdfWorkRepository(graph),
        edition_repository=RdfEditionRepository(graph),
        language_service=WorkLanguageService(),
    )

    result = use_case.execute(WORK_ID)

    assert result.work_id == WORK_ID
    assert result.edition_count == 2
    assert result.language_count == 2
    assert result.editions_without_language == 0
    assert result.has_multilingual_evidence
