import csv
import re
import json
import hashlib
from pathlib import Path
from collections import Counter

csv.field_size_limit(2147483647)

BASE = Path("data")
INPUT = BASE / "job_postings.csv"
OUTPUT = BASE / "jobguard_classification.csv"
REPORT = BASE / "dataset_insights.json"

JOB_PATTERN = re.compile(
    r"\bjob\s+(posting|offer|listing)\b|\bemployment\b",
    re.I
)

POSTING_PATTERN = re.compile(
    r"\bPosting\s*:\s*(.*)",
    re.I | re.S
)

TOKEN_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z'-]{2,}")

STOPWORDS = set("""
the and for that with this from are was were you your our their
they have has had will would can could should not but all any
job jobs posting position role company candidate experience
work working real fake apply required requirements
""".split())


def get_label(value):
    value = (value or "").strip().lower()
    value = value.strip(" \t\r\n\"'`*_#.")

    return value if value in ("real", "fake") else None


def get_description(prompt):
    match = POSTING_PATTERN.search(prompt or "")

    if match:
        return match.group(1).strip()

    return ""


def get_keywords(text):
    words = TOKEN_PATTERN.findall(text.lower())

    return [
        word for word in words
        if word not in STOPWORDS
    ]


def main():

    if not INPUT.exists():
        print("Dataset not found:", INPUT)
        return

    total_rows = 0
    classification_rows = 0

    labels = Counter()
    domains = Counter()
    sources = Counter()

    keywords = {
        "real": Counter(),
        "fake": Counter()
    }

    missing_values = Counter()

    seen = {}
    duplicate_count = 0
    label_conflicts = 0

    missing_job_text = 0

    char_total = 0
    word_total = 0

    min_chars = None
    max_chars = 0

    with INPUT.open(
        "r",
        encoding="utf-8-sig",
        errors="replace",
        newline=""
    ) as infile:

        reader = csv.DictReader(infile)

        columns = reader.fieldnames or []

        output_columns = [
            "prompt",
            "completion",
            "enhanced_prompt",
            "enhanced_completion",
            "job_description",
            "label",
            "domain",
            "expand_row_source"
        ]

        with OUTPUT.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as outfile:

            writer = csv.DictWriter(
                outfile,
                fieldnames=output_columns
            )

            writer.writeheader()

            print("Processing dataset...")

            for row in reader:

                total_rows += 1

                for column in columns:
                    if not (row.get(column) or "").strip():
                        missing_values[column] += 1

                prompt = row.get("original_prompt") or ""
                completion = row.get("original_completion") or ""

                label = get_label(completion)

                is_classification = (
                    label is not None
                    and JOB_PATTERN.search(prompt)
                    and re.search(r"\b(real|fake)\b", prompt, re.I)
                )

                if not is_classification:
                    continue

                classification_rows += 1
                labels[label] += 1

                domain = (row.get("domain") or "").strip() or "Blank"
                source = (
                    row.get("expand_row_source") or ""
                ).strip() or "Blank"

                domains[domain] += 1
                sources[source] += 1

                description = get_description(prompt)

                if not description:
                    missing_job_text += 1
                else:

                    normalized = re.sub(
                        r"\s+",
                        " ",
                        description.lower()
                    ).strip()

                    fingerprint = hashlib.sha256(
                        normalized.encode("utf-8")
                    ).hexdigest()

                    if fingerprint in seen:

                        duplicate_count += 1

                        if seen[fingerprint] != label:
                            label_conflicts += 1

                    else:
                        seen[fingerprint] = label

                    char_count = len(description)
                    word_count = len(description.split())

                    char_total += char_count
                    word_total += word_count

                    min_chars = (
                        char_count if min_chars is None
                        else min(min_chars, char_count)
                    )

                    max_chars = max(max_chars, char_count)

                    keywords[label].update(
                        get_keywords(description)
                    )

                writer.writerow({
                    "prompt": prompt,
                    "completion": label,
                    "enhanced_prompt": row.get("enhanced_prompt", ""),
                    "enhanced_completion": row.get("enhanced_completion", ""),
                    "job_description": description,
                    "label": label,
                    "domain": domain,
                    "expand_row_source": source
                })

                if total_rows % 10000 == 0:
                    print(f"Processed {total_rows:,} records")

    def distribution(label):

        count = labels[label]

        percentage = (
            count / classification_rows * 100
            if classification_rows else 0
        )

        return {
            "count": count,
            "percentage": round(percentage, 2)
        }

    valid_texts = classification_rows - missing_job_text

    report = {

        "dataset": {
            "total_records": total_rows,
            "classification_records": classification_rows,
            "other_records": total_rows - classification_rows,
            "columns": columns
        },

        "class_distribution": {
            "real": distribution("real"),
            "fake": distribution("fake")
        },

        "dataset_quality": {
            "missing_values": dict(missing_values),
            "missing_job_descriptions": missing_job_text,
            "duplicate_postings": duplicate_count,
            "unique_postings": len(seen),
            "label_conflicts": label_conflicts
        },

        "text_analysis": {
            "average_characters": round(
                char_total / valid_texts, 2
            ) if valid_texts else 0,

            "average_words": round(
                word_total / valid_texts, 2
            ) if valid_texts else 0,

            "minimum_characters": min_chars,
            "maximum_characters": max_chars
        },

        "domains": dict(domains),
        "sources": dict(sources),

        "keywords": {

            label: [
                {"word": word, "count": count}
                for word, count in keywords[label].most_common(20)
            ]

            for label in ("real", "fake")
        }

    }

    REPORT.write_text(
        json.dumps(report, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n========== JOBGUARD DATASET ==========")

    print("Total records:", f"{total_rows:,}")
    print("Classification records:", f"{classification_rows:,}")

    print("\nREAL:", labels["real"])
    print("FAKE:", labels["fake"])

    print("\nDuplicate postings:", duplicate_count)
    print("Missing job descriptions:", missing_job_text)

    print("\nGenerated files:")
    print(OUTPUT)
    print(REPORT)

    print("\nDATASET PROCESSING COMPLETE!")


if __name__ == "__main__":
    main()