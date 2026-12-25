from sqlalchemy import create_engine, inspect, select, func

from biblio_graph.infrastructure.database.config import (
    get_database_url,
)
from biblio_graph.infrastructure.database.tables import metadata


def main() -> None:
    engine = create_engine(get_database_url())

    expected_tables = {
        table.name
        for table in metadata.tables.values()
        if table.schema == "catalog"
    }

    if len(expected_tables) != 14:
        raise RuntimeError("Expected 14 metadata tables.")

    try:
        with engine.connect() as connection:
            inspector = inspect(connection)

            actual_tables = set(
                inspector.get_table_names(schema="catalog")
            )

            missing = expected_tables - actual_tables
            unexpected = actual_tables - expected_tables

            if missing or unexpected:
                raise RuntimeError(
                    f"Schema mismatch: "
                    f"missing={missing}, "
                    f"unexpected={unexpected}"
                )

            print("Catalog schema verification successful.")
            print(f"Total tables: {len(actual_tables)}")
            print()

            for table in sorted(
                    metadata.tables.values(),
                    key=lambda table: table.name,
            ):
                if table.schema != "catalog":
                    continue

                statement = (
                    select(func.count())
                    .select_from(table)
                )

                count = connection.execute(
                    statement
                ).scalar_one()

                print(f"{table.name}: {count} rows")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
