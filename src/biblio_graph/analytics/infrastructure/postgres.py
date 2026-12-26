from sqlalchemy import Integer, Table, case, cast, distinct, func, select
from sqlalchemy.engine import Connection

from biblio_graph.infrastructure.database.tables import (
    authors,
    edition_languages,
    edition_source_languages,
    editions,
    publishers,
    subjects,
    work_authors,
    work_subjects,
    works,
)

from ..application.catalog_overview import CatalogOverview, EditionsPerWork
from ..application.language_and_translation import (
    EditionLanguageCount,
    EditionLanguageDistribution,
    LanguageAndTranslation,
)
from ..application.publication_trend import EditionYearCount, PublicationTrend
from ..application.subjects_and_authors import AuthorWorkCount, SubjectWorkCount

_YEAR = r"(?:1[0-9]{3}|20[0-9]{2})"
_NUMERIC_MONTH = r"(?:0[1-9]|1[0-2])"
_NUMERIC_DAY = r"(?:0[1-9]|[12][0-9]|3[01])"
_NAMED_DATE_DAY = r"(?:0?[1-9]|[12][0-9]|3[01])"
_ENGLISH_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?"
    r"|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_PUBLICATION_DATE = (
    rf"^(?:{_YEAR}(?:-{_NUMERIC_MONTH}(?:-{_NUMERIC_DAY})?)?"
    rf"|{_ENGLISH_MONTH}\.?[[:space:]]+(?:{_NAMED_DATE_DAY},?[[:space:]]+)?{_YEAR}"
    rf"|{_NAMED_DATE_DAY}[[:space:]]+{_ENGLISH_MONTH}\.?[[:space:]]+{_YEAR})$"
)


class PostgresCatalogOverviewQuery:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def execute(self) -> CatalogOverview:
        editions_by_work = (
            select(func.count(editions.c.id).label("edition_count"))
            .select_from(works.outerjoin(editions))
            .group_by(works.c.id)
            .subquery()
        )
        edition_count = editions_by_work.c.edition_count
        statement = select(
            func.count().label("work_count"),
            select(func.count()).select_from(editions).scalar_subquery().label("edition_count"),
            select(func.count()).select_from(authors).scalar_subquery().label("author_count"),
            select(func.count()).select_from(publishers).scalar_subquery().label("publisher_count"),
            func.count().filter(edition_count == 0).label("without_editions"),
            func.count().filter(edition_count == 1).label("one_edition"),
            func.count().filter(edition_count.between(2, 5)).label("two_to_five_editions"),
            func.count().filter(edition_count >= 6).label("six_or_more_editions"),
        ).select_from(editions_by_work)

        row = self._connection.execute(statement).one()
        return CatalogOverview(
            work_count=row.work_count,
            edition_count=row.edition_count,
            author_count=row.author_count,
            publisher_count=row.publisher_count,
            editions_per_work=EditionsPerWork(
                without_editions=row.without_editions,
                one_edition=row.one_edition,
                two_to_five_editions=row.two_to_five_editions,
                six_or_more_editions=row.six_or_more_editions,
            ),
        )


class PostgresLanguageAndTranslationQuery:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def execute(self) -> LanguageAndTranslation:
        return LanguageAndTranslation(
            publication=self._distribution(edition_languages, limit=10),
            translation_source=self._distribution(edition_source_languages),
        )

    def _distribution(
        self, associations: Table, *, limit: int | None = None,
    ) -> EditionLanguageDistribution:
        code = associations.c.language_code
        count = func.count(distinct(editions.c.id))
        statement = (
            select(code, count)
            .select_from(editions.outerjoin(associations))
            .group_by(code)
            .order_by(count.desc(), code)
        )
        counts = dict((code, total) for code, total in self._connection.execute(statement))
        missing = counts.pop(None, 0)
        undetermined = counts.pop("und", 0)
        multiple = counts.pop("mul", 0)
        languages = tuple(
            EditionLanguageCount(code, total)
            for code, total in counts.items()
        )
        return EditionLanguageDistribution(
            languages=languages[:limit],
            undetermined_count=undetermined,
            multiple_languages_count=multiple,
            missing_count=missing,
        )


class PostgresSubjectsAndAuthorsQuery:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def top_subjects(self) -> tuple[SubjectWorkCount, ...]:
        work_count = func.count(distinct(work_subjects.c.work_id))
        statement = (
            select(subjects.c.subject_key, subjects.c.name, work_count)
            .select_from(subjects.join(work_subjects))
            .group_by(subjects.c.id)
            .order_by(work_count.desc(), subjects.c.subject_key)
            .limit(10)
        )
        return tuple(SubjectWorkCount(*row) for row in self._connection.execute(statement))

    def top_authors(self, subject_key: str) -> tuple[AuthorWorkCount, ...]:
        work_count = func.count(distinct(work_authors.c.work_id))
        statement = (
            select(authors.c.open_library_key, authors.c.name, work_count)
            .select_from(
                subjects.join(work_subjects).join(
                    work_authors, work_authors.c.work_id == work_subjects.c.work_id
                ).join(authors)
            )
            .where(subjects.c.subject_key == subject_key)
            .group_by(authors.c.id)
            .order_by(work_count.desc(), authors.c.open_library_key)
            .limit(10)
        )
        return tuple(AuthorWorkCount(*row) for row in self._connection.execute(statement))


class PostgresPublicationTrendQuery:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def execute(self) -> PublicationTrend:
        publication_date = func.nullif(
            func.regexp_replace(
                editions.c.publish_date_raw, r"^[[:space:]]+|[[:space:]]+$", "", "g"
            ),
            "",
        )
        # Match the entire date before extracting its one explicit year.
        publication_year = case(
            (
                publication_date.regexp_match(_PUBLICATION_DATE, flags="i"),
                cast(func.substring(publication_date, _YEAR), Integer),
            )
        ).label("publication_year")
        date_missing = publication_date.is_(None).label("date_missing")
        statement = (
            select(publication_year, date_missing, func.count().label("edition_count"))
            .group_by(publication_year, date_missing)
            .order_by(publication_year.asc().nulls_last())
        )

        editions_by_year = []
        missing_date_count = 0
        unparseable_date_count = 0
        for row in self._connection.execute(statement):
            if row.date_missing:
                missing_date_count = row.edition_count
            elif row.publication_year is None:
                unparseable_date_count = row.edition_count
            else:
                editions_by_year.append(EditionYearCount(row.publication_year, row.edition_count))

        return PublicationTrend(
            editions_by_year=tuple(editions_by_year),
            missing_date_count=missing_date_count,
            unparseable_date_count=unparseable_date_count,
        )
