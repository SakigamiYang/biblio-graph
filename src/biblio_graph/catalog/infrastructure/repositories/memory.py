from collections.abc import Iterable

from ...domain.entities import Author
from ...domain.value_objects import AuthorId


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
