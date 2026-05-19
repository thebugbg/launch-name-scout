---
description: Brainstorm launch names, check domains, and estimate naming/hosting costs
allowed-tools: Bash(python3 .claude/scripts/domain_scout.py:*), WebSearch, WebFetch
---

# Launch Name Scout

Use this command to turn a rough product, app, SaaS, platform, or company idea into a practical launch-name shortlist.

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
2. Brainstorm 20-40 names across varied routes:
   - descriptive
   - coined or abstract
   - compound
   - metaphorical
   - short functional
   - local-language or market-specific, when relevant
3. Filter before domain checks. Prefer names that are easy to say, spell, remember, and search. Remove options with obvious trademark, pronunciation, spelling, or negative-meaning risk.
4. Shortlist 8-15 names and generate domain candidates. Default TLDs: `.com`, `.io`, `.app`, `.dev`, `.ai`, `.co`, `.net`, plus local TLDs when relevant.
5. If `.claude/scripts/domain_scout.py` exists, run it from the project root for an RDAP availability pass:

```bash
python3 .claude/scripts/domain_scout.py --names "Name One" "Name Two" --tlds com,io,app,dev,ai,co --table
```

Use `--candidates-only` when network access is unavailable.

6. Treat RDAP results conservatively:
   - `registered`: usually unavailable without aftermarket purchase
   - `likely_available`: RDAP returned not found; verify at a registrar before purchase
   - `unknown`: network, registry, rate limit, or RDAP behavior prevented a reliable result
7. For price checks, use current web research. Domain and hosting prices change often, and first-year promos can hide renewal costs. Compare first-year registration, renewal, premium flags, privacy/WHOIS, VAT/tax, transfer costs, hosting monthly cost, storage, bandwidth, build minutes, SSL/CDN, backups, logs, and support.
8. Check launch-readiness signals when relevant:
   - exact and near-match web results
   - trademark databases for target jurisdictions
   - social handles
   - app store names
   - package manager names
   - email deliverability and typo risk
   - international meaning and pronunciation

## Output

Return:

- naming strategy summary
- grouped name ideas
- ranked shortlist table: name, primary domain, availability signal, price signal, pros, risks
- fallback domains and TLDs
- checks performed and sources used
- checks still needed
- recommendation: best practical pick, safest pick, boldest pick

Never say a domain is secured until the user registers it.
