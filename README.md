# BiblioGraph

BiblioGraph is an ontology-driven bibliographic analytics platform based on the [Open Library dataset](https://openlibrary.org/developers/dumps). It explores ontology engineering, knowledge graphs, Domain-Driven Design (DDD), and microservice architecture through a read-only data analytics system with interactive dashboards.

The project focuses on semantic data organization, logical reasoning, data validation, and analytical queries. The original Open Library data remains unchanged.

## Current Status

Ontology v1.0, SHACL rules, automated fixture tests, sample extraction, and RDF transformation are implemented. The next steps are to confirm SHACL conformance of the generated RDF and define the DDD architecture.

The ontology covers six core classes: Author, Work, Edition, Publisher, Subject, and Language.

## Data Source

- URL: [Open Library](https://openlibrary.org/developers/dumps)
- Dump: [All Types Dump](https://openlibrary.org/data/ol_dump_latest.txt.gz)
- Local snapshot: `ol_dump_2026-10-31.txt`

The project uses a static Open Library data dump and its accompanying JSON schemas. Source records are extracted into JSONL and transformed into RDF while preserving Open Library identifiers and retaining the original dataset.

## Documentation

| Document | Contents |
| --- | --- |
| [Ontology Design](docs/ontology.md) | Core classes, semantic relationships, OWL reasoning, and identifiers |
| [SHACL Data Validation](docs/shacl.md) | Validation rules, RDF fixtures, and automated tests |
| [Data Pipeline](docs/data-pipeline.md) | Sample extraction, RDF mapping, and real-data validation status |

## Technology Stack

| Component | Technology |
| --- | --- |
| Ontology modeling | Protégé, OWL 2, RDF, Turtle |
| Logical reasoning | HermiT |
| Data validation | SHACL, pySHACL |
| Development and testing | uv, pytest, RDFLib |
| Data processing | Python, JSONL, RDFLib |
| Knowledge graph (planned) | Apache Jena Fuseki, SPARQL |
| Backend (planned) | Python, FastAPI, DDD |
| Deployment (planned) | Docker, Docker Compose, Rancher Desktop |
| Visualization (planned) | Interactive analytics dashboard |
 
## Quick Start

From the repository root, with [uv](https://docs.astral.sh/uv/) installed and the local dump in `data/raw/`:

```bash
uv sync
uv run python scripts/extract_sample.py
uv run python scripts/transform_sample_to_rdf.py
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human data/rdf/sample.ttl
uv run pytest -v
```

See the documentation above for individual steps and expected validation results.

## Project Structure

```text
biblio-graph/
├── data/           # Raw dump, extracted samples, and RDF outputs
├── docs/           # Technical documentation
│   ├── ontology.md
│   ├── shacl.md
│   └── data-pipeline.md
├── ontology/       # OWL ontology, JSON schemas, and SHACL shapes
├── scripts/        # Data extraction and transformation
├── src/            # Application source code
├── tests/          # Automated tests and RDF fixtures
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
- [ ] Define DDD bounded contexts and refactor the sample pipeline into application modules
- [ ] Import a validated dataset into Apache Jena Fuseki
- [ ] Develop SPARQL queries and analytical services
- [ ] Design and implement domain-oriented microservices
- [ ] Build and deploy interactive analytics dashboards

## Project Scope

BiblioGraph is an educational and experimental analytics project. Library inventory, member management, borrowing workflows, and user-facing CRUD operations are outside the current scope.

## LICENSE

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)
