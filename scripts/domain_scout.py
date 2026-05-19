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
