from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    ForeignKey,
    Identity,
    Index,
    Integer,
    PrimaryKeyConstraint,
    Table,
    Text,
    UniqueConstraint,
)

from .metadata import metadata

# Core entity tables

authors = Table(
    "authors",
    metadata,
    Column(
        "id",
        BigInteger,
        Identity(always=True),
        primary_key=True,
    ),
    Column("open_library_key", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("entity_type", Text),
    Column("birth_date_raw", Text),
    Column("death_date_raw", Text),
    UniqueConstraint("open_library_key"),
    CheckConstraint(
        "open_library_key ~ '^/authors/OL[0-9]+A$'",
        name="key_format",
    ),
    CheckConstraint(
        "name ~ '[^[:space:]]'",
        name="name_nonblank",
    ),
    CheckConstraint(
        "entity_type IN ('person', 'org', 'event')",
        name="entity_type",
    ),
)

works = Table(
    "works",
    metadata,
    Column(
        "id",
        BigInteger,
        Identity(always=True),
        primary_key=True,
    ),
    Column("open_library_key", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("description", Text),
    Column("first_publish_date_raw", Text),
    UniqueConstraint("open_library_key"),
    CheckConstraint(
        "open_library_key ~ '^/works/OL[0-9]+W$'",
        name="key_format",
    ),
    CheckConstraint(
        "title ~ '[^[:space:]]'",
        name="title_nonblank",
    ),
)

editions = Table(
    "editions",
    metadata,
    Column(
        "id",
        BigInteger,
        Identity(always=True),
        primary_key=True,
    ),
    Column("open_library_key", Text, nullable=False),
    Column(
        "work_id",
        BigInteger,
        ForeignKey(
            "catalog.works.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column("title", Text, nullable=False),
    Column("publish_date_raw", Text),
    Column("page_count", Integer),
    Column("physical_format", Text),
    UniqueConstraint("open_library_key"),
    CheckConstraint(
        "open_library_key ~ '^/books/OL[0-9]+M$'",
        name="key_format",
    ),
    CheckConstraint(
        "title ~ '[^[:space:]]'",
        name="title_nonblank",
    ),
    CheckConstraint(
        "page_count > 0",
        name="page_count_positive",
    ),
)

publishers = Table(
    "publishers",
    metadata,
    Column(
        "id",
        BigInteger,
        Identity(always=True),
        primary_key=True,
    ),
    Column("publisher_key", Text, nullable=False),
    Column("name", Text, nullable=False),
    UniqueConstraint("publisher_key"),
    CheckConstraint(
        "publisher_key ~ '[^[:space:]]'",
        name="key_nonblank",
    ),
    CheckConstraint(
        "name ~ '[^[:space:]]'",
        name="name_nonblank",
    ),
)

subjects = Table(
    "subjects",
    metadata,
    Column(
        "id",
        BigInteger,
        Identity(always=True),
        primary_key=True,
    ),
    Column("subject_key", Text, nullable=False),
    Column("name", Text, nullable=False),
    UniqueConstraint("subject_key"),
    CheckConstraint(
        "subject_key ~ '[^[:space:]]'",
        name="key_nonblank",
    ),
    CheckConstraint(
        "name ~ '[^[:space:]]'",
        name="name_nonblank",
    ),
)

languages = Table(
    "languages",
    metadata,
    Column("language_code", Text, primary_key=True),
    Column("name", Text),
    CheckConstraint(
        "language_code ~ '^[a-z]{3}$'",
        name="code_format",
    ),
)

# Association tables

work_authors = Table(
    "work_authors",
    metadata,
    Column(
        "work_id",
        BigInteger,
        ForeignKey(
            "catalog.works.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column("position", Integer, nullable=False),
    Column(
        "author_id",
        BigInteger,
        ForeignKey(
            "catalog.authors.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column("role", Text),
    Column("credited_as", Text),
    PrimaryKeyConstraint("work_id", "position"),
    CheckConstraint(
        "position >= 1",
        name="position_positive",
    ),
)

edition_authors = Table(
    "edition_authors",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column("position", Integer, nullable=False),
    Column(
        "author_id",
        BigInteger,
        ForeignKey(
            "catalog.authors.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("edition_id", "position"),
    CheckConstraint(
        "position >= 1",
        name="position_positive",
    ),
)

work_subjects = Table(
    "work_subjects",
    metadata,
    Column(
        "work_id",
        BigInteger,
        ForeignKey(
            "catalog.works.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column(
        "subject_id",
        BigInteger,
        ForeignKey(
            "catalog.subjects.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("work_id", "subject_id"),
)

edition_subjects = Table(
    "edition_subjects",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column(
        "subject_id",
        BigInteger,
        ForeignKey(
            "catalog.subjects.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("edition_id", "subject_id"),
)

edition_publishers = Table(
    "edition_publishers",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column(
        "publisher_id",
        BigInteger,
        ForeignKey(
            "catalog.publishers.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("edition_id", "publisher_id"),
)

edition_languages = Table(
    "edition_languages",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column(
        "language_code",
        Text,
        ForeignKey(
            "catalog.languages.language_code",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("edition_id", "language_code"),
)

edition_source_languages = Table(
    "edition_source_languages",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column(
        "language_code",
        Text,
        ForeignKey(
            "catalog.languages.language_code",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    PrimaryKeyConstraint("edition_id", "language_code"),
)

# Dependent identifier table

edition_isbns = Table(
    "edition_isbns",
    metadata,
    Column(
        "edition_id",
        BigInteger,
        ForeignKey(
            "catalog.editions.id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    ),
    Column("isbn", Text, nullable=False),
    PrimaryKeyConstraint("edition_id", "isbn"),
    CheckConstraint(
        "isbn ~ '^([0-9]{9}[0-9X]|[0-9]{13})$'",
        name="format",
    ),
)

# Catalog traversal indexes

Index(
    "ix_editions_work_id",
    editions.c.work_id,
)

Index(
    "ix_work_authors_author_id_work_id",
    work_authors.c.author_id,
    work_authors.c.work_id,
)

Index(
    "ix_edition_authors_author_id_edition_id",
    edition_authors.c.author_id,
    edition_authors.c.edition_id,
)

Index(
    "ix_work_subjects_subject_id_work_id",
    work_subjects.c.subject_id,
    work_subjects.c.work_id,
)

Index(
    "ix_edition_subjects_subject_id_edition_id",
    edition_subjects.c.subject_id,
    edition_subjects.c.edition_id,
)

Index(
    "ix_edition_publishers_publisher_id_edition_id",
    edition_publishers.c.publisher_id,
    edition_publishers.c.edition_id,
)

Index(
    "ix_edition_languages_language_code_edition_id",
    edition_languages.c.language_code,
    edition_languages.c.edition_id,
)

Index(
    "ix_edition_source_languages_language_code_edition_id",
    edition_source_languages.c.language_code,
    edition_source_languages.c.edition_id,
)

Index(
    "ix_edition_isbns_isbn_edition_id",
    edition_isbns.c.isbn,
    edition_isbns.c.edition_id,
)
