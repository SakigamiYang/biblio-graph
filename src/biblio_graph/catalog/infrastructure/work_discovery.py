import re

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.engine import Connection

from biblio_graph.infrastructure.database.tables import (
    authors, edition_isbns, edition_publishers, editions, publishers, work_authors, works,
)

from ..application.work_discovery import (
    EditionDetails, WorkAuthor, WorkBibliography, WorkSearchPage, WorkSummary,
)
from ..domain.value_objects import AuthorId, EditionId, WorkId


class PostgresWorkSearch:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def search(self, query: str, *, page: int = 1, page_size: int = 20) -> WorkSearchPage:
        query = query.strip()
        if not query:
            raise ValueError("Search query cannot be empty")
        if not 1 <= page <= 1_000_000 or not 1 <= page_size <= 100:
            raise ValueError("Page must be 1–1,000,000 and page size must be 1–100")

        key_match = re.fullmatch(r"(?:/works/)?(OL[0-9]+W)", query, re.IGNORECASE | re.ASCII)
        if key_match:
            predicate = works.c.open_library_key == f"/works/{key_match[1].upper()}"
        else:
            predicate = works.c.title.icontains(query, autoescape=True)

        statement = (
            select(works.c.open_library_key, works.c.title)
            .where(predicate)
            .order_by(func.lower(works.c.title), works.c.open_library_key)
            .offset((page - 1) * page_size)
            .limit(page_size + 1)
        )
        rows = self._connection.execute(statement).all()
        return WorkSearchPage(
            works=tuple(WorkSummary(WorkId(row.open_library_key), row.title) for row in rows[:page_size]),
            page=page,
            page_size=page_size,
            has_next=len(rows) > page_size,
        )


class PostgresWorkBibliographyQuery:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self, work_id: WorkId) -> WorkBibliography | None:
        work = self._connection.execute(
            select(works.c.id, works.c.title).where(works.c.open_library_key == work_id.value)
        ).one_or_none()
        if work is None:
            return None

        # A repeated author credit keeps its first position in the work.
        author_statement = (
            select(authors.c.open_library_key, authors.c.name)
            .select_from(work_authors.join(authors))
            .where(work_authors.c.work_id == work.id)
            .group_by(authors.c.id)
            .order_by(func.min(work_authors.c.position))
        )
        work_author_rows = self._connection.execute(author_statement)
        work_author_details = tuple(
            WorkAuthor(AuthorId(row.open_library_key), row.name) for row in work_author_rows
        )

        publisher_names = (
            select(func.array_agg(aggregate_order_by(publishers.c.name, publishers.c.name)))
            .select_from(edition_publishers.join(publishers))
            .where(edition_publishers.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        isbns = (
            select(func.array_agg(aggregate_order_by(edition_isbns.c.isbn, edition_isbns.c.isbn)))
            .where(edition_isbns.c.edition_id == editions.c.id)
            .scalar_subquery()
        )
        edition_statement = (
            select(
                editions.c.open_library_key, editions.c.title, editions.c.publish_date_raw,
                publisher_names.label("publishers"), isbns.label("isbns"),
            )
            .where(editions.c.work_id == work.id)
            .order_by(editions.c.open_library_key)
        )
        return WorkBibliography(
            work=WorkSummary(work_id, work.title),
            authors=work_author_details,
            editions=tuple(
                EditionDetails(
                    EditionId(row.open_library_key), row.title, row.publish_date_raw,
                    tuple(row.publishers or ()), tuple(row.isbns or ()),
                )
                for row in self._connection.execute(edition_statement)
            ),
        )
