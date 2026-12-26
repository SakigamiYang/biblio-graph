import pytest

from biblio_graph.analytics.application.language_and_translation import EditionLanguageCount
from biblio_graph.analytics.infrastructure.postgres import PostgresLanguageAndTranslationQuery
from biblio_graph.infrastructure.database.tables import (
    edition_languages,
    edition_source_languages,
    editions,
    languages,
)

pytestmark = pytest.mark.database


def test_language_rankings_and_separate_quality_counts(db_connection, sample_work, sample_edition):
    second_edition, _ = db_connection.execute(
        editions.insert().returning(editions.c.id),
        [
            {"open_library_key": f"/books/OL93000000{n}M", "work_id": sample_work, "title": "Test"}
            for n in (1, 2)
        ],
    ).scalars().all()
    codes = ("ara", "cat", "chi", "dan", "dut", "eng", "fre", "ger", "ita", "jpn", "spa")
    db_connection.execute(
        languages.insert(),
        [{"language_code": code} for code in (*codes, "und", "mul")],
    )
    db_connection.execute(
        edition_languages.insert(),
        [{"edition_id": sample_edition, "language_code": code} for code in (*codes, "und", "mul")]
        + [{"edition_id": second_edition, "language_code": "spa"}],
    )
    db_connection.execute(
        edition_source_languages.insert(),
        [{"edition_id": second_edition, "language_code": code} for code in ("fre", "und")],
    )

    report = PostgresLanguageAndTranslationQuery(db_connection).execute()

    assert report.publication.languages == (
        EditionLanguageCount("spa", 2),
        *(EditionLanguageCount(code, 1) for code in codes[:9]),
    )
    assert report.publication.undetermined_count == 1
    assert report.publication.multiple_languages_count == 1
    assert report.publication.missing_count == 1
    assert report.translation_source.languages == (EditionLanguageCount("fre", 1),)
    assert report.translation_source.undetermined_count == 1
    assert report.translation_source.multiple_languages_count == 0
    assert report.translation_source.missing_count == 2


def test_empty_catalog(reader_engine):
    with reader_engine.connect() as connection:
        report = PostgresLanguageAndTranslationQuery(connection).execute()

    for distribution in (report.publication, report.translation_source):
        assert distribution.languages == ()
        assert distribution.undetermined_count == 0
        assert distribution.multiple_languages_count == 0
        assert distribution.missing_count == 0
