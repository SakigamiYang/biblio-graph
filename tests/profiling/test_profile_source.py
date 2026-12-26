import json

import pytest

from scripts.profile_source import (
    FieldProfile,
    profile_source,
)


def make_record(record_type, key, payload):
    return "\t".join(
        [
            record_type,
            key,
            "1",
            "2026-10-31T00:00:00",
            json.dumps(payload),
        ]
    ) + "\n"


@pytest.fixture
def sample_dump(tmp_path):
    source = tmp_path / "sample_dump.txt"

    records = [
        make_record(
            "/type/author",
            "/authors/OL1A",
            {
                "key": "/authors/OL1A",
                "name": "Test Author",
            },
        ),
        make_record(
            "/type/work",
            "/works/OL1W",
            {
                "key": "/works/OL1W",
                "title": "Test Work",
            },
        ),
        make_record(
            "/type/edition",
            "/books/OL1M",
            {
                "key": "/books/OL1M",
                "title": "Test Edition",
                "works": [
                    {"key": "/works/OL1W"}
                ],
                "number_of_pages": 200,
            },
        ),
        make_record(
            "/type/edition",
            "/books/OL2M",
            {
                "key": "/books/OL2M",
                "title": "Invalid Edition",
                "works": [],
                "number_of_pages": -10,
            },
        ),
        "invalid record\n",
    ]

    source.write_text(
        "".join(records),
        encoding="utf-8",
    )

    return source


def test_field_completeness():
    profile = FieldProfile()

    for value in [
        None,
        "",
        "   ",
        [],
        {},
        "Valid",
    ]:
        profile.update(value)

    result = profile.to_dict(total=8)

    assert result["present"] == 6
    assert result["absent"] == 2
    assert result["null"] == 1
    assert result["empty"] == 4
    assert result["nonempty"] == 1

    assert result["completeness"] == 0.125


def test_full_scan(sample_dump):
    report, samples = profile_source(sample_dump)

    assert report["complete_scan"] is True
    assert report["scanned_records"] == 5
    assert report["scan_fraction"] == 1

    assert report["record_types"] == {
        "/type/author": 1,
        "/type/work": 1,
        "/type/edition": 2,
    }


def test_invalid_tsv(sample_dump):
    report, _ = profile_source(sample_dump)

    assert (
            report["parsing_errors"][
                "invalid_tsv_structure"
            ]
            == 1
    )


def test_edition_work_cardinality(sample_dump):
    report, _ = profile_source(sample_dump)

    editions = report["entities"]["/type/edition"]

    assert editions["work_reference_counts"] == {
        "0": 1,
        "1": 1,
    }


def test_page_count_validation(sample_dump):
    report, _ = profile_source(sample_dump)

    editions = report["entities"]["/type/edition"]

    assert editions["anomalies"]["invalid_page_count"] == 1

    assert editions["page_count"] == {
        "valid": 1,
        "min": 200,
        "max": 200,
        "mean": 200,
    }


def test_prefix_scan(sample_dump):
    report, _ = profile_source(
        sample_dump,
        limit=2,
    )

    assert report["complete_scan"] is False
    assert report["scanned_records"] == 2
    assert 0 < report["scan_fraction"] < 1


def test_reservoir_capacity(sample_dump):
    _, samples = profile_source(
        sample_dump,
        sample_size=1,
    )

    assert all(
        len(records) <= 1
        for records in samples.values()
    )


def test_field_count_invariant(sample_dump):
    report, _ = profile_source(sample_dump)

    for entity in report["entities"].values():
        total = entity["records"]

        for profile in entity["fields"].values():
            assert total == (
                    profile["absent"]
                    + profile["null"]
                    + profile["empty"]
                    + profile["nonempty"]
            )

            assert profile["present"] == sum(
                profile["types"].values()
            )
