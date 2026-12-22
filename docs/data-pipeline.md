# Data Pipeline

A small, connected subset of the original Open Library dump is used to test the ontology and RDF mapping before scaling up to a larger dataset.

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

The generated RDF is the input to the Catalog context. The RDFLib AuthorRepository reconstructs an Author entity from the explicitly typed RDF node and its properties. AuthorRepository validation, including the real-sample retrieval milestone, is complete. Further Work and Edition retrieval and end-to-end application service integration remain to be implemented; see [Domain Design](domain-design.md#84-repository-and-dependency-inversion).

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
