import pytest

from biblio_graph.analytics.application.subjects_and_authors import AuthorWorkCount, SubjectWorkCount
from biblio_graph.analytics.infrastructure.postgres import PostgresSubjectsAndAuthorsQuery
from biblio_graph.infrastructure.database.tables import (
    authors, edition_authors, edition_subjects, subjects, work_authors, work_subjects, works,
)

pytestmark = pytest.mark.database


def test_rankings_count_distinct_works_and_ignore_edition_links(
    db_connection, sample_work, sample_author, sample_edition,
):
    other_work = db_connection.scalar(works.insert().values(
        open_library_key="/works/OL940000001W", title="Other work",
    ).returning(works.c.id))
    edition_author = db_connection.scalar(authors.insert().values(
        open_library_key="/authors/OL940000001A", name="Edition author",
    ).returning(authors.c.id))
    topic = db_connection.scalar(subjects.insert().values(
        subject_key="topic", name="Same label",
    ).returning(subjects.c.id))
    other_topic = db_connection.scalar(subjects.insert().values(
        subject_key="other-topic", name="Same label",
    ).returning(subjects.c.id))
    db_connection.execute(work_subjects.insert(), [
        {"work_id": sample_work, "subject_id": topic},
        {"work_id": other_work, "subject_id": topic},
        {"work_id": other_work, "subject_id": other_topic},
    ])
    db_connection.execute(work_authors.insert(), [
        {"work_id": sample_work, "author_id": sample_author, "position": 1},
        {"work_id": sample_work, "author_id": sample_author, "position": 2},
        {"work_id": other_work, "author_id": sample_author, "position": 1},
    ])
    db_connection.execute(edition_subjects.insert().values(
        edition_id=sample_edition, subject_id=other_topic,
    ))
    db_connection.execute(edition_authors.insert().values(
        edition_id=sample_edition, author_id=edition_author, position=1,
    ))

    query = PostgresSubjectsAndAuthorsQuery(db_connection)

    assert query.top_subjects() == (
        SubjectWorkCount("topic", "Same label", 2),
        SubjectWorkCount("other-topic", "Same label", 1),
    )
    assert query.top_authors("topic") == (
        AuthorWorkCount("/authors/OL900000001A", "Test Author", 2),
    )
    assert query.top_authors("other-topic") == (
        AuthorWorkCount("/authors/OL900000001A", "Test Author", 1),
    )
    assert query.top_authors("unknown") == ()
