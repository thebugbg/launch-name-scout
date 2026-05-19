# Naming Evaluation

Use this reference for structured naming work: 50 generated candidates, visible filtering, point-based validation, live search/domain signals, and a final checked shortlist of 10 names.

## Process

1. Context snapshot
   - Summarize product, audience, market, geography, tone, constraints, competitors, and launch horizon.
   - If using the current workspace, mention the files or folders inspected.
2. Generate 50 names
   - Use varied routes: descriptive, coined, compound, metaphorical, short functional, local-language, future-category, and user-outcome names.
   - Show route counts, for example `descriptive 8, coined 8, compound 8, metaphorical 8, functional 6, local/international 6, user-outcome 6`.
3. First filter
   - Remove weak names before domain checks.
   - Summarize counts and reasons: unclear, generic, hard to spell, weak user promise, bad pronunciation, weak market fit, likely collision, narrow future fit, awkward domain shape, negative meaning.
4. Score the stronger set
   - Score 15-25 names across all categories below.
   - Each category is 0-100 points. Do not use subcategory sums as the final total; use the category score.
   - Keep unverified signals conservative.
5. Check search, domain, and launch risks
   - For Google/search, run exact and near-intent searches when web access is available.
   - For domains, prefer live registrar API checks for the finalists when credentials are available; otherwise use RDAP and mark confidence lower.
6. Final recommendation
   - Return 10 checked names.
   - Identify best practical pick, safest pick, boldest pick, user-facing winner, and names rejected late.

## Formula

Use category scores on a 0-100 scale.

Default categories:

1. `marketing_brand`
2. `user_appeal`
3. `google_search_seo`
4. `technical_product_fit`
5. `domain_logistics`
6. `legal_collision_risk`
7. `strategic_business_fit`

Compute both:

```text
category_count = number of scored categories
total_points = marketing_brand + user_appeal + google_search_seo + technical_product_fit + domain_logistics + legal_collision_risk + strategic_business_fit
average_score = total_points / category_count
```

Rank primarily by `average_score`. Use `total_points` as a visible audit number. If a category is not assessed, do not silently award points; either score it conservatively or mark it unscored and explain why.

Add a confidence score:

```text
confidence = average of evidence confidence across search, domain, legal/collision, and user-context signals
```

Confidence is not part of the ranking score unless the user asks for weighted scoring. It tells the user how much live evidence supports the score.

## Categories

### Marketing and Brand Fit

Score 0-100 for memorability, clarity, differentiation, category signal, emotional tone, and word-of-mouth potential.

High score: distinctive, easy to remember, category-relevant without being generic.

Low score: bland, too descriptive, hard to remember, or indistinguishable from competitors.

### User Appeal and Adoption

Score 0-100 for how well the name speaks to the intended user.

Assess:

- Does the name communicate a user outcome or emotional payoff?
- Would the target user understand the promise in 3-5 seconds?
- Is it easy to say in conversation?
- Does it reduce anxiety or friction for the buyer/user?
- Does it fit onboarding, buttons, emails, notifications, and support language?
- Can users recommend it naturally to someone else?

High score: users can quickly understand, repeat, and feel the benefit.

Low score: clever internally, but unclear or cold to the real user.

### Google Search and SEO Forecast

Score 0-100 using live search when available.

Run searches like:

- exact phrase: `"<Name>"`
- category: `"<Name>" app`, `"<Name>" software`, `"<Name>" AI`, or the relevant category
- domain-like: `"<name>.com"`, `"<name> app"`
- competitor/collision: `"<Name>" + competitor/category`

Assess:

- exact-match clutter and existing brands
- whether the name can own page one for its category
- ambiguity with common words, places, people, or unrelated products
- content strategy potential: homepage title, comparison pages, use-case pages, docs, blog topics
- paid search confusion or competitor bidding risk
- local-language and international search noise

High score: low conflict, clear category path, strong content angles.

Low score: crowded SERP, famous collision, generic phrase, or unclear intent.

### Technical and Product Fit

Score 0-100 for how well the name works in the code/product surface.

Assess slug simplicity, package/app-store friendliness, command/API naming, voice UI, typo risk, extensibility beyond current features, and compatibility with future modules.

High score: short, stable, easy to type, works as domain, handle, command, package, and product label.

Low score: punctuation, spelling traps, awkward casing, narrow feature lock-in, or common package collisions.

### Domain and Logistics

Score 0-100 from live domain/API checks when possible.

Assess:

- exact `.com` or strongest market TLD availability
- quality of fallback TLDs
- first-year and renewal price
- premium-domain risk
- email deliverability and business email clarity
- social handle shape
- local-market TLD fit
- registration/hosting operational simplicity

High score: clean primary domain or strong fallback, normal price, easy email/social use.

Low score: unavailable exact match, expensive premium, awkward fallback, or confusing email shape.

### Legal and Collision Risk

Score 0-100 where higher means lower risk.

Assess trademarks, famous brands, category competitors, app stores, package registries, social handles, and pronunciation/meaning issues in target languages.

High score: no obvious collision in target category and geography.

Low score: trademark conflict, competitor confusion, famous mark, or negative meaning.

### Strategic and Business Fit

Score 0-100 for long-term positioning.

Assess future expansion, category ownership, investor/customer credibility, pricing power, partner friendliness, hiring/recruiting fit, and whether the name can grow from MVP to company.

High score: credible beyond the initial feature and supports a broader product story.

Low score: too small, novelty-only, feature-bound, or limiting.

## Penalties

Apply penalties after category scoring and explain them. Penalties reduce `adjusted_average_score`, not the raw category average.

```text
adjusted_average_score = max(0, average_score - total_penalty_points)
```

Default penalties:

- obvious trademark or famous-brand collision: 30-50
- unavailable or unusable primary domain path: 10-25
- hard to pronounce or spell: 5-20
- misleading category signal: 5-20
- poor international meaning in target market: 10-30
- premium-only domain with high likely cost: 5-20
- user promise unclear after 5 seconds: 5-15

Show both `average_score` and `adjusted_average_score` when penalties apply.

## Output Tables

Process table:

| Stage | Count | What changed | Why |
| --- | ---: | --- | --- |
| Generated | 50 | grouped by route | broad exploration |
| First filter | 25 | removed weak names | spelling, generic, collision, user promise, fit |
| Scored | 15-25 | ranked by category averages | marketing, user, search, technical, domain, legal, strategy |
| Checked | 10 | search/domain/risk checked | final shortlist |

Scoring table:

| Name | Marketing | User | Search | Technical | Domain | Legal | Strategy | Total | Avg | Adjusted Avg | Confidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |

Final table:

| Rank | Name | Avg | Total | Best domain | Domain signal | Google/search forecast | User-facing angle | Main risk | Recommendation |
| ---: | --- | ---: | ---: | --- | --- | --- | --- | --- | --- |

Use concise notes in the final table. Put detailed reasoning below the table for the top 3-5 names, including the "why this can win" hypothesis.
