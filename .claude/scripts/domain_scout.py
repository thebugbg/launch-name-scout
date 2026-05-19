#!/usr/bin/env python3
"""Check candidate product-name domains.

Default behavior uses RDAP because it needs no API key. When Cloudflare
Registrar credentials are available, use the Cloudflare API for live
registrability and pricing signals.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import socket
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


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
    provider: str
    lookup_url: str = ""
    registrar: Optional[str] = None
    expires: Optional[str] = None
    rdap_status: Optional[List[str]] = None
    reason: Optional[str] = None
    currency: Optional[str] = None
    registration_cost: Optional[str] = None
    renewal_cost: Optional[str] = None
    premium: Optional[bool] = None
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


def chunked(items: Sequence[Tuple[str, str, str]], size: int) -> Iterable[Sequence[Tuple[str, str, str]]]:
    for index in range(0, len(items), size):
        yield items[index : index + size]


def rdap_lookup(name: str, slug: str, domain: str, timeout: float) -> DomainResult:
    lookup_url = f"https://rdap.org/domain/{urllib.parse.quote(domain)}"
    request = urllib.request.Request(
        lookup_url,
        headers={
            "Accept": "application/rdap+json, application/json",
            "User-Agent": "launch-name-scout/0.2",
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
                provider="rdap",
                lookup_url=lookup_url,
                note="RDAP returned not found; verify price and purchasability with a registrar.",
            )
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            provider="rdap",
            lookup_url=lookup_url,
            note=f"RDAP HTTP {exc.code}: {exc.reason}",
        )
    except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            provider="rdap",
            lookup_url=lookup_url,
            note=f"RDAP lookup failed: {exc}",
        )
    except json.JSONDecodeError as exc:
        return DomainResult(
            name=name,
            slug=slug,
            domain=domain,
            status="unknown",
            provider="rdap",
            lookup_url=lookup_url,
            note=f"RDAP returned invalid JSON: {exc}",
        )

    registrar = None
    for entity in payload.get("entities", []):
        if "registrar" in entity.get("roles", []):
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
        provider="rdap",
        lookup_url=lookup_url,
        registrar=registrar,
        expires=expires,
        rdap_status=payload.get("status"),
    )


def run_rdap(candidates: Sequence[Tuple[str, str, str]], timeout: float, workers: int) -> List[DomainResult]:
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = [
            executor.submit(rdap_lookup, name, slug, domain, timeout)
            for name, slug, domain in candidates
        ]
        return [future.result() for future in concurrent.futures.as_completed(futures)]


def cloudflare_status(item: Dict[str, object]) -> Tuple[str, Optional[str]]:
    registrable = item.get("registrable")
    reason = item.get("reason")
    if registrable is True:
        return "available", None
    if reason == "domain_unavailable":
        return "registered", str(reason)
    if reason == "domain_premium":
        return "premium_unavailable", str(reason)
    if isinstance(reason, str):
        return "not_registrable", reason
    return "unknown", None


def cloudflare_lookup(
    candidates: Sequence[Tuple[str, str, str]],
    timeout: float,
    account_id: str,
    token: str,
) -> List[DomainResult]:
    lookup_url = f"https://api.cloudflare.com/client/v4/accounts/{urllib.parse.quote(account_id)}/registrar/domain-check"
    by_domain = {domain.lower(): (name, slug, domain) for name, slug, domain in candidates}
    results: Dict[str, DomainResult] = {}

    for batch in chunked(candidates, 20):
        domains = [domain for _, _, domain in batch]
        request = urllib.request.Request(
            lookup_url,
            data=json.dumps({"domains": domains}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "launch-name-scout/0.2",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8", "replace"))
        except (urllib.error.HTTPError, urllib.error.URLError, socket.timeout, TimeoutError) as exc:
            for name, slug, domain in batch:
                results[domain.lower()] = DomainResult(
                    name=name,
                    slug=slug,
                    domain=domain,
                    status="unknown",
                    provider="cloudflare",
                    lookup_url=lookup_url,
                    note=f"Cloudflare API lookup failed: {exc}",
                )
            continue
        except json.JSONDecodeError as exc:
            for name, slug, domain in batch:
                results[domain.lower()] = DomainResult(
                    name=name,
                    slug=slug,
                    domain=domain,
                    status="unknown",
                    provider="cloudflare",
                    lookup_url=lookup_url,
                    note=f"Cloudflare API returned invalid JSON: {exc}",
                )
            continue

        if not payload.get("success"):
            message = "; ".join(error.get("message", "unknown error") for error in payload.get("errors", []))
            for name, slug, domain in batch:
                results[domain.lower()] = DomainResult(
                    name=name,
                    slug=slug,
                    domain=domain,
                    status="unknown",
                    provider="cloudflare",
                    lookup_url=lookup_url,
                    note=f"Cloudflare API error: {message or 'unknown error'}",
                )
            continue

        for item in payload.get("result", {}).get("domains", []):
            domain = str(item.get("name", "")).lower()
            if domain not in by_domain:
                continue
            name, slug, original_domain = by_domain[domain]
            status, reason = cloudflare_status(item)
            pricing = item.get("pricing") if isinstance(item.get("pricing"), dict) else {}
            tier = item.get("tier")
            results[domain] = DomainResult(
                name=name,
                slug=slug,
                domain=original_domain,
                status=status,
                provider="cloudflare",
                lookup_url=lookup_url,
                reason=reason,
                currency=pricing.get("currency"),
                registration_cost=pricing.get("registration_cost"),
                renewal_cost=pricing.get("renewal_cost"),
                premium=(tier == "premium") if tier else None,
                note="Live Cloudflare Registrar check with pricing." if status == "available" else reason,
            )

        for name, slug, domain in batch:
            results.setdefault(
                domain.lower(),
                DomainResult(
                    name=name,
                    slug=slug,
                    domain=domain,
                    status="unknown",
                    provider="cloudflare",
                    lookup_url=lookup_url,
                    note="Cloudflare API did not return this domain; it may be malformed or unsupported.",
                ),
            )

    return list(results.values())


def print_table(results: List[DomainResult]) -> None:
    def price_text(result: DomainResult) -> str:
        if not result.registration_cost and not result.renewal_cost:
            return ""
        amount = f"{result.registration_cost or '?'} / {result.renewal_cost or '?'}"
        return f"{amount} {result.currency or ''}".strip()

    widths = {
        "domain": max([len("domain"), *(len(result.domain) for result in results)]),
        "status": max([len("status"), *(len(result.status) for result in results)]),
        "provider": max([len("provider"), *(len(result.provider) for result in results)]),
        "price": max([len("price"), *(len(price_text(result)) for result in results)]),
    }
    print(
        f"{'domain'.ljust(widths['domain'])}  "
        f"{'status'.ljust(widths['status'])}  "
        f"{'provider'.ljust(widths['provider'])}  "
        f"{'price'.ljust(widths['price'])}  note"
    )
    print(
        f"{'-' * widths['domain']}  "
        f"{'-' * widths['status']}  "
        f"{'-' * widths['provider']}  "
        f"{'-' * widths['price']}  "
        f"{'-' * 40}"
    )
    for result in results:
        price = price_text(result)
        note = result.note or result.reason or result.registrar or ""
        print(
            f"{result.domain.ljust(widths['domain'])}  "
            f"{result.status.ljust(widths['status'])}  "
            f"{result.provider.ljust(widths['provider'])}  "
            f"{price.ljust(widths['price'])}  "
            f"{note}"
        )


def resolve_provider(args: argparse.Namespace) -> str:
    if args.provider != "auto":
        return args.provider
    if (args.cloudflare_account_id or os.getenv("CLOUDFLARE_ACCOUNT_ID") or os.getenv("ACCOUNT_ID")) and (
        args.cloudflare_token or os.getenv("CLOUDFLARE_API_TOKEN")
    ):
        return "cloudflare"
    return "rdap"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check candidate domains through RDAP or registrar APIs.")
    parser.add_argument("--names", nargs="*", help="Product or company names to check.")
    parser.add_argument("--names-file", help="Plain-text file with one name per line.")
    parser.add_argument(
        "--tlds",
        default=",".join(DEFAULT_TLDS),
        help="Comma-separated TLDs, for example: com,io,app,dev,ai,co",
    )
    parser.add_argument("--provider", choices=("auto", "rdap", "cloudflare"), default="auto")
    parser.add_argument("--cloudflare-account-id", help="Cloudflare account ID. Prefer env CLOUDFLARE_ACCOUNT_ID.")
    parser.add_argument("--cloudflare-token", help="Cloudflare API token. Prefer env CLOUDFLARE_API_TOKEN.")
    parser.add_argument("--timeout", type=float, default=8.0, help="Request timeout in seconds.")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent RDAP lookups.")
    parser.add_argument("--candidates-only", action="store_true", help="Generate domains without availability lookups.")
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
            DomainResult(name=name, slug=slug, domain=domain, status="candidate", provider="none")
            for name, slug, domain in candidates
        ]
        if args.table:
            print_table(results)
        else:
            print(json.dumps({"results": [asdict(result) for result in results]}, indent=2, ensure_ascii=False))
        return 0

    started = time.time()
    provider = resolve_provider(args)
    if provider == "cloudflare":
        account_id = args.cloudflare_account_id or os.getenv("CLOUDFLARE_ACCOUNT_ID") or os.getenv("ACCOUNT_ID")
        token = args.cloudflare_token or os.getenv("CLOUDFLARE_API_TOKEN")
        if not account_id or not token:
            parser.error("Cloudflare provider requires CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN.")
        results = cloudflare_lookup(candidates, args.timeout, account_id, token)
        caveat = "Cloudflare Registrar API gives live registrability and pricing for supported extensions; verify immediately before purchase."
    else:
        results = run_rdap(candidates, args.timeout, args.workers)
        caveat = "RDAP not-found means likely available; verify price and purchasability with a registrar."

    results.sort(key=lambda result: (result.name.lower(), result.slug, result.domain))

    if args.table:
        print_table(results)
    else:
        print(
            json.dumps(
                {
                    "checked_at_unix": int(started),
                    "provider": provider,
                    "caveat": caveat,
                    "results": [asdict(result) for result in results],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
