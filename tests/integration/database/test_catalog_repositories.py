import pytest

from biblio_graph.catalog.application.use_cases import (
    GetWorkLanguageCoverage,
    WorkNotFoundError,
)
from biblio_graph.catalog.domain.services import WorkLanguageService
from biblio_graph.catalog.domain.value_objects import (
    AuthorId,
    EditionId,
    LanguageCode,
    PageCount,
    PublisherId,
    SubjectId,
    WorkId,
)
from biblio_graph.catalog.infrastructure.repositories.postgres import (
    PostgresAuthorRepository,
    PostgresEditionRepository,
    PostgresWorkRepository,
)
from biblio_graph.infrastructure.database.tables import (
    authors,
    edition_languages,
    edition_publishers,
    edition_source_languages,
    edition_subjects,
    editions,
    languages,
    publishers,
    subjects,
)

pytestmark = pytest.mark.database

WORK_ID = WorkId("/works/OL900000001W")
MISSING_WORK_ID = WorkId("/works/OL900000009W")
AUTHOR_ID = AuthorId("/authors/OL900000001A")
EDITION_ID = EditionId("/books/OL900000001M")
EDITION_WITHOUT_LANGUAGE_ID = EditionId("/books/OL900000002M")


@pytest.fixture
def work_with_editions(db_connection, sample_work, sample_edition):
    db_connection.execute(
        editions.update().where(editions.c.id == sample_edition).values(
            publish_date_raw="October 2001",
            physical_format="Paperback",
        )
    )
    db_connection.execute(editions.insert().values(
        open_library_key=EDITION_WITHOUT_LANGUAGE_ID.value,
        work_id=sample_work,
        title="Edition without language",
    ))
    db_connection.execute(
        languages.insert(),
        [{"language_code": code} for code in ("ger", "eng", "fre")],
    )
    db_connection.execute(
        edition_languages.insert(),
        [{"edition_id": sample_edition, "language_code": code} for code in ("ger", "eng")],
    )
    db_connection.execute(edition_source_languages.insert().values(
        edition_id=sample_edition, language_code="fre",
    ))
    publisher_ids = db_connection.execute(
        publishers.insert().returning(publishers.c.id),
        [
            {"publisher_key": "test-publisher-b", "name": "Publisher B"},
            {"publisher_key": "test-publisher-a", "name": "Publisher A"},
        ],
    ).scalars().all()
    db_connection.execute(
        edition_publishers.insert(),
        [{"edition_id": sample_edition, "publisher_id": pk} for pk in publisher_ids],
    )
    subject_id = db_connection.execute(
        subjects.insert()
        .values(subject_key="test-subject", name="Subject")
        .returning(subjects.c.id)
    ).scalar_one()
    db_connection.execute(edition_subjects.insert().values(
        edition_id=sample_edition, subject_id=subject_id,
    ))


@pytest.fixture
def use_case(db_connection):
    return GetWorkLanguageCoverage(
        work_repository=PostgresWorkRepository(db_connection),
        edition_repository=PostgresEditionRepository(db_connection),
        language_service=WorkLanguageService(),
    )


def test_author_repository_maps_existing_author(db_connection, sample_author):
    db_connection.execute(
        authors.update().where(authors.c.id == sample_author).values(birth_date_raw="1775")
    )
    author = PostgresAuthorRepository(db_connection).get(AUTHOR_ID)

    assert author is not None
    assert author.id == AUTHOR_ID
    assert author.name == "Test Author"
    assert author.birth_date == "1775"
    assert author.death_date is None


def test_author_repository_returns_none_for_unknown_author(db_connection):
    assert PostgresAuthorRepository(db_connection).get(AUTHOR_ID) is None


def test_edition_repository_maps_all_relationships(db_connection, work_with_editions):
    edition, edition_without_language = PostgresEditionRepository(
        db_connection
    ).find_by_work_id(WORK_ID)

    assert edition.id == EDITION_ID
    assert edition.work_id == WORK_ID
    assert edition.title == "Test Edition"
    assert edition.publish_date == "October 2001"
    assert edition.page_count == PageCount(300)
    assert edition.physical_format == "Paperback"
    assert edition.publisher_ids == (
        PublisherId("test-publisher-a"),
        PublisherId("test-publisher-b"),
    )
    assert edition.subject_ids == (SubjectId("test-subject"),)
    assert edition.language_codes == (LanguageCode("eng"), LanguageCode("ger"))
    assert edition.translated_from_language_codes == (LanguageCode("fre"),)
    assert edition_without_language.id == EDITION_WITHOUT_LANGUAGE_ID
    assert edition_without_language.page_count is None
    assert edition_without_language.language_codes == ()


def test_work_language_coverage(use_case, work_with_editions):
    result = use_case.execute(WORK_ID)

    assert result.work_id == WORK_ID
    assert result.edition_count == 2
    assert result.editions_without_language == 1
    assert result.language_codes == {LanguageCode("eng"), LanguageCode("ger")}
    assert result.has_multilingual_evidence


def test_work_language_coverage_for_work_without_editions(use_case, sample_work):
    result = use_case.execute(WORK_ID)

    assert result.edition_count == 0
    assert result.language_codes == frozenset()
    assert not result.has_multilingual_evidence


def test_work_language_coverage_for_unknown_work(use_case):
    with pytest.raises(WorkNotFoundError, match=MISSING_WORK_ID.value):
        use_case.execute(MISSING_WORK_ID)
