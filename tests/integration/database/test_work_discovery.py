import pytest

from biblio_graph.catalog.application.use_cases import GetWorkLanguageCoverage, WorkNotFoundError
from biblio_graph.catalog.application.work_discovery import GetWorkDetails
from biblio_graph.catalog.domain.services import WorkLanguageService
from biblio_graph.catalog.domain.value_objects import WorkId
from biblio_graph.catalog.infrastructure.repositories.postgres import (
    PostgresEditionRepository, PostgresWorkRepository,
)
from biblio_graph.catalog.infrastructure.work_discovery import (
    PostgresWorkBibliographyQuery, PostgresWorkSearch,
)
from biblio_graph.infrastructure.database.tables import (
    edition_isbns, edition_languages, edition_publishers, languages, publishers, work_authors, works,
)

pytestmark = pytest.mark.database
WORK_ID = WorkId("/works/OL900000001W")


def test_search_pagination_exact_key_and_literal_wildcards(db_connection, sample_work):
    db_connection.execute(works.update().where(works.c.id == sample_work).values(title="100% Test"))
    db_connection.execute(works.insert(), [
        {"open_library_key": "/works/OL900000002W", "title": "100% TEST"},
        {"open_library_key": "/works/OL900000003W", "title": "1000 Test"},
    ])
    search = PostgresWorkSearch(db_connection)
    first = search.search(" 100% test ", page_size=1)
    second = search.search("100% test", page=2, page_size=1)

    assert first.works[0].id == WORK_ID
    assert first.has_next
    assert second.works[0].id == WorkId("/works/OL900000002W")
    assert not second.has_next
    assert search.search("100% test", page=3, page_size=1).works == ()
    assert search.search("/works/OL900000001W").works == first.works
    assert search.search("ol900000001w").works == first.works
    with pytest.raises(ValueError):
        search.search("test", page=0)
    with pytest.raises(ValueError):
        search.search("test", page_size=101)
    with pytest.raises(ValueError):
        search.search(" ")


def test_details_and_language_coverage(db_connection, sample_work, sample_author, sample_edition):
    publisher_id = db_connection.scalar(publishers.insert().values(
        publisher_key="test-publisher", name="Test Press",
    ).returning(publishers.c.id))
    db_connection.execute(work_authors.insert(), [
        {"work_id": sample_work, "author_id": sample_author, "position": 1},
        {"work_id": sample_work, "author_id": sample_author, "position": 2},
    ])
    db_connection.execute(edition_publishers.insert().values(
        edition_id=sample_edition, publisher_id=publisher_id,
    ))
    db_connection.execute(edition_isbns.insert(), [
        {"edition_id": sample_edition, "isbn": "0306406152"},
        {"edition_id": sample_edition, "isbn": "9780306406157"},
    ])
    db_connection.execute(languages.insert().values(language_code="eng"))
    db_connection.execute(edition_languages.insert().values(
        edition_id=sample_edition, language_code="eng",
    ))
    coverage = GetWorkLanguageCoverage(
        PostgresWorkRepository(db_connection),
        PostgresEditionRepository(db_connection),
        WorkLanguageService(),
    )
    query = GetWorkDetails(PostgresWorkBibliographyQuery(db_connection), coverage)
    result = query.execute(WORK_ID)

    assert result.bibliography.work.id == WORK_ID
    assert [author.name for author in result.bibliography.authors] == ["Test Author"]
    edition, = result.bibliography.editions
    assert edition.id.value == "/books/OL900000001M"
    assert edition.publishers == ("Test Press",)
    assert edition.isbns == ("0306406152", "9780306406157")
    assert result.language_coverage.edition_count == 1
    assert {code.value for code in result.language_coverage.language_codes} == {"eng"}
    with pytest.raises(WorkNotFoundError):
        query.execute(WorkId("/works/OL900000009W"))
