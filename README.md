# BiblioGraph

BiblioGraph is an ontology-driven bibliographic analytics platform based on the [Open Library dataset](https://openlibrary.org/developers/dumps). It explores ontology engineering, knowledge graphs, Domain-Driven Design (DDD), and microservice architecture through a read-only data analytics system with interactive dashboards.

The project focuses on semantic data organization, logical reasoning, data validation, and analytical queries. The original Open Library data remains unchanged.

## Current Development Stage

Ontology v1.0 is complete, and the project has entered the SHACL data validation phase. The six-class domain model is defined in Protégé using OWL 2 and Turtle, with HermiT for logical reasoning and consistency testing.

### Domain Model

Ontology v1.0 consists of six core classes:

| Class | Description |
| --- | --- |
| Author | An author, organization, or event credited with a work |
| Work | An abstract bibliographic work |
| Edition | A specific published version of a work |
| Publisher | A publishing entity associated with an edition |
| Subject | A topic associated with a work or edition |
| Language | A language associated with an edition |

The model distinguishes an abstract work from its published editions. Publisher, Subject, and Language extend the initial Author, Work, and Edition model to support semantic analytics.

### Semantic Relationships

| Object Property | Domain | Range |
| --- | --- | --- |
| hasAuthor | Work | Author |
| authorOf | Author | Work |
| hasEdition | Work | Edition |
| editionOf | Edition | Work |
| publishedBy | Edition | Publisher |
| publishesEdition | Publisher | Edition |
| hasSubject | Work or Edition | Subject |
| isSubjectOf | Subject | Work or Edition |
| hasLanguage | Edition | Language |
| isLanguageOf | Language | Edition |
| translatedFromLanguage | Edition | Language |
| hasWorkAuthor | Edition | Author |
| hasWorkEdition | Author | Edition |
| availableInLanguage | Work | Language |

Data properties describe titles, names, publication dates, ISBNs, page counts, language codes, and other bibliographic metadata.

### Logical Modeling and Reasoning

The ontology uses:

- Class hierarchies and disjoint classes
- Object and data property domains and ranges
- Inverse properties and property characteristics
- Datatype and cardinality restrictions
- Equivalent classes for automatic classification
- Property chains for inferring semantic relationships

For example, an edition is modeled as belonging to exactly one work. The property chain `editionOf o hasAuthor` derives the work author associated with an edition. Defined classes such as `PersonAuthor`, `LongEdition`, and `TranslatedEdition` support semantic classification.

OWL reasoning follows the open-world assumption. SHACL complements it by checking the completeness and quality of explicitly recorded RDF data.

The ontology uses the following identifiers:

- Ontology IRI: `https://z-yang.org/ontology/library`
- Version IRI: `https://z-yang.org/ontology/library/1.0.0`

The property chain `hasEdition o hasLanguage` derives a work's available languages. Multilingual work counts will be calculated through SPARQL aggregation rather than OWL cardinality restrictions on this derived property.

## SHACL Data Validation

The initial SHACL validation model covers the six core classes. Its rules include:

| Class | Key validation rules |
| --- | --- |
| Author | Required Open Library key and name; optional dates and author entity type |
| Work | Required Open Library key and title; valid author and subject references |
| Edition | Required Open Library key, title, and exactly one Work; optional ISBN, page count, publisher, and language constraints |
| Publisher | Required publisher name |
| Subject | Required subject name |
| Language | Required three-letter language code; optional name |

Validation uses pySHACL with no pre-inference for the initial checks. The rules distinguish required data, optional values, datatype restrictions, and references to other RDF nodes. Inferred inverse relations and property-chain results do not need to be explicitly duplicated in the input data.

### Run validation

Install the development dependencies:

```bash
uv add --dev pyshacl rdflib pytest
```

Validate the RDF test fixtures:

```bash
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human tests/fixtures/rdf/valid.ttl
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human tests/fixtures/rdf/invalid.ttl
```

The expected results are `Conforms: True` for valid data and `Conforms: False` for invalid data.

Run the automated validation tests:

```bash
uv run pytest tests/test_shacl.py -v
```

## Project Structure

```text
biblio-graph/
├── data/                          # Original Open Library data
├── docs/                          # Project documentation
├── ontology/
│   ├── schemata/                  # Original JSON schemas
│   ├── shapes/
│   │   └── bibliograph.shacl.ttl   # RDF validation constraints
│   └── bibliograph.ttl            # OWL ontology
├── scripts/                       # Data processing and utility scripts
├── src/                           # Application source code
├── tests/
│   ├── fixtures/rdf/
│   │   ├── valid.ttl
│   │   └── invalid.ttl
│   └── test_shacl.py
├── pyproject.toml
├── uv.lock
├── LICENSE
└── README.md
```

## Data Source

- URL: [Open Library](https://openlibrary.org/developers/dumps)
- Dump: [All Types Dump](https://openlibrary.org/data/ol_dump_latest.txt.gz)
- Local snapshot: `ol_dump_2026-10-31.txt`

The project uses a static Open Library data dump and its accompanying JSON schemas. Source records will be transformed into RDF while preserving Open Library identifiers and retaining the original dataset.

## Technology Stack

| Component | Technology |
| --- | --- |
| Ontology modeling | Protégé, OWL 2, RDF, Turtle |
| Logical reasoning | HermiT |
| Data validation | SHACL, pySHACL |
| Development and testing | uv, pytest, RDFLib |
| Data processing (planned) | Python, RDFLib |
| Knowledge graph (planned) | Apache Jena Fuseki, SPARQL |
| Backend (planned) | Python, FastAPI, DDD |
| Deployment (planned) | Docker, Docker Compose, Rancher Desktop |
| Visualization (planned) | Interactive analytics dashboard |

## Roadmap

- [x] Analyze Open Library JSON schemas
- [x] Establish the initial Author, Work, and Edition model
- [x] Explore OWL reasoning, restrictions, and automatic classification
- [x] Finalize the expanded six-class ontology
- [x] Finalize the six-class SHACL validation rules and verify RDF test fixtures
- [x] Complete automated SHACL tests with pytest
- [ ] Transform and import a representative subset of Open Library records
- [ ] Develop SPARQL queries and analytical services
- [ ] Design domain-oriented microservices
- [ ] Build and deploy interactive analytics dashboards

## Project Scope

BiblioGraph is an educational and experimental analytics project. Library inventory, member management, borrowing workflows, and user-facing CRUD operations are outside the current scope.

## LICENSE

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)
