import argparse
import json
from dataclasses import asdict

from sqlalchemy import create_engine

from biblio_graph.analytics.application.subjects_and_authors import SubjectsAndAuthorsQuery
from biblio_graph.analytics.infrastructure.postgres import PostgresSubjectsAndAuthorsQuery
from biblio_graph.infrastructure.database.config import get_database_url


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject-key", help="List top authors for this catalog subject key")
    args = parser.parse_args()
    engine = create_engine(get_database_url())
    try:
        with engine.connect() as connection:
            query: SubjectsAndAuthorsQuery = PostgresSubjectsAndAuthorsQuery(connection)
            if args.subject_key is None:
                rows = query.top_subjects()
            else:
                rows = query.top_authors(args.subject_key)
    finally:
        engine.dispose()

    print(json.dumps([asdict(row) for row in rows], indent=2))


if __name__ == "__main__":
    main()
