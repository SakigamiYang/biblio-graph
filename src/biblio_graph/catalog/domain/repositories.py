from typing import Protocol

from .entities import Author, Edition
from .value_objects import AuthorId, WorkId


class AuthorRepository(Protocol):

    def get(self, author_id: AuthorId) -> Author | None:
        ...


class WorkRepository(Protocol):

    def exists(self, work_id: WorkId) -> bool:
        ...


class EditionRepository(Protocol):

    def find_by_work_id(
            self,
            work_id: WorkId,
    ) -> tuple[Edition, ...]:
        ...
