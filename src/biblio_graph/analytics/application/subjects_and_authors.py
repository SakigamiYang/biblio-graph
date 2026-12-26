from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SubjectWorkCount:
    subject_key: str
    name: str
    work_count: int


@dataclass(frozen=True, slots=True)
class AuthorWorkCount:
    open_library_key: str
    name: str
    work_count: int


class SubjectsAndAuthorsQuery(Protocol):
    def top_subjects(self) -> tuple[SubjectWorkCount, ...]:
        ...

    def top_authors(self, subject_key: str) -> tuple[AuthorWorkCount, ...]:
        ...
