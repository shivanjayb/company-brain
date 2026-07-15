---
title: Code Review Guidelines
department: Engineering
updated: 2026-01-18
---
# Code Review Guidelines

- Every PR needs **one approval** from a code owner; security-sensitive paths (`auth/`, `billing/`) need **two**.
- Reviews should start within **4 working hours** of request; small PRs (<200 lines) are the norm.
- Use conventional commits (`feat:`, `fix:`, `chore:`) — release notes are generated from them.
- CI must be green before review starts; do not review red PRs.
- Prefer suggesting over blocking: block only for correctness, security, or data-loss risks.
