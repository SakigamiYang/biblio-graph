# Ontology Design

The BiblioGraph ontology is modeled in Protégé using OWL 2 and Turtle. HermiT is used for logical reasoning and consistency testing.

**Ontology file:** [bibliograph.ttl](../ontology/bibliograph.ttl)

## Role in the Current Architecture

Ontology v1.0 remains the semantic reference for bibliographic concepts and relationships. PostgreSQL is the selected runtime persistence engine. OWL reasoning remains available for semantic modeling; the [medium catalog](data-pipeline.md#catalog-verification) supports direct SQL queries. The verified RDF prototype is retained for reference.

## Domain Model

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

## Semantic Relationships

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

## Logical Modeling and Reasoning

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

The property chain `hasEdition o hasLanguage` derives a work's available languages. The [SQL exploration](data-pipeline.md#publication-language-codes) follows this chain by joining works to editions and counting distinct publication language codes. Translation source languages are excluded.

## Related Documentation

- [SHACL validation](shacl.md)
- [Data pipeline](data-pipeline.md)
