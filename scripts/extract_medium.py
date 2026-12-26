"""Run from the biblio-graph root with uv run python scripts/extract_medium.py."""
import hashlib
import heapq
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path("data/raw/ol_dump_2026-10-31.txt")
OUTPUT = Path("data/medium")
LIMIT = 100_000

KEYS = {
    "work": re.compile(rb"/works/OL[0-9]+W"),
    "edition": re.compile(rb"/books/OL[0-9]+M"),
    "author": re.compile(rb"/authors/OL[0-9]+A"),
}


def rows(source, kind):
    prefix = f"/type/{kind}\t".encode()
    with source.open("rb") as stream:
        for i, line in enumerate(stream, 1):
            if i % 10_000_000 == 0:
                print(f"  {kind}: {i:,} source lines", flush=True)
            if line.startswith(prefix):
                parts = line.split(b"\t", 4)
                if len(parts) == 5 and KEYS[kind].fullmatch(parts[1]):
                    yield parts[1], parts[4]


def parse(key, raw, field):
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    if isinstance(obj, dict) and obj.get("key") == key.decode():
        value = obj.get(field)
        if isinstance(value, str) and value.strip() and "\x00" not in value:
            return obj
    return None


def author_key(ref):
    # Work uses author roles, while Edition usually references authors directly.
    if isinstance(ref, dict):
        author = ref.get("author", ref)
        if isinstance(author, dict) and isinstance(author.get("key"), str):
            return author["key"]


def refs(obj):
    authors = obj.get("authors")
    return authors if isinstance(authors, list) else []


def write(out, obj):
    out.write(json.dumps(obj, ensure_ascii=True, separators=(",", ":")) + "\n")


def extract(source=SOURCE, output=OUTPUT, limit=LIMIT):
    print("[1/3] Sampling works...", flush=True)
    # Keep the lowest k hash scores. The largest retained score is evicted first.
    heap = []
    works = {}
    for key, raw in rows(source, "work"):
        score = int.from_bytes(hashlib.blake2b(key, digest_size=16).digest(), "big")
        if len(heap) == limit and score >= -heap[0][0]:
            continue
        name = key.decode()
        if name in works or not parse(key, raw, "title"):
            continue
        if len(heap) == limit:
            del works[heapq.heappop(heap)[1]]
        heapq.heappush(heap, (-score, name))
        works[name] = raw
    if not works:
        raise ValueError("No valid works found. Check the source file.")
    print(f"Works: {len(works):,}", flush=True)

    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        folder = Path(temp)
        needed = set()
        for raw in works.values():
            needed.update(author_key(r) for r in refs(json.loads(raw)))

        print("[2/3] Finding related editions...", flush=True)
        editions = set()
        with (folder / "pending.jsonl").open("w", encoding="utf-8") as out:
            for key, raw in rows(source, "edition"):
                obj = parse(key, raw, "title")
                if not obj or key in editions:
                    continue
                links = obj.get("works")
                if not isinstance(links, list) or len(links) != 1:
                    continue
                link = links[0]
                work = link.get("key") if isinstance(link, dict) else None
                if not isinstance(work, str) or work not in works:
                    continue
                pages = obj.get("number_of_pages")
                if type(pages) is not int or not 0 < pages < 2**31 - 1:
                    obj.pop("number_of_pages", None)
                editions.add(key)
                needed.update(author_key(r) for r in refs(obj))
                write(out, obj)
        print(f"Editions: {len(editions):,}", flush=True)

        print("[3/3] Finding referenced authors...", flush=True)
        needed.discard(None)
        found = set()
        with (folder / "authors.jsonl").open("w", encoding="utf-8") as out:
            for key, raw in rows(source, "author"):
                name = key.decode()
                if name in needed and name not in found:
                    obj = parse(key, raw, "name")
                    if obj:
                        write(out, obj)
                        found.add(name)

        # Remove dangling author links only within the small extracted subset.
        def save(filename, records):
            with (folder / filename).open("w", encoding="utf-8") as out:
                for raw in records:
                    obj = json.loads(raw)
                    if "authors" in obj:
                        obj["authors"] = [r for r in refs(obj) if author_key(r) in found]
                    write(out, obj)

        save("works.jsonl", works.values())
        with (folder / "pending.jsonl").open(encoding="utf-8") as pending:
            save("editions.jsonl", pending)
        for file in ("works.jsonl", "editions.jsonl", "authors.jsonl"):
            (folder / file).replace(output / file)
        print(f"Authors: {len(found):,}")
        print(f"Unresolved author keys skipped: {len(needed - found):,}")
        print(f"Saved to {output}")


if __name__ == "__main__":
    extract()
