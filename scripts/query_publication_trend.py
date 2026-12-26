import json
from dataclasses import asdict

from sqlalchemy import create_engine

from biblio_graph.analytics.application.publication_trend import PublicationTrendQuery
from biblio_graph.analytics.infrastructure.postgres import PostgresPublicationTrendQuery
from biblio_graph.infrastructure.database.config import get_database_url


def main() -> None:
    engine = create_engine(get_database_url())
    try:
        with engine.connect() as connection:
            query: PublicationTrendQuery = PostgresPublicationTrendQuery(connection)
            trend = query.execute()
    finally:
        engine.dispose()

    print(json.dumps(asdict(trend), indent=2))


if __name__ == "__main__":
    main()
