import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AuthorId:
    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"/authors/OL[0-9]+A", self.value):
            raise ValueError(f"Invalid author ID: {self.value}")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class WorkId:
    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"/works/OL[0-9]+W", self.value):
            raise ValueError(f"Invalid work ID: {self.value}")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class EditionId:
    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"/books/OL[0-9]+M", self.value):
            raise ValueError(f"Invalid edition ID: {self.value}")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class PageCount:
    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int or self.value <= 0:
            raise ValueError("Page count must be a positive integer")


@dataclass(frozen=True, slots=True)
class PublisherId:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("Invalid publisher ID")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class SubjectId:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("Invalid subject ID")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class LanguageCode:
    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z]{3}", self.value):
            raise ValueError(
                f"Invalid language code: {self.value}"
            )

    def __str__(self) -> str:
        return self.value
