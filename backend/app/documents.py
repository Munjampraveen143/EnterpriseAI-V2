
from io import BytesIO
from pathlib import Path

import pandas as pd

from pypdf import PdfReader
from docx import Document


def extract_text(filename, content):

    extension = Path(filename).suffix.lower()

    if extension == ".pdf":

        reader = PdfReader(BytesIO(content))

        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    if extension == ".docx":

        document = Document(BytesIO(content))

        return "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

    if extension in [".txt", ".md"]:

        return content.decode(
            "utf-8",
            errors="replace"
        )

    if extension == ".csv":

        return pd.read_csv(
            BytesIO(content)
        ).to_string(index=False)

    raise ValueError("Unsupported document format")


def chunk_text(
    text,
    chunk_size=900,
    overlap=150
):

    text = " ".join(text.split())

    chunks = []

    start = 0

    while start < len(text):

        end = min(
            start + chunk_size,
            len(text)
        )

        chunks.append(
            text[start:end]
        )

        if end == len(text):
            break

        start = end - overlap

    return chunks
