# The analysis playbook

This is the framework every teardown follows, in seven parts: the business, the numbers, competitors and governance, relative valuation, intrinsic value, risks, and the conclusion. Generated from `schema/coverage.json`, which `validate.py` reads, so the two never drift.

Not every section suits every company. The deck scales with the company. A small single-product business can fold several sections into one slide, a conglomerate may need two slides for one section. Each section has an id. A slide lists the ids it covers in `sections`, and `validate.py` checks that every id is either on a slide or skipped on purpose in `meta.coverage_skipped` with a reason. Sections marked core cannot be skipped. A slide is placed in the part of its first section id, whoever wrote it.

Sector packs (`references/sectors/*.json`, picked by `sector.py` from the SEC industry code) add their own sections and can make optional sections core. They are listed at the end.

## Executive summary

### 0.1 Executive summary

- Verdict in words, the one sentence that justifies it
- Three strengths and three risks
- Five headline KPIs
- Business quality score from 1.12

## Part 1. The business

### 1.1 Business model and revenue generation

- How does the company generate revenue?
- What is its business model, and how does it create value?
- What are its primary revenue streams and sources of profitability?

### 1.2 Business segments and revenue breakdown

- Segments by product, service, customer type and geography
- Revenue and profitability contribution of each segment
- Core growth drivers and the most important segments

### 1.3 Competitive advantage and economic moat

- Key competitive advantages
- What protects the market position
- Barriers to entry, switching costs, network effects, IP, scale, brand (where they apply)
- Durability of the advantages

### 1.4 Industry and sector analysis

- Industry structure, size and TAM
- Growth prospects, maturity, cyclicality, long-term trends
- Demand drivers, technology shifts, structural changes
- Competitive landscape, concentration, the company's relative position

### 1.5 Pricing power and customer retention

- Ability to raise prices without hurting demand
- Customer price sensitivity and demand elasticity
- Switching cost for customers
- Retention, contract structure, recurring revenue, customer concentration

### 1.6 Products and services, lifecycle and development (optional)

- Main products and their lifecycle stage
- Differentiation, adoption, demand sustainability
- Upcoming launches
- Effect of new products on revenue, margins and position

### 1.7 Mergers, acquisitions and strategic investments (optional)

- Significant acquisitions, divestitures and investments
- Strategic rationale of each
- Price paid, integration, value created
- Did they strengthen the position or add risk
- Future acquisition strategy

### 1.8 Growth strategy and geographic expansion (optional)

- Where and why the company will expand
- New markets, customers, products, regions
- Organic versus acquired growth
- Required investment, execution risk, expected benefit

### 1.9 Overall business quality assessment

- Business model, advantages and long-term sustainability
- Strongest attributes and biggest structural weaknesses
- Durability of position and of profits and cash flows
- Quality judged apart from the share price

## Part 2. Financial analysis

### 2.1 Revenue performance and growth

- Historical revenue and CAGR
- Year-over-year growth and drivers
- Cyclicality and inflection points
- Organic versus acquisition-driven growth

### 2.2 Revenue mix and growth quality (optional)

- Revenue by segment, product, geography, end market
- Recurring versus non-recurring revenue
- Customer concentration and visibility
- Sustainability of growth drivers

### 2.3 Profitability and margins

- Gross profit and gross margin
- Operating income and operating margin
- Net income and net margin
- Margin trends and drivers

### 2.4 Operating expenses and operating leverage (optional)

- R&D, SG&A, other opex
- Opex as % of revenue
- Revenue growth versus opex growth
- Fixed-cost absorption and scalability

### 2.5 Earnings quality and normalized profitability

- GAAP versus adjusted earnings
- One-off gains, restructuring, impairments
- Acquisition amortization
- SBC and dilution
- Normalized, sustainable earnings

### 2.6 Cash flow generation and conversion

- Operating cash flow and free cash flow
- Capex and FCF margin
- Cash conversion, earnings to cash reconciliation
- Quality and sustainability of cash

### 2.7 Working capital efficiency (optional)

- Receivables and DSO
- Inventory and turnover
- Payables and supplier financing
- Cash conversion cycle, operating working capital
- Working capital needs relative to revenue

### 2.8 Balance sheet quality (optional)

- Cash and short-term investments
- Receivables, inventory, other current assets
- Goodwill and intangibles
- Asset quality and impairment exposure
- Current assets, liabilities, working capital

### 2.9 Debt, liquidity and financial risk

- Short and long-term debt
- Net debt and net debt to EBITDA
- Debt to equity and interest coverage
- Maturity profile and refinancing
- Liquidity, credit facilities, flexibility

### 2.10 Capital expenditure and capital intensity (optional)

- Historical and projected capex
- Capex % of revenue
- Maintenance versus growth capex where estimable
- Depreciation and amortization
- Capital needed for future growth

### 2.11 Capital allocation

- Organic investment versus acquisitions
- M&A strategy and returns
- Buybacks and dividends
- Debt repayment and financing
- Dilution and discipline

### 2.12 Returns on capital and shareholder performance

- ROIC
- ROE
- ROA where relevant
- Diluted EPS and EPS growth
- Share count and per-share value
- Returns against the cost of capital

### 2.13 Financial peer benchmarking

- Growth and margins
- Cash generation and capital efficiency
- Leverage and liquidity
- Valuation multiples
- Business model and accounting differences

### 2.14 Financial outlook and key takeaways

- Historical inflection points
- Main strengths and weaknesses
- Key drivers and risks
- Sustainability of growth, margins, cash flow
- What it means for forecasting and valuation

### 2.15 Interim comparison (year to date vs prior year to date) (optional)

- Latest year-to-date against the same months a year earlier (9M vs 9M, H1 vs H1)
- Revenue, earnings, margins and cash flow on the same footing
- What changed and why, cited to the 10-Q

## Part 3. Competitors, owners and governance

### 3.1 Competitor analysis

- Competitive positioning: product quality, features, pricing, value versus main competitors
- Pricing power: which competitors can raise prices without losing customers
- Competitive exposure by product, customer segment and geography
- Recent developments: competitor M&A, partnerships
- Competitive threats to share, profitability and growth

### 3.2 Ownership and insider activity

- Institutional ownership: major holders and changes
- Insider ownership and significant purchases or sales
- Buybacks: size, rationale, effect on value

### 3.3 Management, board and governance

- Background and track record of the CEO, CFO and key executives
- Board expertise and independence
- Capital allocation and execution record
- Insider ownership, alignment, pay incentives
- Credibility, governance quality, value creation

### 3.4 Competitive pressures and brand strength (optional)

- External pressures: competitive, regulatory, government
- Brand strength and customer loyalty
- Credible customer surveys and independent studies against competitors

## Part 4. Relative valuation

### 4.1 Multiples versus peers and own history (same period for every company)

- P/E, EV/EBITDA, EV/sales, P/FCF, FCF yield against peer medians
- Same multiples against the company's own 5-year range

### 4.2 Sector multiples and valuation versus quality (optional)

- Forward EV/EBITDA, P/CFO and normalized FCF yield against peers
- Valuation against returns (EV/EBITDA vs ROIC) so a premium is tied to quality
- Why EV/Sales and the historical P/E carry little weight here, when they do not

## Part 5. Intrinsic value

### 5.1 Cost of capital build

- Risk-free, beta and its source, ERP, cost of equity
- Pre-tax and after-tax cost of debt and where it comes from
- Weights and the resulting WACC
- ROE against cost of equity, ROIC against WACC

### 5.2 DCF model and scenarios

- FCFF or FCFE stated, with the matching discount rate
- Enterprise value to equity bridge (net debt, minorities, other claims)
- Bear, base and bull with the drivers behind each and a reason for each probability
- Segment forecast for driver models (volume, price, cost, capex, tax, working capital)

### 5.3 Sensitivities

- WACC against terminal growth
- For commodity businesses, each price deck and volume moved on its own
- Which input moves the value most

### 5.4 Sum of the parts (optional)

- Each segment valued on its own (peer multiple with a reason, and its DCF share)
- Corporate costs capitalized
- Bridge to equity and comparison with the DCF

### 5.5 Reverse DCF: what the price assumes

- Owner FCF growth and revenue growth the current price implies
- Whether that is plausible against history, guidance and the industry

### 5.6 Valuation summary (football field)

- All methods on one chart against the price
- Where the price sits and what has to go right

## Part 6. Risks

### 6.1 Operational and dependency risks

- Dependence on major customers, suppliers, channels, technologies, partners
- Supply chain bottlenecks
- Exposure to key components, IP or third-party platforms
- Impact if a critical dependency breaks

### 6.2 Strategic and competitive threats

- Existing competitors and new entrants
- Technological disruption and obsolescence
- Substitutes and changing customer preferences
- Regulatory, geopolitical and industry risks
- Effect on the long-term advantage

### 6.3 Financial, commodity and geopolitical risks, sized

- Each risk with a number: the hit to EBITDA, FCF or value per share under a stated scenario
- Leverage, payout coverage and liquidity in a downturn (bear deck)
- Geopolitical exposure by asset, damaged or offline assets kept apart from new projects

## Part 7. Investment conclusion

### 7.1 Investment conclusion

- Upside or downside to the probability-weighted value and to the SOTP
- Margin of safety (how far the bear case sits from the price)
- Time horizon for the view

### 7.2 Catalysts and KPIs that confirm or reject the view

- Dated catalysts
- Four to six KPIs with thresholds that would change the view

### 7.3 Thesis and what would change my mind

- The investment case in three short paragraphs
- Four to six measurable signposts that would change the view

## Sector pack: Oil and gas (integrated majors, E&Ps, refiners)

Applies to SEC industry codes 1311, 1321, 2911, 2990, 5171, 5172. DCF model: driver. Makes core: 5.4, 2.15.

### 1.10 Reserves and resource base

- Proved reserves, developed and undeveloped, oil and gas split
- Share of proved undeveloped (PUD) and the capex it needs
- Reserve replacement ratio, organic (extensions, discoveries, revisions) and total (with acquisitions), three-year average
- Reserve life (proved reserves / annual production)
- The largest fields or basins and what share of reserves they hold

### 1.11 Production by region and the production bridge

- Production (kboe/d) by region and by product for five years
- A bridge from last year to this year: base decline, new projects, acquisitions, divestments, entitlement and price effects, downtime and disruptions
- Disruptions sized on their own and kept apart from growth projects

### 2.16 Unit costs and breakevens

- Production (lifting) cost per boe by region from the results-of-operations table
- DD&A per boe and finding and development cost per boe (three-year average, costs incurred / reserve additions)
- Cash breakeven Brent for the dividend and for dividend plus buybacks, the company figure and an own estimate
- Cost savings split into company-reported and those visible in the filings

### 2.17 Segment earnings, capital employed and returns

- Earnings by segment for five years (Upstream, Energy Products, Chemical Products, Specialty Products or the company's own segments)
- Capital employed by segment and segment return on capital
- Intersegment sales eliminated so segment revenue does not double count
- For each weak segment, whether the weakness is cyclical (margin at the bottom of its range) or structural (capacity, feedstock, demand)

Rules for this sector:

- Benchmark margins (an industry refining margin indicator, a chemical margin index) are labelled 'indicative industry benchmark', never the company's own margin. Put the company's realized figure next to it when it is disclosed.
- Damaged, shut-in or offline assets get their own line with a recovery date and a source. New projects get theirs. Never net the two into one 'LNG growth' or 'production growth' number, and use the same recovery date in every scenario narrative.
- Production changes are explained with a bridge, not with one cause.
- Cost savings are 'company-reported' unless they show in unit costs in the filings.
- Peers are compared on the same period (peers.py picks it) and pro forma for large deals closed in that period (peers.py proforma).
- EV/Sales and the historical P/E carry little weight for a commodity producer. Lead with EV/EBITDA, P/CFO and FCF yield at a stated price deck.
- Mid-cycle is a price deck, not the average of the last three years of EPS. State the Brent, gas and refining margin a 'normal' year assumes.
