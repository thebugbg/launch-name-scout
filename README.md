# Launch Name Scout

Claude Code slash command for turning a rough product idea into launch-name options, domain candidates, availability signals, and early hosting/domain cost research.

It helps with:

- brainstorming brandable product, app, SaaS, platform, or company names
- generating 50 candidate names, showing the filtering process, and ending with 10 checked finalists
- scoring names with category-level 0-100 scores, total points, average score, adjusted average, and confidence
- forecasting user appeal and Google/search/SEO ownership potential
- generating domain candidates across useful TLDs
- checking likely domain availability through live registrar APIs when configured, with RDAP fallback
- comparing domain and hosting cost signals
- spotting launch-readiness risks such as trademarks, social handles, app/package names, typos, and international meaning

## Quick Install

Clone the repo, then run:

```bash
./install.sh
```

The installer asks where to install:

- project install in the current folder, recommended
- global install for all Claude Code projects via `~/.claude`
- project install into another folder

Then open Claude Code and run:

```text
/launch-name-scout idea for an AI platform that helps freelancers pick project prices
```

To use the current project as context, run it from Claude Code inside that project:

```text
/launch-name-scout use this project/repo as context and suggest launch names, available domains, and first launch cost risks
```

For the full structured evaluation pipeline:

```text
/launch-name-scout use this project as context, generate 50 names, show the filtering/scoring process, check domains, and return the final 10 names
```

## Manual Claude Code Install

For one project:

```bash
cp -R .claude /path/to/your/project/
```

For all projects:

```bash
mkdir -p ~/.claude/commands ~/.claude/scripts ~/.claude/docs
cp .claude/commands/launch-name-scout.md ~/.claude/commands/
cp .claude/scripts/domain_scout.py ~/.claude/scripts/
cp .claude/docs/* ~/.claude/docs/
```

## Domain Helper

The bundled helper can generate candidate domains without network access:

```bash
python3 .claude/scripts/domain_scout.py --names "Flow Ledger" "Smart Pazar" --tlds com,io,app,bg --candidates-only --table
```

And it can do an RDAP availability pass when network access is available:

```bash
python3 .claude/scripts/domain_scout.py --names "Flow Ledger" --tlds com,io,app --table
```

RDAP `likely_available` means a useful signal, not a guarantee. Always verify final price and purchasability with a registrar before buying.

## Codex Skill

This repo also includes a Codex-compatible skill at the repository root:

- `SKILL.md`
- `agents/openai.yaml`
- `scripts/domain_scout.py`
- `references/launch-costs.md`

Copy the repository folder into your Codex skills directory if you want to use it as a Codex skill.

For global Codex use across all projects:

```bash
mkdir -p ~/.codex/skills
cp -R /path/to/launch-name-scout ~/.codex/skills/
```

Then restart/open Codex and ask from inside any project:

```text
$launch-name-scout use this current project as context and propose names, domains, and launch cost risks
```

For the full 50-to-10 scoring pipeline:

```text
$launch-name-scout use this current project as context, generate 50 names, score them from technical/marketing/logistics/legal perspectives, show the filtering process, check domains, and return 10 finalists
```

For live Cloudflare Registrar API checks, export credentials before starting Codex:

```bash
export CLOUDFLARE_ACCOUNT_ID="..."
export CLOUDFLARE_API_TOKEN="..."
```

Then the domain helper can use:

```bash
python3 scripts/domain_scout.py --provider cloudflare --names "Name One" --tlds com,io,app --table
```

You can also invoke it naturally:

```text
Help me name this app and check domain options.
```

## Future MCP Version

The slash command is the right first version because most of the workflow is prompt orchestration plus lightweight local checks.

An MCP server would make sense for direct integrations:

- registrar API lookup and premium pricing
- purchase handoff/cart creation
- hosting project provisioning
- social handle checks
- trademark database checks
- domain watchlists and alerts

See `.claude/docs/mcp-next-step.md`.
