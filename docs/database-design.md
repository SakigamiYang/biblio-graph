# Database Design

## 1. Overview

This document describes the planned PostgreSQL catalog for
bibliographic data extracted from Open Library.

PostgreSQL has been selected as the primary storage engine
for the catalog and analytical workloads.

The database is designed for a read-only application backed
by an offline data ingestion pipeline.

## 2. Data Modeling Approach

The database design follows three levels of data modeling.

| Level      | Responsibility                                     |
|------------|----------------------------------------------------|
| Conceptual | Identify business entities and relationships       |
| Logical    | Define relational structures, keys and constraints |
| Physical   | Implement and optimize the schema in PostgreSQL    |

The domain model and persistence model are designed independently
and connected through repository adapters.

## 3. Conceptual Data Model

### 3.1 Entities

| Entity    | Description                                                                  |
|-----------|------------------------------------------------------------------------------|
| Author    | A person, organization or event represented by an Open Library author record |
| Work | An abstract intellectual or creative work |
| Edition   | A specific published manifestation of a work                                 |
| Publisher | An organization responsible for publishing an edition                        |
| Subject   | A topic associated with a work or edition                                    |
| Language  | A language associated with an edition                                        |

### 3.2 Relationships

| Entity  | Relationship    | Entity    | Cardinality |
|---------|-----------------|-----------|-------------|
| Author  | writes          | Work      | M:N         |
| Work    | has             | Edition   | 1:N         |
| Work    | categorized by  | Subject   | M:N         |
| Edition | references      | Author    | M:N         |
| Edition | categorized by  | Subject   | M:N         |
| Edition | published by    | Publisher | M:N         |
| Edition | written in      | Language  | M:N         |
| Edition | translated from | Language  | M:N         |

### 3.3 Conceptual ERD

```mermaid
erDiagram
    AUTHOR }o--o{ WORK : writes
    WORK ||--o{ EDITION : has
    WORK }o--o{ SUBJECT : categorized_by
    EDITION }o--o{ AUTHOR : references
    EDITION }o--o{ SUBJECT : categorized_by
    EDITION }o--o{ PUBLISHER : published_by
    EDITION }o--o{ LANGUAGE : written_in
    EDITION }o--o{ LANGUAGE : translated_from
```

### 3.4 Design Assumptions

- A work may have zero or more editions.
- Each catalog edition belongs to exactly one work.
- A work may have multiple authors.
- An edition may have multiple publishers.
- Both works and editions may have subjects.
- An edition may have multiple publication languages.
- Publication languages and translation source languages
  are modeled separately.
- Missing source metadata is preserved where appropriate.
- Derived relationships are calculated when needed.
- Work-level and edition-level author references are preserved separately.
- An edition may have multiple ISBN identifiers.
- Source array order is preserved for author references.
- Missing language metadata does not imply a default language.

## 4. Logical Data Model

The initial relational model contains 14 tables.

- 6 core entity tables
- 7 association tables
- 1 dependent identifier table

The model covers the catalog domain. Raw ingestion, staging
and analytical models are designed separately.

### 4.1 Core Entity Tables

| Table | Primary Key | Alternate Key | Attributes |
|---|---|---|---|
| authors | id | open_library_key | name, entity_type, birth_date_raw, death_date_raw |
| works | id | open_library_key | title, description, first_publish_date_raw |
| editions | id | open_library_key | work_id, title, publish_date_raw, page_count, physical_format |
| publishers | id | publisher_key | name |
| subjects | id | subject_key | name |
| languages | language_code | | name |

### 4.2 Association Tables

| Table                    | Composite Primary Key     | Additional Attributes        |
|--------------------------|---------------------------|------------------------------|
| work_authors             | work_id, position         | author_id, role, credited_as |
| edition_authors          | edition_id, position      | author_id                    |
| work_subjects            | work_id, subject_id       |                              |
| edition_subjects         | edition_id, subject_id    |                              |
| edition_publishers       | edition_id, publisher_id  |                              |
| edition_languages        | edition_id, language_code |                              |
| edition_source_languages | edition_id, language_code |                              |

### 4.3 Dependent Tables

| Table         | Composite Primary Key |
|---------------|-----------------------|
| edition_isbns | edition_id, isbn      |

### 4.4 Logical ERD

```mermaid
erDiagram
    AUTHORS ||--o{ WORK_AUTHORS : contributes
    WORKS ||--o{ WORK_AUTHORS : has
    AUTHORS ||--o{ EDITION_AUTHORS : referenced_by
    EDITIONS ||--o{ EDITION_AUTHORS : has
    WORKS ||--o{ EDITIONS : has
    WORKS ||--o{ WORK_SUBJECTS : has
    SUBJECTS ||--o{ WORK_SUBJECTS : classifies
    EDITIONS ||--o{ EDITION_SUBJECTS : has
    SUBJECTS ||--o{ EDITION_SUBJECTS : classifies
    EDITIONS ||--o{ EDITION_PUBLISHERS : has
    PUBLISHERS ||--o{ EDITION_PUBLISHERS : publishes
    EDITIONS ||--o{ EDITION_LANGUAGES : published_in
    LANGUAGES ||--o{ EDITION_LANGUAGES : identifies
    EDITIONS ||--o{ EDITION_SOURCE_LANGUAGES : translated_from
    LANGUAGES ||--o{ EDITION_SOURCE_LANGUAGES : identifies
    EDITIONS ||--o{ EDITION_ISBNS : identified_by

    AUTHORS {
        bigint id PK
        string open_library_key UK
        string name
        string entity_type
        string birth_date_raw
        string death_date_raw
    }

    WORKS {
        bigint id PK
        string open_library_key UK
        string title
        string description
        string first_publish_date_raw
    }

    EDITIONS {
        bigint id PK
        string open_library_key UK
        bigint work_id FK
        string title
        string publish_date_raw
        integer page_count
        string physical_format
    }

    PUBLISHERS {
        bigint id PK
        string publisher_key UK
        string name
    }

    SUBJECTS {
        bigint id PK
        string subject_key UK
        string name
    }

    LANGUAGES {
        string language_code PK
        string name
    }

    WORK_AUTHORS {
        bigint work_id PK, FK
        integer position PK
        bigint author_id FK
        string role
        string credited_as
    }

    EDITION_AUTHORS {
        bigint edition_id PK, FK
        integer position PK
        bigint author_id FK
    }

    WORK_SUBJECTS {
        bigint work_id PK, FK
        bigint subject_id PK, FK
    }

    EDITION_SUBJECTS {
        bigint edition_id PK, FK
        bigint subject_id PK, FK
    }

    EDITION_PUBLISHERS {
        bigint edition_id PK, FK
        bigint publisher_id PK, FK
    }

    EDITION_LANGUAGES {
        bigint edition_id PK, FK
        string language_code PK, FK
    }

    EDITION_SOURCE_LANGUAGES {
        bigint edition_id PK, FK
        string language_code PK, FK
    }

    EDITION_ISBNS {
        bigint edition_id PK, FK
        string isbn PK
    }
```

### 4.5 Modeling Decisions

#### Work and Edition

Each catalog edition references exactly one work through
a mandatory foreign key.

A work may exist without any associated editions.

#### Authorship

Work-level and edition-level author references are stored
separately to preserve source semantics.

Author reference positions preserve the original array order.
Work-level authorship may additionally contain a role and
a credited name.

#### Publishers and Subjects

Publishers and subjects are modeled as independent entities.

Name normalization and entity matching are managed by the
ingestion pipeline.

The catalog stores resolved entity identifiers and display names.
Matching records are maintained separately for traceability.

#### Languages

Publication languages and translation source languages are
represented through separate association tables.

Language codes retain their original Open Library representation.

#### ISBN Identifiers

ISBN values are stored as canonical strings to preserve leading
zeros and non-numeric check digits.

Multiple ISBN values may be associated with an edition.

The composite primary key consists of edition_id and isbn.

ISBN types are derived from validated canonical values.
Original representations and invalid values are retained
outside the catalog for data quality analysis.

Global ISBN uniqueness remains subject to source data profiling.

#### Publication Dates

Original publication date strings are preserved in the catalog.

Publication years are derived through the data processing
pipeline and exposed through analytical models where appropriate.

Incomplete dates retain their original precision.

#### Derived Relationships

Work-level language availability is derived from associated
editions and their publication languages.

Derived relationships may be materialized later when justified
by measured query performance.

### 4.6 Open Design Questions

- Validate source cardinality assumptions against the full dump.
- Investigate duplicate and unresolved author references.
- Evaluate publisher and subject identity resolution.
- Analyze ISBN duplication and validity.
- Review date parsing coverage and ambiguity.
- Ensure sample extraction includes edition-level author references.

## 5. Database Normalization

### 5.1 Normalization Strategy

The catalog follows a normalized relational design targeting
Third Normal Form (3NF) and Boyce-Codd Normal Form (BCNF)
where appropriate.

Independent multi-valued relationships are separated according
to Fourth Normal Form (4NF) principles.

The normalization strategy has four goals.

- Reduce unnecessary data redundancy.
- Preserve referential integrity.
- Prevent independent relationships from producing
  unnecessary Cartesian combinations.
- Maintain consistent entity identities.
- Support reliable analytical and graph projections.

### 5.2 Functional Dependencies

Each determinant below identifies one row within its own table.
Where two keys appear, either key alone determines the row.

| Table | Determinant | Dependent attributes |
|---|---|---|
| authors | `id` or `open_library_key` | All remaining attributes |
| works | `id` or `open_library_key` | All remaining attributes |
| editions | `id` or `open_library_key` | All remaining attributes |
| publishers | `id` or `publisher_key` | All remaining attributes |
| subjects | `id` or `subject_key` | All remaining attributes |
| languages | `language_code` | name |
| work_authors | `(work_id, position)` | author_id, role, credited_as |
| edition_authors | `(edition_id, position)` | author_id |

The other six tables contain only the attributes of their composite keys.
The review assumes that all alternate keys are unique and mandatory.

### 5.3 Normalization Decisions

- Multi-valued attributes are represented through separate
  association or dependent tables.
- Authorship attributes are stored alongside their respective
  author references.
- Independent publisher, subject and language relationships
  are stored separately.
- Publication years are excluded from the normalized catalog.
- Normalized entity names are managed during ingestion.
- ISBN types are derived from validated canonical ISBN values.
- Derived work-language relationships are calculated from
  edition-level language associations.

### 5.4 Normalization Review

| Table | Target | Status |
|---|---|---|
| authors | BCNF | Reviewed |
| works | BCNF | Reviewed |
| editions | BCNF | Reviewed |
| publishers | BCNF | Reviewed |
| subjects | BCNF | Reviewed |
| languages | BCNF | Reviewed |
| work_authors | BCNF | Reviewed |
| edition_authors | BCNF | Reviewed |
| work_subjects | 4NF | Reviewed |
| edition_subjects | 4NF | Reviewed |
| edition_publishers | 4NF | Reviewed |
| edition_languages | 4NF | Reviewed |
| edition_source_languages | 4NF | Reviewed |
| edition_isbns | BCNF | Reviewed |

The review is based on the currently identified functional
and multivalued dependencies. Full dataset validation is pending.

### 5.5 Denormalization Strategy

The analytical layer may introduce controlled redundancy
to improve query performance.

The following optimizations are candidates for benchmarking.

- Precomputed publication years.
- Aggregated author and publisher statistics.
- Work-level language coverage.
- Materialized views.
- Analytical read models.

Denormalization decisions will be evaluated against measured
query performance and data consistency requirements.

The catalog remains the authoritative source of resolved
bibliographic entities and their relationships.

## 6. Identity and Key Strategy

### 6.1 Identity across layers

The catalog uses stable identifiers to recognize entities across imports.
PostgreSQL uses local identifiers for joins. Repository adapters translate
between these representations.

### 6.2 Primary and alternate keys

Every alternate key requires both `UNIQUE` and `NOT NULL`. Each composite
primary key applies to the complete combination of columns.

| Table | Primary key | Alternate key |
|---|---|---|
| authors | id | open_library_key |
| works | id | open_library_key |
| editions | id | open_library_key |
| publishers | id | publisher_key |
| subjects | id | subject_key |
| languages | language_code |  |
| work_authors | work_id, position |  |
| edition_authors | edition_id, position |  |
| work_subjects | work_id, subject_id |  |
| edition_subjects | edition_id, subject_id |  |
| edition_publishers | edition_id, publisher_id |  |
| edition_languages | edition_id, language_code |  |
| edition_source_languages | edition_id, language_code |  |
| edition_isbns | edition_id, isbn |  |

### 6.3 Surrogate keys

PostgreSQL generates a `BIGINT` identity column named `id` for authors,
works, editions, publishers and subjects. Each table declares it as the
primary key. Foreign keys such as `editions.work_id` reference the parent
table's `id`. An independent rebuild may assign different numbers.

### 6.4 Open Library identifiers

Authors, works and editions keep the full Open Library path in
`open_library_key`. The importer uses this key to match incoming records
and detect repeated source identifiers within each table.

### 6.5 Publisher and subject identifiers

The ingestion pipeline assigns stable `publisher_key` and `subject_key`
values. It must preserve the identity mapping or reproduce it on rebuild.
Normalized names help identify possible matches. Ambiguous names require
a resolution rule before records can be merged.

### 6.6 Language codes

The catalog uses the three-letter source code as a natural key.
For example, the source path `/languages/ger` maps to `ger`. Both language
association tables reference `languages.language_code`.

### 6.7 Composite keys

Authorship tables identify each source entry by its parent and its
one-based array position. This preserves repeated author references.
Positions may change between snapshots.

The remaining association tables enforce one row per distinct pair.
The ISBN table enforces uniqueness within each edition.

### 6.8 Repository mapping

For a request using `WorkId("/works/OL14903346W")`, the adapter matches
`works.open_library_key` and joins `editions.work_id` to `works.id`.
It reconstructs domain objects with the full source keys. This keeps
database-generated numbers out of the domain and application interfaces.

### 6.9 Cross-system references

API responses, graph nodes and vector metadata should carry stable
domain identifiers. After a rebuild, the same work must remain queryable
by its Open Library key even if PostgreSQL assigns it a new internal ID.

### 6.10 Future multi-source support

The current catalog covers one Open Library snapshot. If additional
sources are introduced, a mapping from `(source_id, external_key)` to
a canonical entity could preserve multiple source references per entity.

## 7. Data Integrity and Constraints

### 7.1 Integrity Strategy

The catalog enforces entity integrity, domain integrity
and referential integrity through PostgreSQL constraints.

The ingestion pipeline validates source records before
loading them into the catalog.

Domain value objects and entities enforce business invariants
independently of the persistence implementation.

### 7.2 Constraint Naming Convention

| Constraint | Naming Convention |
|---|---|
| Primary Key | `pk_<table>` |
| Foreign Key | `fk_<table>_<column>` |
| Unique Key | `uq_<table>_<column>` |
| Check Constraint | `ck_<table>_<rule>` |
| Index | `ix_<table>_<columns>` |

### 7.3 Entity Integrity

- Every catalog table has a primary key.
- Database-generated identifiers use BIGINT identity columns.
- External Open Library identifiers are mandatory and unique.
- Publisher and subject keys are mandatory and unique.
- Language codes serve as natural primary keys.
- Association tables use composite primary keys.
- Entity names are not assumed to be globally unique.

### 7.4 Domain Integrity

| Attribute | Constraint |
|---|---|
| Author key | Valid Open Library author key |
| Work key | Valid Open Library work key |
| Edition key | Valid Open Library edition key |
| Author name | Mandatory and nonblank |
| Work title | Mandatory and nonblank |
| Edition title | Mandatory and nonblank |
| Publisher name | Mandatory and nonblank |
| Subject name | Mandatory and nonblank |
| Publisher key | Mandatory and nonblank |
| Subject key | Mandatory and nonblank |
| Author entity type | person, org or event when provided |
| Page count | Positive integer when provided |
| Author position | Positive integer |
| Language code | Three lowercase ASCII letters |
| ISBN | Canonical ISBN-10 or ISBN-13 format |

Original date strings retain their source precision.
Date parsing and ISBN checksum validation are managed
by the ingestion pipeline.

### 7.5 Referential Integrity

Every catalog edition references exactly one existing work.

All association records reference existing parent entities.

| Table | Referenced Tables |
|---|---|
| editions | works |
| work_authors | works, authors |
| edition_authors | editions, authors |
| work_subjects | works, subjects |
| edition_subjects | editions, subjects |
| edition_publishers | editions, publishers |
| edition_languages | editions, languages |
| edition_source_languages | editions, languages |
| edition_isbns | editions |

All foreign key columns are mandatory.

The initial schema uses ON DELETE RESTRICT and
ON UPDATE RESTRICT for catalog foreign keys.

Data replacement is managed through controlled offline
ingestion procedures.

### 7.6 Missing Data and NULL Semantics

Optional metadata may be represented by NULL.

Missing values are distinct from invalid values and
known zero values.

Missing language metadata does not generate a default
language association.

A work may exist without editions or author references.

An edition may exist without publisher, subject,
language or ISBN associations.

### 7.7 Validation Responsibilities

| Layer | Responsibility |
|---|---|
| Source Schema | Describe external record structures |
| Ingestion | Validate, normalize and resolve references |
| Domain | Enforce domain invariants |
| Database | Enforce persistent data integrity |
| Analytics | Validate derived metrics and aggregates |

Critical invariants may be enforced at multiple boundaries.

Cross-layer tests will verify consistency between domain,
ingestion and database validation rules.

### 7.8 Data Quality Policy

Source records are classified according to validation severity.

| Severity | Default Action |
|---|---|
| ERROR | Quarantine records that violate mandatory requirements |
| WARNING | Retain valid data and record recoverable issues |
| INFO | Apply routine normalization and collect metrics |

Records with invalid identities or unresolved mandatory
references are excluded from the catalog until resolved.

Invalid optional metadata may be omitted from the catalog
while retaining the original value and failure reason.

Unresolved optional relationships are recorded separately.

Raw source records are retained for traceability.

### 7.9 Validation Scope

The following checks require ingestion or analytical processing:

- Cross-record identity resolution.
- Duplicate source record analysis.
- ISBN checksum validation.
- Publication date parsing.
- Unresolved relationship analysis.
- Source metadata completeness.
- Derived language coverage.
- Aggregate consistency.

Detailed data quality rules and exception reporting
will be defined during the data engineering phase.

## 8. Physical Data Model

To be defined in Database Engineering 07.

## 9. PostgreSQL Deployment

Local deployment uses Docker Compose with PostgreSQL 18 and a named volume.

| Setting | Verified value |
| --- | --- |
| Image | `postgres:18` |
| Server version | 18.7 |
| Service | `postgres` |
| Host endpoint | `127.0.0.1:5432` |
| Volume | `biblio-graph_postgres_data` |
| Database | `biblio_graph` |
| Reader role | `biblio_reader` |
| Encoding | UTF8 |
| Default transaction read-only | on (reported by connection check) |
| Time zone | Etc/UTC |

```bash
docker compose up -d
docker compose ps
docker volume ls
uv run --env-file .env python scripts/check_database.py
```

The container health check and Python connection check passed. The named volume exists. A restart persistence test and business-table privileges have not yet been verified. A read-only transaction setting alone does not establish least-privilege access; table grants and write restrictions must be verified after schema creation.

Application queries will use a restricted reader role; schema management and offline ingestion require separately authorized write access. Keep local credentials outside version control.

Docker Compose is sufficient for the current local environment. Kubernetes/k3s deployment is deferred; the physical schema and repository contracts should remain independent of orchestration choices.

