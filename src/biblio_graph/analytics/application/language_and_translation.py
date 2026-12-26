from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EditionLanguageCount:
    language_code: str
    edition_count: int


@dataclass(frozen=True, slots=True)
class EditionLanguageDistribution:
    languages: tuple[EditionLanguageCount, ...]
    undetermined_count: int
    multiple_languages_count: int
    missing_count: int


@dataclass(frozen=True, slots=True)
class LanguageAndTranslation:
    publication: EditionLanguageDistribution
    translation_source: EditionLanguageDistribution


class LanguageAndTranslationQuery(Protocol):
    def execute(self) -> LanguageAndTranslation:
        ...
