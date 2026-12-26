from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.engine import Connection

from biblio_graph.infrastructure.database.tables import (
    authors,
    edition_languages,
    edition_publishers,
    edition_source_languages,
    edition_subjects,
    editions,
    publishers,
    subjects,
    works,
)

from ...domain.entities import Author, Edition
from ...domain.value_objects import (
    AuthorId,
    EditionId,
    LanguageCode,
    PageCount,
    PublisherId,
    SubjectId,
    WorkId,
)


class PostgresAuthorRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self, author_id: AuthorId) -> Author | None:
        statement = select(
            authors.c.name,
            authors.c.birth_date_raw,
            authors.c.death_date_raw,
        ).where(authors.c.open_library_key == author_id.value)
        row = self._connection.execute(statement).one_or_none()
        if row is None:
            return None

        return Author(
            id=author_id,
            name=row.name,
            birth_date=row.birth_date_raw,
            death_date=row.death_date_raw,
        )


class PostgresWorkRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def exists(self, work_id: WorkId) -> bool:
        work = select(works.c.id).where(
            works.c.open_library_key == work_id.value
        )
        return self._connection.execute(select(work.exists())).scalar_one()


class PostgresEditionRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def find_by_work_id(self, work_id: WorkId) -> tuple[Edition, ...]:
        # Aggregate each relationship independently to preserve one row per edition.
        publisher_keys = (
            select(func.array_agg(aggregate_order_by(
                publishers.c.publisher_key, publishers.c.publisher_key
            )))
            .select_from(edition_publishers.join(publishers))
            .where(edition_publishers.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        subject_keys = (
            select(func.array_agg(aggregate_order_by(
                subjects.c.subject_key, subjects.c.subject_key
            )))
            .select_from(edition_subjects.join(subjects))
            .where(edition_subjects.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        publication_codes = (
            select(func.array_agg(aggregate_order_by(
                edition_languages.c.language_code, edition_languages.c.language_code
            )))
            .where(edition_languages.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        source_codes = (
            select(func.array_agg(aggregate_order_by(
                edition_source_languages.c.language_code,
                edition_source_languages.c.language_code,
            )))
            .where(edition_source_languages.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        statement = (
            select(
                editions.c.open_library_key,
                editions.c.title,
                editions.c.publish_date_raw,
                editions.c.page_count,
                editions.c.physical_format,
                publisher_keys.label("publisher_keys"),
                subject_keys.label("subject_keys"),
                publication_codes.label("publication_codes"),
                source_codes.label("source_codes"),
            )
            .select_from(editions.join(works))
            .where(works.c.open_library_key == work_id.value)
            .order_by(editions.c.open_library_key)
        )

        return tuple(
            Edition(
                id=EditionId(row.open_library_key),
                title=row.title,
                work_id=work_id,
                publish_date=row.publish_date_raw,
                page_count=PageCount(row.page_count) if row.page_count is not None else None,
                physical_format=row.physical_format,
                publisher_ids=tuple(PublisherId(key) for key in row.publisher_keys or ()),
                subject_ids=tuple(SubjectId(key) for key in row.subject_keys or ()),
                language_codes=tuple(LanguageCode(code) for code in row.publication_codes or ()),
                translated_from_language_codes=tuple(
                    LanguageCode(code) for code in row.source_codes or ()
                ),
            )
            for row in self._connection.execute(statement)
        )
