"""Department router — keyword scoring decides which context to search.

This is the core differentiator: instead of brute-forcing the whole corpus,
queries are routed to the most relevant department's documents first.
"""
import logging

logger = logging.getLogger("company_brain.router")

DEPARTMENT_KEYWORDS = {
    "hr": ["leave", "vacation", "pto", "sick", "holiday", "benefits", "policy",
           "onboard", "onboarding", "salary", "hire", "hiring", "payroll",
           "parental", "employee", "handbook", "review", "appraisal"],
    "engineering": ["deploy", "deployment", "release", "api", "code", "architecture",
                    "microservice", "monolith", "database", "pr", "pull request",
                    "git", "pipeline", "ci", "cd", "bug", "performance", "rollback",
                    "staging", "production", "adr", "infra", "service"],
    "finance": ["budget", "invoice", "revenue", "expense", "cost", "payment",
                "financial", "profit", "quarterly", "reimbursement", "spend",
                "forecast", "p&l", "accounting", "vendor cost"],
    "product": ["roadmap", "feature", "sprint", "backlog", "milestone", "quarter",
                "q1", "q2", "q3", "q4", "launch", "release plan", "prd", "spec",
                "user story", "epic"],
}


def detect_department(query: str) -> str | None:
    q = query.lower()
    scores = {
        dept: sum(1 for kw in kws if kw in q)
        for dept, kws in DEPARTMENT_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    if scores[best] > 0:
        logger.info("Routed query to '%s' (score=%d)", best, scores[best])
        return best
    logger.info("No department match — searching full corpus")
    return None
