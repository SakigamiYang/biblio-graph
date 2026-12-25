import os

from sqlalchemy.engine import URL


def get_database_url(
        *,
        migration: bool = False,
        testing: bool = False,
) -> URL:
    if migration:
        username = os.environ["MIGRATION_DB_USER"]
        password = os.environ["MIGRATION_DB_PASSWORD"]
    else:
        username = os.environ["DB_USER"]
        password = os.environ["DB_PASSWORD"]

    if testing:
        database = os.environ["TEST_DB_NAME"]

        if database != "biblio_graph_test":
            raise RuntimeError(
                "Unsafe test database configuration."
            )

        if database == os.environ["DB_NAME"]:
            raise RuntimeError(
                "Test and development databases must differ."
            )
    else:
        database = os.environ["DB_NAME"]

    return URL.create(
        drivername="postgresql+psycopg",
        username=username,
        password=password,
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        database=database,
    )
