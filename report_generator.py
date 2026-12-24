
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4


def generate_report(
    filename,
    document_label,
    sections,
    findings,
    summary=None
):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=50
    )

    styles = getSampleStyleSheet()

    navy = colors.HexColor("#173B57")
    slate = colors.HexColor("#1E293B")
    light_grey = colors.HexColor("#F1F5F9")

    styles["Title"].textColor = navy
    styles["Heading2"].textColor = navy
    styles["Normal"].textColor = slate
    styles["Normal"].leading = 15

    elements = []


    # Helper function for safe formatted text

    def paragraph(value, style="Normal"):

        if value is None:
            value = "Not specified"

        text = escape(str(value))
        text = text.replace("\n", "<br/>")

        return Paragraph(text, styles[style])


    # REPORT HEADER

    elements.append(
        paragraph("DocuCheck AI", "Title")
    )

    elements.append(
        paragraph("Document Review Report", "Heading2")
    )

    elements.append(paragraph(f"Document: {filename}"))

    elements.append(
        paragraph(f"Document type: {document_label}")
    )

    elements.append(Spacer(1, 18))


    # ANALYSIS SUMMARY

    passed = sum(
        item["status"] == "Passed"
        for item in findings
    )

    review = sum(
        item["status"] in [
            "Needs review", "Unable to assess"
        ]
        for item in findings
    )

    red_flags = sum(
        item["status"] == "Red flag"
        for item in findings
    )

    if document_label != "General document":

        summary_table = Table(
            [
                [
                    "Checks passed",
                    "Review / unknown",
                    "Potential red flags"
                ],
                [
                    passed,
                    review,
                    red_flags
                ]
            ],
            colWidths=[document.width / 3] * 3
        )

        summary_table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

            ("BACKGROUND", (0, 1), (0, 1),
             light_grey),

            ("BACKGROUND", (1, 1), (1, 1),
             colors.HexColor("#FFFBEB")),

            ("BACKGROUND", (2, 1), (2, 1),
             colors.HexColor(
                 "#FEF2F2" if red_flags else "#F0FDF4"
             )),

            ("TEXTCOLOR", (1, 1), (1, 1),
             colors.HexColor("#B45309")),

            ("TEXTCOLOR", (2, 1), (2, 1),
             colors.HexColor(
                 "#B91C1C" if red_flags else "#15803D"
             )),

            ("ALIGN", (0, 0), (-1, -1), "CENTER"),

            ("FONTNAME", (0, 0), (-1, -1),
             "Helvetica-Bold"),

            ("FONTSIZE", (0, 1), (-1, 1), 16),

            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

        ]))

        elements.append(summary_table)
        elements.append(Spacer(1, 18))


    # GENERAL DOCUMENT SUMMARY

    if summary:

        elements.append(
            paragraph("Executive Summary", "Heading2")
        )

        elements.append(paragraph(summary))
        elements.append(Spacer(1, 15))


    # DYNAMIC DOCUMENT SECTIONS

    for section_title, rows in sections.items():

        elements.append(
            paragraph(section_title, "Heading2")
        )

        table_data = [
            [
                paragraph("Field"),
                paragraph("Information")
            ]
        ]

        for row in rows:

            table_data.append([
                paragraph(row["Field"]),
                paragraph(row["Information"])
            ])

        table = Table(
            table_data,
            colWidths=[
                document.width * 0.35,
                document.width * 0.65
            ],
            repeatRows=1,
            splitInRow=1
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#E2E8F0")),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, light_grey]),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("TOPPADDING", (0, 0), (-1, -1), 8),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)

        ]))

        elements.append(table)
        elements.append(Spacer(1, 16))


    # FINDINGS REQUIRING ATTENTION

    elements.append(
        paragraph(
            "Findings Requiring Attention",
            "Heading2"
        )
    )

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

        elements.append(
            paragraph(
                "No concerns were identified "
                "by the current screening checks."
            )
        )

    for item in attention_items:

        status = item["status"]

        if status == "Red flag":

            accent = colors.HexColor("#B91C1C")
            background = colors.HexColor("#FEF2F2")

        elif status == "Needs review":

            accent = colors.HexColor("#B45309")
            background = colors.HexColor("#FFFBEB")

        else:

            accent = colors.HexColor("#475569")
            background = light_grey


        finding_style = ParagraphStyle(
            name="FindingHeading",
            parent=styles["Normal"],
            textColor=accent,
            backColor=background,
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=16,
            borderPadding=8,
            spaceAfter=8
        )

        heading = escape(
            f"{status.upper()} | {item['check']}"
        )

        elements.append(
            Paragraph(heading, finding_style)
        )

        elements.append(
            paragraph(item["message"])
        )


        # Supporting evidence

        if item.get("evidence"):

            elements.append(Spacer(1, 5))

            elements.append(
                paragraph("Supporting evidence:", "Heading4")
            )

            for quote in item["evidence"]:

                elements.append(paragraph(quote))


        # Recommended next steps

        if item.get("recommendation"):

            elements.append(Spacer(1, 5))

            elements.append(
                paragraph("Recommended action:", "Heading4")
            )

            elements.append(
                paragraph(item["recommendation"])
            )

        elements.append(Spacer(1, 15))


    # DISCLAIMER

    elements.append(
        paragraph("Important Notice", "Heading2")
    )

    elements.append(paragraph(
        "This report was generated using automated "
        "information extraction and document screening. "
        "Findings do not establish document authenticity "
        "and do not constitute professional legal, "
        "medical or financial advice."
    ))

    if document_label == "Employment offer":

        elements.append(
            paragraph(
                "Official resource: https://www.mohre.gov.ae/"
            )
        )


    # FOOTER

    def add_footer(canvas, doc):

        canvas.saveState()

        canvas.setStrokeColor(
            colors.HexColor("#CBD5E1")
        )

        canvas.line(
            40, 35, A4[0] - 40, 35
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            40, 22,
            "DocuCheck AI | Automated document review"
        )

        canvas.drawRightString(
            A4[0] - 40,
            22,
            f"Page {doc.page}"
        )

        canvas.restoreState()


    # Generate PDF

    document.build(
        elements,
        onFirstPage=add_footer,
        onLaterPages=add_footer
    )

    buffer.seek(0)

    return buffer.getvalue()
