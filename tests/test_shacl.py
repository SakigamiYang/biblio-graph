from pathlib import Path

from pyshacl import validate
from rdflib import Graph

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SHAPES_FILE = (
        PROJECT_ROOT
        / "ontology"
        / "shapes"
        / "bibliograph.shacl.ttl"
)

FIXTURES_DIR = (
        PROJECT_ROOT
        / "tests"
        / "fixtures"
        / "rdf"
)


def validate_rdf(data_file: Path):
    data_graph = Graph().parse(
        str(data_file),
        format="turtle"
    )

    shapes_graph = Graph().parse(
        str(SHAPES_FILE),
        format="turtle"
    )

    return validate(
        data_graph=data_graph,
        shacl_graph=shapes_graph,
        inference="none"
    )


def test_valid_data():
    conforms, results_graph, results_text = validate_rdf(
        FIXTURES_DIR / "valid.ttl"
    )

    assert conforms, results_text


def test_invalid_data():
    conforms, results_graph, results_text = validate_rdf(
        FIXTURES_DIR / "invalid.ttl"
    )

    assert not conforms, results_text
