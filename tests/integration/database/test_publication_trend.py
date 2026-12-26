import pytest

from biblio_graph.analytics.application.publication_trend import EditionYearCount, PublicationTrend
from biblio_graph.analytics.infrastructure.postgres import PostgresPublicationTrendQuery
from biblio_graph.infrastructure.database.tables import editions

pytestmark = pytest.mark.database


@pytest.mark.parametrize(
    ("raw_date", "expected"),
    [
        (" 2000\t", EditionYearCount(2000, 1)),
        ("1000", EditionYearCount(1000, 1)),
        ("2099", EditionYearCount(2099, 1)),
        ("2001-02", EditionYearCount(2001, 1)),
        ("2002-12-31", EditionYearCount(2002, 1)),
        ("September 2003", EditionYearCount(2003, 1)),
        ("sEpT. 7, 2004", EditionYearCount(2004, 1)),
        ("June 14 2005", EditionYearCount(2005, 1)),
        ("01 June 2006", EditionYearCount(2006, 1)),
        (None, "missing"),
        ("", "missing"),
        (" \t\r\n ", "missing"),
        ("[n.d.]", "unparseable"),
        ("between 1995 and 1999", "unparseable"),
        ("c1917", "unparseable"),
        ("1850?", "unparseable"),
        ("199u", "unparseable"),
        ("0001", "unparseable"),
        ("5777", "unparseable"),
        ("2001-13-01", "unparseable"),
        ("March 32, 2001", "unparseable"),
        ("Prishtina, 2005", "unparseable"),
        ("03/04/2001", "unparseable"),
    ],
)
def test_publication_date_classification(db_connection, sample_work, raw_date, expected):
    db_connection.execute(editions.insert().values(
        open_library_key="/books/OL920000001M",
        work_id=sample_work,
        title="Test Edition",
        publish_date_raw=raw_date,
    ))

    trend = PostgresPublicationTrendQuery(db_connection).execute()

    assert trend.editions_by_year == ((expected,) if isinstance(expected, EditionYearCount) else ())
    assert trend.missing_date_count == int(expected == "missing")
    assert trend.unparseable_date_count == int(expected == "unparseable")


def test_publication_trend_counts_editions_in_ascending_year_order(db_connection, sample_work):
    db_connection.execute(
        editions.insert(),
        [
            {
                "open_library_key": f"/books/OL{920000001 + index}M",
                "work_id": sample_work,
                "title": "Test Edition",
                "publish_date_raw": raw_date,
            }
            for index, raw_date in enumerate(
                ("2005", "2000-05", "February 2005", None, "[n.d.]")
            )
        ],
    )

    assert PostgresPublicationTrendQuery(db_connection).execute() == PublicationTrend(
        editions_by_year=(EditionYearCount(2000, 1), EditionYearCount(2005, 2)),
        missing_date_count=1,
        unparseable_date_count=1,
    )


def test_publication_trend_for_empty_catalog(reader_engine):
    with reader_engine.connect() as connection:
        trend = PostgresPublicationTrendQuery(connection).execute()

    assert trend == PublicationTrend((), 0, 0)
