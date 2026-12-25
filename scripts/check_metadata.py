from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from biblio_graph.infrastructure.database import tables  # noqa: F401
from biblio_graph.infrastructure.database.metadata import metadata


def main() -> None:
    print(f"Total tables: {len(metadata.tables)}")
    print()

    for table in metadata.sorted_tables:
        print(table.fullname)

    if len(metadata.tables) != 14:
        raise RuntimeError("Expected 14 catalog tables.")

    print("\nGenerated PostgreSQL DDL:")

    dialect = postgresql.dialect()

    for table in metadata.sorted_tables:
        ddl = CreateTable(table).compile(dialect=dialect)
        print(f"{ddl};")


if __name__ == "__main__":
    main()
