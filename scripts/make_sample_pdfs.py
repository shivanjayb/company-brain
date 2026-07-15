"""Generate the bundled sample PDFs into seed_data/pdfs/.

Run once:  backend/.venv/bin/python scripts/make_sample_pdfs.py

The 2025 expense policy PDF deliberately CONTRADICTS the current Finance doc
($50 vs $75 meal limit) — it demos how Company Brain prefers newer sources and
flags the conflict.
"""
from pathlib import Path

from fpdf import FPDF

OUT = Path(__file__).resolve().parents[1] / "seed_data" / "pdfs"
OUT.mkdir(parents=True, exist_ok=True)


def write_pdf(name: str, title: str, paragraphs: list[str]):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 10, title)
    pdf.ln(4)
    pdf.set_font("Helvetica", size=11)
    for p in paragraphs:
        pdf.multi_cell(0, 6, p)
        pdf.ln(2)
    pdf.output(str(OUT / name))
    print("wrote", OUT / name)


write_pdf(
    "expense-policy-2025.pdf",
    "Nimbus Labs Expense & Travel Policy (2025 edition)",
    [
        "Effective March 1, 2025. Owner: Daniel Okafor (CFO).",
        "Meals: the meal limit while travelling is $50 per person per day. "
        "Team events: $30 per person with pre-approval.",
        "Travel: economy flights only. Hotels up to $180/night in tier-1 cities.",
        "Submission: expenses must be submitted within 60 days via Expensify. "
        "Receipts required over $20.",
        "NOTE: this document is the 2025 edition and may be superseded by a newer policy.",
    ],
)

write_pdf(
    "q1-2026-business-review.pdf",
    "Q1 2026 Business Review (Board Summary)",
    [
        "Prepared by Daniel Okafor, April 2026.",
        "ARR ended Q1 at $11.2M, up 9% QoQ. Net revenue retention: 114%. "
        "Logo churn: 1.1% (target <1.5%).",
        "Key wins: two enterprise logos in EMEA; Workflows v2 beta with 40 design partners.",
        "Risks: cloud costs ran 14% over budget in March (ClickHouse storage growth). "
        "Action: platform team to implement tiered retention by May 31, 2026 - owner unassigned.",
        "Hiring: 6 of 22 planned 2026 roles filled by end of Q1.",
    ],
)

write_pdf(
    "security-training-brief.pdf",
    "Security Awareness Training Brief",
    [
        "All employees must complete annual security training by July 15, 2026.",
        "Phishing simulations run monthly; three consecutive failures trigger a "
        "mandatory refresher with the security team.",
        "Password policy: SSO everywhere; hardware keys mandatory for production access.",
        "Report suspected incidents in #incidents immediately - see the Incident Response Runbook.",
    ],
)
