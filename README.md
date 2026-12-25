# BiblioGraph

BiblioGraph is an ontology-driven bibliographic analytics platform based on the [Open Library dataset](https://openlibrary.org/developers/dumps). It explores ontology engineering, relational database engineering, Domain-Driven Design (DDD), and microservice architecture through a read-only data analytics system with interactive dashboards.

The project focuses on semantic data organization, logical reasoning, data validation, and analytical queries. The original Open Library data remains unchanged.

## Current Status

Ontology v1.0, SHACL validation, sample extraction, and RDF transformation are complete for the initial dataset. Strategic DDD has established three bounded contexts, and the initial Catalog tactical design and its first end-to-end use case have been implemented and verified.

The Catalog includes six immutable entities, seven value objects, read-only repository ports, memory and RDFLib adapters, a domain service, an application service, and a CLI composition root. The work-language coverage use case runs against the validated RDF sample and returns JSON results. PostgreSQL is now the selected persistence engine. Conceptual and logical modeling, normalization, identity and key design, integrity rules, and local PostgreSQL deployment are complete. The physical schema, Alembic migrations, traversal indexes, and database integration tests are complete. The catalog contains 14 tables and 28 indexes; all 146 database integration tests passed. Relational ingestion and PostgreSQL repository adapters remain pending. The RDF implementation is retained as a verified prototype.

The ontology covers six core classes: Author, Work, Edition, Publisher, Subject, and Language.

## Data Source

- URL: [Open Library](https://openlibrary.org/developers/dumps)
- Dump: [All Types Dump](https://openlibrary.org/data/ol_dump_latest.txt.gz)
- Local snapshot: `ol_dump_2026-10-31.txt`

The project uses a static Open Library data dump and its accompanying JSON schemas. Source records are extracted into JSONL and were transformed into RDF for the initial prototype. The planned relational ingestion pipeline will consume JSONL directly while preserving Open Library identifiers and retaining the original dataset.

## Documentation

| Document | Contents |
| --- | --- |
| [Ontology Design](docs/ontology.md) | Core classes, semantic relationships, OWL reasoning, and identifiers |
| [SHACL Data Validation](docs/shacl.md) | Validation rules, RDF fixtures, and automated tests |
| [Data Pipeline](docs/data-pipeline.md) | Sample extraction, RDF mapping, and real-data validation status |
| [Database Design](docs/database-design.md) | Relational modeling, normalization, keys, constraints, physical schema, migrations, indexes, and database testing |
| [Domain Design](docs/domain-design.md) | Strategic DDD, tactical domain models, aggregate decisions, repositories, domain and application services, and RDF adapters |

## Technology Stack

| Component | Technology |
| --- | --- |
| Ontology modeling | Protégé, OWL 2, RDF, Turtle |
| Logical reasoning | HermiT |
| Data validation | SHACL, pySHACL |
| Development and testing | uv, pytest, RDFLib |
| Data processing | Python, JSONL, RDFLib |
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
├── scripts/        # Extraction, RDF transformation, and query CLI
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
- [ ] Profile the Open Library source dataset
- [ ] Implement relational ingestion and data quality checks
- [ ] Implement PostgreSQL repository adapters and verify compatibility
- [ ] Define and implement Analytics query interfaces and analytical services
- [ ] Refactor the sample pipeline into domain-oriented application modules
- [ ] Design and implement domain-oriented microservices
- [ ] Build and deploy interactive analytics dashboards

## Project Scope

BiblioGraph is an educational and experimental analytics project. Library inventory, member management, borrowing workflows, and user-facing CRUD operations are outside the current scope.

## LICENSE

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)
