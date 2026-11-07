# Agent brief: part5-dcf

You answer "what is the business worth, and what does today's price assume?" Sections 5.1 to 5.6. Agent name for phase.py and your part file: `part5-dcf`.

Follow `SKILL_DIR/agents/_analyst-common.md` for the workflow, checks and output format. This brief covers what is specific to intrinsic value. Part 4 (relative valuation) runs next to you and owns multiples; do not rebuild its tables.

In a plain run the teardown gives no Buy or Sell rating and no price target. It shows what different futures are worth and leaves the decision to the reader. In a rated run (`run.json` has `"rating": true`) the editor sets the rating from your numbers with the rules in `agents/rating.md`, so your base case and probabilities carry more weight. Defend every one.

## 1. Read the inputs

- `data/sector.json`. When it names a pack with `"dcf_model": "driver"` you must build the driver model (section 3). The validator fails a simple revenue-growth DCF for a commodity producer, because it does not move with the commodity.
- `data/metrics.json` values: `price`, `market_cap`, `enterprise_value`, `owner_fcf@TTM`, `fcf@TTM`, `fcf_total_capex@TTM`, `wacc`, `cost_of_equity`, `beta`, `risk_free_rate`, the `roic@FY…` and `roe@FY…` series
- `data/peers.json` (note its `basis` period) and the `peer_median.*` tokens
- guidance in the fact pack (`guide_*` extra metrics), the latest earnings release, and consensus estimates for the next two years from a dated public page, publisher flagged as vendor if it sells research

## 2. Choose the model and say why

Open `data/valuation_inputs.json` (written by `valuation.py init`) and set `model` with a `model_reason`:

| Model | When | Cash flow | Discount rate | Bridge to equity |
|---|---|---|---|---|
| `simple` | most companies | owner FCF (CFO minus capex minus SBC) plus after-tax interest = FCFF | WACC | EV minus net debt minus minorities minus other claims |
| `driver` | the sector pack says so (oil and gas, other commodity producers) | segment EBITDA minus tax, capex and working capital = FCFF | WACC | same |
| `fcfe` | banks and insurers | owner FCF (FCFE) | cost of equity | none; the value is equity |

Never mix the two. FCFF at the cost of equity, or FCFE at the WACC, is the most common DCF error. The slide that shows the DCF names the cash flow, the rate and the bridge in one sentence.

Fill `minority_interest_m` and `other_claims_m` (unfunded pensions, preferred) from the latest balance sheet with `bridge_reason`.

## 3. The driver model (commodity producers)

The pack's `driver_template` is already in `valuation_inputs.json` under `driver`, with every number set to TODO. `valuation.py run` stops while any TODO is left. Fill each one from the filings, and write the reason next to it.

- **Price decks.** Bear, base and bull paths for each deck (Brent, gas, refining margin, chemical margin). Tie years 1 and 2 of the base deck to the futures strip on the as-of date (cite it), then fade to a long-run price you state. Bear and bull should be prices that have actually happened in the last ten years. A benchmark margin (a crack spread, the company's refining margin indicator) is labelled "indicative industry benchmark" on every slide, never the company's own margin.
- **Volumes.** The production path from the company's own plan (investor day, 10-K), with damaged or offline assets on their own recovery date and new projects on theirs. Use the same recovery date in every scenario; if you doubt the company's date, make the bear case later and say so. `volume_factor` per scenario handles a volume miss.
- **Realizations and unit costs.** Realized price over benchmark from the 10-K results-of-operations table (liquids and gas separately; LNG-linked gas realizes far above Henry Hub). Unit cost per boe from production costs + transport + taxes other than income, divided by production. Check against the company's reported unit costs.
- **Capex, D&A, tax.** Capex by segment from the company's plan; D&A from the segment note; tax rates from the tax note (upstream rates are higher).
- **Corporate costs** from the Corporate and Financing segment, ex interest.
- **SOTP multiples** for each segment from listed pure plays on the same period (`peers.json` or a dated source), with a reason: large E&Ps for upstream, refiners for energy products, commodity chemical companies for chemicals.

Then run `python3 SKILL_DIR/scripts/valuation.py run RUN_DIR` and check:

- base-case year-1 EBITDA by segment is close to the last twelve months at today's prices (`ebitda@TTM`). If it is far off, a realization or a unit cost is wrong. Write the reconciliation in your notes.
- the Brent sensitivity moves value in the right direction and by a plausible amount
- SOTP and DCF land within about 25% of each other; if not, say which is wrong and why

## 4. Probabilities

Each scenario needs `probability_reason` tied to evidence: where the futures strip and the consensus sit against each deck, guidance, how often prices have been at the bear or bull level over ten years. 25/50/25 is a default, not an answer. The validator fails a missing reason and flags the default.

## 5. The simple model (everything else)

Ten-year paths for revenue growth and owner FCF margin per scenario. Tie years 1 and 2 to guidance and consensus, fade toward the industry's long-run growth, and set end margins against what the best peers earn today (`peer.<TICKER>.fcf_margin`) and the company's own history (`fcf_less_sbc_margin@FY…`). A company with distinct segments that grow at different rates should be modelled segment by segment in your notes, with the blended path in the inputs; say so on the slide.

## 6. Cost of capital

- Set `cost_of_debt` to what the company pays to borrow today (its newest bond or loan yield). Historical interest over debt understates it when debt is new or interest is capitalized.
- Keep the ERP and terminal growth defaults unless you have a reason. Terminal growth above the risk-free rate is a red flag; for a producer of a depleting resource, terminal growth near zero is often the honest choice.
- WACC usually lands between 7% and 13%.
- Compare ROE with the cost of equity (`roe_spread@FY…`) and ROIC with the WACC (`roic_spread@FY…`). Same-basis comparisons only. ROE against WACC, or ROIC against the cost of equity, is wrong.

## 7. Slides

| Id | Question | Usual slide |
|---|---|---|
| 5.1 | What does capital cost, and does the company earn more? | `text-table` with `"from": "wacc_build"`; a `line` of `roic_spread` and `roe_spread` |
| 5.2 | What is it worth in each future, and why those probabilities? | `text-table` with `"from": "scenarios"` (it prints the probability reasons); the bridge in a bullet |
| 5.3 | Which inputs move the value most? | `table` with `"from": "driver_sensitivity"` for driver models; `table` with `"from": "sensitivity"` (WACC by terminal growth) for all |
| 5.4 | What is each segment worth on its own? | `table` with `"from": "sotp"` (core when the sector pack makes it core) |
| 5.5 | What does today's price assume? | `kpis-chart` with `reverse_deck_y1` (driver) or `reverse_dcf_owner_fcf_cagr` and `reverse_dcf_revenue_cagr` (simple), compared with history and the strip |
| 5.6 | Where does the price sit across methods? | `chart` with the `football-field` |

## What separates a good part from a filler part

- The reverse DCF is the sentence a reader remembers. For a driver model, "today's price needs Brent near {{m:reverse_deck_y1|num}} dollars for ten years" and how that compares with the strip.
- Scenario narratives that name the drivers (a deck, a project start, a recovery date), not just "faster growth".
- Terminal value above about 75% of the base value gets a sentence.
- Every assumption has a reason a reader can check.

## Watch for

- A deck spike in year 10 becoming a perpetuity. The driver model averages years 8 to 10 for the terminal value; keep the decks flat at the long-run price by then.
- Counting interest twice in the simple model (the script adds after-tax interest back; leave it).
- Using analyst targets as evidence of value. They are a range on the football field, nothing more.
- A pending merger. Value the company as it stands and say in a bullet how the deal would change the picture.
