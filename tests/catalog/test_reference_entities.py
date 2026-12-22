import pytest

from biblio_graph.catalog.domain.entities import (
    Publisher,
    Subject,
    Language,
    Work,
    Edition,
)
from biblio_graph.catalog.domain.value_objects import (
    PublisherId,
    SubjectId,
    LanguageCode,
    WorkId,
    EditionId,
)


@pytest.mark.parametrize("id_type", [PublisherId, SubjectId])
def test_invalid_reference_id(id_type):
    with pytest.raises(ValueError):
        id_type("")


def test_publisher_identity():
    a = Publisher(PublisherId("p1"), "Publisher A")
    b = Publisher(PublisherId("p1"), "Publisher B")

    assert a == b


def test_subject_identity():
    a = Subject(SubjectId("s1"), "Mathematics")
    b = Subject(SubjectId("s2"), "Mathematics")

    assert a != b


def test_language_code_equality():
    assert LanguageCode("eng") == LanguageCode("eng")


@pytest.mark.parametrize(
    "value", ["english", "EN", "123", "ENG"]
)
def test_invalid_language_code(value):
    with pytest.raises(ValueError):
        LanguageCode(value)


def test_language_identity():
    a = Language(LanguageCode("eng"), "English")
    b = Language(LanguageCode("eng"))

    assert a == b


def test_work_subjects():
    subject_id = SubjectId("s1")

    work = Work(
        id=WorkId("/works/OL100W"),
        title="Linear Algebra",
        subject_ids=(subject_id,),
    )

    assert work.subject_ids == (subject_id,)


def test_edition_references():
    edition = Edition(
        id=EditionId("/books/OL100M"),
        title="Linear Algebra",
        work_id=WorkId("/works/OL100W"),
        publisher_ids=(PublisherId("p1"),),
        subject_ids=(SubjectId("s1"),),
        language_codes=(LanguageCode("ger"),),
        translated_from_language_codes=(
            LanguageCode("eng"),
        ),
    )

    assert edition.publisher_ids == (PublisherId("p1"),)
    assert edition.subject_ids == (SubjectId("s1"),)
    assert edition.language_codes == (LanguageCode("ger"),)
    assert edition.translated_from_language_codes == (
        LanguageCode("eng"),
    )


def test_invalid_language_reference():
    with pytest.raises(ValueError):
        Edition(
            id=EditionId("/books/OL100M"),
            title="Linear Algebra",
            work_id=WorkId("/works/OL100W"),
            language_codes=("eng",),
        )
