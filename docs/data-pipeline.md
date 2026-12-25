# Data Pipeline

A small, connected subset of the original Open Library dump is used to test the ontology and RDF mapping before scaling up to a larger dataset. Sections 1–4 document the verified RDF prototype; PostgreSQL is the target for subsequent ingestion and runtime queries.

## 1. Extract sample records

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

## 2. Transform JSONL into RDF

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

## 3. Validate RDF

Validate the generated graph using the commands in [SHACL Data Validation](shacl.md#validate-generated-rdf).

### Validation Status

The initial validation identified a literal representation mismatch in the author entity type enumeration. The correction uses plain string literals consistently with the SHACL enumeration, while retaining explicit numeric datatypes for page counts.

The corrected sample graph has passed SHACL validation (`Conforms: True`), and regression testing is marked complete in the project milestone. This result applies to the initial sample, not the complete Open Library dump.

## 4. Query the validated RDF sample

The generated RDF is the input to the Catalog context. The RDFLib adapters provide Author retrieval, Work existence checks, and Edition retrieval. RdfEditionMapper converts RDF identifiers, literals, and object-property references into the Catalog's domain entities and value objects.

The CLI assembles the RDF repositories, WorkLanguageService, and GetWorkLanguageCoverage application service. Run it from the project root after generating the sample:

```bash
PYTHONPATH=src uv run python scripts/query_work_languages.py /works/OL14903346W
```

The JSON result contains work_id, edition_count, language_count, language_codes, editions_without_language, and has_multilingual_evidence. Missing or incomplete language data is preserved in the coverage result; translation source languages do not count as observed publication languages.

The local RDF retrieval and end-to-end integration milestone has passed validation. Results remain limited to the loaded sample. Full-dump processing remains pending. Fuseki ingestion and remote SPARQL queries are no longer part of the current roadmap.

See [Domain Design](domain-design.md#87-infrastructure-adapters-and-rdf-mapping) for the architecture and mapping boundaries.


## 5. Relational Ingestion (Planned)

The next pipeline will consume the extracted JSONL records directly, without requiring an RDF intermediate representation.

```mermaid
flowchart LR
    A[Open Library dump] --> B[JSONL extraction]
    B --> C[Normalization and validation]
    C --> D[Reference resolution]
    D --> E[PostgreSQL catalog]
    E --> F[Read-only repositories and analytics]
```

Preserve original identifiers, separate work and edition authorship, distinguish publication and translation source languages, and retain missing metadata. Apply the integrity and quarantine policies defined in [Database Design](database-design.md).

PostgreSQL deployment, physical schema, migrations, traversal indexes, and database integration tests are complete. The 14 catalog tables are ready for ingestion. Raw, staging, and analytics schemas exist as namespaces; their data models and loading workflows remain pending. Relational mapping, bulk loading, and reconciliation tests remain pending. The next milestone is source data profiling. The original snapshot and verified RDF artifacts remain available for reference.

## Data Layout

```text
data/
├── raw/
│   └── ol_dump_2026-10-31.txt
├── samples/
│   ├── authors.jsonl
│   ├── works.jsonl
│   └── editions.jsonl
├── processed/
└── rdf/
    ├── sample.ttl
    └── validation_report.txt
```

See the [README](../README.md#data-source) for the original Open Library data source and dump URLs.
