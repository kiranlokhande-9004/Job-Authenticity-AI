import csv
import re
from collections import Counter

CSV_PATH = "data/job_postings.csv"

csv.field_size_limit(2147483647)


def get_label(value):
    value = (value or "").strip().lower()
    value = value.strip(" \t\r\n\"'`*_#.")

    if value in ("real", "fake"):
        return value

    return None


total_rows = 0

original_labels = Counter()
enhanced_labels = Counter()

domains = Counter()
sources = Counter()

classification_rows = 0
samples = []

print("Analyzing augmented dataset...")
print("Please do not close the terminal.\n")

with open(
    CSV_PATH,
    "r",
    encoding="utf-8-sig",
    errors="replace",
    newline=""
) as file:

    reader = csv.DictReader(file)

    print("Columns:", reader.fieldnames)

    for row in reader:

        total_rows += 1

        original_prompt = row.get("original_prompt", "") or ""
        original_completion = row.get("original_completion", "") or ""

        enhanced_prompt = row.get("enhanced_prompt", "") or ""
        enhanced_completion = row.get("enhanced_completion", "") or ""

        domain = (row.get("domain") or "").strip() or "Blank"
        source = (row.get("expand_row_source") or "").strip() or "Blank"

        domains[domain] += 1
        sources[source] += 1

        original_label = get_label(original_completion)
        enhanced_label = get_label(enhanced_completion)

        if original_label:
            original_labels[original_label] += 1

        if enhanced_label:
            enhanced_labels[enhanced_label] += 1

        is_job_classification = (
            original_label is not None
            and re.search(
                r"job\s+(posting|offer|listing)|employment",
                original_prompt,
                re.IGNORECASE
            )
            and re.search(
                r"\b(real|fake)\b",
                original_prompt,
                re.IGNORECASE
            )
        )

        if is_job_classification:
            classification_rows += 1

            if len(samples) < 5:
                samples.append({
                    "prompt": original_prompt[:250],
                    "label": original_label,
                    "domain": domain,
                    "source": source
                })

        if total_rows % 100000 == 0:
            print(f"Processed {total_rows:,} records...")


print("\n========== DATASET REPORT ==========")

print("Total Records:", f"{total_rows:,}")

print("\nOriginal Completion Labels:")
print(original_labels)

print("\nEnhanced Completion Labels:")
print(enhanced_labels)

print("\nPotential Job Classification Records:")
print(f"{classification_rows:,}")

print("\nTop 15 Domains:")
for name, count in domains.most_common(15):
    print(f"{name}: {count:,}")

print("\nExpansion Sources:")
for name, count in sources.most_common():
    print(f"{name}: {count:,}")

print("\nSample Job Classification Records:")

for sample in samples:
    print("\nPrompt:", sample["prompt"])
    print("Label:", sample["label"])
    print("Domain:", sample["domain"])
    print("Source:", sample["source"])

print("\n========== ANALYSIS COMPLETE ==========")