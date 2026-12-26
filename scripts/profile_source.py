import argparse
import json
import random
import re
import time

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

TARGET_TYPES = (
    "/type/author",
    "/type/work",
    "/type/edition",
)

KEY_PATTERNS = {
    "/type/author": re.compile(r"/authors/OL[0-9]+A"),
    "/type/work": re.compile(r"/works/OL[0-9]+W"),
    "/type/edition": re.compile(r"/books/OL[0-9]+M"),
}


def json_type(value):
    if value is None:
        return "null"

    if isinstance(value, bool):
        return "boolean"

    if isinstance(value, int):
        return "integer"

    if isinstance(value, float):
        return "number"

    if isinstance(value, str):
        return "string"

    if isinstance(value, list):
        return "array"

    if isinstance(value, dict):
        return "object"

    return "unknown"


def empty_kind(value):
    if isinstance(value, str):
        if value == "":
            return "empty_string"

        if not value.strip():
            return "blank_string"

    if isinstance(value, list) and not value:
        return "empty_array"

    if isinstance(value, dict) and not value:
        return "empty_object"

    return None


def length_bucket(length):
    return str(length) if length <= 10 else "11+"


@dataclass
class FieldProfile:
    present: int = 0
    null: int = 0

    empty_counts: Counter = field(
        default_factory=Counter
    )

    types: Counter = field(
        default_factory=Counter
    )

    array_lengths: Counter = field(
        default_factory=Counter
    )

    array_items: int = 0
    array_count: int = 0
    max_array_length: int = 0

    def update(self, value):
        self.present += 1
        self.types[json_type(value)] += 1

        if value is None:
            self.null += 1

        kind = empty_kind(value)

        if kind is not None:
            self.empty_counts[kind] += 1

        if isinstance(value, list):
            length = len(value)

            self.array_count += 1
            self.array_items += length

            self.max_array_length = max(
                self.max_array_length,
                length,
            )

            self.array_lengths[
                length_bucket(length)
            ] += 1

    def to_dict(self, total):
        absent = total - self.present
        empty = sum(self.empty_counts.values())

        nonempty = (
                self.present
                - self.null
                - empty
        )

        return {
            "present": self.present,
            "absent": absent,
            "null": self.null,
            "empty": empty,
            "empty_counts": dict(self.empty_counts),
            "nonempty": nonempty,
            "completeness": (
                nonempty / total if total else 0
            ),
            "types": dict(self.types),
            "array_lengths": dict(self.array_lengths),
            "mean_array_length": (
                self.array_items / self.array_count
                if self.array_count
                else None
            ),
            "max_array_length": (
                self.max_array_length
                if self.array_count
                else None
            ),
        }


@dataclass
class EntityProfile:
    records: int = 0

    fields: dict = field(
        default_factory=lambda: defaultdict(FieldProfile)
    )

    anomalies: Counter = field(
        default_factory=Counter
    )

    work_reference_counts: Counter = field(
        default_factory=Counter
    )

    page_count_min: int | None = None
    page_count_max: int | None = None
    page_count_sum: int = 0
    page_count_valid: int = 0

    samples: list = field(default_factory=list)

    def update(
            self,
            record_type,
            key,
            payload,
            sample_size,
            rng,
    ):
        self.records += 1

        for name, value in payload.items():
            self.fields[name].update(value)

        self.check_identity(
            record_type,
            key,
            payload,
        )

        if record_type == "/type/edition":
            self.check_edition(payload)

        self.update_sample(
            payload,
            sample_size,
            rng,
        )

    def check_identity(
            self,
            record_type,
            key,
            payload,
    ):
        pattern = KEY_PATTERNS[record_type]

        if not pattern.fullmatch(key):
            self.anomalies["invalid_outer_key"] += 1

        if "key" not in payload:
            self.anomalies["missing_payload_key"] += 1

        elif payload["key"] != key:
            self.anomalies["key_mismatch"] += 1

        required_field = (
            "name"
            if record_type == "/type/author"
            else "title"
        )

        value = payload.get(required_field)

        if not isinstance(value, str) or not value.strip():
            self.anomalies[
                f"invalid_or_missing_{required_field}"
            ] += 1

    def check_edition(self, payload):
        if "works" not in payload:
            self.work_reference_counts["absent"] += 1

        elif payload["works"] is None:
            self.work_reference_counts["null"] += 1

        elif not isinstance(payload["works"], list):
            self.work_reference_counts["invalid_type"] += 1

        else:
            references = payload["works"]

            self.work_reference_counts[
                length_bucket(len(references))
            ] += 1

            invalid_references = 0

            for reference in references:
                if not isinstance(reference, dict):
                    invalid_references += 1
                    continue

                key = reference.get("key")

                if (
                        not isinstance(key, str)
                        or not KEY_PATTERNS[
                    "/type/work"
                ].fullmatch(key)
                ):
                    invalid_references += 1

            if invalid_references:
                self.anomalies[
                    "editions_with_invalid_work_reference"
                ] += 1

                self.anomalies[
                    "invalid_work_references"
                ] += invalid_references

        self.check_page_count(payload)

    def check_page_count(self, payload):
        pages = payload.get("number_of_pages")

        if pages is None:
            return

        if type(pages) is not int or pages <= 0:
            self.anomalies["invalid_page_count"] += 1
            return

        if pages > 2_147_483_647:
            self.anomalies[
                "page_count_integer_overflow"
            ] += 1
            return

        self.page_count_valid += 1
        self.page_count_sum += pages

        if self.page_count_min is None:
            self.page_count_min = pages
            self.page_count_max = pages

        else:
            self.page_count_min = min(
                self.page_count_min,
                pages,
            )

            self.page_count_max = max(
                self.page_count_max,
                pages,
            )

    def update_sample(
            self,
            payload,
            sample_size,
            rng,
    ):
        if sample_size <= 0:
            return

        if len(self.samples) < sample_size:
            self.samples.append(payload)
            return

        index = rng.randrange(self.records)

        if index < sample_size:
            self.samples[index] = payload

    def to_dict(self):
        return {
            "records": self.records,
            "fields": {
                name: profile.to_dict(self.records)
                for name, profile in sorted(
                    self.fields.items()
                )
            },
            "anomalies": dict(self.anomalies),
            "work_reference_counts": dict(
                self.work_reference_counts
            ),
            "page_count": {
                "valid": self.page_count_valid,
                "min": self.page_count_min,
                "max": self.page_count_max,
                "mean": (
                    self.page_count_sum
                    / self.page_count_valid
                    if self.page_count_valid
                    else None
                ),
            },
        }


def process_line(
        raw_line,
        record_types,
        parsing_errors,
        entities,
        sample_size,
        rng,
):
    try:
        line = raw_line.decode("utf-8")

    except UnicodeDecodeError:
        parsing_errors["invalid_utf8"] += 1
        return

    parts = line.rstrip("\r\n").split("\t", 4)

    if len(parts) != 5:
        parsing_errors["invalid_tsv_structure"] += 1
        return

    record_type, key, revision, modified, raw_json = parts

    record_types[record_type] += 1

    try:
        if int(revision) <= 0:
            raise ValueError

    except ValueError:
        parsing_errors["invalid_revision"] += 1

    if record_type not in entities:
        return

    try:
        payload = json.loads(raw_json)

    except json.JSONDecodeError:
        parsing_errors["invalid_target_json"] += 1
        return

    if not isinstance(payload, dict):
        parsing_errors["non_object_target_json"] += 1
        return

    entities[record_type].update(
        record_type,
        key,
        payload,
        sample_size,
        rng,
    )


def format_duration(seconds):
    seconds = max(0, int(seconds))

    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)

    return f"{hours:02}:{minutes:02}:{seconds:02}"


def print_progress(
        scanned,
        bytes_scanned,
        file_size,
        elapsed,
):
    rate = scanned / elapsed if elapsed else 0

    byte_rate = (
        bytes_scanned / elapsed
        if elapsed
        else 0
    )

    progress = (
        bytes_scanned / file_size
        if file_size
        else 1
    )

    remaining = max(
        0,
        file_size - bytes_scanned,
    )

    eta = (
        remaining / byte_rate
        if byte_rate
        else 0
    )

    print(
        f"Rows: {scanned:,} | "
        f"Progress: {progress:.2%} | "
        f"Rate: {rate:,.0f} rows/s | "
        f"Throughput: {byte_rate / 1_000_000:.2f} MB/s | "
        f"Full-scan ETA: {format_duration(eta)}",
        flush=True,
    )


def profile_source(
        source,
        limit=None,
        sample_size=100,
        progress_every=100_000,
):
    source = Path(source)

    if limit is not None and limit <= 0:
        raise ValueError("limit must be positive")

    if sample_size < 0:
        raise ValueError("sample_size must be non-negative")

    if progress_every <= 0:
        raise ValueError("progress_every must be positive")

    source_stat = source.stat()
    file_size = source_stat.st_size

    rng = random.Random(42)

    record_types = Counter()
    parsing_errors = Counter()

    entities = {
        record_type: EntityProfile()
        for record_type in TARGET_TYPES
    }

    scanned = 0
    bytes_scanned = 0

    started = time.perf_counter()

    with source.open("rb") as stream:
        for raw_line in stream:
            scanned += 1
            bytes_scanned += len(raw_line)

            process_line(
                raw_line,
                record_types,
                parsing_errors,
                entities,
                sample_size,
                rng,
            )

            if scanned % progress_every == 0:
                print_progress(
                    scanned,
                    bytes_scanned,
                    file_size,
                    time.perf_counter() - started,
                )

            if limit is not None and scanned >= limit:
                break

    elapsed = time.perf_counter() - started

    final_stat = source.stat()

    if (
            final_stat.st_size != source_stat.st_size
            or final_stat.st_mtime_ns != source_stat.st_mtime_ns
    ):
        raise RuntimeError(
            "Source file changed during profiling"
        )

    complete_scan = bytes_scanned == file_size

    report = {
        "source": str(source),
        "source_filename": source.name,
        "source_bytes": file_size,
        "source_mtime_ns": source_stat.st_mtime_ns,
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "scan_mode": (
            "full" if limit is None else "prefix"
        ),
        "complete_scan": complete_scan,
        "requested_limit": limit,
        "scanned_records": scanned,
        "bytes_scanned": bytes_scanned,
        "scan_fraction": (
            bytes_scanned / file_size
            if file_size
            else 1
        ),
        "elapsed_seconds": elapsed,
        "records_per_second": (
            scanned / elapsed if elapsed else 0
        ),
        "megabytes_per_second": (
            bytes_scanned / elapsed / 1_000_000
            if elapsed
            else 0
        ),
        "record_types": dict(record_types),
        "parsing_errors": dict(parsing_errors),
        "entities": {
            record_type: profile.to_dict()
            for record_type, profile in entities.items()
        },
    }

    samples = {
        record_type: profile.samples
        for record_type, profile in entities.items()
    }

    return report, samples


def write_report(output, report, samples):
    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_path = output / "profile.json"

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    for record_type, records in samples.items():
        name = record_type.rsplit("/", 1)[-1]

        sample_path = output / f"{name}_samples.jsonl"

        with sample_path.open(
                "w",
                encoding="utf-8",
        ) as stream:
            for record in records:
                stream.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                    )
                    + "\n"
                )


def main():
    parser = argparse.ArgumentParser(
        description="Profile Open Library TXT dump"
    )

    parser.add_argument(
        "--source",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--sample-size",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--progress-every",
        type=int,
        default=100_000,
    )

    args = parser.parse_args()

    if not args.source.is_file():
        parser.error("Source file does not exist")

    report, samples = profile_source(
        source=args.source,
        limit=args.limit,
        sample_size=args.sample_size,
        progress_every=args.progress_every,
    )

    write_report(
        args.output,
        report,
        samples,
    )

    print()
    print("Source profiling completed.")
    print(f"Records: {report['scanned_records']:,}")
    print(f"Scanned: {report['scan_fraction']:.2%}")
    print(f"Complete scan: {report['complete_scan']}")

    print(
        f"Elapsed: "
        f"{format_duration(report['elapsed_seconds'])}"
    )

    print(
        f"Rate: "
        f"{report['records_per_second']:,.0f} rows/s"
    )

    print(
        f"Throughput: "
        f"{report['megabytes_per_second']:.2f} MB/s"
    )

    print()
    print("Record types:")

    for name, count in sorted(
            report["record_types"].items(),
            key=lambda item: item[1],
            reverse=True,
    ):
        print(f"  {name}: {count:,}")

    print()
    print(f"Report: {args.output / 'profile.json'}")


if __name__ == "__main__":
    main()
