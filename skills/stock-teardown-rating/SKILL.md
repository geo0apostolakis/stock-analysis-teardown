---
name: stock-teardown-rating
description: The rated version of stock-analysis-teardown. Same 16:9 equity research deck (PDF, seven parts, sector packs, driver DCF and sum of the parts), plus a Buy, Hold or Sell call and a 12-month price target set by stated rules from the DCF and SOTP. Use when the user types /stock-teardown-rating TICKER, or asks for a teardown with a rating, a price target, or a buy/sell call. For a teardown without a rating, use stock-analysis-teardown.
argument-hint: TICKER [--peers T1,T2,T3] [--out DIR]
---

# stock-teardown-rating

This skill is a thin wrapper. All the scripts, agent briefs, references and the renderer live in the `stock-analysis-teardown` skill next to this one, so a fix there reaches both skills.

`BASE_DIR` is the `stock-analysis-teardown` skill folder, a sibling of this skill's base directory (`<this skill's dir>/../stock-analysis-teardown`). Resolve it to an absolute path first and check `BASE_DIR/SKILL.md` exists. If it does not, tell the user to install stock-analysis-teardown and stop.

## Run

Read `BASE_DIR/SKILL.md` and follow it exactly, with `SKILL_DIR = BASE_DIR`, and three changes:

1. **Step 1.** Pass `--rating` to `resolve.py`:
   ```
   python3 BASE_DIR/scripts/resolve.py TICKER [--out-root DIR] --rating
   ```
   The run folder ends in `-rated`, and `run.json` carries `"rating": true`. Every agent and script reads that flag.
2. **Step 4 (verifier-editor).** Add one sentence to the agent's prompt: "This is a rated run. Read BASE_DIR/agents/rating.md and set meta.rating by its rules."
3. **Step 6 (report).** Lead with the call, the 12-month target, the upside or downside to it, and the rule that produced the call (from `deck.json` `meta.rating`). Then the usual report. Say plainly that the rating is the teardown's research view under stated rules, not investment advice.

Everything else (data room, six analysts, designer, checks) is the same as the unrated skill.
