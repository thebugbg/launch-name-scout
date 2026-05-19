---
name: launch-name-scout
description: Brainstorm and validate product, company, app, SaaS, project, or platform names from a concept or current codebase; generate 50 candidates; score names with category-level 0-100 scores, total points, average score, confidence, Google/search forecast, user appeal, technical fit, domain/logistics, legal risk, and strategy; shortlist 10 checked names; verify candidate domains through live registrar APIs such as Cloudflare when credentials exist, with RDAP fallback. Use when Codex is asked to name a new idea, name the current project, find an available domain, estimate naming/hosting costs, or prepare early launch identity options.
---

# Launch Name Scout

## Overview

Use this skill to turn a rough product idea or current codebase into a practical launch-name shortlist with domain, cost, score, and risk signals. Treat naming as both creative and operational: a good answer should show the process, generate broad options, score them consistently, check the best candidates, and end with 10 usable names.

## Workflow

1. Extract the idea context: audience, category, tone, geography, language constraints, competitors, must-have words, forbidden words, and launch horizon. When the user asks to name "this project", "this app", "this repo", "the current project", or provides sparse context, inspect the current workspace first:
   - read `README*`, `CLAUDE.md`, `AGENTS.md`, `package.json`, `pyproject.toml`, `Cargo.toml`, `composer.json`, `Gemfile`, `go.mod`, or similar manifest files
   - inspect `docs/`, `app/`, `src/`, `pages/`, `components/`, `routes/`, and obvious product/spec files
   - look for existing product names, user-facing copy, domain mentions, target users, competitors, and feature descriptions
   - do not read secrets or private credential files
   If context remains sparse, make reasonable assumptions and label them.
2. Generate 50 name ideas unless the user asks for a different count. Use distinct naming routes:
   - descriptive
   - coined or abstract
   - compound
   - metaphorical
   - short functional
   - local or language-specific, when relevant
3. Show the filtering sequence. Summarize how the list moved from 50 candidates to a smaller working set, including removal reasons such as pronunciation risk, weak positioning, obvious collision, spelling friction, domain weakness, narrow future fit, or logistics risk.
4. Score the stronger candidates using `references/naming-evaluation.md`. Each category gets its own 0-100 score. Compute both `total_points` and `average_score`; rank primarily by average, then apply any explicit penalties as `adjusted_average_score`.
5. Build domain candidates from the strongest 15-20 names. Include the primary TLDs for the market and category; default to `.com`, `.io`, `.app`, `.dev`, `.ai`, `.co`, `.net`, and local TLDs when relevant.
6. Use `scripts/domain_scout.py` for domain checks. Prefer `--provider cloudflare` when Cloudflare Registrar API credentials are available because it can return live registrability and pricing for supported TLDs. Use `--provider rdap` as a neutral fallback. Read `references/domain-apis.md` when API-backed checking matters.
7. Research current prices from live registrar or hosting pages when the user asks for cost estimates. Do not rely on stale memorized pricing. Compare first-year price, renewal price, transfer price, WHOIS/privacy cost, VAT/tax, premium pricing, and promo lock-in.
8. Check launch-readiness signals:
   - exact-match and near-match web search results
   - trademark databases for target jurisdictions
   - social handles on the user's priority platforms
   - app store and package manager names, when relevant
   - email deliverability and typo risk
   - pronunciation, spelling, and international meaning
9. Return a final list of 10 checked names with evidence. Make recommendations decisive, but mark uncertainty.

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

## Scoring

For structured naming work, read `references/naming-evaluation.md`. Use it whenever the user asks for a "process", "validation", "точкова система", "оценка", "50 имена", "Google търсения", "коe ще спечели", or final checked shortlist.

Keep the score useful, not falsely precise. If a signal is unverified, mark it as unverified, lower confidence, and avoid awarding full points for it.

## Output Shape

For brainstorming only, return:

- naming strategy summary
- grouped name ideas
- top 5-10 shortlist with rationale

For structured validation, return:

- process log: context inspected, assumptions, 50-name generation routes, first filter, scoring pass, domain check pass
- score summary: top 15-20 before checks with score and main reason
- scoring table: category scores, total points, average score, adjusted average when penalties apply, and confidence
- final checked shortlist table: 10 names, average score, total points, primary domain, availability signal, estimated price when checked, Google/search forecast, user-facing angle, logistics/legal risk, recommendation
- runner-up domains, fallback TLDs, and near-misses
- checks performed and sources used
- checks still needed
- recommendation: best practical pick, safest pick, boldest pick

Avoid presenting a domain as secured until the user actually registers it.

## MCP Escalation

Keep this as a skill when the task is research, brainstorming, or checklist-driven. Build an MCP server if users need direct transactional integrations such as registrar API lookup, cart creation, purchase flows, hosting account provisioning, social handle checks, or persistent monitoring alerts.
