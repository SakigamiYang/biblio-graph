import pytest

from biblio_graph.catalog.domain.entities import Edition
from biblio_graph.catalog.domain.services import WorkLanguageService
from biblio_graph.catalog.domain.value_objects import (
    WorkId,
    EditionId,
    LanguageCode,
)

WORK_ID = WorkId("/works/OL100W")


def make_edition(
        number: int,
        languages: tuple[str, ...] = (),
        work_id: WorkId = WORK_ID,
        translated_from: tuple[str, ...] = (),
) -> Edition:
    return Edition(
        id=EditionId(f"/books/OL{number}M"),
        title="Example Edition",
        work_id=work_id,
        language_codes=tuple(
            LanguageCode(code) for code in languages
        ),
        translated_from_language_codes=tuple(
            LanguageCode(code) for code in translated_from
        ),
    )


def test_distinct_languages():
    editions = [
        make_edition(1, ("eng",)),
        make_edition(2, ("ger",)),
        make_edition(3, ("eng",)),
    ]

    result = WorkLanguageService().assess(
        WORK_ID, editions
    )

    assert result.edition_count == 3
    assert result.language_count == 2

    assert result.language_codes == frozenset([
        LanguageCode("eng"),
        LanguageCode("ger"),
    ])

    assert result.has_multilingual_evidence


def test_missing_language():
    editions = [
        make_edition(1, ("eng",)),
        make_edition(2),
    ]

    result = WorkLanguageService().assess(
        WORK_ID, editions
    )

    assert result.edition_count == 2
    assert result.language_count == 1
    assert result.editions_without_language == 1
    assert not result.has_multilingual_evidence


def test_empty_editions():
    result = WorkLanguageService().assess(
        WORK_ID, []
    )

    assert result.edition_count == 0
    assert result.language_count == 0
    assert result.editions_without_language == 0
    assert not result.has_multilingual_evidence


def test_unrelated_edition():
    edition = make_edition(
        1,
        ("eng",),
        WorkId("/works/OL200W"),
    )

    with pytest.raises(ValueError):
        WorkLanguageService().assess(
            WORK_ID, [edition]
        )


def test_duplicate_edition():
    edition = make_edition(1, ("eng",))

    with pytest.raises(ValueError):
        WorkLanguageService().assess(
            WORK_ID, [edition, edition]
        )


def test_translation_source_is_not_edition_language():
    edition = make_edition(
        1,
        languages=("ger",),
        translated_from=("eng",),
    )

    result = WorkLanguageService().assess(
        WORK_ID, [edition]
    )

    assert result.language_codes == frozenset([
        LanguageCode("ger")
    ])

    assert result.language_count == 1
    assert not result.has_multilingual_evidence
