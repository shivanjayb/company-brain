"""Seed the vector store with sample company knowledge so the demo works
immediately — even with no external API keys. This runs real documents
through the real chunk → embed → store pipeline (not a mock).

Run:  python -m scripts.seed
"""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils.logger import setup_logging      # noqa: E402
setup_logging()
logger = logging.getLogger("company_brain.seed")

from vector.chunker import chunk_documents  # noqa: E402
from vector.store import store              # noqa: E402

SAMPLE_DOCS = [
    {
        "content": (
            "Leave Policy. Employees receive 18 days of annual paid leave per "
            "calendar year, with up to 5 unused days carried over. Sick leave is "
            "12 days per year and does not roll over; absences beyond 3 consecutive "
            "days require a medical certificate. Parental leave is 26 weeks for the "
            "primary caregiver and 4 weeks for the secondary caregiver. All leave "
            "requests are submitted through the HRIS portal with at least 5 working "
            "days notice."
        ),
        "metadata": {"source": "Employee Handbook 2024", "platform": "notion",
                     "page": "HR > Leave Policy", "department": "hr", "updated": "Mar 2024"},
    },
    {
        "content": (
            "Engineering Onboarding. New engineers follow a 30-day onboarding plan. "
            "Week 1 covers development environment setup and a codebase walkthrough. "
            "Weeks 2 to 3 involve completing a first ticket tagged 'good-first-issue' "
            "and participating in code reviews. Week 4 ends with the engineer "
            "independently deploying a small feature to production with pair support."
        ),
        "metadata": {"source": "Engineering Onboarding Guide", "platform": "notion",
                     "page": "HR > Onboarding", "department": "hr", "updated": "Jan 2024"},
    },
    {
        "content": (
            "Deployment Process. Deployments use a blue-green strategy via GitHub "
            "Actions. The pipeline runs unit tests, then integration tests, builds a "
            "Docker image, pushes it to ECR, deploys to staging, runs smoke tests, "
            "waits for a manual approval gate, and finally deploys to production. "
            "Automatic rollback triggers if the error rate exceeds 2 percent within "
            "15 minutes of a production deploy."
        ),
        "metadata": {"source": "deployment.yml", "platform": "github",
                     "page": ".github/workflows", "department": "engineering", "updated": "May 2024"},
    },
    {
        "content": (
            "ADR-023: Microservices Migration. We migrated from a monolith to "
            "microservices for three reasons: scalability bottlenecks in the payments "
            "module under peak load, the need to deploy the notification service "
            "independently, and team autonomy across backend squads. A modular "
            "monolith was considered and rejected because it would not solve the "
            "independent-deployment requirement. Decision recorded November 2023."
        ),
        "metadata": {"source": "ADR-023: Microservices Migration", "platform": "github",
                     "page": "docs/architecture", "department": "engineering", "updated": "Nov 2023"},
    },
    {
        "content": (
            "API Design Spec v2. The public API follows REST conventions on version 2. "
            "Authentication uses OAuth 2.0 with JWT access tokens that expire after 15 "
            "minutes and refresh tokens valid for 30 days. Rate limits are 1000 "
            "requests per minute for authenticated clients and 60 for public clients. "
            "Every response uses a consistent envelope containing data, meta, and error."
        ),
        "metadata": {"source": "API Design Spec v2", "platform": "github",
                     "page": "wiki/API-Design", "department": "engineering", "updated": "Apr 2024"},
    },
    {
        "content": (
            "Q3 2024 Product Roadmap. Three priorities this quarter. First, mobile "
            "parity: bring iOS and Android to feature parity with web by end of July. "
            "Second, advanced analytics: ship cohort analysis and retention dashboards "
            "for general availability in August. Third, API v2: launch the public API "
            "with OAuth and rate limiting in September."
        ),
        "metadata": {"source": "Q3 2024 Roadmap", "platform": "notion",
                     "page": "Product > Roadmap", "department": "product", "updated": "Apr 2024"},
    },
]


def main():
    logger.info("Seeding vector store with %d sample documents...", len(SAMPLE_DOCS))
    chunks = chunk_documents(SAMPLE_DOCS)
    added = store.add_documents(chunks)
    logger.info("Done. %d chunks indexed. Total in store: %d", added, store.count())


if __name__ == "__main__":
    main()
