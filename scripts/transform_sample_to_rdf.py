import hashlib
import json
import re
import unicodedata
from pathlib import Path

from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, XSD

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SAMPLE_DIR = PROJECT_ROOT / "data" / "samples"
OUTPUT_DIR = PROJECT_ROOT / "data" / "rdf"

BG = Namespace("https://z-yang.org/ontology/library#")

graph = Graph()
graph.bind("bg", BG)
graph.bind("xsd", XSD)


def read_jsonl(filename):
    with (SAMPLE_DIR / filename).open(
            "r", encoding="utf-8"
    ) as file:
        for line in file:
            yield json.loads(line)


def key_to_iri(key):
    identifier = key.rsplit("/", 1)[-1]
    return BG[identifier]


def normalize_name(name):
    name = unicodedata.normalize("NFKC", name)
    name = " ".join(name.split())
    return name.casefold()


def add_string(subject, predicate, value):
    if isinstance(value, dict):
        value = value.get("value")

    if isinstance(value, str):
        graph.add((
            subject,
            predicate,
            Literal(value.strip())
        ))


def create_named_entity(name, entity_class, name_property):
    normalized = normalize_name(name)

    digest = hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

    entity_type = str(entity_class).rsplit("#", 1)[-1].lower()

    iri = BG[f"{entity_type}_{digest}"]

    graph.add((iri, RDF.type, entity_class))

    if graph.value(iri, name_property) is None:
        add_string(iri, name_property, name)

    return iri


def map_author(record):
    author = key_to_iri(record["key"])

    graph.add((author, RDF.type, BG.Author))

    add_string(
        author, BG.hasOpenLibraryKey, record["key"]
    )

    add_string(
        author, BG.hasName, record.get("name")
    )

    add_string(
        author, BG.hasBirthDate, record.get("birth_date")
    )

    add_string(
        author, BG.hasDeathDate, record.get("death_date")
    )

    add_string(
        author,
        BG.hasAuthorEntityType,
        record.get("entity_type")
    )


def map_subjects(entity, record):
    for name in record.get("subjects", []):
        if not isinstance(name, str) or not name.strip():
            continue

        subject = create_named_entity(
            name,
            BG.Subject,
            BG.hasSubjectName
        )

        graph.add((
            entity,
            BG.hasSubject,
            subject
        ))


def map_work(record):
    work = key_to_iri(record["key"])

    graph.add((work, RDF.type, BG.Work))

    add_string(
        work, BG.hasOpenLibraryKey, record["key"]
    )

    add_string(
        work, BG.hasTitle, record.get("title")
    )

    add_string(
        work,
        BG.hasDescription,
        record.get("description")
    )

    add_string(
        work,
        BG.hasFirstPublishDate,
        record.get("first_publish_date")
    )

    for author_role in record.get("authors", []):
        author_key = author_role.get("author", {}).get("key")

        if author_key:
            graph.add((
                work,
                BG.hasAuthor,
                key_to_iri(author_key)
            ))

    map_subjects(work, record)


def map_languages(edition, record, field, predicate):
    for language in record.get(field, []):
        if not isinstance(language, dict):
            continue

        key = language.get("key", "")
        code = key.rsplit("/", 1)[-1]

        if not re.fullmatch(r"[a-z]{3}", code):
            print(f"Invalid language code: {key}")
            continue

        language_iri = BG[f"language_{code}"]

        graph.add((
            language_iri,
            RDF.type,
            BG.Language
        ))

        add_string(
            language_iri,
            BG.hasLanguageCode,
            code
        )

        graph.add((
            edition,
            predicate,
            language_iri
        ))


def map_edition(record):
    edition = key_to_iri(record["key"])

    graph.add((edition, RDF.type, BG.Edition))

    add_string(
        edition, BG.hasOpenLibraryKey, record["key"]
    )

    add_string(
        edition, BG.hasTitle, record.get("title")
    )

    add_string(
        edition,
        BG.hasDescription,
        record.get("description")
    )

    add_string(
        edition,
        BG.hasPublishDate,
        record.get("publish_date")
    )

    add_string(
        edition,
        BG.hasPhysicalFormat,
        record.get("physical_format")
    )

    # Page count
    pages = record.get("number_of_pages")

    if type(pages) is int and pages > 0:
        graph.add((
            edition,
            BG.hasPageCount,
            Literal(pages, datatype=XSD.positiveInteger)
        ))
    elif pages is not None:
        print(f"Invalid page count: {record['key']}: {pages}")

    # ISBN
    for isbn in record.get("isbn_10", []):
        add_string(edition, BG.hasISBN10, isbn)

    for isbn in record.get("isbn_13", []):
        add_string(edition, BG.hasISBN13, isbn)

    # Work reference
    for work in record.get("works", []):
        if work.get("key"):
            graph.add((
                edition,
                BG.editionOf,
                key_to_iri(work["key"])
            ))

    # Publishers
    for name in record.get("publishers", []):
        if not isinstance(name, str) or not name.strip():
            continue

        publisher = create_named_entity(
            name,
            BG.Publisher,
            BG.hasPublisherName
        )

        graph.add((
            edition,
            BG.publishedBy,
            publisher
        ))

    # Subjects
    map_subjects(edition, record)

    # Languages
    map_languages(
        edition, record, "languages", BG.hasLanguage
    )

    map_languages(
        edition,
        record,
        "translated_from",
        BG.translatedFromLanguage
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for record in read_jsonl("authors.jsonl"):
        map_author(record)

    for record in read_jsonl("works.jsonl"):
        map_work(record)

    for record in read_jsonl("editions.jsonl"):
        map_edition(record)

    output_file = OUTPUT_DIR / "sample.ttl"

    graph.serialize(
        destination=str(output_file),
        format="turtle"
    )

    print(f"Total RDF triples: {len(graph)}")

    for entity_class in [
        BG.Author,
        BG.Work,
        BG.Edition,
        BG.Publisher,
        BG.Subject,
        BG.Language
    ]:
        count = len(set(
            graph.subjects(RDF.type, entity_class)
        ))

        print(f"{entity_class.split('#')[-1]}: {count}")

    print(f"RDF saved to: {output_file}")


if __name__ == "__main__":
    main()
