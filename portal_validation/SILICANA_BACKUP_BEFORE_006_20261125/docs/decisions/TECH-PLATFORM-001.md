# SILICANA — Founder Technology Decision TECH-PLATFORM-001
**Adopted:** 2026-11-14 (America/Los_Angeles)  
**Status:** FOUNDER-APPROVED TECHNICAL DIRECTION, not a deployed product or commercial authorization  
**Supersession:** Additive to `DR-PORTAL-001` and founder SDS decisions A–F; explicitly refines P0-001 persistence guidance. No engineering authority, model selection, or pricing is granted.

## Decision
Develop SILICANA as **one durable, portable, API-first, open-source-first customer-and-engineering platform**. The portal is the customer-facing operating surface of the eventual spec-to-GDS factory and uses the **existing canonical SDS v0.5** engine. No fork of SDS in the frontend, no fabricated or decorative engineering progress.

**Adopted engineering baseline:**
1. **Version control:** founder-controlled **private GitHub** repository for source, review, pinned releases, issue and milestone tracking; GitHub is *not* the runtime application database, engineering authority, or customer-facing SaaS backend. Preserve local mirror/export and verify repository access controls.
2. **Frontend:** **React + TypeScript**, browser consumes versioned SILICANA APIs. Static frontend hosting may use **Netlify** within free-plan constraints; keep deploy config portable, preserve existing silicana.ai domain management independently.
3. **Backend:** **Python + FastAPI** as a thin integration/application layer around preexisting `SDS_Core/src` implementations (`unified_sds`, `engineering`, `authority`, etc.). Reuse original validators and engineering digests without rewriting them.
4. **Persistence:** **PostgreSQL** is the portal data-system target from P0 implementation (local database for development); SQLite may remain a transient test fixture only. This refines the previous P0-001 contract's permissive SQLite/equivalent choice; no second domain schema. Database does **not** replace authoritative SDS snapshots, specialized repositories or immutable evidence references.
5. **AI gateway:** stable SILICANA-owned provider-neutral interface (model identity/version, tools/capabilities, structured result validation, provenance, evidence pins, metering, error/fallback). **Local inference first**, e.g. Ollama/open-weight model subject to license and benchmark. Cloud APIs later as adapters only, not a required dependency. Do not promise local AI quality.
6. **Default spending:** AI paid-provider calls **disabled**; monthly authorized cloud-AI budget **$0** for P0. No paid services, billable deployment, or credit card autofunding without separate explicit authorization. Local hardware/power, domain renewal, developer effort and legal advice are not zero-cost. Free tiers have limitations and may change.
7. **Identity and tenancy:** one local founder workspace for P0; schema has stable organization/project ownership, immutable actor/revision/evidence records. Do not claim production tenant isolation until tested and audited; before any private external beta enforce authentication, server-side authorization, rate limits, audit/security controls and tenant-isolation tests.
8. **Learning:** instrument qualified engineering events and non-proprietary product-usage signals separately, with retention/confidentiality permissions. Retrieval-based learning permitted only as advisory and with provenance; **no unapproved model training, customer-data pooling, or cross-tenant reuse**. Prove learning improves outcomes via held-out comparisons.
9. **Business:** design subscription/entitlement model now; do **not** build Stripe/billing/public signup during P0. Product and pricing hypotheses remain open. SDS Studio as standalone subscription is a hypothesis, high-value qualified design delivery remains strategic core.
10. **Deployment portability:** local containerized setup + documented environment, database migrations, source export and restore scripts, cloud-agnostic config. Do not embed secrets/client-only trust. GitHub or Netlify outage must not make source/history/engineering data irrecoverable.

## Strict permanent-asset test
Each new component must identify: (a) future factory role, (b) existing SDS integration, (c) evidence/acceptance criterion, (d) portability/replacement strategy, (e) maximum permitted cost and security boundary. Otherwise defer it.

## Non-decisions / authorization boundaries
- No production deployment, external customer access, paid subscriptions, public signups, GPU rental or cloud AI calls authorized.
- No particular cloud LLM is endorsed; benchmark before adoption. No assumption that ChatGPT subscription includes API usage.
- No incorporation type or clearance of employment/IP/contractor ownership determined. Independent counsel review is required before external IP-sharing and commercial activity.
- SW-1 research SDS remains EXPLORATION; SLC-002 gated write-back is research-only. E1-AB structural research candidate does not have independent semantic qualification, real generative μArch demonstration or founder-approved SL-001..007/OPT-A.
- No promise of zero *total* cost; the approved constraint is **zero new recurring hosted services and paid AI-API charges during internal P0**, subject to existing infrastructure and no separately approved spend.

## Status and amendments
Decision made for architecture and planning only. The execution plan `TECH-PLATFORM-001_EXECUTION_PLAN.md` supplies bounded release gates. Changes to stack, AI spending, commercial/customer access, canonical SDS authority or deployment model require a dated amendment and founder approval. Future checkpoints carry both `DR-PORTAL-001` and `TECH-PLATFORM-001`.
