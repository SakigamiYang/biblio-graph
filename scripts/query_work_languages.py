import argparse
import json
from pathlib import Path

from biblio_graph.catalog.application.use_cases import (
    GetWorkLanguageCoverage,
    WorkNotFoundError,
)
from biblio_graph.catalog.domain.services import (
    WorkLanguageService,
)
from biblio_graph.catalog.domain.value_objects import WorkId
from biblio_graph.catalog.infrastructure.repositories.rdf import (
    RdfWorkRepository,
    RdfEditionRepository,
)
from rdflib import Graph

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RDF_PATH = PROJECT_ROOT / "data" / "rdf" / "sample.ttl"


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("work_id")

    args = parser.parse_args()

    graph = Graph()
    graph.parse(RDF_PATH, format="turtle")

    use_case = GetWorkLanguageCoverage(
        work_repository=RdfWorkRepository(graph),
        edition_repository=RdfEditionRepository(graph),
        language_service=WorkLanguageService(),
    )

    try:
        result = use_case.execute(
            WorkId(args.work_id)
        )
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
