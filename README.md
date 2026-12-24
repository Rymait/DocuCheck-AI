
# DocuCheck AI
An intelligent document review assistant that combines generative AI, structured information extraction and rule-based validation to simplify document analysis.

## Overview

Reviewing documents manually can be time-consuming, particularly when identifying missing information, contradictory statements and potentially concerning conditions.

DocuCheck AI automates parts of this process by identifying the document type, extracting relevant information, performing specialized validation and generating a structured review report.

The application is designed as a decision-support prototype rather than an official document authenticity verification service.

## Supported Document Types

| Document Type | Analysis Capabilities |
|---|---|
| Employment offers | Employment details, salary inconsistencies, recruitment fees and missing information |
| Rental agreements | Rental amounts, contract dates, security deposits and contractual terms |
| Business proposals | Project scope, deliverables, pricing, arithmetic discrepancies and payment terms |
| General documents | Summaries, key information, important dates, obligations and action items |

## Key Features

- Automatic document classification
- Document-specific AI analysis
- Structured information extraction using Pydantic
- Rule-based validation and red flag detection
- Contextual findings with supporting quotations
- Evidence verification against source document text
- Dynamic, downloadable PDF review reports
- API retry and timeout handling
- Modular and extensible architecture
- Automated evaluation framework

## Technical Architecture

```mermaid
flowchart TD
    A[PDF Upload] --> B[Text Extraction]
    B --> C[AI Document Classification]
    C --> D[Document Router]
    D --> E[Employment Analyzer]
    D --> F[Rental Analyzer]
    D --> G[Proposal Analyzer]
    D --> H[General Analyzer]
    E --> I[Validation and Evidence Verification]
    F --> I
    G --> I
    H --> I
    I --> J[Interactive Review Dashboard]
    J --> K[PDF Report Export]
```

The application combines AI-based interpretation with deterministic validation rules to identify inconsistencies and reduce unsupported findings.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10 | Application development |
| Streamlit | Interactive user interface |
| Google Gemini API | Document classification and analysis |
| Pydantic | Structured response validation |
| pypdf | PDF text extraction |
| ReportLab | PDF report generation |
| HTTPX | Network error handling |
| Git | Version control |

## Project Structure

```text
DocuCheck-AI/
├── .streamlit/
│   └── config.toml
├── analyzers/
│   ├── __init__.py
│   ├── common.py
│   ├── employment.py
│   ├── rental.py
│   ├── proposal.py
│   └── general.py
├── tests/
│   ├── evaluate.py
│   ├── expected_results.json
│   └── samples/
├── app.py
├── document_classifier.py
├── document_router.py
├── document_formatter.py
├── report_generator.py
├── ui_components.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Evaluation

The application was evaluated using 15 synthetic PDF documents covering all four supported document categories.

Test scenarios included missing information, conflicting salaries, disguised recruitment fees, reversed rental dates, arithmetic discrepancies and embedded instructions attempting to influence AI analysis.

### Regression Evaluation Results

| Metric | Result |
|---|---:|
| Documents successfully processed | 15/15 |
| Automated classification accuracy | 100% |
| Selected field accuracy | 98% (50/51) |
| Rule-based red flag precision | 100% |
| Rule-based red flag recall | 100% |
| PDF report checks passed | 15/15 |
| Mean end-to-end processing time | 9.76 seconds |
| Processing errors | 0 |

The initial regression evaluation passed 14 of 15 cases. The remaining case involved equivalent document category terminology. After updating the evaluation to accept appropriate synonyms, the individual case passed on retesting.

These results apply only to the synthetic evaluation dataset and do not establish real-world accuracy or complete resistance to prompt injection.

## Running Locally

### 1. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure the Gemini API key

Create a file named `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEY = "YOUR_API_KEY"
```

Never commit this file or share your API key.

### 4. Start the application

```powershell
python -m streamlit run app.py
```

## Running Tests

Evaluate all 15 documents:

```powershell
python tests/evaluate.py
```

Evaluate a specific document category:

```powershell
python tests/evaluate.py --category employment_offer
```

Export evaluation results and PDF reports:

```powershell
python tests/evaluate.py --export
```

Generated results are stored in `tests/results/` and excluded from version control.

## Limitations

- Supports text-based PDF documents only.
- Documents are limited to 10 MB and 20 pages.
- AI-generated information may contain inaccuracies.
- Supporting quotation verification does not guarantee correct interpretation.
- Document authenticity cannot be independently established.
- Performance depends on Gemini API availability and usage limits.
- Only fictional test documents should be submitted to this prototype.
- Findings do not constitute professional legal, medical or financial advice.

## Future Improvements

- Optical character recognition for scanned documents
- Additional specialized document categories
- Multilingual document support
- Larger and more diverse evaluation datasets

## Author

**Ryma Ait Tayeb**
Computing and Information Technology Graduate  
Rochester Institute of Technology, Dubai
