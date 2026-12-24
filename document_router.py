from document_classifier import classify_document

from analyzers.employment import (
    analyze_employment,
    validate_employment
)

from analyzers.rental import (
    analyze_rental,
    validate_rental
)

from analyzers.proposal import (
    analyze_proposal,
    validate_proposal
)

from analyzers.general import (
    analyze_general,
    validate_general
)


# SUPPORTED DOCUMENT TYPES

DOCUMENT_MODULES = {

    "employment_offer": {
        "label": "Employment offer",
        "analyzer": analyze_employment,
        "validator": validate_employment
    },

    "rental_agreement": {
        "label": "Rental agreement",
        "analyzer": analyze_rental,
        "validator": validate_rental
    },

    "business_proposal": {
        "label": "Business proposal",
        "analyzer": analyze_proposal,
        "validator": validate_proposal
    },

    "general": {
        "label": "General document",
        "analyzer": analyze_general,
        "validator": validate_general
    }
}


# COMBINE RULE-BASED AND CONTEXTUAL FINDINGS

def merge_findings(rule_findings, contextual_findings):

    combined = [
        {
            **item,
            "evidence": [],
            "recommendation": None
        }
        for item in rule_findings
    ]

    for finding in contextual_findings:

        description = (
            finding.category + " " + finding.title
        ).lower()

        match = None

        for item in combined:

            check = item["check"].lower()

            if item["status"] != "Red flag":
                continue

            # Match recruitment fee concerns

            if (
                check == "recruitment fee"
                and "recruitment" in description
                and any(
                    word in description
                    for word in ["fee", "payment", "charge"]
                )
            ):

                match = item
                break

            # Match salary inconsistency concerns

            if (
                check == "salary consistency"
                and "salary" in description
                and any(
                    word in description
                    for word in [
                        "inconsisten",
                        "contradict",
                        "conflict",
                        "multiple"
                    ]
                )
            ):

                match = item
                break

        if match:

            match["evidence"] = list(dict.fromkeys(
                match["evidence"] + finding.evidence
            ))

            match["recommendation"] = finding.recommendation

        else:

            combined.append({
                "check": finding.title,
                "status": "Needs review",
                "message": finding.explanation,
                "evidence": finding.evidence,
                "recommendation": finding.recommendation
            })

    return combined


# MAIN DOCUMENT REVIEW WORKFLOW

def review_document(document_text):

    # Identify document type

    classification = classify_document(document_text)

    document_type = classification.document_type

    # Select the appropriate analyzer

    module = DOCUMENT_MODULES[document_type]

    # Extract information and contextual findings

    result = module["analyzer"](document_text)

    # Check employment classification consistency

    if (
        document_type == "employment_offer"
        and result.document_type != "employment_offer"
    ):

        raise ValueError(
            "The employment analyzer and classifier disagree."
        )

    # Perform rule-based validation

    rule_findings = module["validator"](result)

    # Combine validation and contextual findings

    findings = merge_findings(
        rule_findings,
        result.contextual_findings
    )

    # Return the complete review

    return {
        "document_type": document_type,
        "document_label": module["label"],
        "classification_reason": classification.reason,
        "result": result,
        "findings": findings
    }