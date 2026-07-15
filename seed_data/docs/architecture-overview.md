---
title: Engineering Architecture Overview
department: Engineering
updated: 2026-05-02
---
# Nimbus Labs Platform — Architecture Overview

Maintained by Sofia Reyes (Platform Lead).

## High level
Nimbus Labs runs a multi-tenant SaaS on AWS (eu-west-1 primary, us-east-1 DR):
- **api-gateway** — REST API v2 (Go), fronts all public traffic. See ADR-014.
- **core** — domain services (Go), talk gRPC internally (ADR-009).
- **ingest** — event pipeline on Kafka; consumers write to ClickHouse.
- **web** — customer dashboard (React + TypeScript).

## Data stores
- PostgreSQL (Aurora) for transactional data; one schema per tenant tier.
- ClickHouse for analytics; 90-day hot retention, S3 for cold.
- Redis for sessions and rate-limit counters.

## Deployment
- Every merge to `main` deploys to staging automatically; production deploys are gated by a manual approval in GitHub Actions and happen **Tuesday–Thursday only** (decided after the Feb 2026 Friday-deploy incident, see the incident runbook).

## On-call
PagerDuty rotation of 6 engineers, one-week shifts. Sev1 response SLA: 15 minutes.
