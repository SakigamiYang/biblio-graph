# Data Pipeline

The medium dataset is a deterministic sample of works from the [Open Library snapshot](../README.md#data-source). The full file was profiled. Only the sample was loaded into PostgreSQL. The [RDF prototype](#rdf-prototype) is a separate workflow.

## Source profiling

The uncompressed file `data/raw/ol_dump_2026-10-31.txt` contains 94,026,962,135 bytes. The full scan took 21 min 49 s at 71.83 MB/s and counted 120,079,775 records across 32 types. The profiler reported no parsing errors within its checks. Eight profiling tests passed.

| Source type | Records |
| --- | ---: |
| Work | 41,731,960 |
| Edition | 56,900,885 |
| Author | 15,474,645 |
| Other types | 5,972,285 |

Of all editions, 55,018,779 referenced one work, 1,882,101 had no `works` field and five referenced two works. A single reference can still point to a missing work.

To reproduce the profile independently of the import, run these commands from the repository root.

```bash
PYTHONPATH=.:src uv run pytest tests/profiling
uv run python scripts/profile_source.py --source data/raw/ol_dump_2026-10-31.txt --output reports/profiling/full --sample-size 100
```

## Medium extraction

```bash
uv run python scripts/extract_medium.py
```

The script makes three passes over the original file.

1. Keep the 100,000 valid, distinct work keys with the lowest 128-bit BLAKE2b scores.
2. Keep editions with a title and exactly one work reference pointing to a selected work.
3. Collect authors referenced by either works or editions. Remove unresolved author links from the extracted records.

Malformed records and duplicate keys are skipped. The script replaces the following three JSONL files on success. Keep generated data and reports outside Git.

| File under `data/medium/` | JSONL lines | Catalog rows |
| --- | ---: | ---: |
| `works.jsonl` | 100,000 | 100,000 |
| `editions.jsonl` | 131,823 | 131,823 |
| `authors.jsonl` | 101,713 | 101,713 |
| **Total** | **333,536** | **333,536** |

The files occupied 216 MB on the development machine. Sampling by work preserves eligible editions of selected works. Author and publisher totals cover only the selected works and editions.

## Bulk import

Start with the [migrated development database](database-design.md). The importer connects to `biblio_graph` as `biblio_migrator` and prompts for the password if needed. It locks and checks the 14 catalog tables before writing. If any table contains rows, it stops without deleting data.

```bash
uv run --env-file .env python scripts/import_catalog.py
```

Psycopg 3 streams rows through `COPY FROM STDIN` in one transaction. A database error rolls back the import.

1. Load authors and works, read back their generated IDs and resolve each edition’s work key.
2. Derive subjects and publishers from trimmed names and collect language codes from `languages` and `translated_from`. Language names remain unset.
3. Load the eight relationship and ISBN tables. Keep work and edition author order separate. Preserve raw date strings and omit invalid ISBNs.

The importer reads JSONL directly. It needs no RDF conversion, persistent staging tables or quarantine tables. See [data quality policy](database-design.md#78-data-quality-policy).

## Catalog verification

The development database occupied **215 MB** after import according to `pg_database_size`. The 14 tables contained **1,445,618 rows** including the three core tables above. The remaining counts were as follows.

| Table | Rows |
| --- | ---: |
| `languages` | 227 |
| `publishers` | 53,730 |
| `subjects` | 97,962 |
| `work_authors` | 107,834 |
| `work_subjects` | 171,424 |
| `edition_authors` | 137,559 |
| `edition_isbns` | 116,054 |
| `edition_languages` | 116,197 |
| `edition_source_languages` | 556 |
| `edition_publishers` | 130,522 |
| `edition_subjects` | 180,017 |

To repeat the checks, open a read-only session.

```bash
docker compose exec postgres psql -U biblio_reader -d biblio_graph
```

In psql, generate and execute an exact count for each table.

```sql
SELECT format('SELECT %L AS table_name, count(*) AS row_count FROM catalog.%I',
              tablename, tablename)
FROM pg_tables
WHERE schemaname = 'catalog'
ORDER BY tablename
\gexec
```

### Editions per work

```sql
WITH counts AS (
    SELECT w.id, count(e.id) AS n
    FROM catalog.works w
    LEFT JOIN catalog.editions e ON e.work_id = w.id
    GROUP BY w.id
)
SELECT count(*) FILTER (WHERE n = 0) AS without_edition,
       count(*) FILTER (WHERE n = 1) AS single_edition,
       count(*) FILTER (WHERE n > 1) AS multiple_editions,
       round(avg(n), 2) AS mean_editions, max(n) AS max_editions
FROM counts;
```

The sample contained 348 works with no linked edition, 84,440 with one and 15,212 with multiple editions. These groups account for all 100,000 works. The mean was 1.32 and the maximum was 418. A missing link describes this snapshot only.

### Publication language codes

```sql
SELECT w.open_library_key, w.title,
       count(DISTINCT el.language_code) AS code_count,
       array_agg(DISTINCT el.language_code ORDER BY el.language_code) AS codes
FROM catalog.works w
JOIN catalog.editions e ON e.work_id = w.id
JOIN catalog.edition_languages el ON el.edition_id = e.id
GROUP BY w.id
HAVING count(DISTINCT el.language_code) >= 2
ORDER BY code_count DESC, w.open_library_key
LIMIT 20;
```

*The Da Vinci Code* (`/works/OL76837W`) led the sample with 25 distinct publication language codes. *The drowning pool* (`/works/OL2460908W`) had 13. This query excludes translation source languages. It counts special codes such as `und` (undetermined) and `mul` (multiple languages) when present. A dashboard reporting individually identified languages should handle these codes separately.

## RDF prototype

### 1. Extract sample records

The extraction script selects editions with a single work reference, retrieves their associated works, and resolves authors referenced by those works. The extracted records are stored as JSON Lines (JSONL) files without modifying the source dump.

```bash
uv run python scripts/extract_sample.py
```

The initial extraction produced:

| Record type | Records | Output |
| --- | ---: | --- |
| Edition | 20 | `data/samples/editions.jsonl` |
| Work | 17 | `data/samples/works.jsonl` |
| Author | 3 | `data/samples/authors.jsonl` |
| **Total** | **40** | |

This is a small integration-test sample. It is not intended to represent the statistical distribution of the full Open Library dataset.

### 2. Transform JSONL into RDF

```bash
uv run python scripts/transform_sample_to_rdf.py
```

The transformation uses RDFLib to generate `data/rdf/sample.ttl` based on the six-class ontology.

Mapping principles:

- Preserve Open Library keys and generate stable IRIs for authors, works, and editions.
- Create Publisher and Subject nodes from normalized names, and Language nodes from language codes.
- Map bibliographic metadata to ontology data properties and references to object properties.
- Preserve publication dates and ISBNs as strings, and represent valid page counts as positive integers.
- Keep work-level authorship separate from edition-level contributor metadata.
- Generate explicit RDF relationships; inverse properties and property-chain results can be inferred separately.

Name-based identifiers for publishers and subjects are a first-pass normalization strategy, rather than authoritative entity resolution.

### 3. Validate RDF

Validate the generated graph using the commands in [SHACL Data Validation](shacl.md#validate-generated-rdf).

#### Validation Status

The initial validation identified a literal representation mismatch in the author entity type enumeration. The correction uses plain string literals consistently with the SHACL enumeration, while retaining explicit numeric datatypes for page counts.

The corrected sample graph has passed SHACL validation (`Conforms: True`), and regression testing is marked complete in the project milestone. This result applies to the initial sample, not the complete Open Library dump.

### 4. Query the validated RDF sample

The generated RDF is the input to the Catalog context. The RDFLib adapters provide Author retrieval, Work existence checks, and Edition retrieval. RdfEditionMapper converts RDF identifiers, literals, and object-property references into the Catalog's domain entities and value objects.

The CLI assembles the RDF repositories, WorkLanguageService, and GetWorkLanguageCoverage application service. Run it from the project root after generating the sample:

```bash
PYTHONPATH=src uv run python scripts/query_work_languages.py /works/OL14903346W
```

The JSON result contains work_id, edition_count, language_count, language_codes, editions_without_language, and has_multilingual_evidence. Missing or incomplete language data is preserved in the coverage result; translation source languages do not count as observed publication languages.

The local RDF retrieval and end-to-end integration milestone has passed validation. Results remain limited to the loaded sample. Fuseki ingestion and remote SPARQL queries are no longer part of the current roadmap.

See [Domain Design](domain-design.md#87-infrastructure-adapters-and-rdf-mapping) for the architecture and mapping boundaries.
