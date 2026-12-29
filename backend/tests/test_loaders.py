from pathlib import Path

import pytest

from app.ingestion.errors import (
    DocumentExtractionError,
    EmptyDocumentError,
    UnsupportedDocumentTypeError,
)
from app.ingestion.loaders import DocumentIngestor
from backend.tests.document_factory import write_docx, write_pdf


def test_loads_supported_sample_documents_and_preserves_metadata() -> None:
    sample_dir = Path(__file__).resolve().parents[2] / "sample_documents"
    ingestor = DocumentIngestor()
    for filename in (
        "project_risk_summary.pdf",
        "project_plan.docx",
        "project_risks.csv",
        "project_overview.txt",
    ):
        extracted = ingestor.load(filename, (sample_dir / filename).read_bytes())
        assert extracted.text
        assert extracted.metadata.filename == filename
        assert extracted.metadata.size_bytes > 0
        assert len(extracted.metadata.sha256) == 64
        assert extracted.metadata.document_id
        assert extracted.metadata.uploaded_at

    docx = ingestor.load(
        "project_plan.docx",
        (sample_dir / "project_plan.docx").read_bytes(),
    )
    assert "Schedule | Delivery delay" in docx.text


@pytest.mark.parametrize(
    ("filename", "content", "error"),
    [
        ("empty.txt", b"", EmptyDocumentError),
        ("blank.txt", b" \n\t ", EmptyDocumentError),
        ("unsupported.md", b"content", UnsupportedDocumentTypeError),
        ("broken.pdf", b"not a pdf", DocumentExtractionError),
        ("broken.docx", b"not a zip file", DocumentExtractionError),
        ("broken.csv", b"\xff", DocumentExtractionError),
        ("broken.txt", b"\xff", DocumentExtractionError),
    ],
)
def test_rejects_empty_unsupported_or_corrupt_documents(
    filename: str,
    content: bytes,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        DocumentIngestor().load(filename, content)


def test_loaders_read_pdf_and_docx_test_documents(tmp_path: Path) -> None:
    pdf_path = tmp_path / "fixture.pdf"
    docx_path = tmp_path / "fixture.docx"
    write_pdf(pdf_path, "A readable PDF delivery schedule.")
    write_docx(docx_path, "A readable DOCX budget review.")

    ingestor = DocumentIngestor()
    assert "delivery schedule" in ingestor.load(pdf_path.name, pdf_path.read_bytes()).text
    assert "budget review" in ingestor.load(docx_path.name, docx_path.read_bytes()).text
