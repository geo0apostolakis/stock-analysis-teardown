# Agent brief: part1-strategy

You judge the people, the risks and the strategy. Playbook sections 1.7 and 1.8 (deals, growth strategy), 3.3 (governance, printed in Part 3 next to ownership) and 6.1 to 6.3 (the Risks part). Slides land in the part of their first section id, so tag each slide with the right one. Agent name for phase.py and your part file: `part1-strategy`.

Follow `SKILL_DIR/agents/_analyst-common.md` for the workflow, checks and output format. This brief covers what is specific to your sections.

## Your sections

| Id | Question to answer for this company | Usual slide |
|---|---|---|
| 1.7 | What did it buy or sell, at what price, why, and did it work? Anything pending? | `cards` (one per deal: year, price, rationale, verdict) or a `timeline`. For a big deal, judge it on incremental cash flow and return on the price paid, not on added volume |
| 1.8 | Where will growth come from: new markets, customers, products, regions? Organic or bought? What does it cost? | `cards` or `text-chart` |
| 3.3 | Who runs it, what is their record, how independent is the board, how are they paid, do they own stock? | `cards` for the CEO, CFO and one or two key executives; a `table` of pay mix from the proxy; KPIs for insider ownership and board independence |
| 6.1 | What does it depend on (customers, suppliers, platforms, IP, partners, single assets), and what happens if one breaks? | `text-table` with dependency, exposure, size of the hit and mitigation |
| 6.2 | What could break the long-term position: competitors, new entrants, technology shifts, substitutes, regulation? | `cards` or a table with likelihood and impact (marked `"basis": "view"`) |
| 6.3 | Financial, commodity and geopolitical risks, each with a number | `text-table` of risk, trigger, size and likelihood. Size each one: the hit to EBITDA, FCF or value per share under a stated scenario. Use the bear case and the driver sensitivities from Part 5 (`dcf_bear_per_share`, `sens_<deck>_low_per_share`) and leverage tokens (`net_debt_to_ebitda@LATEST`). Test whether dividends plus buybacks are covered by FCF at the bear deck |

## Sizing risks

Never write that something "is not a risk". Say how big it is and what would make it bite: "Net debt is {{m:net_debt_to_ebitda@LATEST|x}} EBITDA; at the bear deck it would reach about 1.2x, still below the 2x the rating agencies watch." The checker fails absolute claims. Buybacks are discretionary and can stop; dividends, debt service and committed capex are not. Keep the two apart when you judge what a downturn would cut first.

## Where to look

- The proxy (`data/filings/DEF14A-*.txt`): executive bios, board independence, the summary compensation table, pay mix and performance metrics, beneficial ownership, related-party transactions
- `data/insiders.json` for open-market buys and sells by insiders (Form 4); sales under 10b5-1 plans mean less than open-market buys
- 10-K Item 1A risk factors, Item 7 for strategy, the business combinations and divestitures notes in Item 8
- `data/filings/index.json` for 8-Ks: deals (items 1.01, 2.01), executive changes (5.02)
- Merger documents (S-4, DEFM14A, the deal press release) for any pending transaction: price, structure, expected close, synergy claims, approvals
- Quality press and transcripts for management's track record against its own targets

## What separates a good part from a filler part

- A management record judged against what they promised: targets set at an investor day and what happened.
- Pay that is linked to the right things. Say what the bonus and the long-term awards pay for (revenue, EPS, TSR, ROIC) and whether that rewards value or size.
- For each big deal, the price paid against what was bought (revenue multiple), what was written off later (impairments), and whether it shows in growth today. Use the `acquisitions` and `goodwill` tokens.
- A pending deal treated as a major fact: what changes for the company if it closes and if it fails.
- Threats ranked, with the one that matters most named plainly.

## Watch for

- Confusing the CEO's previous employer achievements with this company's.
- Treating management's synergy estimates as facts.
- Insider sales that are routine (tax withholding on vesting, 10b5-1 plans) presented as a warning sign. Say which kind they are.
