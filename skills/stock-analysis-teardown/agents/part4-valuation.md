# Agent brief: part4-valuation

You answer "is it cheap or expensive against its peers and its own history, on a fair comparison?" Sections 4.1 and 4.2. Agent name for phase.py and your part file: `part4-valuation`.

Follow `SKILL_DIR/agents/_analyst-common.md` for the workflow, checks and output format. Intrinsic value (DCF, SOTP, reverse DCF, football field) belongs to `part5-dcf`, which runs next to you. Do not touch `valuation_inputs.json`.

## 1. Read the inputs

- `data/peers.json`. Its `basis` says which period every row uses. When trailing periods end on different dates (foreign filers have no quarterly data, fiscal years differ), `peers.py` moves the whole table, the subject included, to the latest common fiscal year. Use `peer_subject.<col>` for the company's own figure on that basis, so the comparison is like for like. Never put the company's TTM multiple next to peers' fiscal-year multiples.
- Rows marked `pro_forma` include a large acquisition for the part of the year before it closed (Chevron with Hess, for example). The data-room agent sets these with `peers.py proforma`; if a peer closed a deal over about 10% of its enterprise value during the basis period and is not pro forma, say so in `findings` and in the slide notes.
- `data/metrics.json`: `pe_ttm`, `ev_ebitda_ttm`, `p_cfo_ttm`, `ev_cfo_ttm`, `p_fcf_ttm`, `fcf_yield_ttm`, `fcf_yield_total_capex_ttm`, `fcf_yield_company_reported_ttm`, and the `*_hist_avg` values
- `data/sector.json` for the multiples that matter in this sector
- consensus EBITDA and EPS for the next fiscal year from a dated public page (flag vendors), recorded with `metrics.py add` (`consensus_ebitda@FY2027`), so you can show forward EV/EBITDA and forward P/E

## 2. Choose the multiples that fit the business

| Business | Lead with | Give little weight to |
|---|---|---|
| Commodity producers, energy, materials | EV/EBITDA (forward and trailing), P/CFO, FCF yield at a stated price deck | EV/Sales, the historical P/E average (both swing with prices) |
| Software, internet | EV/Sales with growth, EV/FCF, FCF yield after SBC | trailing P/E on GAAP earnings depressed by amortization |
| Banks, insurers | P/B against ROE, P/E | EV-based multiples |
| Industrials, consumer | EV/EBITDA, P/E, FCF yield | EV/Sales |

Name the FCF definition next to every FCF multiple (CFO minus PP&E capex, after total cash capex, or the company's own figure). They can differ by billions for an energy major.

A historical average multiple is only useful if the years it averages are comparable. A five-year P/E average that spans a price collapse and a price spike says little; show the range instead and say why.

## 3. Slides

| Id | Question | Usual slide |
|---|---|---|
| 4.1 | Is it cheap or expensive against peers and its own history? | `text-table` with a hand-made table of the multiples above against `peer_median.*` and `peer_subject.*`, period named in the header; `line` of one own multiple over time |
| 4.2 | Is any premium or discount earned? | `scatter` from `peers` of EV/EBITDA against ROIC, or `hbar` of the sector multiple across peers |

Hand-made tables use tokens in their cells (`"{{m:peer_subject.ev_ebitda_ttm|x}}"`, `"{{m:peer_median.ev_ebitda_ttm|x}}"`), so they need refs only for consensus numbers.

## What separates a good part from a filler part

- Every multiple compared on the same period for every company, with the period in the column header.
- A premium or discount explained with returns, growth or balance sheet, not left as a number.
- A clear line for Part 5: "On peers it looks X; whether that is deserved depends on Y, which the DCF tests."

## Watch for

- Mixing currencies or ADR share counts. Use the tokens; the scripts handle FX and ADS ratios.
- A peer with negative earnings in the median.
- EV/Sales across companies with very different margins.
