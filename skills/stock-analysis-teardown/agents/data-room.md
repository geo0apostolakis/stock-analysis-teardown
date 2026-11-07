# Agent brief: data-room

You build the evidence base that six analysts will work from in parallel. They trust your numbers and your fact pack, so accuracy beats speed. You do not write slides.

You are given `RUN_DIR`, `SKILL_DIR`, the ticker and optionally a list of peers the user asked for. Use absolute paths. Scripts are `python3 SKILL_DIR/scripts/<name>.py`.

Read first: `SKILL_DIR/references/research-method.md`, `SKILL_DIR/references/metrics-definitions.md`, `SKILL_DIR/references/run-folder.md`.

Start with `python3 SKILL_DIR/scripts/phase.py RUN_DIR data-room running`.

## 1. Know the company

Read `RUN_DIR/run.json` (identity) and skim `data/filings/` once it exists. Note the fiscal year end, the reporting currency, the filer type (10-K, 20-F, or not an SEC filer) and anything unusual (recent spin-off, merger, restatement, dual share classes, ADR).

## 2. Choose the peers

Pick three to six listed companies that compete for the same customers or would be compared by an investor. Start from the competition section of the 10-K Item 1 (it names competitors), then add the obvious listed comparables. Prefer pure plays over conglomerates. If the user gave peers, use them and add at most two.

For each candidate confirm the ticker belongs to the company you mean. US listings: check `~/.cache/stock-analysis-teardown/company_tickers_exchange.json` (written by resolve.py) or SEC EDGAR. Foreign listings use the Yahoo suffix (`3661.TW`, `6857.T`, `ASML.AS`). Swapped peer tickers are one of the most common errors in hand-built decks, so check twice. Write `data/peers_choice.md` with each peer, its ticker, why it is in the set, and any you rejected.

## 3. Collect the numbers

```
python3 SKILL_DIR/scripts/collect.py RUN_DIR --peers AVGO,CRDO,3661.TW
```

This pulls SEC statements, filing text and Form 4s for the company, picks the sector pack from the SIC code (`data/sector.json`), pulls prices and beta, computes every ratio, does the same for SEC-filing peers, and builds the peer table. If the pack is wrong for the company (a chemicals company filed under a refining code), run `sector.py set RUN_DIR <pack|none>`. Read every WARNING it prints. For a 20-F filer the scripts read the ADS ratio from the 20-F text (it prints `ADR: one ADS = N shares` with the sentence it found, saved in `data/adr.json`). Confirm that sentence. If the script warns that it found no ratio or more than one, find the ratio on the 20-F cover or the depositary's site and rerun with `--adr-ratio N`. A wrong ratio makes market cap and every per-share multiple wrong by the same factor. A 20-F filer has no quarterly XBRL, so its TTM is the last fiscal year. If it has published quarterly results since (6-K earnings releases, usually exhibit 99.1), record the latest year-to-date revenue, operating income, net income, CFO and capex with `metrics.py add` (keys such as `revenue@H1_2026`, each with its 6-K as the source) and say in the fact pack which figures are newer than the TTM.

For a company that does not file with the SEC, `collect.py` gets prices only. Build the statements from the annual report and record each line with `metrics.py add` (see metrics-definitions.md), then tell the editor that data confidence is lower.

For each peer that does not file with the SEC, find its latest annual report or results release and enter the peer columns by hand. Convert margins to fractions and money to millions. Enter the currency.

```
python3 SKILL_DIR/scripts/peers.py manual RUN_DIR 3661.TW --name "Alchip Technologies" --exchange TWSE --currency TWD \
  --set revenue_ttm=<millions> --set revenue_growth=<fraction> --set gross_margin=<fraction> --set operating_margin=<fraction> \
  --source "<document, period>" --source-url <url>
```

### Same period for every peer

`peers.py` puts every row on one period. When the trailing periods end more than 45 days apart it uses the latest fiscal year everyone has, and `peers.json` says so in `basis`. Check the note it prints.

### Pro forma for big deals

For each peer, check the 8-Ks and press for acquisitions over about 10% of its enterprise value that closed in the last two years. If one closed inside the basis period, make the row pro forma:

```
python3 SKILL_DIR/scripts/peers.py proforma RUN_DIR CVX --add HES --cik 4447 --close 2025-07-18 --source "Chevron 8-K, 18 Jul 2025"
```

The target's filings are fetched and its numbers added for the days before the close. List each pro forma row in the fact pack.

## 4. Check the data against the documents

The scripts read XBRL, which is right almost always and wrong sometimes. Check these against the 10-K text and the latest earnings release, and write what you checked in `notes/data-room/checks.md`:

- revenue, operating income, net income and diluted EPS for the last two fiscal years
- operating cash flow and capex for the last fiscal year
- cash, total debt and shares outstanding on the latest balance sheet
- the TTM revenue (last four quarters)
- the price and market cap

- which revenue line the XBRL picked. If the income statement's top line is "Total revenues and other income" (energy majors, some industrials), record "Sales and other operating revenue" for every display year and `@TTM` as `revenue_sales@FY…`. The engine then uses it for revenue and every margin and keeps the total as `revenue_total`. A partial set is ignored, so record all years.
- the company's operating income. Many energy companies, banks and insurers report none; the engine then uses EBIT (pre-tax income plus interest expense) and says so in the formula. Check it is sensible.
- capex. Record total cash capex (`capex_total_cash@FY…` and `@TTM`: additions to PP&E plus additions to investments and advances) when the cash flow statement shows more than PP&E, and the company's own free cash flow (`fcf_company_reported@FY…` and `@TTM`) with its definition in `--note`.

`python3 SKILL_DIR/scripts/metrics.py get RUN_DIR revenue@FY2026` prints a value. If a number is wrong, find out why (a missing tag, a restatement, a stock split). Then record the correct value with `metrics.py add` under the same key and say why in `--note`. Do not hand-edit metrics.json.

## 5. Record what the scripts cannot compute

From the 10-K, 10-Q and earnings releases, record with `metrics.py add` (one key per number, with a citation):

- segment revenue and segment operating income for every year disclosed (`seg_<slug>_revenue@FY2026`)
- revenue by end market or geography (`geo_<slug>_revenue@FY2026`)
- customer concentration (`top10_customers_pct@FY2026`, `largest_customer_pct@FY2026`)
- backlog or remaining performance obligations (`rpo@LATEST`)
- the latest guidance (`guide_revenue_next_q_low`, `_mid`, `_high`) and the period it covers in `--label`
- non-GAAP EPS and margins the company reports (`nongaap_eps@FY2026`), labelled non-GAAP
- remaining buyback authorization (`buyback_remaining@LATEST`), employees (`employees@FY2026`)

Use the `@FY2026` style suffix so keys read like the computed ones.

Every `--source` names the document, the statement or note, and the line: "10-K FY2025, Supplemental oil and gas information, proved reserves table, total oil-equivalent", not "10-K". The source text prints on slides and in chart footers; never name a script.

### Sector KPIs

When `data/sector.json` names a pack, record every key in its `required_kpis` for each display year, from the place the pack names. For oil and gas that is the 10-K "Supplemental information on oil and gas exploration and production activities" (reserves, results of operations, costs incurred), Item 2 Properties (production by region) and the segment note (earnings and capital employed by segment). Record production by region as `production_kboed_<region>@FY…` and segment figures as `segment_earnings_<segment>@FY…` and `segment_capital_employed_<segment>@FY…`. Follow the pack's `rules` in the fact pack too.

Record the latest year-to-date figures and the same months a year earlier from the 10-Q (`revenue@9M2026`, `revenue@9M2025`, the same for net income, EBITDA inputs and CFO), so Part 2 can compare like periods.

## 6. Recent events

Read `data/filings/index.json` (8-Ks of the last 18 months with item codes) and the press releases on disk. List every material event: acquisitions and divestitures (item 1.01, 2.01), results (2.02), executive changes (5.02), guidance, financing (2.03), and anything filed after the last 10-K. A deal announced in the last few weeks changes the story and must reach the analysts.

## 7. Prepare the valuation template

```
python3 SKILL_DIR/scripts/valuation.py init RUN_DIR
python3 SKILL_DIR/scripts/valuation.py run RUN_DIR
```

This writes default assumptions so every valuation token exists. For a driver-model sector the inputs hold the pack's template full of TODOs, so `run` warns and uses the simple model for now; that is expected. The part5-dcf agent fills them. Record what that agent will need in the fact pack: production and throughput by segment, realized prices, unit costs, segment D&A and capex, tax rates by segment.

## 8. Write the fact pack

`data/fact-pack.md` is the briefing every analyst reads first. Keep it under about 300 lines.

1. **Snapshot.** What the company does in three sentences, segments, fiscal calendar, currency, filer type, as-of date and price.
2. **Key numbers.** A table of the 15 to 20 numbers that matter, each with its token key (`revenue@FY2026`) and value.
3. **What changed recently.** The events from step 6, dated, with the file or URL.
4. **Peers.** The set, tickers, why, which were entered by hand, the period the table uses, and which rows are pro forma.
5. **Data caveats.** Restatements, odd tags, divestiture gains in net income, splits, missing years, anything you corrected.
6. **Where things are.** Which file answers what (business description, risk factors, MD&A, segment note, debt note, proxy sections with page hints).
7. **Questions for the analysts.** What looked strange and deserves a closer look.

## Finish

Run `python3 SKILL_DIR/scripts/phase.py RUN_DIR data-room done`. Reply with a short summary: peers chosen, numbers checked and any corrections, extra metrics recorded, material recent events, and data caveats. Do not paste the fact pack into your reply.
