import pytest

from biblio_graph.analytics.application.catalog_overview import (
    CatalogOverview,
    EditionsPerWork,
)
from biblio_graph.analytics.infrastructure.postgres import PostgresCatalogOverviewQuery
from biblio_graph.infrastructure.database.tables import (
    authors,
    edition_authors,
    edition_publishers,
    editions,
    publishers,
    work_authors,
    works,
)

pytestmark = pytest.mark.database


def test_catalog_overview_for_empty_catalog(reader_engine):
    with reader_engine.connect() as connection:
        overview = PostgresCatalogOverviewQuery(connection).execute()

    assert overview == CatalogOverview(0, 0, 0, 0, EditionsPerWork(0, 0, 0, 0))


def test_catalog_overview_counts_entities_and_all_edition_buckets(
        db_connection, sample_author,
):
    editions_per_work = {
        "/works/OL910000000W": 0,
        "/works/OL910000001W": 1,
        "/works/OL910000002W": 2,
        "/works/OL910000005W": 5,
        "/works/OL910000006W": 6,
        "/works/OL910000007W": 7,
    }
    work_rows = db_connection.execute(
        works.insert().returning(works.c.open_library_key, works.c.id),
        [{"open_library_key": key, "title": "Test Work"} for key in editions_per_work],
    )
    edition_values = []
    for work_key, work_id in work_rows:
        for _ in range(editions_per_work[work_key]):
            edition_values.append({
                "open_library_key": f"/books/OL{910000001 + len(edition_values)}M",
                "work_id": work_id,
                "title": "Test Edition",
            })
    edition_rows = db_connection.execute(
        editions.insert().returning(editions.c.id, editions.c.work_id),
        edition_values,
    ).all()

    db_connection.execute(authors.insert().values(
        open_library_key="/authors/OL910000002A", name="Unlinked author",
    ))
    publisher_ids = db_connection.execute(
        publishers.insert().returning(publishers.c.publisher_key, publishers.c.id),
        [
            {"publisher_key": "test-publisher-linked", "name": "Linked publisher"},
            {"publisher_key": "test-publisher-unlinked", "name": "Unlinked publisher"},
        ],
    )
    publisher_id = {
        key: publisher_id for key, publisher_id in publisher_ids
    }["test-publisher-linked"]

    # Repeated credits and publisher links must not inflate entity or edition counts.
    linked_edition = edition_rows[0]
    db_connection.execute(work_authors.insert().values(
        work_id=linked_edition.work_id, author_id=sample_author, position=1,
    ))
    db_connection.execute(edition_authors.insert().values(
        edition_id=linked_edition.id, author_id=sample_author, position=1,
    ))
    db_connection.execute(
        edition_publishers.insert(),
        [
            {"edition_id": edition.id, "publisher_id": publisher_id}
            for edition in edition_rows[:2]
        ],
    )

    assert PostgresCatalogOverviewQuery(db_connection).execute() == CatalogOverview(
        work_count=6,
        edition_count=21,
        author_count=2,
        publisher_count=2,
        editions_per_work=EditionsPerWork(
            without_editions=1,
            one_edition=1,
            two_to_five_editions=2,
            six_or_more_editions=2,
        ),
    )
