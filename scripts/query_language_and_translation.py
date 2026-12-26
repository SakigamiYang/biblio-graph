import json
from dataclasses import asdict

from sqlalchemy import create_engine

from biblio_graph.analytics.application.language_and_translation import LanguageAndTranslationQuery
from biblio_graph.analytics.infrastructure.postgres import PostgresLanguageAndTranslationQuery
from biblio_graph.infrastructure.database.config import get_database_url


def main() -> None:
    engine = create_engine(get_database_url())
    try:
        with engine.connect() as connection:
            query: LanguageAndTranslationQuery = PostgresLanguageAndTranslationQuery(connection)
            report = query.execute()
    finally:
        engine.dispose()

    print(json.dumps(asdict(report), indent=2))


if __name__ == "__main__":
    main()
