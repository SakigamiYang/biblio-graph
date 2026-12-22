from dataclasses import dataclass

from .value_objects import WorkId, LanguageCode


@dataclass(frozen=True, slots=True)
class WorkLanguageCoverage:
    work_id: WorkId

    language_codes: frozenset[LanguageCode]

    edition_count: int

    editions_without_language: int

    @property
    def language_count(self) -> int:
        return len(self.language_codes)

    @property
    def has_multilingual_evidence(self) -> bool:
        return self.language_count >= 2
