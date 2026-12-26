"""One-time import of data/medium into an empty development catalog."""
import json
import os
import re
from collections import Counter
from getpass import getpass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import psycopg

DATA = Path("data/medium")
# Fixed identifiers only. Data values go through Psycopg COPY.write_row().
COLUMNS = {
    "authors": "open_library_key,name,entity_type,birth_date_raw,death_date_raw",
    "works": "open_library_key,title,description,first_publish_date_raw",
    "editions": "open_library_key,work_id,title,publish_date_raw,page_count,physical_format",
    "subjects": "subject_key,name",
    "publishers": "publisher_key,name",
    "languages": "language_code",
    "work_authors": "work_id,position,author_id,role,credited_as",
    "edition_authors": "edition_id,position,author_id",
    "work_subjects": "work_id,subject_id",
    "edition_subjects": "edition_id,subject_id",
    "edition_publishers": "edition_id,publisher_id",
    "edition_languages": "edition_id,language_code",
    "edition_source_languages": "edition_id,language_code",
    "edition_isbns": "edition_id,isbn",
}
PATTERNS = {"works": r"/works/OL[0-9]+W", "authors": r"/authors/OL[0-9]+A",
            "editions": r"/books/OL[0-9]+M"}


def text(value):
    if isinstance(value, str) and "\0" not in value:
        return value.encode("utf8", "replace").decode().strip() or None


def key(ref):
    return text(ref.get("key")) if isinstance(ref, dict) else None


def items(obj, field):
    values = obj.get(field)
    return values if isinstance(values, list) else []


def records(table, skipped=None):
    seen = set()
    with (DATA / f"{table}.jsonl").open("rb") as stream:
        for line in stream:
            try:
                obj = json.loads(line)
            except (ValueError, RecursionError):
                obj = None
            k = key(obj)
            field = "name" if table == "authors" else "title"
            if not (k and re.fullmatch(PATTERNS[table], k)
                    and k not in seen and text(obj.get(field))):
                if skipped is not None:
                    skipped[table] += 1
                continue
            seen.add(k)
            yield k, obj


def core_rows(table, work_ids, skipped):
    for k, obj in records(table, skipped):
        if table == "authors":
            kind = text(obj.get("entity_type"))
            yield (k, text(obj["name"]), kind if kind in ("person", "org", "event") else None,
                   text(obj.get("birth_date")), text(obj.get("death_date")))
        elif table == "works":
            desc = obj.get("description")
            if isinstance(desc, dict):
                desc = desc.get("value")
            yield k, text(obj["title"]), text(desc), text(obj.get("first_publish_date"))
        else:
            refs = items(obj, "works")
            if len(refs) != 1 or key(refs[0]) not in work_ids:
                skipped[table] += 1
                continue
            pages = obj.get("number_of_pages")
            if type(pages) is not int or not 0 < pages < 2**31 - 1:
                pages = None
            yield (k, work_ids[key(refs[0])], text(obj["title"]),
                   text(obj.get("publish_date")), pages, text(obj.get("physical_format")))


def names(obj, field):
    return {s for v in items(obj, field) if (s := text(v))}


def codes(obj, field):
    return {path[-3:] for ref in items(obj, field)
            if (path := key(ref)) and re.fullmatch(r"/languages/[a-z]{3}", path)}


def isbns(obj):
    for field in ("isbn_10", "isbn_13"):
        for value in names(obj, field):
            s = re.sub(r"[\s-]", "", value).upper()
            if re.fullmatch(r"[0-9]{9}[0-9X]", s):
                if sum((10-i) * (10 if c == "X" else int(c)) for i, c in enumerate(s)) % 11 == 0:
                    yield s
            elif re.fullmatch(r"97[89][0-9]{10}", s):
                if sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(s)) % 10 == 0:
                    yield s


def copy_rows(cur, table, rows):
    count = 0
    with cur.copy(f"COPY catalog.{table} ({COLUMNS[table]}) FROM STDIN") as writer:
        for row in rows:
            writer.write_row(row)
            count += 1
    print(f"  {table}: {count:,}", flush=True)
    return count


def ids(cur, table, column="open_library_key"):
    return dict(cur.execute(f"SELECT {column}, id FROM catalog.{table}"))


def load(cur):
    # Serialize competing imports before checking that every table is empty.
    tables = ", ".join(f"catalog.{t}" for t in COLUMNS)
    cur.execute(f"LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE")
    for t in COLUMNS:
        if cur.execute(f"SELECT 1 FROM catalog.{t} LIMIT 1").fetchone():
            raise SystemExit(f"Stopped: catalog.{t} already contains data. Nothing changed.")

    print("[1/3] Core entities")
    skipped = Counter()
    lookup = {}
    for table in ("authors", "works", "editions"):
        rows = core_rows(table, lookup.get("works"), skipped)
        if not copy_rows(cur, table, rows):
            raise ValueError(f"No usable {table}. Rolling back.")
        lookup[table] = ids(cur, table)

    print("[2/3] Subjects, publishers and languages")
    subjects, publishers, languages = set(), set(), set()
    for table in ("works", "editions"):
        for k, obj in records(table):
            if k not in lookup[table]:
                continue
            subjects.update(names(obj, "subjects"))
            if table == "editions":
                publishers.update(names(obj, "publishers"))
                languages.update(codes(obj, "languages"))
                languages.update(codes(obj, "translated_from"))

    for table, values in (("subjects", subjects), ("publishers", publishers)):
        # Exact trimmed names only. Do not merge spelling or case variants.
        rows = ((str(uuid5(NAMESPACE_URL, f"biblio-graph/{table}/{v}")), v)
                for v in sorted(values))
        copy_rows(cur, table, rows)
        lookup[table] = ids(cur, table, "name")
    copy_rows(cur, "languages", ((v,) for v in sorted(languages)))

    print("[3/3] Relationships and ISBNs")
    # Read the small local files again to keep source JSON out of memory.
    links = {t: [] for t in COLUMNS if t.startswith(("work_", "edition_"))}
    for table in ("works", "editions"):
        prefix = table[:-1]
        for k, obj in records(table):
            parent = lookup[table].get(k)
            if parent is None:
                continue
            for pos, ref in enumerate(items(obj, "authors"), 1):
                if not isinstance(ref, dict):
                    continue
                author = lookup["authors"].get(key(ref.get("author", ref)))
                if author is None:
                    skipped["author links"] += 1
                    continue
                row = (parent, pos, author)
                if table == "works":
                    row += (text(ref.get("role")), text(ref.get("as")))
                links[prefix + "_authors"].append(row)
            for s in names(obj, "subjects"):
                links[prefix + "_subjects"].append((parent, lookup["subjects"][s]))
            if table == "editions":
                for p in names(obj, "publishers"):
                    links["edition_publishers"].append((parent, lookup["publishers"][p]))
                for code in codes(obj, "languages"):
                    links["edition_languages"].append((parent, code))
                for code in codes(obj, "translated_from"):
                    links["edition_source_languages"].append((parent, code))
                for isbn in set(isbns(obj)):
                    links["edition_isbns"].append((parent, isbn))
    for table, rows in links.items():
        copy_rows(cur, table, rows)
    print("Skipped core records / unresolved author links:", dict(skipped))


def main():
    for table in PATTERNS:
        if not (DATA / f"{table}.jsonl").is_file():
            raise SystemExit(f"Missing {DATA}/{table}.jsonl. Run from the project root.")
    env = os.environ
    password = (env.get("DB_MIGRATOR_PASSWORD") or env.get("MIGRATOR_PASSWORD")
                or env.get("MIGRATION_DB_PASSWORD") or env.get("MIGRATOR_DB_PASSWORD")
                or getpass("Password for biblio_migrator: "))
    with psycopg.connect(host=env.get("DB_HOST", "127.0.0.1"),
                         port=env.get("DB_PORT", "5432"), dbname="biblio_graph",
                         user="biblio_migrator", password=password) as conn:
        with conn.cursor() as cur:
            load(cur)
    print("Import committed to biblio_graph.catalog.")


if __name__ == "__main__":
    main()
