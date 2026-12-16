# ShopClaw AEO skill

Get a Shopify store found, recommended and cited by AI shopping agents and answer engines (ChatGPT, Perplexity, Google AI Mode, Gemini, Copilot, Claude). One skill, five modules:

1. **Onboard**: store profile, competitors AI actually names, 25 to 30 real buyer prompts, connected data, work already done.
2. **Analyze**: agent access, agent discovery files (agents.md, llms.txt, UCP), product JSON-LD against Google merchant listing and against live prices, whole-catalog data quality, AI answer visibility, AI referral traffic.
3. **Recommend**: ranked findings with evidence, owner, effort and approval gate.
4. **Plan**: 90 days in three phases, grouped into change-sets the owner approves.
5. **Control**: a fix is `verified` only when the check that found it passes again; regressions go to the top.

Read-only until the owner approves a change-set. Scripts are Python 3 standard library only.

## Install

| Where | How |
|---|---|
| Claude.ai | zip this folder and upload it in Settings > Capabilities > Skills |
| Claude Code | copy this folder to `~/.claude/skills/` or to `.claude/skills/` in your project |
| Codex | copy this folder to `~/.codex/skills/` |

Then ask: "Onboard <store> for AEO", "Run the AEO audit", "What should we fix first?", "Make the AEO plan", "Check AEO progress".

## Layout

```
SKILL.md                 the procedure the agent follows
scripts/                 site audit, catalog audit, answer scoring, scorecard, plan + verify
references/              checks, scoring rules, prompts method, fixes, plan and control, Shopify GraphQL, sources
templates/               brand.json, report, change-set, Liquid snippets (product and organization JSON-LD, agents.md, robots.txt)
```

## Test

```bash
python3 -I scripts/tests/test_scripts.py
```

The test runs the whole pipeline on a fictional offline store.

## Credits

Method draws on wespreadjam/openaeo (MIT), danishashko/geo-aeo-tracker (MIT), adobe/structured-data-validator, ora/webmcp, the Universal Commerce Protocol, Shopify's agentic storefront docs and Google's merchant listing docs. See `references/sources.md`.
