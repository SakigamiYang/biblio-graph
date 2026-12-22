from dataclasses import dataclass, field

from .value_objects import (
    AuthorId,
    WorkId,
    EditionId,
    PageCount,
    PublisherId,
    SubjectId,
    LanguageCode,
)


def _validate_references(
        values: object,
        expected_type: type,
        field_name: str,
) -> None:
    if not isinstance(values, tuple) or not all(
            isinstance(value, expected_type)
            for value in values
    ):
        raise ValueError(
            f"{field_name} requires a tuple of "
            f"{expected_type.__name__} values"
        )


@dataclass(frozen=True, slots=True)
class Author:
    id: AuthorId

    name: str = field(compare=False)

    birth_date: str | None = field(
        default=None,
        compare=False,
    )

    death_date: str | None = field(
        default=None,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Author name cannot be empty")


@dataclass(frozen=True, slots=True)
class Work:
    id: WorkId

    title: str = field(compare=False)

    author_ids: tuple[AuthorId, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    description: str | None = field(
        default=None,
        compare=False,
    )

    first_publish_date: str | None = field(
        default=None,
        compare=False,
    )

    subject_ids: tuple[SubjectId, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.id, WorkId):
            raise ValueError("Work requires a valid WorkId")

        if not self.title.strip():
            raise ValueError("Work title cannot be empty")

        _validate_references(
            self.author_ids, AuthorId, "author_ids"
        )

        _validate_references(
            self.subject_ids, SubjectId, "subject_ids"
        )


@dataclass(frozen=True, slots=True)
class Edition:
    id: EditionId

    title: str = field(compare=False)

    work_id: WorkId = field(compare=False)

    publish_date: str | None = field(
        default=None,
        compare=False,
    )

    page_count: PageCount | None = field(
        default=None,
        compare=False,
    )

    physical_format: str | None = field(
        default=None,
        compare=False,
    )

    publisher_ids: tuple[PublisherId, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    subject_ids: tuple[SubjectId, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    language_codes: tuple[LanguageCode, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    translated_from_language_codes: tuple[LanguageCode, ...] = field(
        default_factory=tuple,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.id, EditionId):
            raise ValueError("Edition requires a valid EditionId")

        if not self.title.strip():
            raise ValueError("Edition title cannot be empty")

        if not isinstance(self.work_id, WorkId):
            raise ValueError("Edition requires a valid WorkId")

        if self.page_count is not None and not isinstance(
                self.page_count, PageCount
        ):
            raise ValueError("Invalid PageCount")

        _validate_references(
            self.publisher_ids, PublisherId, "publisher_ids"
        )

        _validate_references(
            self.subject_ids, SubjectId, "subject_ids"
        )

        _validate_references(
            self.language_codes, LanguageCode, "language_codes"
        )

        _validate_references(
            self.translated_from_language_codes,
            LanguageCode,
            "translated_from_language_codes",
        )


@dataclass(frozen=True, slots=True)
class Publisher:
    id: PublisherId

    name: str = field(compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.id, PublisherId):
            raise ValueError("Publisher requires a valid PublisherId")

        if not self.name.strip():
            raise ValueError("Publisher name cannot be empty")


@dataclass(frozen=True, slots=True)
class Subject:
    id: SubjectId

    name: str = field(compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.id, SubjectId):
            raise ValueError("Subject requires a valid SubjectId")

        if not self.name.strip():
            raise ValueError("Subject name cannot be empty")


@dataclass(frozen=True, slots=True)
class Language:
    code: LanguageCode

    name: str | None = field(
        default=None,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.code, LanguageCode):
            raise ValueError("Language requires a valid LanguageCode")

        if self.name is not None and not self.name.strip():
            raise ValueError("Language name cannot be empty")
