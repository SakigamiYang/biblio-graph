from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EditionsPerWork:
    without_editions: int
    one_edition: int
    two_to_five_editions: int
    six_or_more_editions: int


@dataclass(frozen=True, slots=True)
class CatalogOverview:
    work_count: int
    edition_count: int
    author_count: int
    publisher_count: int
    editions_per_work: EditionsPerWork


class CatalogOverviewQuery(Protocol):
    def execute(self) -> CatalogOverview:
        ...
