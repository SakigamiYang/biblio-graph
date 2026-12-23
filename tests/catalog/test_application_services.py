import pytest

from biblio_graph.catalog.application.use_cases import (
    GetWorkLanguageCoverage,
    WorkNotFoundError,
)
from biblio_graph.catalog.domain.entities import (
    Work,
    Edition,
)
from biblio_graph.catalog.domain.services import (
    WorkLanguageService,
)
from biblio_graph.catalog.domain.value_objects import (
    WorkId,
    EditionId,
    LanguageCode,
)
from biblio_graph.catalog.infrastructure.repositories.memory import (
    MemoryWorkRepository,
    MemoryEditionRepository,
)

WORK_ID = WorkId("/works/OL100W")
OTHER_WORK_ID = WorkId("/works/OL200W")


@pytest.fixture
def use_case():
    work_repository = MemoryWorkRepository([
        Work(WORK_ID, "Example Work"),
        Work(OTHER_WORK_ID, "Other Work"),
    ])

    edition_repository = MemoryEditionRepository([
        Edition(
            id=EditionId("/books/OL1M"),
            title="English Edition",
            work_id=WORK_ID,
            language_codes=(LanguageCode("eng"),),
        ),
        Edition(
            id=EditionId("/books/OL2M"),
            title="German Edition",
            work_id=WORK_ID,
            language_codes=(LanguageCode("ger"),),
        ),
    ])

    return GetWorkLanguageCoverage(
        work_repository=work_repository,
        edition_repository=edition_repository,
        language_service=WorkLanguageService(),
    )


def test_get_work_language_coverage(use_case):
    result = use_case.execute(WORK_ID)

    assert result.work_id == WORK_ID
    assert result.edition_count == 2
    assert result.language_count == 2
    assert result.has_multilingual_evidence


def test_work_not_found(use_case):
    with pytest.raises(WorkNotFoundError):
        use_case.execute(
            WorkId("/works/OL999W")
        )


def test_work_without_editions(use_case):
    result = use_case.execute(OTHER_WORK_ID)

    assert result.edition_count == 0
    assert result.language_count == 0
    assert not result.has_multilingual_evidence
