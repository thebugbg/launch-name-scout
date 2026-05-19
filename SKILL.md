---
name: launch-name-scout
description: Brainstorm product, company, app, SaaS, project, or platform names from a concept; shortlist brandable names; check candidate domain availability; research live domain and hosting prices; compare registrar, social handle, trademark, package-name, and launch-readiness risks. Use when Codex is asked to name a new idea, find an available domain, estimate naming/hosting costs, or prepare early launch identity options.
---

# Launch Name Scout

## Overview

Use this skill to turn a rough product idea into a practical launch-name shortlist with domain, cost, and risk signals. Treat naming as both creative and operational: a good answer should include memorable names, domain candidates, current availability checks, price caveats, and next actions.

## Workflow

1. Extract the idea context: audience, category, tone, geography, language constraints, competitors, must-have words, forbidden words, and launch horizon. When the user asks to name "this project", "this app", "this repo", "the current project", or provides sparse context, inspect the current workspace first:
   - read `README*`, `CLAUDE.md`, `AGENTS.md`, `package.json`, `pyproject.toml`, `Cargo.toml`, `composer.json`, `Gemfile`, `go.mod`, or similar manifest files
   - inspect `docs/`, `app/`, `src/`, `pages/`, `components/`, `routes/`, and obvious product/spec files
   - look for existing product names, user-facing copy, domain mentions, target users, competitors, and feature descriptions
   - do not read secrets or private credential files
   If context remains sparse, make reasonable assumptions and label them.
2. Generate 20-40 name ideas across distinct naming routes:
   - descriptive
   - coined or abstract
   - compound
   - metaphorical
   - short functional
   - local or language-specific, when relevant
3. Filter aggressively before domain checks. Prefer names that are easy to say, spell, remember, and search. Avoid names with obvious trademark collisions, awkward pronunciation, unclear meaning, or negative connotations in the target market.
4. Build domain candidates from the strongest 8-15 names. Include the primary TLDs for the market and category; default to `.com`, `.io`, `.app`, `.dev`, `.ai`, `.co`, `.net`, and local TLDs when relevant.
5. Use `scripts/domain_scout.py` for a first RDAP availability pass when network access is available. RDAP `not found` means likely available, not guaranteed purchasable; premium, reserved, registry-blocked, and recently changed domains require registrar confirmation.
6. Research current prices from live registrar or hosting pages when the user asks for cost estimates. Do not rely on stale memorized pricing. Compare first-year price, renewal price, transfer price, WHOIS/privacy cost, VAT/tax, premium pricing, and promo lock-in.
7. Check launch-readiness signals:
   - exact-match and near-match web search results
   - trademark databases for target jurisdictions
   - social handles on the user's priority platforms
   - app store and package manager names, when relevant
   - email deliverability and typo risk
   - pronunciation, spelling, and international meaning
8. Return a ranked shortlist with evidence. Make recommendations decisive, but mark uncertainty.

## Domain Checks

Run the helper from the skill folder:

```bash
python3 scripts/domain_scout.py --names "Acme Flow" "Northstar Labs" --tlds com,io,app,dev,ai,co --json
```

Use `--names-file` for larger lists. The script emits JSON by default and supports `--table` for quick human review. Use `--candidates-only` to generate domain candidates without network access.

Interpret results conservatively:

- `registered`: RDAP found a record; usually unavailable without aftermarket purchase.
- `likely_available`: RDAP returned not found; verify with a registrar before presenting as buyable.
- `unknown`: RDAP, network, rate limit, or registry behavior prevented a reliable answer.

If live browsing or network access is unavailable, produce a domain candidate matrix and tell the user which checks remain unverified.

## Cost Research

Use live sources for current price checks. Domain and hosting pricing changes frequently, and promos often hide renewal costs.

When comparing options, capture:

- domain first-year registration
- renewal price
- premium-domain flag
- WHOIS/privacy inclusion
- DNS/email forwarding inclusion
- hosting plan monthly and annual cost
- bandwidth, storage, build minutes, seats, and overage limits
- SSL, CDN, backups, logs, staging, and analytics inclusion
- VAT/tax or local invoicing needs

For detailed launch-cost categories, read `references/launch-costs.md`.

## Output Shape

For brainstorming only, return:

- naming strategy summary
- grouped name ideas
- top 5-10 shortlist with rationale

For domain and launch checks, return:

- ranked shortlist table: name, primary domain, availability signal, estimated price, pros, risks
- runner-up domains and fallback TLDs
- checks performed and sources used
- checks still needed
- recommendation: best practical pick, safest pick, boldest pick

Avoid presenting a domain as secured until the user actually registers it.

## MCP Escalation

Keep this as a skill when the task is research, brainstorming, or checklist-driven. Build an MCP server if users need direct transactional integrations such as registrar API lookup, cart creation, purchase flows, hosting account provisioning, social handle checks, or persistent monitoring alerts.
