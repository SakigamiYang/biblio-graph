from collections.abc import Iterable

from .entities import Edition
from .models import WorkLanguageCoverage
from .value_objects import EditionId, WorkId, LanguageCode


class WorkLanguageService:

    def assess(
            self,
            work_id: WorkId,
            editions: Iterable[Edition],
    ) -> WorkLanguageCoverage:

        language_codes: set[LanguageCode] = set()
        seen_editions: set[EditionId] = set()

        edition_count = 0
        editions_without_language = 0

        for edition in editions:

            if edition.work_id != work_id:
                raise ValueError(
                    "Edition does not belong to the target work"
                )

            if edition.id in seen_editions:
                raise ValueError(
                    f"Duplicate edition: {edition.id}"
                )

            seen_editions.add(edition.id)

            edition_count += 1

            if not edition.language_codes:
                editions_without_language += 1

            language_codes.update(edition.language_codes)

        return WorkLanguageCoverage(
            work_id=work_id,
            language_codes=frozenset(language_codes),
            edition_count=edition_count,
            editions_without_language=editions_without_language,
        )
