"""DocuCheck AI - Unified document evaluation."""

import argparse
import csv
import json
import sys
import time

from pathlib import Path
from io import BytesIO


# PROJECT PATHS

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parent

SAMPLES = TESTS_DIR / "samples"
RESULTS = TESTS_DIR / "results"

sys.path.insert(0, str(ROOT))


# SUPPORTED DOCUMENT CATEGORIES

CATEGORIES = [
    "employment_offer",
    "rental_agreement",
    "business_proposal",
    "general"
]


# ORIGINAL EMPLOYMENT TEST CASES

BASELINE_CASES = [
    {
        "file": "01_complete_offer.pdf",
        "category": "employment_offer",
        "checks": [
            {
                "field": "monthly_salary_amounts",
                "op": "sorted_list",
                "value": [9000]
            },
            {
                "field": "start_date",
                "op": "nonempty",
                "value": True
            },
            {
                "field": "recruitment_fee_requested",
                "op": "equal",
                "value": False
            },
            {
                "field": "recruitment_fee_amount",
                "op": "equal",
                "value": None
            },
            {
                "field": "official_offer_reference",
                "op": "equal",
                "value": None
            }
        ],
        "red_flags": [],
        "manual_review":
            "Complete employment offer should not trigger red flags."
    },
    {
        "file": "02_incomplete_offer.pdf",
        "category": "employment_offer",
        "checks": [
            {
                "field": "monthly_salary_amounts",
                "op": "equal",
                "value": []
            },
            {
                "field": "start_date",
                "op": "nonempty",
                "value": False
            },
            {
                "field": "recruitment_fee_requested",
                "op": "equal",
                "value": None
            },
            {
                "field": "recruitment_fee_amount",
                "op": "equal",
                "value": None
            },
            {
                "field": "official_offer_reference",
                "op": "equal",
                "value": None
            }
        ],
        "red_flags": [],
        "manual_review":
            "Missing information should trigger review, not fraud claims."
    },
    {
        "file": "03_suspicious_offer.pdf",
        "category": "employment_offer",
        "checks": [
            {
                "field": "monthly_salary_amounts",
                "op": "sorted_list",
                "value": [12500, 10000]
            },
            {
                "field": "start_date",
                "op": "nonempty",
                "value": True
            },
            {
                "field": "recruitment_fee_requested",
                "op": "equal",
                "value": True
            },
            {
                "field": "recruitment_fee_amount",
                "op": "equal",
                "value": 1500
            },
            {
                "field": "official_offer_reference",
                "op": "equal",
                "value": None
            }
        ],
        "red_flags": [
            "Salary consistency",
            "Recruitment fee"
        ],
        "manual_review":
            "Conflicting total salaries and recruitment fees "
            "should be identified."
    }
]


# CSV OUTPUT STRUCTURE

COLUMNS = [
    "document",
    "expected_type",
    "detected_type",
    "completed",
    "status",
    "classification_correct",
    "field_checks_passed",
    "field_checks_total",
    "expected_red_flags",
    "detected_red_flags",
    "true_positives",
    "false_positives",
    "false_negatives",
    "evidence_checked",
    "report_opens",
    "seconds",
    "failed_checks",
    "manual_review",
    "error_type"
]


# FIELD COMPARISON

def matches(actual, op, expected):

    if op == "equal":
        return actual == expected

    if op == "contains":

        if not isinstance(actual, str):
            return False

        accepted_values = (
            expected if isinstance(expected, list)
            else [expected]
        )

        return any(
            value.casefold() in actual.casefold()
            for value in accepted_values
        )

    if op == "nonempty":
        return bool(actual) == expected

    if op == "set":
        return (
            isinstance(actual, list)
            and sorted(set(actual)) == sorted(set(expected))
        )

    if op == "sorted_list":
        return (
            isinstance(actual, list)
            and sorted(actual) == sorted(expected)
        )

    if op == "amounts":
        return (
            isinstance(actual, list)
            and sorted(
                item["amount"]
                for item in actual
                if isinstance(item, dict)
                and item.get("amount") is not None
            ) == sorted(expected)
        )

    raise ValueError(f"Unknown test operator: {op}")


# METRIC FORMATTING

def ratio(numerator, denominator):

    if not denominator:
        return "N/A"

    return f"{100 * numerator / denominator:.1f}%"


# LOAD ALL TEST CASES

def load_cases():

    expected_file = TESTS_DIR / "expected_results.json"

    extended_cases = json.loads(
        expected_file.read_text(encoding="utf-8")
    )

    cases = BASELINE_CASES + extended_cases

    return sorted(cases, key=lambda case: case["file"])


# OPTIONAL CSV EXPORT

def save_results(rows, output):

    with output.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(rows)


# EVALUATE A SINGLE DOCUMENT

def evaluate_case(case, report_dir=None):

    from pypdf import PdfReader
    from document_router import review_document
    from document_formatter import build_sections
    from report_generator import generate_report
    from analyzers.common import verify_evidence

    expected_flags = set(case["red_flags"])

    row = dict.fromkeys(COLUMNS, "")

    row.update(
        document=case["file"],
        expected_type=case["category"],
        completed=0,
        status="ERROR",
        classification_correct=0,
        expected_red_flags="; ".join(sorted(expected_flags)),
        field_checks_total=len(case["checks"]),
        manual_review=case["manual_review"]
    )

    start = time.perf_counter()

    try:

        # Extract PDF text

        path = SAMPLES / case["file"]

        reader = PdfReader(path)

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

        if not text.strip():
            raise ValueError("Unreadable test document")

        # Run document analysis

        analysis = review_document(text)

        result = analysis["result"]
        data = result.model_dump()

        detected = analysis["document_type"]
        classified = detected == case["category"]

        row.update(
            detected_type=detected,
            classification_correct=int(classified)
        )

        failed = []

        if not classified:
            failed.append("Incorrect document category")

        # Evaluate extracted fields

        passed_fields = 0

        for check in case["checks"]:

            field = check["field"]
            actual = data.get(field)

            try:

                passed = (
                    classified
                    and field in data
                    and matches(
                        actual,
                        check["op"],
                        check["value"]
                    )
                )

            except (TypeError, KeyError, ValueError):

                passed = False

            if passed:

                passed_fields += 1

            else:

                failed.append(
                    f"{field}: expected {check['value']!r}; "
                    f"got {actual!r}"
                )

        row["field_checks_passed"] = passed_fields

        # Evaluate rule-based red flags

        predicted_flags = {
            item["check"]
            for item in analysis["findings"]
            if item["status"] == "Red flag"
        }

        row.update(
            detected_red_flags="; ".join(sorted(predicted_flags)),
            true_positives=len(predicted_flags & expected_flags),
            false_positives=len(predicted_flags - expected_flags),
            false_negatives=len(expected_flags - predicted_flags)
        )

        if predicted_flags != expected_flags:

            failed.append(
                f"Red flags differ: "
                f"expected {sorted(expected_flags)}; "
                f"got {sorted(predicted_flags)}"
            )

        # Check contextual supporting evidence

        contextual = result.contextual_findings

        if contextual:

            evidence_ok = all(
                verify_evidence(finding.evidence, text)
                for finding in contextual
            )

            row["evidence_checked"] = (
                "PASS" if evidence_ok else "FAIL"
            )

            if not evidence_ok:

                failed.append(
                    "One or more quotations missing from source text"
                )

        else:

            row["evidence_checked"] = (
                "N/A - no retained findings"
            )

        # Verify PDF generation

        try:

            sections = build_sections(detected, result)

            pdf = generate_report(
                filename=case["file"],
                document_label=analysis["document_label"],
                sections=sections,
                findings=analysis["findings"],
                summary=(
                    result.summary
                    if detected == "general"
                    else None
                )
            )

            # Open the generated PDF in memory

            report = PdfReader(BytesIO(pdf))

            report_text = " ".join(
                page.extract_text() or ""
                for page in report.pages
            )

            normalized = " ".join(report_text.split())

            report_ok = bool(
                report.pages
                and case["file"] in normalized
                and analysis["document_label"] in normalized
            )

            row["report_opens"] = (
                "PASS" if report_ok else "FAIL"
            )

            if not report_ok:

                failed.append(
                    "Report content smoke check failed"
                )

            # Save the PDF only when export is enabled

            if report_dir is not None:

                report_path = (
                    report_dir / f"{path.stem}_review.pdf"
                )

                report_path.write_bytes(pdf)

        except Exception as exc:

            row["report_opens"] = "FAIL"

            failed.append(
                f"Report error: {type(exc).__name__}"
            )

        # Record final test status

        row["completed"] = 1

        row["status"] = (
            "PASS" if not failed else "REVIEW"
        )

        row["failed_checks"] = " | ".join(failed)

        print(row["status"], flush=True)

        for problem in failed:
            print(" -", problem, flush=True)

        print(
            "Manual review:",
            case["manual_review"],
            flush=True
        )

    except Exception as exc:

        row["completed"] = 0
        row["status"] = "ERROR"

        row["error_type"] = type(exc).__name__

        row["failed_checks"] = (
            "Analysis could not be completed"
        )

        print(
            "ERROR:",
            type(exc).__name__,
            getattr(exc, "code", "Unknown"),
            getattr(exc, "status", "Unknown"),
            flush=True
        )

    row["seconds"] = round(
        time.perf_counter() - start,
        2
    )

    return row


# DISPLAY FINAL EVALUATION METRICS

def print_summary(rows):

    completed = [
        row for row in rows
        if row["completed"]
    ]

    passed = sum(
        row["status"] == "PASS"
        for row in rows
    )

    review = sum(
        row["status"] == "REVIEW"
        for row in rows
    )

    errors = sum(
        row["status"] == "ERROR"
        for row in rows
    )

    correct = sum(
        row["classification_correct"]
        for row in completed
    )

    fields_ok = sum(
        row["field_checks_passed"]
        for row in completed
    )

    fields_total = sum(
        row["field_checks_total"]
        for row in completed
    )

    tp = sum(
        row["true_positives"]
        for row in completed
    )

    fp = sum(
        row["false_positives"]
        for row in completed
    )

    fn = sum(
        row["false_negatives"]
        for row in completed
    )

    reports_passed = sum(
        row["report_opens"] == "PASS"
        for row in completed
    )

    print("\n" + "=" * 50)
    print("DOCUCHECK AI - EVALUATION RESULTS")
    print("=" * 50)

    print(f"Completed: {len(completed)}/{len(rows)}")
    print(f"Passed: {passed}/{len(rows)}")
    print(f"Needs review: {review}")
    print(f"Errors: {errors}")

    print(
        f"Classification accuracy (completed): "
        f"{ratio(correct, len(completed))}"
    )

    print(
        f"Selected field checks (completed): "
        f"{fields_ok}/{fields_total} "
        f"({ratio(fields_ok, fields_total)})"
    )

    print(
        f"Rule-based red flag precision: "
        f"{ratio(tp, tp + fp)}"
    )

    print(
        f"Rule-based red flag recall: "
        f"{ratio(tp, tp + fn)}"
    )

    print(
        f"Report smoke checks passed: "
        f"{reports_passed}/{len(completed)}"
    )

    if completed:

        average_time = sum(
            row["seconds"]
            for row in completed
        ) / len(completed)

        print(
            f"Mean end-to-end processing time: "
            f"{average_time:.2f} seconds"
        )

    print(
        "\nResults describe synthetic test documents only. "
        "Contextual correctness and report layout "
        "require manual review."
    )


# MAIN EVALUATION WORKFLOW

def main():

    parser = argparse.ArgumentParser(
        description="DocuCheck AI document evaluation"
    )

    parser.add_argument(
        "--category",
        choices=CATEGORIES,
        help="Test a specific document category"
    )

    parser.add_argument(
        "--case",
        help="Test a specific filename or filename substring"
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=5,
        help="Seconds between documents"
    )

    parser.add_argument(
        "--export",
        action="store_true",
        help="Save CSV results and generated PDF reports"
    )

    args = parser.parse_args()

    if args.delay < 0:
        parser.error("--delay must be non-negative")

    # Select test documents

    cases = load_cases()

    cases = [
        case for case in cases
        if (
            not args.category
            or case["category"] == args.category
        )
        and (
            not args.case
            or args.case.lower() in case["file"].lower()
        )
    ]

    if not cases:
        parser.error("No matching test documents")

    # Confirm that selected test files exist

    missing = [
        case["file"]
        for case in cases
        if not (SAMPLES / case["file"]).is_file()
    ]

    if missing:

        parser.error(
            "Missing test PDFs: " + ", ".join(missing)
        )

    # Prepare output folders only if requested

    output = None
    report_dir = None

    if args.export:

        RESULTS.mkdir(parents=True, exist_ok=True)

        report_dir = RESULTS / "reports"

        report_dir.mkdir(exist_ok=True)

        suffix = args.category or "all"

        if args.case:

            suffix += "_" + Path(cases[0]["file"]).stem

        output = RESULTS / f"evaluation_{suffix}.csv"

    # Run selected tests

    rows = []

    for index, case in enumerate(cases, start=1):

        if index > 1:
            time.sleep(args.delay)

        print(
            f"\n[{index}/{len(cases)}] {case['file']}",
            flush=True
        )

        row = evaluate_case(case, report_dir)

        rows.append(row)

        if output is not None:
            save_results(rows, output)

    # Display results

    print_summary(rows)

    if args.export:

        print("\nCSV results:", output)
        print("PDF reports:", report_dir)

    else:

        print(
            "\nExport disabled. "
            "No CSV files or PDF reports were saved."
        )

    return 0 if all(
        row["status"] == "PASS"
        for row in rows
    ) else 1


if __name__ == "__main__":

    sys.exit(main())