"""Create reproducible PDF and DOCX examples alongside the text fixtures."""

from pathlib import Path

from document_factory import write_docx, write_pdf

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_documents"


def main() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    write_pdf(
        SAMPLE_DIR / "project_risk_summary.pdf",
        "Project risk review: the delivery schedule has a two week delay risk.",
    )
    write_docx(
        SAMPLE_DIR / "project_plan.docx",
        "Project plan: review dependencies and agree mitigation owners.",
        [["Risk", "Impact"], ["Schedule", "Delivery delay"]],
    )
    print(f"Generated PDF and DOCX examples in {SAMPLE_DIR}")


if __name__ == "__main__":
    main()
