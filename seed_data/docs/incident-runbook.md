---
title: Incident Response Runbook
department: Engineering
updated: 2026-02-28
---
# Incident Response Runbook

## Severity levels
- **Sev1** — full outage or data loss. Page immediately; incident commander required; status page update within 20 minutes.
- **Sev2** — degraded core functionality. Respond within 1 hour.
- **Sev3** — minor issue, workaround exists. Next business day.

## Process
1. Whoever detects the incident posts in **#incidents** with the `/incident` shortcut.
2. On-call engineer becomes responder; for Sev1 the on-call manager assigns an incident commander.
3. All communication in the incident channel; no DMs.
4. Postmortem (blameless) due **within 5 working days**, filed in Notion.

## Decision: no production deploys on Fridays
After the February 13, 2026 outage (4h Sev1 caused by a Friday-evening schema migration), the engineering leads (Mei Chen, Sofia Reyes) decided on **February 20, 2026** that production deploys are allowed **Tuesday to Thursday only**. Rejected alternative: keeping Friday deploys with extended on-call coverage — rejected because weekend MTTR was 3x weekday MTTR.
