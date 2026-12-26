from dataclasses import dataclass
from typing import Protocol

from ..domain.models import WorkLanguageCoverage
from ..domain.value_objects import AuthorId, EditionId, WorkId
from .use_cases import GetWorkLanguageCoverage, WorkNotFoundError


@dataclass(frozen=True, slots=True)
class WorkSummary:
    id: WorkId
    title: str


@dataclass(frozen=True, slots=True)
class WorkSearchPage:
    works: tuple[WorkSummary, ...]
    page: int
    page_size: int
    has_next: bool


@dataclass(frozen=True, slots=True)
class WorkAuthor:
    id: AuthorId
    name: str


@dataclass(frozen=True, slots=True)
class EditionDetails:
    id: EditionId
    title: str
    publish_date: str | None
    publishers: tuple[str, ...]
    isbns: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class WorkBibliography:
    work: WorkSummary
    authors: tuple[WorkAuthor, ...]
    editions: tuple[EditionDetails, ...]


@dataclass(frozen=True, slots=True)
class WorkDetails:
    bibliography: WorkBibliography
    language_coverage: WorkLanguageCoverage


class WorkBibliographyQuery(Protocol):
    def get(self, work_id: WorkId) -> WorkBibliography | None:
        ...


class GetWorkDetails:
    def __init__(
        self, bibliography_query: WorkBibliographyQuery, coverage: GetWorkLanguageCoverage,
    ) -> None:
        self._bibliography_query = bibliography_query
        self._coverage = coverage

    def execute(self, work_id: WorkId) -> WorkDetails:
        bibliography = self._bibliography_query.get(work_id)
        if bibliography is None:
            raise WorkNotFoundError(f"Work not found: {work_id}")
        return WorkDetails(bibliography, self._coverage.execute(work_id))
