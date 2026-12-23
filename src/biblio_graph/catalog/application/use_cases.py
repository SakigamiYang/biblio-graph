from ..domain.models import WorkLanguageCoverage
from ..domain.repositories import (
    WorkRepository,
    EditionRepository,
)
from ..domain.services import WorkLanguageService
from ..domain.value_objects import WorkId


class WorkNotFoundError(LookupError):
    pass


class GetWorkLanguageCoverage:

    def __init__(
            self,
            work_repository: WorkRepository,
            edition_repository: EditionRepository,
            language_service: WorkLanguageService,
    ) -> None:
        self._work_repository = work_repository
        self._edition_repository = edition_repository
        self._language_service = language_service

    def execute(
            self,
            work_id: WorkId,
    ) -> WorkLanguageCoverage:
        if not self._work_repository.exists(work_id):
            raise WorkNotFoundError(
                f"Work not found: {work_id}"
            )

        editions = (
            self._edition_repository.find_by_work_id(work_id)
        )

        return self._language_service.assess(
            work_id,
            editions,
        )
