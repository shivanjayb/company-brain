---
title: API Design Decision Record — REST vs GraphQL
department: Engineering
updated: 2026-03-12
---
# ADR-014: Public API uses REST, not GraphQL

**Status:** Accepted — **Decided on March 10, 2026** by the API working group (Mei Chen — CTO, Aleks Novak — Staff Engineer, Sofia Reyes — Platform Lead).

## Decision
The Nimbus Labs public API v2 is a **resource-oriented REST API with cursor pagination**, served under `api.nimbuslabs.io/v2`. GraphQL will not be offered publicly.

## Why
1. Our top 20 enterprise customers integrate via generated SDKs; OpenAPI tooling for REST is far more mature than GraphQL codegen for our target languages (Java, C#).
2. Per-field authorization in GraphQL added an estimated 6 weeks to the security review.
3. Rate limiting and caching are simpler at the resource level: CDN caching cut p95 latency by 41% in the prototype.

## Rejected alternatives
- **GraphQL gateway** — rejected for security-review cost and cache complexity.
- **gRPC-only** — rejected because 60% of customers are on platforms without first-class gRPC support.

## Consequences
- All new public endpoints go through the OpenAPI spec review in the platform repo.
- Internal service-to-service traffic may still use gRPC (see ADR-009).
- Revisit this decision if more than 25% of customer feature requests ask for flexible field selection.
