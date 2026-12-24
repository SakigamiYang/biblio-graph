# SHACL Data Validation

**Shapes file:** [bibliograph.shacl.ttl](../ontology/shapes/bibliograph.shacl.ttl)

## Scope

These shapes and tests apply to the verified RDF prototype. PostgreSQL is now the target persistence engine; relational ingestion will use source validation, domain invariants, and database constraints as described in [Database Design](database-design.md). SHACL conformance does not establish relational data integrity. The existing RDF validation artifacts are retained for reference.

## Validation Rules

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

## Run Validation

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

## Validate Generated RDF

After generating the sample graph, apply the same constraints:

```bash
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human data/rdf/sample.ttl
```

To save the validation report:

```bash
uv run pyshacl -s ontology/shapes/bibliograph.shacl.ttl -i none -f human data/rdf/sample.ttl > data/rdf/validation_report.txt
```

The target result is `Conforms: True`. See [Data Pipeline](data-pipeline.md#validation-status) for the initial real-data validation result.
