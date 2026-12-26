import argparse
import json
from contextlib import ExitStack
from pathlib import Path

from biblio_graph.catalog.application.use_cases import (
    GetWorkLanguageCoverage,
    WorkNotFoundError,
)
from biblio_graph.catalog.domain.services import (
    WorkLanguageService,
)
from biblio_graph.catalog.domain.value_objects import WorkId

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RDF_PATH = PROJECT_ROOT / "data" / "rdf" / "sample.ttl"


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("work_id")
    parser.add_argument("--backend", choices=("rdf", "postgres"), default="rdf")

    args = parser.parse_args()

    try:
        work_id = WorkId(args.work_id)
        with ExitStack() as stack:
            if args.backend == "postgres":
                from sqlalchemy import create_engine

                from biblio_graph.catalog.infrastructure.repositories.postgres import (
                    PostgresEditionRepository,
                    PostgresWorkRepository,
                )
                from biblio_graph.infrastructure.database.config import get_database_url

                engine = create_engine(get_database_url())
                stack.callback(engine.dispose)
                connection = stack.enter_context(engine.connect())
                work_repository = PostgresWorkRepository(connection)
                edition_repository = PostgresEditionRepository(connection)
            else:
                from rdflib import Graph

                from biblio_graph.catalog.infrastructure.repositories.rdf import (
                    RdfEditionRepository,
                    RdfWorkRepository,
                )

                graph = Graph()
                graph.parse(RDF_PATH, format="turtle")
                work_repository = RdfWorkRepository(graph)
                edition_repository = RdfEditionRepository(graph)

            use_case = GetWorkLanguageCoverage(
                work_repository=work_repository,
                edition_repository=edition_repository,
                language_service=WorkLanguageService(),
            )
            result = use_case.execute(work_id)
    except (ValueError, WorkNotFoundError) as error:
        parser.exit(1, f"Error: {error}\n")

    output = {
        "work_id": result.work_id.value,
        "edition_count": result.edition_count,
        "language_count": result.language_count,
        "language_codes": sorted(
            code.value
            for code in result.language_codes
        ),
        "editions_without_language":
            result.editions_without_language,
        "has_multilingual_evidence":
            result.has_multilingual_evidence,
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
