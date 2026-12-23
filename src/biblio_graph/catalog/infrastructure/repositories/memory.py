from collections.abc import Iterable

from ...domain.entities import Author, Work, Edition
from ...domain.value_objects import AuthorId, WorkId


class MemoryAuthorRepository:

    def __init__(
            self,
            authors: Iterable[Author],
    ) -> None:
        self._authors: dict[AuthorId, Author] = {}

        for author in authors:
            if author.id in self._authors:
                raise ValueError(f"Duplicate author ID: {author.id}")

            self._authors[author.id] = author

    def get(self, author_id: AuthorId) -> Author | None:
        return self._authors.get(author_id)


class MemoryWorkRepository:

    def __init__(
            self,
            works: Iterable[Work],
    ) -> None:
        self._works = {
            work.id: work for work in works
        }

    def exists(self, work_id: WorkId) -> bool:
        return work_id in self._works


class MemoryEditionRepository:

    def __init__(
            self,
            editions: Iterable[Edition],
    ) -> None:
        self._editions = tuple(editions)

    def find_by_work_id(
            self,
            work_id: WorkId,
    ) -> tuple[Edition, ...]:
        return tuple(
            edition
            for edition in self._editions
            if edition.work_id == work_id
        )
