import time
import httpx
import streamlit as st
from pydantic import BaseModel
from google import genai
from google.genai import errors, types


# Shared structure for contextual findings

class ContextualFinding(BaseModel):
    category: str
    title: str
    explanation: str
    evidence: list[str]
    recommendation: str

# Central API configuration

MODEL_NAME = "gemini-3.1-flash-lite"
TIMEOUT_MS = 30000
MAX_ATTEMPTS = 3

RETRYABLE_ERRORS = {408, 500, 502, 503, 504, 529}


# Shared Gemini API request

def request_structured_output(document_text, prompt, schema):

    contents = prompt + "\n\nDOCUMENT TEXT:\n" + document_text

    for attempt in range(MAX_ATTEMPTS):

        try:

            with genai.Client(
                api_key=st.secrets["GEMINI_API_KEY"],
                http_options=types.HttpOptions(
                    timeout=TIMEOUT_MS,
                    retry_options=types.HttpRetryOptions(
                        attempts=1
                    )
                )
            ) as client:

                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=contents,
                    config={
                        "response_mime_type": "application/json",
                        "response_json_schema":
                            schema.model_json_schema()
                    }
                )

            return schema.model_validate_json(response.text)

        except errors.APIError as error:

            if error.code not in RETRYABLE_ERRORS:
                raise

            if attempt == MAX_ATTEMPTS - 1:
                raise

        except httpx.TransportError:

            if attempt == MAX_ATTEMPTS - 1:
                raise

        time.sleep(2 ** attempt)


# Verify supporting quotations against the original text

def verify_evidence(evidence, document_text):

    normalized_document = " ".join(document_text.split())

    for quote in evidence:

        normalized_quote = " ".join(quote.split())

        if not normalized_quote:
            return False

        if normalized_quote not in normalized_document:
            return False

    return bool(evidence)


# Shared document analysis

def run_document_analysis(document_text, prompt, schema):

    result = request_structured_output(
        document_text,
        prompt,
        schema
    )

    result.contextual_findings = [
        finding
        for finding in result.contextual_findings
        if verify_evidence(finding.evidence, document_text)
    ]

    return result