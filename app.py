
import streamlit as st
from pypdf import PdfReader
import hashlib

from document_router import review_document
from document_formatter import build_sections

from ui_components import (
    render_document_header,
    render_summary,
    render_findings
)

from report_generator import generate_report


st.set_page_config(
    page_title="DocuCheck AI",
    page_icon="📄",
    layout="wide"
)


# SIDEBAR

with st.sidebar:

    st.title("DocuCheck AI")
    st.caption("Intelligent Document Processing")

    st.divider()

    st.subheader("Upload document")

    uploaded_file = st.file_uploader(
        "Upload your PDF",
        type=["pdf"]
    )

    consent = st.checkbox(
        "I confirm this is a fictional test document "
        "and its text may be sent to Google Gemini."
    )

    analyze_button = st.button(
        "Analyze document",
        type="primary",
        disabled=uploaded_file is None or not consent,
        use_container_width=True
    )

    st.divider()

    st.markdown("**Supported document types**")

    st.write("• Employment offers")
    st.write("• Rental agreements")
    st.write("• Business proposals")
    st.write("• General documents")

    st.divider()

    st.caption(
        "PDF format | Maximum 10 MB | Maximum 20 pages"
    )

    st.caption(
        "Document screening does not constitute "
        "official authenticity verification."
    )


# MAIN PAGE

st.title("Document review")

st.caption(
    "Intelligent information extraction, "
    "document-specific validation and contextual analysis."
)


# INITIAL SCREEN

if uploaded_file is None:

    st.session_state.pop("review", None)

    with st.container(border=True):

        st.subheader("Start a document review")

        st.write(
            "Upload a PDF to automatically identify "
            "its document type and generate an analysis."
        )

    st.stop()


# Identify uploaded file

file_id = hashlib.sha256(
    uploaded_file.getvalue()
).hexdigest()

previous_review = st.session_state.get("review")

if previous_review and previous_review["file_id"] != file_id:

    st.session_state.pop("review", None)


# DOCUMENT ANALYSIS

if analyze_button and consent:

    st.session_state.pop("review", None)

    try:

        if uploaded_file.size > 10 * 1024 * 1024:

            st.warning("Please upload a PDF smaller than 10 MB.")
            st.stop()

        reader = PdfReader(uploaded_file)

        if len(reader.pages) > 20:

            st.warning(
                "Please upload a document with "
                "20 pages or fewer."
            )
            st.stop()

        page_texts = [
            page.extract_text() or ""
            for page in reader.pages
        ]

        extracted_text = "\n".join(page_texts)

        if not extracted_text.strip():

            st.warning("No readable text found.")
            st.stop()

        if any(not text.strip() for text in page_texts):

            st.warning(
                "One or more pages contain no readable text. "
                "Use a fully text-based PDF."
            )
            st.stop()

        with st.spinner(
            "Identifying document type and analyzing contents..."
        ):

            analysis = review_document(extracted_text)

            sections = build_sections(
                analysis["document_type"],
                analysis["result"]
            )

        st.session_state["review"] = {
            **analysis,
            "file_id": file_id,
            "text": extracted_text,
            "pages": len(reader.pages),
            "sections": sections
        }

    except Exception:

        st.error(
            "Analysis could not be completed. "
            "Please check the document, API configuration "
            "and available quota."
        )


# DISPLAY RESULTS

review = st.session_state.get("review")

if review is None or not consent:

    st.info(
        "Select Analyze document to generate your review."
    )

    st.stop()


document_type = review["document_type"]
document_label = review["document_label"]

result = review["result"]
findings = review["findings"]
sections = review["sections"]


# Document header

render_document_header(
    uploaded_file.name,
    review["pages"],
    document_label
)

st.caption(
    review["classification_reason"]
)


# SUMMARY METRICS

passed = sum(
    item["status"] == "Passed"
    for item in findings
)

needs_review = sum(
    item["status"] in [
        "Needs review",
        "Unable to assess"
    ]
    for item in findings
)

red_flags = sum(
    item["status"] == "Red flag"
    for item in findings
)

if document_type == "general":

    st.info(
        "General analysis mode: information extraction "
        "and contextual review without specialized "
        "validation rules."
    )

    st.subheader("Document summary")

    st.write(result.summary)

else:

    render_summary(
        passed,
        needs_review,
        red_flags
    )

st.divider()


# DYNAMIC INFORMATION AND FINDINGS

details_column, findings_column = st.columns([1, 1.2])


with details_column:

    for section_title, rows in sections.items():

        st.subheader(section_title)

        with st.container(border=True):

            for row in rows:

                st.caption(row["Field"])
                st.text(row["Information"])


with findings_column:

    st.subheader("Findings requiring attention")

    render_findings(findings)


# ADDITIONAL INFORMATION

st.divider()

if document_type != "general":

    with st.expander("View passed checks"):

        for item in findings:

            if item["status"] == "Passed":

                st.write("✓ " + item["check"])


with st.expander("View original extracted text"):

    st.text_area(
        "Document text",
        review["text"],
        height=300,
        disabled=True
    )


with st.expander("Technical analysis output"):

    st.json(result.model_dump())


# REPORT EXPORT

st.divider()

st.subheader("Export review")

pdf_report = generate_report(
    filename=uploaded_file.name,
    document_label=document_label,
    sections=sections,
    findings=findings,
    summary=(
        result.summary
        if document_type == "general"
        else None
    )
)

st.download_button(
    label="Download PDF report",
    data=pdf_report,
    file_name=f"DocuCheck_{document_type}_Review.pdf",
    mime="application/pdf",
    type="primary"
)

if document_type == "employment_offer":

    st.link_button(
        "Visit MoHRE for independent verification",
        "https://www.mohre.gov.ae/"
    )

# DISCLAIMER

st.caption(
    "DocuCheck AI is an automated document screening "
    "prototype. Findings do not establish authenticity "
    "or constitute professional legal, medical or "
    "financial advice."
)
