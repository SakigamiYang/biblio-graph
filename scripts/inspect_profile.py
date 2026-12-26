import argparse
import json

from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Inspect source profiling report"
    )

    parser.add_argument(
        "report",
        type=Path,
    )

    args = parser.parse_args()

    report = json.loads(
        args.report.read_text(encoding="utf-8")
    )

    print("=" * 100)
    print("SOURCE PROFILE")
    print("=" * 100)

    print(f"Source: {report['source_filename']}")
    print(f"Mode: {report['scan_mode']}")
    print(f"Complete: {report['complete_scan']}")
    print(f"Records: {report['scanned_records']:,}")
    print(f"Progress: {report['scan_fraction']:.2%}")

    print(
        f"Throughput: "
        f"{report['megabytes_per_second']:.2f} MB/s"
    )

    print()
    print("RECORD TYPES")

    for name, count in sorted(
            report["record_types"].items(),
            key=lambda item: item[1],
            reverse=True,
    ):
        print(f"  {name}: {count:,}")

    print()
    print("PARSING ERRORS")
    print(report["parsing_errors"])

    for record_type, entity in report["entities"].items():
        print()
        print("=" * 100)
        print(record_type)
        print(f"Records: {entity['records']:,}")
        print("=" * 100)

        print(
            f"{'Field':30}"
            f"{'Present':>12}"
            f"{'Absent':>12}"
            f"{'Null':>12}"
            f"{'Empty':>12}"
            f"{'Complete':>12}"
        )

        fields = sorted(
            entity["fields"].items(),
            key=lambda item: item[1]["completeness"],
            reverse=True,
        )

        for name, profile in fields:
            print(
                f"{name:30}"
                f"{profile['present']:>12,}"
                f"{profile['absent']:>12,}"
                f"{profile['null']:>12,}"
                f"{profile['empty']:>12,}"
                f"{profile['completeness']:>12.2%}"
            )

        print()
        print("FIELD TYPES")

        for name, profile in fields:
            print(f"  {name}: {profile['types']}")

        print()
        print("ARRAY STATISTICS")

        for name, profile in fields:
            if profile["array_lengths"]:
                print(
                    f"  {name}: "
                    f"mean={profile['mean_array_length']:.2f}, "
                    f"max={profile['max_array_length']}, "
                    f"distribution={profile['array_lengths']}"
                )

        print()
        print("ANOMALIES")
        print(entity["anomalies"])

        if entity["work_reference_counts"]:
            print()
            print("WORK REFERENCE COUNTS")
            print(entity["work_reference_counts"])

        if record_type == "/type/edition":
            print()
            print("PAGE COUNT STATISTICS")
            print(entity["page_count"])


if __name__ == "__main__":
    main()
