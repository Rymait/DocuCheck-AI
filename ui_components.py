
import streamlit as st
from html import escape


# Safely display document and AI-generated text
def safe(value):
    return escape(str(value or ""))


# DOCUMENT HEADER

def render_document_header(filename, pages, document_label):

    st.html(f"""
        <div style="
            background: #173B57;
            color: white;
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 12px;
        ">
            <div style="font-size: 22px; font-weight: 600;">
                {safe(filename)}
            </div>

            <div style="
                color: #CBD5E1;
                font-size: 14px;
                margin-top: 8px;
            ">
            {safe(document_label)} · {pages} page(s)                
            · Analysis complete
            </div>
        </div>
    """)


# SUMMARY CARDS

def render_summary(passed, needs_review, red_flags):

    metrics = [
        (
            "Checks passed",
            passed,
            "#F1F5F9",
            "#173B57"
        ),
        (
            "Needs review / unknown",
            needs_review,
            "#FFFBEB" if needs_review else "#F1F5F9",
            "#B45309" if needs_review else "#173B57"
        ),
        (
            "Potential red flags",
            red_flags,
            "#FEF2F2" if red_flags else "#F0FDF4",
            "#B91C1C" if red_flags else "#15803D"
        )
    ]

    columns = st.columns(3)

    for column, metric in zip(columns, metrics):

        label, value, background, color = metric

        with column:

            st.html(f"""
                <div style="
                    background: {background};
                    border-radius: 12px;
                    border-left: 4px solid {color};
                    padding: 20px;
                    min-height: 105px;
                ">
                    <div style="
                        font-size: 14px;
                        font-weight: 500;
                        color: {color};
                    ">
                        {label}
                    </div>

                    <div style="
                        font-size: 34px;
                        font-weight: 700;
                        color: {color};
                        margin-top: 6px;
                    ">
                        {value}
                    </div>
                </div>
            """)


# FINDING CARDS

def render_findings(findings):

    attention_items = [
        item for item in findings
        if item["status"] != "Passed"
    ]

    attention_items.sort(
        key=lambda item: {
            "Red flag": 0,
            "Needs review": 1,
            "Unable to assess": 2
        }.get(item["status"], 3)
    )

    if not attention_items:

        st.success(
            "No concerns identified by the current checks."
        )

        return

    for item in attention_items:

        status = item["status"]

        if status == "Red flag":

            background = "#FEF2F2"
            border = "#FECACA"
            accent = "#B91C1C"
            badge_background = "#FEE2E2"
            status_label = "POTENTIAL RED FLAG"

        elif status == "Needs review":

            background = "#FFFBEB"
            border = "#FDE68A"
            accent = "#B45309"
            badge_background = "#FEF3C7"
            status_label = "NEEDS REVIEW"

        else:

            background = "#F1F5F9"
            border = "#CBD5E1"
            accent = "#475569"
            badge_background = "#E2E8F0"
            status_label = "UNABLE TO ASSESS"


        evidence_html = ""

        if item.get("evidence"):

            quotes = "".join(
                f"<p style='margin: 6px 0;'>{safe(quote)}</p>"
                for quote in item["evidence"]
            )

            evidence_html = f"""
                <details style="margin-top: 14px;">
                    <summary style="
                        cursor: pointer;
                        font-size: 13px;
                        color: {accent};
                        font-weight: 600;
                    ">
                        Supporting evidence
                    </summary>

                    <div style="
                        background: rgba(255,255,255,0.7);
                        padding: 12px;
                        border-radius: 6px;
                        margin-top: 8px;
                        font-size: 13px;
                        color: #475569;
                        overflow-wrap: anywhere;
                    ">
                        {quotes}
                    </div>
                </details>
            """


        recommendation_html = ""

        if item.get("recommendation"):

            recommendation_html = f"""
                <div style="
                    border-top: 1px solid {border};
                    margin-top: 14px;
                    padding-top: 10px;
                ">
                    <div style="
                        font-size: 12px;
                        font-weight: 600;
                        color: #475569;
                        margin-bottom: 4px;
                    ">
                        RECOMMENDED ACTION
                    </div>

                    <div style="
                        font-size: 14px;
                        color: #1E293B;
                    ">
                        {safe(item['recommendation'])}
                    </div>
                </div>
            """


        st.html(f"""
            <div style="
                background: {background};
                border: 1px solid {border};
                border-left: 4px solid {accent};
                border-radius: 10px;
                padding: 18px;
                margin-bottom: 10px;
                overflow-wrap: anywhere;
            ">
                <span style="
                    background: {badge_background};
                    color: {accent};
                    font-size: 11px;
                    font-weight: 700;
                    padding: 5px 9px;
                    border-radius: 6px;
                    letter-spacing: 0.4px;
                ">
                    {status_label}
                </span>

                <div style="
                    font-size: 17px;
                    font-weight: 650;
                    color: {accent};
                    margin-top: 12px;
                    margin-bottom: 5px;
                ">
                    {safe(item['check'])}
                </div>

                <div style="
                    font-size: 14px;
                    color: #334155;
                    line-height: 1.6;
                ">
                    {safe(item['message'])}
                </div>

                {evidence_html}

                {recommendation_html}
            </div>
        """)
