import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DUMP_FILE = (
        PROJECT_ROOT
        / "data"
        / "raw"
        / "ol_dump_2026-10-31.txt"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "samples"


def iter_records():
    with DUMP_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            parts = line.rstrip("\n").split("\t", 4)

            if len(parts) != 5:
                continue

            record_type, key, revision, modified, raw_json = parts

            yield record_type, key, raw_json


def extract_editions(limit: int = 20):
    editions = {}
    work_keys = set()

    for record_type, key, raw_json in iter_records():
        if record_type != "/type/edition":
            continue

        record = json.loads(raw_json)
        works = record.get("works", [])

        if not isinstance(works, list) or len(works) != 1:
            continue

        work = works[0]

        if not isinstance(work, dict) or not work.get("key"):
            continue

        work_key = work["key"]

        editions[key] = record
        work_keys.add(work_key)

        if len(editions) >= limit:
            break

    return editions, work_keys


def extract_by_keys(record_type: str, keys: set[str]):
    results = {}
    remaining = set(keys)

    if not remaining:
        return results

    for current_type, key, raw_json in iter_records():
        if current_type != record_type:
            continue

        if key not in remaining:
            continue

        results[key] = json.loads(raw_json)
        remaining.remove(key)

        if not remaining:
            break

    if remaining:
        print(f"Missing {record_type}: {len(remaining)}")

    return results


def extract_author_keys(works: dict):
    author_keys = set()

    for work in works.values():
        for author_role in work.get("authors", []):
            author = author_role.get("author", {})
            key = author.get("key")

            if key:
                author_keys.add(key)

    return author_keys


def save_jsonl(filename: str, records: dict):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = OUTPUT_DIR / filename

    with output_file.open("w", encoding="utf-8") as file:
        for record in records.values():
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print(f"Saved {len(records)} records to {output_file}")


def main():
    print("Extracting editions...")

    editions, work_keys = extract_editions(limit=20)

    print("Extracting works...")

    works = extract_by_keys(
        "/type/work",
        work_keys
    )

    print("Extracting authors...")

    author_keys = extract_author_keys(works)

    authors = extract_by_keys(
        "/type/author",
        author_keys
    )

    save_jsonl("editions.jsonl", editions)
    save_jsonl("works.jsonl", works)
    save_jsonl("authors.jsonl", authors)

    print("\nExtraction summary")
    print(f"Editions: {len(editions)}")
    print(f"Works: {len(works)}")
    print(f"Authors: {len(authors)}")


if __name__ == "__main__":
    main()
