# BiblioGraph

BiblioGraph is an ontology-driven bibliographic analytics platform based on the [Open Library dataset](https://openlibrary.org/developers/dumps). It explores ontology engineering, knowledge graphs, Domain-Driven Design (DDD), and microservice architecture through a read-only data analytics system with interactive dashboards.

The project focuses on semantic data organization, logical reasoning, data validation, and analytical queries. The original Open Library data remains unchanged.

## Current Development Stage

The project is currently in the ontology modeling phase. The initial domain model is designed in Protégé using OWL 2 and Turtle, with HermiT for logical reasoning and consistency testing.

### Domain Model

The proposed ontology v1 consists of six core classes:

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

OWL reasoning follows the open-world assumption. Missing statements and incomplete records will be addressed separately through SHACL validation.

## Data Source

- URL: [Open Library](https://openlibrary.org/developers/dumps)
- Dump: [All Types Dump](https://openlibrary.org/data/ol_dump_latest.txt.gz)

The project uses a static Open Library data dump and its accompanying JSON schemas. Source records will be transformed into RDF while preserving Open Library identifiers and retaining the original dataset.

## Technology Stack

| Component | Technology |
| --- | --- |
| Ontology modeling | Protégé, OWL 2, RDF, Turtle |
| Logical reasoning | HermiT |
| Data validation (planned) | SHACL |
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
- [ ] Implement SHACL data validation
- [ ] Transform and import a representative subset of Open Library records
- [ ] Develop SPARQL queries and analytical services
- [ ] Design domain-oriented microservices
- [ ] Build and deploy interactive analytics dashboards

## Project Scope

BiblioGraph is an educational and experimental analytics project. Library inventory, member management, borrowing workflows, and user-facing CRUD operations are outside the current scope.

## LICENSE

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)
