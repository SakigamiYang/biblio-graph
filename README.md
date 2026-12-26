# BiblioGraph

BiblioGraph is a read-only bibliographic analytics project built on [Open Library](https://openlibrary.org/developers/dumps). It connects ontology modeling and Domain-Driven Design (DDD) with a PostgreSQL catalog. An interactive dashboard is planned.

## Current Status

**Data Engineering is complete for the medium sample.** The pipeline profiled 120,079,775 source records, selected 100,000 works and loaded them with 131,823 editions and 101,713 authors. All three input counts match their PostgreSQL tables. The [pipeline report](docs/data-pipeline.md#catalog-verification) records all 14 table counts and the first analytical queries.

PostgreSQL 18 hosts the catalog with 28 indexes. The isolated database suite passed 146 tests. The next step is to implement read-only PostgreSQL adapters for the existing Catalog repository ports and verify work-language coverage.

The six-class ontology defines Author, Work, Edition, Publisher, Subject and Language. The RDF and SHACL prototype remains available for comparison. Its CLI still reads the small RDF sample.

## Data Source

- URL: [Open Library](https://openlibrary.org/developers/dumps)
- Dump: [All Types Dump](https://openlibrary.org/data/ol_dump_latest.txt.gz)
- Local snapshot: `ol_dump_2026-10-31.txt`

The download link tracks the latest release. Reproducing the reported counts requires the dated snapshot above. The pipeline reads the unchanged dump and loads extracted JSONL directly into PostgreSQL.

## Documentation

| Document | Contents |
| --- | --- |
| [Ontology Design](docs/ontology.md) | Core classes, semantic relationships, OWL reasoning, and identifiers |
| [SHACL Data Validation](docs/shacl.md) | Validation rules, RDF fixtures, and automated tests |
| [Data Pipeline](docs/data-pipeline.md) | Source profiling, medium sample, bulk import, verification and the RDF prototype |
| [Database Design](docs/database-design.md) | Relational modeling, normalization, keys, constraints, physical schema, migrations, indexes, and database testing |
| [Domain Design](docs/domain-design.md) | Strategic DDD, tactical domain models, aggregate decisions, repositories, domain and application services, and RDF adapters |

## Technology Stack

| Component | Technology |
| --- | --- |
| Ontology modeling | Protégé, OWL 2, RDF, Turtle |
| Logical reasoning | HermiT |
| Data validation | SHACL, pySHACL |
| Development and testing | uv, pytest, RDFLib |
| Data processing | Python, JSONL, PostgreSQL COPY |
| Primary persistence | PostgreSQL 18 |
| Relational access | SQLAlchemy Core, Psycopg 3 |
| Schema migrations | Alembic |
| Domain modeling | Python, dataclasses, DDD |
| Backend (planned) | FastAPI |
| Local deployment | Docker, Docker Compose, Rancher Desktop |
| Visualization (planned) | Interactive analytics dashboard |

## Quick Start

### PostgreSQL environment

With the local `.env` configured and Docker running:

```bash
uv sync
docker compose up -d
docker compose ps
uv run --env-file .env python scripts/check_database.py
```

For a newly provisioned database, bootstrap the roles and migration schema as described in [Database Design](docs/database-design.md), then apply migrations:

```bash
uv run --env-file .env alembic upgrade head
uv run --env-file .env alembic check
PYTHONPATH=src uv run --env-file .env python scripts/check_schema.py
```

The reader has verified SELECT access to all catalog tables. Keep `.env` out of version control.

### Load the medium sample

Run once from the repository root with the uncompressed snapshot under `data/raw/` and an empty, migrated development catalog. Extraction replaces the three generated files under `data/medium/`. The importer uses `biblio_migrator` and stops if any catalog table already contains rows.

```bash
uv run python scripts/extract_medium.py
uv run --env-file .env python scripts/import_catalog.py
```

For an existing catalog, go straight to [read-only verification](docs/data-pipeline.md#catalog-verification).

### Database integration tests

Provision `biblio_graph_test` separately as described in the database design document and set `TEST_DB_NAME=biblio_graph_test` in `.env`.

```bash
./scripts/test_database.sh
```

Latest reported result: **146 passed in 0.46s**, with no pending Alembic upgrade operations. The test script targets the test database; destructive migration experiments must never target the development database.

### Verified RDF prototype

From the repository root, with [uv](https://docs.astral.sh/uv/) installed and the local dump in `data/raw/`:

```bash
uv sync
uv run python scripts/extract_sample.py
uv run python scripts/transform_sample_to_rdf.py
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human data/rdf/sample.ttl
PYTHONPATH=src uv run pytest -m "not database" -v
```

Run the first end-to-end Catalog use case against the generated RDF sample:

```bash
PYTHONPATH=src uv run python scripts/query_work_languages.py /works/OL14903346W
```

The example returns observed publication languages, edition counts, missing-language counts, and multilingual evidence as JSON. Results describe the loaded sample, not the complete Open Library dataset.

See the documentation above for individual steps and validation details.

## Project Structure

```text
biblio-graph/
├── data/           # Raw dump, extracted samples, and RDF outputs
├── docs/           # Technical documentation
│   ├── ontology.md
│   ├── shacl.md
│   ├── data-pipeline.md
│   ├── domain-design.md
│   └── database-design.md
├── ontology/       # OWL ontology, JSON schemas, and SHACL shapes
├── scripts/        # Data processing, database checks and CLI
│   ├── profile_source.py
│   ├── extract_medium.py
│   ├── import_catalog.py
│   ├── extract_sample.py
│   ├── transform_sample_to_rdf.py
│   ├── query_work_languages.py
│   ├── check_database.py
│   ├── check_metadata.py
│   ├── check_schema.py
│   └── test_database.sh
├── src/
│   └── biblio_graph/
│       ├── infrastructure/database/  # Connection configuration and SQLAlchemy tables
│       └── catalog/
│           ├── domain/          # Entities, value objects, repositories, services
│           ├── application/     # Use cases
│           └── infrastructure/  # Memory and RDF repository adapters, mappers
├── tests/
│   ├── catalog/                 # Domain, application, repository, and integration tests
│   ├── integration/database/    # PostgreSQL integration tests
│   ├── profiling/               # Source profiling tests
│   ├── fixtures/rdf/
│   └── test_shacl.py
├── migrations/    # Alembic migration history
├── alembic.ini
├── compose.yaml
├── .env.example
├── pyproject.toml
├── uv.lock
├── LICENSE
└── README.md
```

## Roadmap

- [x] Analyze Open Library JSON schemas
- [x] Establish the initial Author, Work, and Edition model
- [x] Explore OWL reasoning, restrictions, and automatic classification
- [x] Finalize the expanded six-class ontology
- [x] Finalize the six-class SHACL validation rules and verify RDF test fixtures
- [x] Complete automated SHACL tests with pytest
- [x] Extract a connected sample of Open Library records
- [x] Implement the JSONL-to-RDF transformation
- [x] Confirm SHACL conformance of the generated RDF and rerun regression tests
- [x] Define strategic DDD: subdomains, ubiquitous language, bounded contexts, and context map
- [x] Implement the six Catalog entities and seven value objects
- [x] Verify Catalog domain models with pytest
- [x] Evaluate aggregate boundaries and defer transactional aggregates
- [x] Implement the first read-only AuthorRepository contract and adapters
- [x] Verify AuthorRepository implementations and retrieval from real RDF
- [x] Implement and test WorkLanguageService and WorkLanguageCoverage
- [x] Implement Work and Edition repository ports and memory/RDF adapters
- [x] Implement and test GetWorkLanguageCoverage
- [x] Separate RDF mapping from repository access
- [x] Establish a CLI composition root and verify end-to-end retrieval from the RDF sample
- [x] Select PostgreSQL and define the relational persistence strategy
- [x] Complete conceptual and logical entity-relationship modeling
- [x] Review database normalization
- [x] Define identity and key strategy
- [x] Define data integrity and constraints
- [x] Deploy PostgreSQL locally and verify the reader connection
- [x] Design and implement the physical database schema
- [x] Establish versioned schema migrations and reader grants
- [x] Benchmark index access methods and implement catalog traversal indexes
- [x] Establish isolated database integration testing (146 passing tests)
- [x] Profile the full Open Library snapshot and pass eight profiling tests
- [x] Extract a deterministic medium sample of 100,000 works and linked records
- [x] Load 14 catalog tables with COPY and reconcile core entity counts
- [x] Explore edition counts and publication language codes with SQL
- [ ] Implement PostgreSQL repository adapters and verify compatibility
- [ ] Define and implement Analytics query interfaces and analytical services
- [ ] Design and implement domain-oriented microservices
- [ ] Build and deploy interactive analytics dashboards

## Project Scope

BiblioGraph is an educational and experimental analytics project. Library inventory, member management, borrowing workflows, and user-facing CRUD operations are outside the current scope.

## LICENSE

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)
