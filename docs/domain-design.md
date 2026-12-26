# Domain Design

This document describes the strategic and tactical Domain-Driven Design (DDD) of BiblioGraph, an ontology-driven, read-only bibliographic analytics platform based on Open Library.

**Status:** The first end-to-end Catalog use case runs against the RDF prototype and the medium PostgreSQL sample. Both backends implement the existing repository ports and use WorkLanguageService and GetWorkLanguageCoverage. Analytics provides a catalog overview and annual edition counts for the loaded PostgreSQL snapshot.

## 1. Domain and Scope

**Domain:** Bibliographic Knowledge Management and Analytics.

The system organizes bibliographic knowledge, preserves semantic relationships between records, and makes that knowledge accessible for exploration and statistical analysis.

### Business Objectives

- Represent authors, works, editions, publishers, subjects, and languages consistently.
- Preserve the distinction between abstract works and their published editions.
- Integrate and validate bibliographic records from a fixed Open Library snapshot.
- Support semantic exploration, publication trends, language distributions, and other analytical queries.
- Provide results through a read-only dashboard.

Library inventory, borrowing, membership management, and user-facing create, update, and delete operations are outside the current scope. Offline dataset ingestion writes normalized records to PostgreSQL; the original snapshot remains unchanged.

## 2. Subdomains

| Subdomain | Classification | Responsibility |
| --- | --- | --- |
| Bibliographic Catalog | Core | Represent bibliographic concepts, identities, and semantic relationships; provide access to bibliographic knowledge. |
| Bibliographic Analytics | Core | Define and compute analytical metrics, trends, distributions, and statistics. |
| Dataset Ingestion & Quality | Supporting | Extract, normalize, transform, validate, and import source records. |

Both core subdomains contribute to the project's educational and analytical objectives. No generic subdomain is currently required. Common infrastructure such as logging, database storage, and container orchestration does not automatically constitute a business subdomain.

## 3. Ubiquitous Language

The following terminology should be used consistently within the relevant bounded contexts, in discussions, code, queries, API contracts, tests, and documentation.

### Bibliographic Terms

| Term | Definition |
| --- | --- |
| Author | A person, organization, or event credited with a work. |
| Work | An abstract bibliographic creation, distinct from its particular published versions. |
| Edition | A specific published version of a work. |
| Publisher | A publishing entity associated with an edition. |
| Subject | A topic associated with a work or edition. |
| Language | A language associated with an edition. |
| Work Author | An author associated with the work through its authorship relationship. |
| Translated Edition | An edition classified as translated according to the ontology and available translation information. |
| Open Library Key | The original identifier of an Open Library record, such as /works/OL14903346W. |

The term Book is avoided when it could refer to either a work or an edition.

### Ingestion and Analytics Terms

| Term | Definition |
| --- | --- |
| Dataset Snapshot | A fixed version of the source dataset used by an ingestion run. |
| Source Record | A record expressed in the external Open Library format. |
| Dataset Validation | Evaluation of source and derived data against applicable validation rules, including SHACL for the RDF prototype. |
| Validation Report | The result of that evaluation, including conformance and reported violations. |
| Work Count | Number of distinct works within a specified scope. |
| Edition Count | Number of distinct editions within a specified scope. |
| Language Count | Number of distinct languages within a specified scope. |
| Publication Trend | Publication-related measurements grouped over time, according to a defined date and aggregation policy. |
| Analysis Filter | Criteria specifying the scope of an analytical query. |

Metrics must specify their population, relationship path, treatment of missing data, and relevant time range. Missing bibliographic information must not be interpreted as proof that a relationship does not exist.

## 4. Bounded Contexts

Subdomains describe problem areas; bounded contexts define boundaries within which a model and its language are consistent. The initial design uses one bounded context per subdomain for simplicity.

| Bounded Context | Subdomain | Primary Model |
| --- | --- | --- |
| Ingestion Context | Dataset Ingestion & Quality | Source records, mapping rules, dataset quality |
| Catalog Context | Bibliographic Catalog | Bibliographic concepts and relationships |
| Analytics Context | Bibliographic Analytics | Analytical filters, read models, and metric definitions |

### 4.1 Ingestion Context

Responsibilities:

- Read the static Open Library dump and extract linked records.
- Resolve external references and retain source identifiers.
- Normalize and map source values to the bibliographic persistence model.
- Skip invalid records and unresolved links according to the [import policy](database-design.md#78-data-quality-policy).
- Load the relational catalog without altering the source snapshot. SHACL applies to the separate RDF prototype.

Candidate models include DatasetSnapshot, SourceRecord, SourceAuthorRecord, SourceWorkRecord, SourceEditionRecord, and ValidationReport. These names are provisional, and their eventual roles as domain objects, DTOs, or infrastructure representations will be decided during tactical design.

The offline scripts `extract_medium.py` and `import_catalog.py` implement this boundary. They write through Psycopg COPY and leave the Catalog repository ports read-only.

### 4.2 Catalog Context

Responsibilities:

- Represent Author, Work, Edition, Publisher, Subject, and Language.
- Preserve identities and the distinction between a work and its editions.
- Interpret authorship, publication, subject, and language relationships.
- Provide reliable access to bibliographic knowledge and semantic queries.

The [OWL ontology](../ontology/bibliograph.ttl) provides the semantic foundation. The six core concepts now have initial Python domain models. Additional models will be introduced only where required by application behavior. OWL classes do not automatically require corresponding Python classes or aggregates.

The Catalog context owns the interpretation of bibliographic concepts. The read-only repository contracts isolate callers from the details of storage and querying.

### 4.3 Analytics Context

Responsibilities:

- Define the meaning and scope of analytical metrics.
- Query and aggregate bibliographic knowledge.
- Provide read models for dashboards and analytical exploration.
- Handle incomplete, ambiguous, or non-normalized source values according to explicit analytical policies.

Candidate read models include AuthorStatistics, PublicationTrend, LanguageDistribution, PublisherStatistics, SubjectStatistics, and AnalysisFilter.

For example, the Catalog model Author is concerned with identity and bibliographic relationships, while AuthorStatistics is concerned with work, edition, and language counts. The models may share an author identifier without sharing an implementation or inheritance hierarchy.

The first Analytics query, `CatalogOverviewQuery`, returns an immutable read model. Its PostgreSQL adapter uses the shared SQLAlchemy Core table definitions. Works, editions, authors, and publishers are counted at their respective entity grain, including unlinked entity rows. The distribution groups by work and uses a left join with `COUNT(editions.id)` to retain works with zero linked editions. Four mutually exclusive buckets cover 0, 1, 2–5, and 6 or more editions. Each metric describes the loaded work-based sample.

`PublicationTrendQuery` reads `catalog.editions.publish_date_raw` and assigns each edition to one of three categories:

- **Parsed:** An explicit year between 1000 and 2099 in a supported format. The formats are `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, and dates with a case-insensitive English month name or abbreviation, such as `June 2003`, `Sept. 7, 2004`, or `01 June 2006`. The query checks numeric month and day ranges for these forms and extracts the year at the precision supplied by the source.
- **Missing:** A null, empty, or whitespace-only string.
- **Unparseable:** Nonempty text outside the supported rules, including ranges, uncertain years, and placeholders such as `[n.d.]`.

The fixed range is an Analytics policy for the current snapshot. It keeps outlier values such as `0001` and `5777` outside the annual series. Counts use the edition's recorded date, preserve the raw date string, and include only observed years in the annual series.

## 5. Context Map

The map below represents the direction in which knowledge and data are supplied. A downstream context may initiate queries toward the upstream context. The map is a logical design, not a deployment diagram.

```mermaid
flowchart TD
    OL["Open Library (external upstream)"]
    I["Ingestion Context (supporting)"]
    C["Catalog Context (core)"]
    A["Analytics Context (core)"]
    D["Dashboard (presentation)"]

    OL -->|"Source records / ACL"| I
    I -->|"Validated bibliographic data / Published Language"| C
    C -->|"Query contract / OHS and Customer-Supplier"| A
    A -->|"Analytical read models"| D
```

| Upstream | Downstream | Selected Pattern | Exchange |
| --- | --- | --- | --- |
| Open Library | Ingestion | Anti-Corruption Layer (ACL) | Source TSV and JSON records |
| Ingestion | Catalog | Published Language (PL) | Validated bibliographic data conforming to the agreed semantic and relational contracts |
| Catalog | Analytics | Open Host Service (OHS), Customer-Supplier (C/S) | Bibliographic query results through a defined interface |
| Analytics | Dashboard | Presentation boundary | Analytical results and read models |

### 5.1 Anti-Corruption Layer

The Open Library data model is external and can contain source-specific structures. The Ingestion context translates these into the internal semantic model to prevent external schema details from propagating across contexts.

For example, authors may be referenced through authors[].author.key in a Work record or authors[].key in an Edition record. The mapper must preserve the difference in authorship semantics rather than treating those references as interchangeable.

The current transformation script already performs some ACL responsibilities. Tactical design will separate source adapters, mapping policies, and orchestration where useful.

### 5.2 Published Language

The initial RDF prototype used the following exchange contract:

| Component | Role |
| --- | --- |
| RDF | Graph data model |
| Turtle | RDF serialization used by the current pipeline |
| OWL | Domain vocabulary and semantic definitions |
| SHACL | Explicit data conformance constraints |

Ontology IRI: https://z-yang.org/ontology/library

Version IRI: https://z-yang.org/ontology/library/1.0.0

Entity namespace: https://z-yang.org/ontology/library#

The RDF prototype accepts the agreed RDF representation independently of the original source format. The relational importer uses normalized records and the constraints in [Database Design](database-design.md). OWL reasoning and SHACL validation serve complementary roles; inferred relationships need not be duplicated in the input graph unless required by the exchange contract.

The Catalog owns the bibliographic meaning of this contract, even though validated data flows from Ingestion to Catalog. Changes to the vocabulary and shapes must be coordinated with their consumers.

### 5.3 Open Host Service and Customer-Supplier

The Catalog should expose clearly defined read-only access to bibliographic knowledge. Candidate interfaces include:

- A repository or query interface within the initial Python application.
- Dedicated SQL-backed query interfaces for analytical aggregation.
- REST endpoints for standard bibliographic queries when justified by application requirements.

Analytics consumes this knowledge and defines its own metric and read-model semantics. In the Customer-Supplier relationship, the Catalog considers analytical requirements while maintaining the integrity of its vocabulary and contracts.

The verified prototype uses Python repository ports and RDFLib adapters. PostgreSQL is the selected runtime persistence engine. New adapters will implement the existing ports; dedicated SQL query interfaces may support analytics. Independent service deployments and separate databases are not assumed.

### 5.4 Shared Kernel

Stable identifiers and a small shared domain vocabulary are candidates for a Shared Kernel. However, sharing the ontology as a Published Language does not by itself require a shared Python domain model.

A separate shared_kernel package will not be introduced until concrete shared domain types and coordinated ownership justify it.

## 6. Architecture Principles

- Keep the original Open Library snapshot unchanged and distinguish source data from derived representations.
- Maintain semantic consistency through the ontology, with SHACL for RDF artifacts and ingestion/domain/database validation for relational data.
- Keep source-specific parsing and translation inside the Ingestion boundary.
- Keep analytical definitions separate from catalog entity representations.
- Avoid artificial CRUD workflows, transactional aggregates, or domain events introduced solely to exercise a pattern.
- Begin with modular Python boundaries and evolve toward independent services only when their responsibilities and interfaces are sufficiently understood.
- Keep infrastructure dependencies separate from domain policies where this improves testability and clarity.

A bounded context is a model boundary. Python packages are code organization boundaries, microservices are independent operation and deployment boundaries, and containers provide runtime isolation. These boundaries need not correspond one-to-one.

## 7. Aggregate Design Decision

Aggregates define consistency boundaries for business operations. The current Catalog is read-only and has no use case that requires Work and all its Editions to be modified atomically. Consequently, the six entities remain independently accessible, with relationships represented by typed identifiers.

| Pattern | Decision |
| --- | --- |
| Entity and Value Object | Adopted for identity, local invariants, and typed references |
| Aggregate and Aggregate Root | Deferred until a genuine transactional consistency requirement is identified |
| Read Model | Planned for detail views and analytics results |
| Domain Events | Deferred because there are no relevant user-facing state transitions |

The OWL constraint that an Edition belongs to exactly one Work does not by itself establish an aggregate boundary. Python enforces a single WorkId on Edition, while graph-level reference constraints are checked through SHACL. A future WorkDetails read model may combine a Work, its Editions, and its Authors for display without creating a transactional aggregate.

## 8. Tactical Catalog Design

### 8.1 Entities and Value Objects

| Entity | Identity Value Object | Main Attributes and Relationships |
| --- | --- | --- |
| Author | AuthorId | Name, optional birth and death dates |
| Work | WorkId | Title, author IDs, subject IDs, optional description and first publication date |
| Edition | EditionId | Title, required WorkId, optional publication date, page count, format, publisher IDs, subject IDs, language codes, and source-language codes |
| Publisher | PublisherId | Name |
| Subject | SubjectId | Name |
| Language | LanguageCode | Optional display name |

The seventh value object, PageCount, represents a positive integer. An unknown page count is represented by None rather than a zero-valued page count.

Entities and value objects use frozen, slotted Python dataclasses. Entity equality is based on identity, while value-object equality is based on the stored value. Non-identity fields have compare=False. Tuples preserve the immutability of reference collections.

### 8.2 Identity Strategies and Invariants

| Value Object | Validation and Identity Strategy |
| --- | --- |
| AuthorId | Full Open Library author key, e.g. /authors/OL46053A |
| WorkId | Full Open Library work key, e.g. /works/OL14903346W |
| EditionId | Full Open Library edition key, e.g. /books/OL10000008M |
| PublisherId | Non-empty opaque identifier generated by the existing source normalization strategy |
| SubjectId | Non-empty opaque identifier generated by the existing source normalization strategy |
| LanguageCode | Three lowercase letters; format validation only |
| PageCount | Strictly positive integer; booleans and non-integers are rejected |

Publisher and Subject identifiers are generated from normalized source names. They are local identities, not authoritative real-world entity resolution. RDF adapters reuse existing RDF identifiers. PostgreSQL adapters must preserve domain identity according to the database key strategy.

The initial entities reject blank required names and titles, enforce typed references, and require exactly one WorkId on Edition. Empty optional reference collections represent the absence of recorded information. Python validates the structure of a reference, while SHACL checks the corresponding graph relationship. The stricter local name/title rules should be checked against real data as the mapping expands.

### 8.3 Ontology Relationship Mapping

| OWL Object Property | Python Representation |
| --- | --- |
| hasAuthor | Work.author_ids |
| editionOf | Edition.work_id |
| publishedBy | Edition.publisher_ids |
| hasSubject | Work.subject_ids, Edition.subject_ids |
| hasLanguage | Edition.language_codes |
| translatedFromLanguage | Edition.translated_from_language_codes |

Inverse and property-chain relationships remain available through graph queries or reasoning and are not duplicated as stored fields in Python entities. ISBN and author entity type are not yet modeled in the initial tactical classes.

### 8.4 Repository and Dependency Inversion

The read-only repository ports are Python Protocols defined in the Catalog domain layer:

```python
class AuthorRepository(Protocol):
    def get(self, author_id: AuthorId) -> Author | None:
        ...


class WorkRepository(Protocol):
    def exists(self, work_id: WorkId) -> bool:
        ...


class EditionRepository(Protocol):
    def find_by_work_id(
        self, work_id: WorkId
    ) -> tuple[Edition, ...]:
        ...
```

| Adapter | Role |
| --- | --- |
| MemoryAuthorRepository | In-memory lookup for unit tests; rejects duplicate author identifiers |
| RdfAuthorRepository | RDFLib-based lookup and conversion from RDF to Author |
| MemoryWorkRepository | In-memory existence check |
| RdfWorkRepository | Explicit Work type and Open Library key validation |
| MemoryEditionRepository | In-memory Edition filtering by WorkId |
| RdfEditionRepository | RDF editionOf lookup with RdfEditionMapper |
| PostgresAuthorRepository | Author lookup by Open Library key |
| PostgresWorkRepository | Work existence check by Open Library key |
| PostgresEditionRepository | Edition lookup and relationship mapping by WorkId |

The RDF adapters receive a Graph through constructor injection; they do not load the source file on every query. The Author adapter locates the RDF node using the existing namespace and final segment of the Open Library key, checks explicit Author membership and key consistency, and converts RDF literals for name and optional dates into a domain object. A missing author returns None; malformed required data raises an error. Multiple values for single-valued properties are rejected rather than silently selecting one.

```mermaid
flowchart TD
    APP["Catalog caller"] --> PORT["AuthorRepository Protocol"]
    PORT --> MODEL["Author and AuthorId"]
    MEM["MemoryAuthorRepository"] -. implements .-> PORT
    RDF["RdfAuthorRepository"] -. implements .-> PORT
    RDF --> GRAPH["Injected RDFLib Graph"]
```

The domain layer has no RDFLib, FastAPI, or database dependency. Adapters import and conform to domain-facing contracts. Since the Catalog is read-only, this repository-style query port does not expose add, save, or delete methods. Work and Edition ports have been added to support the first application service; further repository operations will be introduced only when justified by use cases. Analytical aggregation can use dedicated SQL query interfaces.

### 8.5 Domain Service: Work Language Coverage

The Catalog domain service evaluates the recorded publication languages of a target work from a supplied collection of Edition entities. This operation crosses entity boundaries and is kept independent of persistence or application orchestration.

| Component | Responsibility |
| --- | --- |
| WorkLanguageService | Apply language coverage rules to the supplied editions |
| WorkLanguageCoverage | Immutable calculation result containing the WorkId, distinct language codes, examined edition count, and editions without recorded languages |

The service exposes the following domain operation:

```python
assess(
    work_id: WorkId,
    editions: Iterable[Edition],
) -> WorkLanguageCoverage
```

The service implements these rules:

- Every supplied edition must reference the target WorkId. Unrelated editions are rejected.
- Duplicate EditionIds are rejected to prevent double counting.
- Publication language codes are deduplicated and returned as a frozenset of LanguageCode values.
- Editions with empty language collections are counted separately.
- Translation source languages are excluded from publication-language coverage.
- Multilingual evidence is confirmed only when at least two distinct publication languages are observed.

The result exposes language_count and has_multilingual_evidence as derived properties. A false evidence flag does not imply that the work is monolingual. Missing language information or an empty edition collection is insufficient to draw that conclusion.

The service does not check whether the work exists in storage or whether every edition was supplied. Its results describe only the supplied edition collection. It performs no RDF queries, file access, or network operations.

This policy builds on the ontology's hasEdition / hasLanguage relationship without introducing a new OWL class or altering existing SHACL rules. It is an independently testable Python implementation for bounded collections. Large-scale relational aggregation should use SQL with equivalent filtering, deduplication, and missing-data semantics; no full-dump Python entity loading is required.

#### Domain and Application Service Boundary

| Component | Responsibility |
| --- | --- |
| Repository | Verify a work exists or retrieve related editions |
| WorkLanguageService | Evaluate the domain rules for a supplied collection |
| GetWorkLanguageCoverage | Verify the work exists, query editions, invoke the domain service, and return a use-case result |

A domain service performs domain behavior; an application service coordinates the use case and its dependencies. The implemented application service completes the end-to-end Catalog query without allowing the domain service to depend on storage infrastructure.

### 8.6 Application Service

GetWorkLanguageCoverage is the first use case in the Catalog application layer (application/use_cases.py). Its constructor receives a WorkRepository, an EditionRepository, and a WorkLanguageService.

The execute(work_id) operation:

1. Checks the existence of the target work.
2. Raises WorkNotFoundError if no matching work exists.
3. Retrieves the supplied work's editions through EditionRepository.
4. Delegates language coverage rules to WorkLanguageService.
5. Returns WorkLanguageCoverage.

A missing work is distinct from an existing work with no editions. The latter produces a valid empty coverage result. The application service coordinates the use case without duplicating domain calculations or depending on RDFLib, HTTP, or a particular storage technology.

### 8.7 Infrastructure Adapters and RDF Mapping

The Infrastructure layer implements domain-facing repository ports. The memory and RDF adapters can be injected into the same application service.

RdfWorkRepository validates explicit Work membership and identity. RdfEditionRepository locates related Edition nodes through editionOf, so the inverse hasEdition property need not be materialized. RdfEditionMapper reconstructs the complete initial Edition domain model from RDF.

| RDF representation | Domain representation |
| --- | --- |
| Open Library key literal | EditionId or WorkId |
| hasTitle, hasPublishDate, hasPhysicalFormat | Title and optional string attributes |
| hasPageCount | PageCount, or None when absent |
| publishedBy / hasSubject | PublisherId / SubjectId, using existing RDF local identifiers |
| hasLanguage / translatedFromLanguage | LanguageCode values read from the corresponding Language nodes |

The mapper checks explicit Edition type, identity consistency, the required Work reference, single-valued attributes, and required literals. Existing Publisher and Subject identifiers are reused to avoid incompatible identity generation. The original source data and RDF graph are not modified during retrieval.

Shared RDF helpers and the namespace are defined in rdf_mapping.py. The Author adapter retains its existing lookup behavior. The current implementation reads explicit RDF statements without requiring reasoning at query time.

### 8.8 Composition Root and End-to-End Use Case

`scripts/query_work_languages.py` is the CLI entry point and composition root. It assembles the selected repositories and domain service, injects them into GetWorkLanguageCoverage, and serializes the result to JSON. The default backend loads the RDF sample. The PostgreSQL backend uses the configured catalog connection.

```mermaid
flowchart TD
    CLI["CLI / Composition Root"] --> APP["GetWorkLanguageCoverage"]
    CLI --> GRAPH["Load sample.ttl"]
    APP --> WP["WorkRepository Protocol"]
    APP --> EP["EditionRepository Protocol"]
    APP --> DS["WorkLanguageService"]
    DS --> RESULT["WorkLanguageCoverage"]
    WR["RdfWorkRepository"] -. implements .-> WP
    ER["RdfEditionRepository"] -. implements .-> EP
    WR --> GRAPH
    ER --> GRAPH
    ER --> MAP["RdfEditionMapper"]
    MAP --> MODEL["Edition / Value Objects"]
```

The diagram shows both runtime assembly and use-case relationships. Application and domain code depend on repository contracts, while infrastructure implements those contracts. The CLI is the outer boundary that knows the concrete adapter types.

```bash
PYTHONPATH=src uv run python scripts/query_work_languages.py /works/OL14903346W
```

Run the same use case against the medium PostgreSQL sample:

```bash
uv run --env-file .env python scripts/query_work_languages.py --backend postgres /works/OL76837W
```

Each result describes the editions in the selected backend's snapshot.

### 8.9 Package Structure and Testing

```text
src/biblio_graph/catalog/
├── domain/
│   ├── entities.py
│   ├── value_objects.py
│   ├── repositories.py
│   ├── models.py
│   └── services.py
├── application/
│   └── use_cases.py
└── infrastructure/
    └── repositories/
        ├── memory.py
        ├── rdf.py
        └── rdf_mapping.py

scripts/
└── query_work_languages.py

tests/catalog/
├── test_author.py
├── test_work.py
├── test_edition.py
├── test_reference_entities.py
├── test_repositories.py
├── test_domain_services.py
├── test_application_services.py
└── test_rdf_adapters.py
```

The domain tests cover value-object validation, identity equality, optional attributes, and typed relationships. Repository tests use parameterized fixtures to exercise the same lookup contract against memory and RDF adapters, plus a malformed RDF case. Domain service tests cover distinct languages, missing language information, empty editions, unrelated editions, duplicate editions, and exclusion of translation source languages. Application service tests cover successful execution, unknown works, and existing works without editions. RDF adapter tests cover Work existence, Edition mapping, missing required data, and end-to-end use-case integration.

Run the suite from the repository root:

```bash
PYTHONPATH=src uv run pytest -m "not database" -v
```

The PostgreSQL integration tests exercise author lookup, complete Edition mapping, and GetWorkLanguageCoverage. They cover absent works, works without editions, and missing publication languages. Fixtures use the isolated test database and roll back their changes.

### 8.10 Relational Persistence Boundary

Shared database infrastructure resides in `src/biblio_graph/infrastructure/database/` and contains connection configuration, SQLAlchemy Core metadata, and table definitions. Alembic owns schema evolution. The domain model remains independent of SQLAlchemy and PostgreSQL surrogate keys.

The PostgreSQL adapters receive a SQLAlchemy Core connection from the caller. The CLI owns its connection lifetime, and tests reuse their fixture transaction. The adapters use stable Open Library keys at the repository boundary and internal BIGINT keys for relational joins.

Edition retrieval aggregates publishers, subjects, publication languages, and translation source languages independently within one SQL statement. This avoids multiplying edition rows across several many-to-many relationships. Empty associations map to empty tuples, and publisher and subject references use the catalog's stable keys.

See [Database Design](database-design.md) for the physical model and test environment.

## 9. Implementation Status and Next Steps

- [x] Define the project domain, scope, and subdomains.
- [x] Establish ubiquitous language, bounded contexts, and context mapping.
- [x] Confirm conformance of the corrected real RDF sample and rerun regression tests.
- [x] Implement six Catalog entities and seven value objects.
- [x] Verify the Catalog domain models with pytest.
- [x] Evaluate consistency boundaries and defer transactional aggregates.
- [x] Implement the initial AuthorRepository contract and memory/RDF adapters.
- [x] Verify AuthorRepository tests and real RDF retrieval.
- [x] Implement and verify WorkLanguageService and WorkLanguageCoverage.
- [x] Implement and verify Work and Edition repository ports and adapters.
- [x] Implement and verify GetWorkLanguageCoverage.
- [x] Implement RdfEditionMapper and shared RDF helpers.
- [x] Establish CLI composition and verify the end-to-end use case.
- [x] Select and deploy PostgreSQL locally.
- [x] Implement the relational catalog, migrations, and traversal indexes.
- [x] Verify database integrity, permissions, and transactions with 146 integration tests.
- [x] Load and verify the medium PostgreSQL catalog through the offline pipeline.
- [x] Implement PostgreSQL repository adapters and verify contract compatibility.
- [ ] Define analytical query interfaces.
- [ ] Implement and validate the Catalog and Analytics query contracts.
- [ ] Decide service and deployment boundaries based on implementation requirements.

This completes the initial Catalog tactical DDD milestone. The design remains an evolving baseline; no separate microservice deployment, full-dump import, or complete Analytics implementation is claimed at this stage.

## Related Documentation

- [Project Overview](../README.md)
- [Ontology Design](ontology.md)
- [SHACL Data Validation](shacl.md)
- [Data Pipeline](data-pipeline.md)
