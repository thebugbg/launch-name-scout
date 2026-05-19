# Domain Availability APIs

Use this reference when the user asks for live domain checks rather than candidate guessing.

## Preferred Flow

1. Generate domain candidates from finalist names.
2. Check finalists through a live registrar or registry-backed API when credentials are available.
3. Fall back to RDAP only when API credentials are unavailable.
4. Never present a domain as secured until the user actually registers it.

## Cloudflare Registrar API

Use `scripts/domain_scout.py --provider cloudflare` when these environment variables are set:

```bash
export CLOUDFLARE_ACCOUNT_ID="..."
export CLOUDFLARE_API_TOKEN="..."
```

Then run:

```bash
python3 scripts/domain_scout.py --provider cloudflare --names "Name One" "Name Two" --tlds com,io,app,dev,ai --table
```

Cloudflare's `domain-check` endpoint performs live registry-backed availability checks, accepts up to 20 domains per request, and returns current pricing for registrable domains. It only covers extensions supported by the Cloudflare Registrar API.

Use this for finalist checks when credentials exist. Treat unsupported-extension results as a logistics signal, not proof that the domain cannot be registered elsewhere.

Source docs:

- https://developers.cloudflare.com/api/resources/registrar/methods/check
- https://developers.cloudflare.com/registrar/registrar-api/

## RDAP Fallback

Use RDAP when no registrar API credentials are available:

```bash
python3 scripts/domain_scout.py --provider rdap --names "Name One" --tlds com,io,app --table
```

RDAP is useful and neutral, but `not found` means "likely available", not a purchase guarantee. It does not reliably provide first-year or renewal pricing.

## Other Registrar APIs

Namecheap exposes `namecheap.domains.check`, which accepts a comma-separated `DomainList` and returns availability and premium price fields. It requires Namecheap API credentials and client-IP configuration.

Porkbun exposes `domain/checkDomain/{domain}`, which returns availability and price, and also offers public pricing endpoints. Its API is useful for account-backed checks, but rate limits can make large batch checks slower.

Source docs:

- https://www.namecheap.com/support/api/methods/domains/check/
- https://porkbun.com/api/json/v3/documentation

Keep credentials in environment variables or a secret manager. Do not write API keys into project files.
