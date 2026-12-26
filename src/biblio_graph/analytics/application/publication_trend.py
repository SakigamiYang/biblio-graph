from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EditionYearCount:
    year: int
    edition_count: int


@dataclass(frozen=True, slots=True)
class PublicationTrend:
    editions_by_year: tuple[EditionYearCount, ...]
    missing_date_count: int
    unparseable_date_count: int


class PublicationTrendQuery(Protocol):
    def execute(self) -> PublicationTrend:
        ...
