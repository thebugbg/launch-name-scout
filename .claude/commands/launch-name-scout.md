---
description: Generate, score, validate, and check launch names, domains, and costs
allowed-tools: Read, Glob, Grep, LS, Bash(python3 .claude/scripts/domain_scout.py:*), WebSearch, WebFetch
---

# Launch Name Scout

Use this command to turn a rough product, app, SaaS, platform, company idea, or current codebase into a scored launch-name shortlist.

User request:

```
$ARGUMENTS
```

## Workflow

1. Extract context from the request: product category, audience, market, tone, language, geography, competitors, must-have words, forbidden words, and launch horizon. If the request mentions "this project", "current app", "this repo", or gives sparse context, inspect the current project first:
   - `README*`, `CLAUDE.md`, `package.json`, `pyproject.toml`, `Cargo.toml`, `composer.json`, `Gemfile`, `go.mod`, or similar manifest files
   - `docs/`, `app/`, `src/`, `pages/`, `components/`, `routes/`, and obvious product/spec files
   - existing product names, domain mentions, competitors, user-facing copy, and feature descriptions
   Do not read secrets. If context is still thin, make explicit assumptions.
2. Generate 50 names across varied routes:
   - descriptive
   - coined or abstract
   - compound
   - metaphorical
   - short functional
   - local-language or market-specific, when relevant
3. Show the filtering sequence from 50 names to a smaller working set. Summarize removals by reason: weak positioning, weak user promise, generic wording, spelling friction, pronunciation risk, likely collision, poor domain shape, narrow future fit, or logistics risk.
4. Score the stronger candidates with category-level 0-100 scores. Include marketing, user appeal, Google/search forecast, technical/product fit, domain/logistics, legal/collision risk, and strategic fit. Compute `total_points`, `average_score`, `adjusted_average_score` when penalties apply, and `confidence`. When available, read `.claude/docs/naming-evaluation.md` for the formula.
5. Shortlist 15-20 names and generate domain candidates. Default TLDs: `.com`, `.io`, `.app`, `.dev`, `.ai`, `.co`, `.net`, plus local TLDs when relevant.
6. If `.claude/scripts/domain_scout.py` exists, run it from the project root for an RDAP availability pass:

```bash
python3 .claude/scripts/domain_scout.py --provider auto --names "Name One" "Name Two" --tlds com,io,app,dev,ai,co --table
```

Use `--provider cloudflare` when `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` are configured for live Cloudflare Registrar checks with pricing. Use `--provider rdap` as fallback and `--candidates-only` when network access is unavailable. Read `.claude/docs/domain-apis.md` when API-backed checking matters.

7. Treat RDAP results conservatively:
   - `registered`: usually unavailable without aftermarket purchase
   - `likely_available`: RDAP returned not found; verify at a registrar before purchase
   - `unknown`: network, registry, rate limit, or RDAP behavior prevented a reliable result
8. For price checks, use current web research. Domain and hosting prices change often, and first-year promos can hide renewal costs. Compare first-year registration, renewal, premium flags, privacy/WHOIS, VAT/tax, transfer costs, hosting monthly cost, storage, bandwidth, build minutes, SSL/CDN, backups, logs, and support.
9. Check launch-readiness signals when relevant:
   - exact and near-match web results
   - trademark databases for target jurisdictions
   - social handles
   - app store names
   - package manager names
   - email deliverability and typo risk
   - international meaning and pronunciation

## Output

Return:

- process log: context inspected, assumptions, 50-name generation routes, first filter, scoring pass, domain check pass
- grouped name ideas and filter summary
- scoring table with category scores, total points, average score, adjusted average, and confidence
- top scoring set before domain checks
- final checked shortlist table with 10 names: rank, name, average score, total points, primary domain, availability signal, price signal, Google/search forecast, user-facing angle, logistics/legal risk, recommendation
- fallback domains and TLDs
- late rejected names and why they lost
- checks performed and sources used
- checks still needed
- recommendation: best practical pick, safest pick, boldest pick

Never say a domain is secured until the user registers it.
