from typing import Protocol

from .entities import Author
from .value_objects import AuthorId


class AuthorRepository(Protocol):

    def get(self, author_id: AuthorId) -> Author | None:
        ...
