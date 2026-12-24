
# User-friendly field labels

FIELD_LABELS = {
    "provider_name": "Service provider",
    "company_name": "Employer",
    "candidate_name": "Candidate",
    "monthly_salary_amounts": "Monthly salary",
    "rent_amounts": "Rental amounts",
    "pricing_items": "Pricing breakdown",
    "total_amount": "Total project value",
    "subtotal": "Subtotal",
    "tax_amount": "Tax",
    "discount_amount": "Discount"
}


# Convert field names into readable labels

def format_label(field):

    return FIELD_LABELS.get(
        field,
        field.replace("_", " ").capitalize()
    )


# Format money values

def format_money(amount, currency=None):

    if amount is None:
        return "Not specified"

    return f"{currency or ''} {amount:,.2f}".strip()


# Format extracted information for display

def format_value(value, field="", currency=None):

    if value is None or value == "":
        return "Not specified"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, dict):

        if "label" in value and "value" in value:

            return f"{value['label']}: {value['value']}"

        if "description" in value and "amount" in value:

            amount = format_money(
                value["amount"],
                value.get("currency") or currency
            )

            return f"{value['description']}: {amount}"

        if "amount" in value and "period" in value:

            amount = format_money(
                value["amount"],
                value.get("currency")
            )

            return f"{amount} ({value['period']})"

        return "; ".join(
            f"{format_label(key)}: {format_value(item)}"
            for key, item in value.items()
        )

    if isinstance(value, list):

        if not value:
            return "Not specified"

        return "\n".join(
            format_value(item, field, currency)
            for item in value
        )

    if field in [
        "monthly_salary_amounts",
        "subtotal",
        "tax_amount",
        "discount_amount",
        "total_amount"
    ] and isinstance(value, (float, int)):

        return format_money(value, currency)

    return str(value)


# Organize document data into displayable sections

def build_sections(document_type, result):

    data = result.model_dump()

    currency = data.get("currency")

    groups = {

        "employment_offer": {

            "Employment details": [
                "company_name",
                "candidate_name",
                "job_title",
                "employment_type",
                "work_location",
                "start_date",
                "monthly_salary_amounts",
                "official_offer_reference"
            ],

            "Payment requests": [
                "recruitment_fee_requested",
                "recruitment_fee_amount"
            ]
        },

        "rental_agreement": {

            "Rental details": [
                "landlord_name",
                "tenant_name",
                "property_address",
                "start_date",
                "end_date"
            ],

            "Financial conditions": [
                "rent_amounts",
                "security_deposit",
                "payment_schedule",
                "additional_charges"
            ],

            "Contractual conditions": [
                "maintenance_responsibility",
                "deposit_refund_terms",
                "renewal_terms",
                "termination_terms"
            ]
        },

        "business_proposal": {

            "Project overview": [
                "provider_name",
                "client_name",
                "project_name",
                "project_objective",
                "scope_of_work",
                "timeline"
            ],

            "Deliverables and milestones": [
                "deliverables",
                "milestones"
            ],

            "Financial details": [
                "pricing_items",
                "subtotal",
                "tax_amount",
                "discount_amount",
                "total_amount",
                "payment_terms"
            ],

            "Project conditions": [
                "validity_period",
                "responsibilities",
                "acceptance_criteria",
                "assumptions",
                "exclusions"
            ]
        },

        "general": {

            "Document overview": [
                "document_title",
                "document_category"
            ],

            "Key information": [
                "key_information"
            ],

            "Important dates": [
                "important_dates"
            ],

            "Financial information": [
                "financial_information"
            ],

            "Responsibilities and actions": [
                "obligations",
                "action_items"
            ]
        }
    }

    sections = {}

    for title, fields in groups[document_type].items():

        rows = []

        for field in fields:

            if (
                document_type == "general"
                and not data.get(field)
            ):
                continue

            rows.append({
                "Field": format_label(field),
                "Information": format_value(
                    data.get(field),
                    field,
                    currency
                )
            })

        if rows:
            sections[title] = rows

    return sections
