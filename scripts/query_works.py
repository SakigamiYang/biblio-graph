import argparse
import json
from dataclasses import asdict

from sqlalchemy import create_engine

from biblio_graph.catalog.application.use_cases import GetWorkLanguageCoverage, WorkNotFoundError
from biblio_graph.catalog.application.work_discovery import GetWorkDetails
from biblio_graph.catalog.domain.services import WorkLanguageService
from biblio_graph.catalog.domain.value_objects import WorkId
from biblio_graph.catalog.infrastructure.repositories.postgres import (
    PostgresEditionRepository, PostgresWorkRepository,
)
from biblio_graph.catalog.infrastructure.work_discovery import (
    PostgresWorkBibliographyQuery, PostgresWorkSearch,
)
from biblio_graph.infrastructure.database.config import get_database_url


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--page", type=int, default=1)
    search.add_argument("--page-size", type=int, default=20)
    details = commands.add_parser("details")
    details.add_argument("work_id")
    args = parser.parse_args()

    engine = create_engine(get_database_url())
    try:
        with engine.connect() as connection:
            if args.command == "search":
                result = PostgresWorkSearch(connection).search(
                    args.query, page=args.page, page_size=args.page_size,
                )
                output = asdict(result)
            else:
                coverage = GetWorkLanguageCoverage(
                    PostgresWorkRepository(connection),
                    PostgresEditionRepository(connection),
                    WorkLanguageService(),
                )
                result = GetWorkDetails(
                    PostgresWorkBibliographyQuery(connection), coverage,
                ).execute(WorkId(args.work_id))
                output = asdict(result)
                output["language_coverage"]["language_codes"] = sorted(
                    code.value for code in result.language_coverage.language_codes
                )
                output["language_coverage"]["language_count"] = result.language_coverage.language_count
                output["language_coverage"]["has_multilingual_evidence"] = (
                    result.language_coverage.has_multilingual_evidence
                )
    except (ValueError, WorkNotFoundError) as error:
        parser.exit(1, f"Error: {error}\n")
    finally:
        engine.dispose()

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
