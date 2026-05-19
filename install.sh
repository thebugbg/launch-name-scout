#!/usr/bin/env bash
set -euo pipefail

VERSION="0.1.0"
COMMAND_NAME="launch-name-scout"
INSTALLER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

say() {
  printf '%s\n' "$*"
}

backup_if_exists() {
  local path="$1"
  if [ -e "$path" ]; then
    local backup="${path}.backup.$(date +%Y%m%d%H%M%S)"
    mv "$path" "$backup"
    say "Existing file moved to: $backup"
  fi
}

write_domain_scout() {
  local target="$1"
  if [ -f "${INSTALLER_DIR}/scripts/domain_scout.py" ]; then
    cp "${INSTALLER_DIR}/scripts/domain_scout.py" "$target"
    chmod +x "$target"
    return
  fi
  cat > "$target" <<'PY'
#!/usr/bin/env python3
"""Check candidate product-name domains through RDAP.

RDAP "not found" is a useful availability signal, but registrars remain the
source of truth for premium, reserved, restricted, or temporarily blocked names.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import socket
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from typing import Iterable, List, Optional, Tuple


DEFAULT_TLDS = ("com", "io", "app", "dev", "ai", "co", "net", "org")

BG_TRANSLIT = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "е": "e",
    "ж": "zh",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "h",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "sht",
    "ъ": "a",
    "ь": "y",
    "ю": "yu",
    "я": "ya",
}


@dataclass(frozen=True)
class DomainResult:
    name: str
    slug: str
    domain: str
    status: str
    rdap_url: str
    registrar: Optional[str] = None
    expires: Optional[str] = None
    rdap_status: Optional[List[str]] = None
    note: Optional[str] = None


def transliterate(text: str) -> str:
    return "".join(BG_TRANSLIT.get(ch, BG_TRANSLIT.get(ch.lower(), ch)) for ch in text)


def slug_variants(name: str) -> List[str]:
    base = transliterate(name)
    base = base.replace("&", " and ").replace("+", " plus ")
    base = unicodedata.normalize("NFKD", base)
    base = base.encode("ascii", "ignore").decode("ascii")
    base = base.lower()
    hyphenated = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    hyphenated = re.sub(r"-{2,}", "-", hyphenated)
    compact = hyphenated.replace("-", "")

    variants: List[str] = []
    for candidate in (compact, hyphenated):
        if candidate and candidate not in variants and len(candidate) <= 63:
            variants.append(candidate)
    return variants


def parse_tlds(raw: str) -> List[str]:
    tlds = []
    for item in raw.split(","):
        tld = item.strip().lower().lstrip(".")
        if tld and re.fullmatch(r"[a-z0-9-]{2,63}", tld):
            tlds.append(tld)
    return list(dict.fromkeys(tlds))


def rdap_lookup(name: str, slug: str, domain: str, timeout: float) -> DomainResult:
    rdap_url = f"https://rdap.org/domain/{urllib.parse.quote(domain)}"
    request = urllib.request.Request(
        rdap_url,
        headers={
            "Accept": "application/rdap+json, application/json",
            "User-Agent": "launch-name-scout/0.1",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return DomainResult(
                name=name,
                slug=slug,
                domain=domain,
                status="likely_available",
                rdap_url=rdap_url,
                note="RDAP returned not found; verify at registrar before purchase.",
            )
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            rdap_url=rdap_url,
            note=f"RDAP HTTP {exc.code}: {exc.reason}",
        )
    except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            rdap_url=rdap_url,
            note=f"RDAP lookup failed: {exc}",
        )
    except json.JSONDecodeError as exc:
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            rdap_url=rdap_url,
            note=f"RDAP returned invalid JSON: {exc}",
        )

    registrar = None
    for entity in payload.get("entities", []):
        roles = entity.get("roles", [])
        if "registrar" in roles:
            vcard = entity.get("vcardArray", [])
            if len(vcard) > 1:
                for entry in vcard[1]:
                    if entry and entry[0] == "fn":
                        registrar = entry[3]
                        break
        if registrar:
            break

    expires = None
    for event in payload.get("events", []):
        if event.get("eventAction") in {"expiration", "expires"}:
            expires = event.get("eventDate")
            break

    return DomainResult(
        name=name,
        slug=slug,
        domain=domain,
        status="registered",
        rdap_url=rdap_url,
        registrar=registrar,
        expires=expires,
        rdap_status=payload.get("status"),
    )


def candidate_domains(names: Iterable[str], tlds: Iterable[str]) -> List[Tuple[str, str, str]]:
    candidates = []
    seen = set()
    for name in names:
        cleaned = name.strip()
        if not cleaned:
            continue
        for slug in slug_variants(cleaned):
            for tld in tlds:
                domain = f"{slug}.{tld}"
                if domain not in seen:
                    candidates.append((cleaned, slug, domain))
                    seen.add(domain)
    return candidates


def read_names(args: argparse.Namespace) -> List[str]:
    names: List[str] = list(args.names or [])
    if args.names_file:
        with open(args.names_file, "r", encoding="utf-8") as handle:
            names.extend(line.strip() for line in handle if line.strip())
    return names


def print_table(results: List[DomainResult]) -> None:
    widths = {
        "domain": max([len("domain"), *(len(result.domain) for result in results)]),
        "status": max([len("status"), *(len(result.status) for result in results)]),
    }
    print(f"{'domain'.ljust(widths['domain'])}  {'status'.ljust(widths['status'])}  note")
    print(f"{'-' * widths['domain']}  {'-' * widths['status']}  {'-' * 40}")
    for result in results:
        note = result.note or result.registrar or ""
        print(f"{result.domain.ljust(widths['domain'])}  {result.status.ljust(widths['status'])}  {note}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check candidate domains through RDAP.")
    parser.add_argument("--names", nargs="*", help="Product or company names to check.")
    parser.add_argument("--names-file", help="Plain-text file with one name per line.")
    parser.add_argument(
        "--tlds",
        default=",".join(DEFAULT_TLDS),
        help="Comma-separated TLDs, for example: com,io,app,dev,ai,co",
    )
    parser.add_argument("--timeout", type=float, default=8.0, help="RDAP request timeout in seconds.")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent RDAP lookups.")
    parser.add_argument("--candidates-only", action="store_true", help="Generate domains without RDAP lookups.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output. This is the default.")
    parser.add_argument("--table", action="store_true", help="Print a compact table instead of JSON.")
    args = parser.parse_args()

    names = read_names(args)
    if not names:
        parser.error("Provide at least one name with --names or --names-file.")

    tlds = parse_tlds(args.tlds)
    if not tlds:
        parser.error("Provide at least one valid TLD.")

    candidates = candidate_domains(names, tlds)
    if args.candidates_only:
        results = [
            DomainResult(name=name, slug=slug, domain=domain, status="candidate", rdap_url="")
            for name, slug, domain in candidates
        ]
        if args.table:
            print_table(results)
        else:
            print(json.dumps({"results": [asdict(result) for result in results]}, indent=2, ensure_ascii=False))
        return 0

    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = [
            executor.submit(rdap_lookup, name, slug, domain, args.timeout)
            for name, slug, domain in candidates
        ]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]

    results.sort(key=lambda result: (result.name.lower(), result.slug, result.domain))

    if args.table:
        print_table(results)
    else:
        print(
            json.dumps(
                {
                    "checked_at_unix": int(started),
                    "caveat": "RDAP not-found means likely available; verify price and purchasability with a registrar.",
                    "results": [asdict(result) for result in results],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
PY
  chmod +x "$target"
}

write_launch_costs() {
  local target="$1"
  if [ -f "${INSTALLER_DIR}/references/launch-costs.md" ]; then
    cp "${INSTALLER_DIR}/references/launch-costs.md" "$target"
    return
  fi
  cat > "$target" <<'MD'
# Launch Cost Research

Use this reference when a user asks for price checks, hosting options, or the full cost of turning a shortlisted name into a launchable web presence.

## Domain Costs

Check live registrar pages or APIs. Capture first-year registration, renewal price, transfer and redemption fees, premium status, WHOIS/privacy, VAT/tax, DNSSEC, email forwarding, and registry restrictions.

Prefer presenting domains as a 1-year and 3-year cost range because promotional first-year prices can mislead users.

## Hosting Costs

Choose hosting category from the product shape:

- static marketing site: static hosting/CDN
- frontend app: static hosting plus serverless functions
- full-stack SaaS: app hosting plus database, object storage, transactional email, observability, backups
- AI product: app hosting plus inference/API usage, vector database or search, rate limiting, logs
- marketplace/community: auth, database, file uploads, moderation, email, abuse controls

Compare free-tier fit, monthly paid floor, scaling costs, build minutes, bandwidth, storage, seat limits, regions, logs, backups, and support.

## Operational Add-ons

Include business email, transactional email, analytics, error monitoring, uptime monitoring, CDN/image optimization, SSL, privacy policy, terms, trademark search or filing, and brand design assets when relevant.

## Recommendation Heuristics

Prefer the option that balances memorability, trust, renewal cost, and risk. A cheap domain is not cheaper if it causes spelling confusion, trademark exposure, or awkward branding.
MD
}

write_naming_evaluation() {
  local target="$1"
  if [ -f "${INSTALLER_DIR}/references/naming-evaluation.md" ]; then
    cp "${INSTALLER_DIR}/references/naming-evaluation.md" "$target"
    return
  fi
  cat > "$target" <<'MD'
# Naming Evaluation

Use this reference for structured naming work: 50 generated candidates, visible filtering, point-based validation, and a final checked shortlist of 10 names.

## Process

1. Context snapshot: summarize product, audience, market, geography, tone, constraints, competitors, and launch horizon.
2. Generate 50 names across descriptive, coined, compound, metaphorical, short functional, local-language, and future-category routes.
3. First filter: remove weak names and summarize counts/reasons.
4. Score 15-25 names on a 100-point scale.
5. Check at least the final 10 names when tools/network allow.
6. Return best practical pick, safest pick, boldest pick, and late rejects.

## 100-Point Rubric

- Marketing and brand fit: 30
- Technical and product fit: 20
- Domain and logistics fit: 20
- Legal and collision risk: 20
- Strategic fit: 10

Keep unverified signals conservative. Penalize obvious trademark collisions, unusable domain paths, spelling friction, misleading category signals, poor international meaning, and premium-only domains.
MD
}

write_domain_apis() {
  local target="$1"
  if [ -f "${INSTALLER_DIR}/references/domain-apis.md" ]; then
    cp "${INSTALLER_DIR}/references/domain-apis.md" "$target"
    return
  fi
  cat > "$target" <<'MD'
# Domain Availability APIs

Prefer live registrar API checks for finalist domains. Use RDAP only when API credentials are unavailable.

For Cloudflare Registrar API, set:

```bash
export CLOUDFLARE_ACCOUNT_ID="..."
export CLOUDFLARE_API_TOKEN="..."
```

Then run:

```bash
python3 .claude/scripts/domain_scout.py --provider cloudflare --names "Name One" --tlds com,io,app --table
```

Never present a domain as secured until it is registered.
MD
}

write_mcp_next_step() {
  local target="$1"
  cat > "$target" <<'MD'
# MCP Next Step

Start with the slash command when the workflow is mostly prompting, research, and local scripts.

Build an MCP server when the workflow needs live integrations:

- registrar API domain lookup
- premium price lookup
- cart creation or purchase handoff
- hosting account/project provisioning
- social handle availability checks
- trademark database APIs
- persistent domain watchlists
- alerts when a domain status changes

Useful future MCP tools:

- `brainstorm_names(context, constraints)`
- `check_domains(names, tlds)`
- `price_domains(domains, registrars)`
- `compare_hosting(product_shape, expected_usage)`
- `check_launch_risks(name, markets, platforms)`
- `create_watchlist(domains, cadence)`
MD
}

write_command() {
  local target="$1"
  local script_cmd="$2"
  local docs_hint="$3"
  local eval_hint="$4"
  local api_hint="$5"
  local allowed_bash="$6"

  cat > "$target" <<MD
---
description: Generate, score, validate, and check launch names, domains, and costs
allowed-tools: Read, Glob, Grep, LS, Bash(${allowed_bash}:*), WebSearch, WebFetch
---

# Launch Name Scout

Use this command to turn a rough product, app, SaaS, platform, company idea, or current codebase into a scored launch-name shortlist.

User request:

\`\`\`
\$ARGUMENTS
\`\`\`

## Workflow

1. Extract context from the request: product category, audience, market, tone, language, geography, competitors, must-have words, forbidden words, and launch horizon. If the request mentions "this project", "current app", "this repo", or gives sparse context, inspect the current project first:
   - \`README*\`, \`CLAUDE.md\`, \`package.json\`, \`pyproject.toml\`, \`Cargo.toml\`, \`composer.json\`, \`Gemfile\`, \`go.mod\`, or similar manifest files
   - \`docs/\`, \`app/\`, \`src/\`, \`pages/\`, \`components/\`, \`routes/\`, and obvious product/spec files
   - existing product names, domain mentions, competitors, user-facing copy, and feature descriptions
   Do not read secrets. If context is still thin, make explicit assumptions.
2. Generate 50 names across varied routes: descriptive, coined, abstract, compound, metaphorical, short functional, local-language, and future-category when relevant.
3. Show the filtering sequence from 50 names to a smaller working set. Summarize removals by reason: weak positioning, weak user promise, generic wording, spelling friction, pronunciation risk, likely collision, poor domain shape, narrow future fit, or logistics risk.
4. Score the stronger candidates with category-level 0-100 scores. Include marketing, user appeal, Google/search forecast, technical/product fit, domain/logistics, legal/collision risk, and strategic fit. Compute \`total_points\`, \`average_score\`, \`adjusted_average_score\` when penalties apply, and \`confidence\`. When available, read the naming-evaluation reference at \`${eval_hint}\`.
5. Shortlist 15-20 names and generate domain candidates. Default TLDs: .com, .io, .app, .dev, .ai, .co, .net, plus local TLDs when relevant.
6. If the helper script exists, run it for a live domain availability pass:

\`\`\`bash
python3 ${script_cmd} --provider auto --names "Name One" "Name Two" --tlds com,io,app,dev,ai,co --table
\`\`\`

Use \`--provider cloudflare\` when \`CLOUDFLARE_ACCOUNT_ID\` and \`CLOUDFLARE_API_TOKEN\` are configured for live Cloudflare Registrar checks with pricing. Use \`--provider rdap\` as fallback and \`--candidates-only\` when network access is unavailable. Read the domain API reference at \`${api_hint}\` when API-backed checking matters.

7. Treat RDAP results conservatively:
   - \`registered\`: usually unavailable without aftermarket purchase
   - \`likely_available\`: RDAP returned not found; verify at a registrar before purchase
   - \`unknown\`: network, registry, rate limit, or RDAP behavior prevented a reliable result
8. For price checks, use current web research. Domain and hosting prices change often, and first-year promos can hide renewal costs. Compare first-year registration, renewal, premium flags, privacy/WHOIS, VAT/tax, transfer costs, hosting monthly cost, storage, bandwidth, build minutes, SSL/CDN, backups, logs, and support.
9. When useful, read the launch-cost reference at \`${docs_hint}\`.
10. Check launch-readiness signals when relevant: exact and near-match web results, trademark databases, social handles, app store names, package manager names, email deliverability, typo risk, international meaning, and pronunciation.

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
MD
}

install_to_base() {
  local base="$1"
  local scope="$2"

  local commands_dir scripts_dir docs_dir command_file script_file costs_file eval_file api_file mcp_file script_cmd docs_hint eval_hint api_hint allowed_bash
  commands_dir="${base}/commands"
  scripts_dir="${base}/scripts"
  docs_dir="${base}/docs"
  command_file="${commands_dir}/${COMMAND_NAME}.md"
  script_file="${scripts_dir}/domain_scout.py"
  costs_file="${docs_dir}/launch-costs.md"
  eval_file="${docs_dir}/naming-evaluation.md"
  api_file="${docs_dir}/domain-apis.md"
  mcp_file="${docs_dir}/mcp-next-step.md"

  mkdir -p "$commands_dir" "$scripts_dir" "$docs_dir"
  backup_if_exists "$command_file"
  backup_if_exists "$script_file"
  backup_if_exists "$costs_file"
  backup_if_exists "$eval_file"
  backup_if_exists "$api_file"
  backup_if_exists "$mcp_file"

  write_domain_scout "$script_file"
  write_launch_costs "$costs_file"
  write_naming_evaluation "$eval_file"
  write_domain_apis "$api_file"
  write_mcp_next_step "$mcp_file"

  if [ "$scope" = "global" ]; then
    script_cmd="$script_file"
    docs_hint="$costs_file"
    eval_hint="$eval_file"
    api_hint="$api_file"
    allowed_bash="python3 ${script_file}"
  else
    script_cmd=".claude/scripts/domain_scout.py"
    docs_hint=".claude/docs/launch-costs.md"
    eval_hint=".claude/docs/naming-evaluation.md"
    api_hint=".claude/docs/domain-apis.md"
    allowed_bash="python3 .claude/scripts/domain_scout.py"
  fi

  write_command "$command_file" "$script_cmd" "$docs_hint" "$eval_hint" "$api_hint" "$allowed_bash"

  say ""
  say "Installed Launch Name Scout ${VERSION}"
  say "Command file: $command_file"
  say "Helper script: $script_file"
  say ""
  say "Open Claude Code and run:"
  say "  /launch-name-scout idea for an AI platform that ..."
}

choose_install() {
  say "Launch Name Scout installer for Claude Code"
  say ""
  say "Choose install type:"
  say "  1) Project install in the current folder (recommended)"
  say "     Works only here and can be committed/shared with this project."
  say "  2) Global install for this user"
  say "     Available in all Claude Code projects via ~/.claude."
  say "  3) Project install into another folder"
  say "  q) Quit"
  say ""
  printf "Selection [1]: "
  read -r choice
  choice="${choice:-1}"

  case "$choice" in
    1)
      install_to_base "${PWD}/.claude" "project"
      ;;
    2)
      install_to_base "${HOME}/.claude" "global"
      ;;
    3)
      printf "Project path: "
      read -r project_path
      if [ -z "$project_path" ]; then
        say "No path provided. Exiting."
        exit 1
      fi
      mkdir -p "$project_path"
      install_to_base "${project_path}/.claude" "project"
      ;;
    q|Q)
      say "No changes made."
      ;;
    *)
      say "Unknown choice: $choice"
      exit 1
      ;;
  esac
}

if ! command -v python3 >/dev/null 2>&1; then
  say "python3 was not found. Install Python 3 before using the domain helper."
  say "The Claude Code command can still be installed."
  say ""
fi

if ! command -v claude >/dev/null 2>&1; then
  say "Claude Code was not found on PATH. That is okay for installation,"
  say "but install Claude Code before trying /launch-name-scout."
  say ""
fi

choose_install
