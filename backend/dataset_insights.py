import csv
import re

from pathlib import Path
from collections import Counter

from fastapi import APIRouter, HTTPException


router = APIRouter(
    prefix="/api",
    tags=["Dataset Insights"]
)


# Dataset location
DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "jobguard_classification.csv"
)


STOP_WORDS = set("""
the a an and or to of in for with on at by from as
is are be this that it we our you your they their will
can should must have has had who what when where how
why about into over under after before not no if then
than also any all each other such more most less very
some many much job posting answer one position company
work working role experience skills required requirements
responsibilities benefits apply application candidate
candidates team based including looking seeking
""".split())


def normalize_label(value):

    value = str(value or "").strip().lower()

    aliases = {
        "real": "real",
        "genuine": "real",
        "legitimate": "real",
        "authentic": "real",
        "fake": "fake",
        "fraudulent": "fake",
        "fraud": "fake",
        "scam": "fake"
    }

    return aliases.get(value)


def get_job_text(row):

    for column in [
        "job_description",
        "enhanced_prompt",
        "prompt"
    ]:

        value = (row.get(column) or "").strip()

        if value:
            return value

    return ""


def get_job_label(row):

    for column in [
        "label",
        "completion",
        "enhanced_completion"
    ]:

        result = normalize_label(row.get(column))

        if result:
            return result

    return None


def get_keywords(records):

    counters = {
        "real": Counter(),
        "fake": Counter()
    }

    for text, label in records:

        words = set(
            re.findall(
                r"[a-z][a-z'-]{2,}",
                text.lower()
            )
        )

        counters[label].update(
            word for word in words
            if word not in STOP_WORDS
        )

    return {
        label: [
            {
                "word": word,
                "count": count
            }
            for word, count in counter.most_common(10)
        ]
        for label, counter in counters.items()
    }


@router.get("/dataset-insights")
def dataset_insights():

    if not DATASET_PATH.exists():

        raise HTTPException(
            status_code=404,
            detail="Dataset not found: jobguard_classification.csv"
        )

    try:

        with open(
            DATASET_PATH,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {"job_description", "label"}

            if not required_columns.issubset(
                set(reader.fieldnames or [])
            ):

                raise HTTPException(
                    status_code=400,
                    detail="Dataset must contain job_description and label columns."
                )

            rows = list(reader)

    except UnicodeDecodeError:

        raise HTTPException(
            status_code=400,
            detail="Unable to decode the CSV file."
        )

    total_records = len(rows)

    labels = {
        "real": 0,
        "fake": 0
    }

    missing_rows = 0
    unknown_labels = 0
    duplicate_rows = 0

    seen_descriptions = set()
    keyword_records = []
    text_lengths = []

    for row in rows:

        text = get_job_text(row)
        label = get_job_label(row)

        if not text or not label:

            missing_rows += 1

            if text and not label:
                unknown_labels += 1

            continue

        normalized_text = re.sub(
            r"\s+",
            " ",
            text.lower()
        ).strip()

        if normalized_text in seen_descriptions:
            duplicate_rows += 1

        seen_descriptions.add(normalized_text)

        labels[label] += 1

        text_lengths.append(len(text))

        keyword_records.append(
            (text, label)
        )

    labelled_records = labels["real"] + labels["fake"]

    real_percentage = (
        round(labels["real"] / labelled_records * 100, 1)
        if labelled_records else 0
    )

    fake_percentage = (
        round(labels["fake"] / labelled_records * 100, 1)
        if labelled_records else 0
    )

    average_length = (
        round(sum(text_lengths) / len(text_lengths), 1)
        if text_lengths else 0
    )

    return {

        "dataset_name": DATASET_PATH.name,

        "summary": {
            "total_records": total_records,
            "labelled_records": labelled_records,
            "real_count": labels["real"],
            "fake_count": labels["fake"],
            "average_posting_chars": average_length
        },

        "class_distribution": {

            "real": {
                "count": labels["real"],
                "percentage": real_percentage
            },

            "fake": {
                "count": labels["fake"],
                "percentage": fake_percentage
            }

        },

        "quality": {
            "missing_rows": missing_rows,
            "duplicate_rows": duplicate_rows,
            "unknown_labels": unknown_labels
        },

        "top_keywords": get_keywords(keyword_records)

    }