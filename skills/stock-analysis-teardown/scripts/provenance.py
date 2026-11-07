"""Where every computed series comes from, in words a reader can check against the filing.

metrics.py stores this per series in metrics.json["provenance"], and prepare.py turns it into the
source line under each chart ("Form 10-K FY2021 to FY2025, cash flow statement (operating cash flow,
additions to PP&E). Free cash flow = operating cash flow minus additions to PP&E."). No slide ever
cites a script.
"""

STATEMENT = {
    "income statement": ["revenue", "cost_of_revenue", "gross_profit", "rnd", "sga", "selling_marketing", "general_admin",
                         "amort_intangibles", "restructuring", "goodwill_impairment", "operating_expenses",
                         "operating_income", "interest_expense", "interest_income", "pretax_income", "income_tax",
                         "net_income", "gain_on_divestiture", "eps_basic", "eps_diluted", "dividends_per_share",
                         "shares_basic", "shares_diluted"],
    "cash flow statement": ["cfo", "capex", "investments_advances", "sbc", "dna", "depreciation", "acquisitions",
                            "divestiture_proceeds", "buybacks", "dividends_paid", "debt_issued", "debt_repaid",
                            "interest_paid", "taxes_paid"],
    "balance sheet": ["cash", "short_term_investments", "receivables", "inventory", "current_assets", "ppe", "goodwill",
                      "intangibles", "total_assets", "payables", "current_liabilities", "short_term_debt",
                      "long_term_debt", "long_term_debt_total", "total_liabilities", "equity", "shares_outstanding"],
}
STATEMENT_OF = {k: s for s, ks in STATEMENT.items() for k in ks}

# series key -> (formula in words, input line items)
DERIVED = {
    "revenue_total": ("Total revenues and other income as reported", ["revenue"]),
    "gross_margin": ("Gross profit / revenue", ["gross_profit", "revenue"]),
    "rnd_pct": ("R&D / revenue", ["rnd", "revenue"]),
    "sga_pct": ("SG&A / revenue", ["sga", "revenue"]),
    "core_opex": ("R&D + SG&A", ["rnd", "sga"]),
    "total_opex": ("Gross profit minus operating income", ["gross_profit", "operating_income"]),
    "opex_pct": ("Total operating expenses / revenue", ["gross_profit", "operating_income", "revenue"]),
    "other_opex": ("Total operating expenses minus R&D and SG&A", ["gross_profit", "operating_income", "rnd", "sga"]),
    "operating_margin": ("Operating income / revenue", ["operating_income", "revenue"]),
    "incremental_operating_margin": ("Change in operating income / change in revenue", ["operating_income", "revenue"]),
    "normalized_operating_income": ("Operating income + amortization of acquired intangibles + restructuring + goodwill impairment",
                                    ["operating_income", "amort_intangibles", "restructuring", "goodwill_impairment"]),
    "normalized_operating_margin": ("Normalized operating income / revenue", ["operating_income", "amort_intangibles", "revenue"]),
    "ebitda": ("Operating income + depreciation, depletion and amortization", ["operating_income", "dna"]),
    "ebitda_margin": ("EBITDA / revenue", ["operating_income", "dna", "revenue"]),
    "adjusted_ebitda": ("EBITDA + stock-based compensation", ["operating_income", "dna", "sbc"]),
    "effective_tax_rate": ("Income tax / income before taxes", ["income_tax", "pretax_income"]),
    "net_margin": ("Net income / revenue", ["net_income", "revenue"]),
    "net_income_ex_divestiture_gain": ("Net income minus gain on sale of business taxed at 21%", ["net_income", "gain_on_divestiture"]),
    "share_count_change": ("Change in diluted weighted shares, year on year", ["shares_diluted"]),
    "sbc_pct_revenue": ("Stock-based compensation / revenue", ["sbc", "revenue"]),
    "sbc_pct_cfo": ("Stock-based compensation / operating cash flow", ["sbc", "cfo"]),
    "capex_pct_revenue": ("Additions to PP&E / revenue", ["capex", "revenue"]),
    "capex_to_depreciation": ("Additions to PP&E / depreciation", ["capex", "depreciation"]),
    "capex_total_cash": ("Additions to PP&E + additions to investments and advances", ["capex", "investments_advances"]),
    "dna_pct_revenue": ("D&A / revenue", ["dna", "revenue"]),
    "fcf": ("Operating cash flow minus additions to PP&E", ["cfo", "capex"]),
    "fcf_total_capex": ("Operating cash flow minus total cash capex (PP&E + investments and advances)",
                        ["cfo", "capex", "investments_advances"]),
    "fcf_margin": ("Free cash flow (operating cash flow minus additions to PP&E) / revenue", ["cfo", "capex", "revenue"]),
    "fcf_conversion": ("Free cash flow / net income", ["cfo", "capex", "net_income"]),
    "cfo_to_net_income": ("Operating cash flow / net income", ["cfo", "net_income"]),
    "fcf_less_sbc": ("Operating cash flow minus additions to PP&E minus stock-based compensation", ["cfo", "capex", "sbc"]),
    "fcf_less_sbc_margin": ("(Free cash flow minus SBC) / revenue", ["cfo", "capex", "sbc", "revenue"]),
    "fcf_per_share": ("Free cash flow / diluted weighted shares", ["cfo", "capex", "shares_diluted"]),
    "shareholder_returns": ("Share repurchases + dividends paid", ["buybacks", "dividends_paid"]),
    "shareholder_returns_pct_fcf": ("(Share repurchases + dividends) / free cash flow (CFO minus PP&E additions)",
                                    ["buybacks", "dividends_paid", "cfo", "capex"]),
    "shareholder_returns_pct_fcf_total_capex": ("(Share repurchases + dividends) / FCF after total cash capex",
                                                ["buybacks", "dividends_paid", "cfo", "capex", "investments_advances"]),
    "dividend_cover_fcf": ("Free cash flow (CFO minus PP&E additions) / dividends paid", ["cfo", "capex", "dividends_paid"]),
    "cash_and_investments": ("Cash and equivalents + short-term investments", ["cash", "short_term_investments"]),
    "working_capital": ("Current assets minus current liabilities", ["current_assets", "current_liabilities"]),
    "operating_working_capital": ("Receivables + inventory minus payables", ["receivables", "inventory", "payables"]),
    "operating_working_capital_pct_revenue": ("Operating working capital / revenue", ["receivables", "inventory", "payables", "revenue"]),
    "dso": ("Receivables / revenue x 365 (year-end balance)", ["receivables", "revenue"]),
    "dio": ("Inventory / cost of revenue x 365 (year-end balance)", ["inventory", "cost_of_revenue"]),
    "dpo": ("Payables / cost of revenue x 365 (year-end balance)", ["payables", "cost_of_revenue"]),
    "ccc": ("DSO + DIO minus DPO", ["receivables", "inventory", "payables", "revenue", "cost_of_revenue"]),
    "inventory_turnover": ("Cost of revenue / inventory", ["cost_of_revenue", "inventory"]),
    "current_ratio": ("Current assets / current liabilities", ["current_assets", "current_liabilities"]),
    "quick_ratio": ("(Cash and short-term investments + receivables) / current liabilities",
                    ["cash", "short_term_investments", "receivables", "current_liabilities"]),
    "goodwill_and_intangibles": ("Goodwill + intangible assets", ["goodwill", "intangibles"]),
    "goodwill_intangibles_pct_assets": ("(Goodwill + intangibles) / total assets", ["goodwill", "intangibles", "total_assets"]),
    "total_debt": ("Long-term debt + short-term debt and current portion", ["long_term_debt", "short_term_debt"]),
    "net_debt": ("Total debt minus cash and short-term investments", ["long_term_debt", "short_term_debt", "cash", "short_term_investments"]),
    "net_debt_to_ebitda": ("Net debt / EBITDA", ["long_term_debt", "short_term_debt", "cash", "operating_income", "dna"]),
    "debt_to_equity": ("Total debt / shareholders' equity", ["long_term_debt", "short_term_debt", "equity"]),
    "interest_coverage": ("Operating income / interest expense", ["operating_income", "interest_expense"]),
    "invested_capital": ("Shareholders' equity + total debt minus cash and short-term investments",
                         ["equity", "long_term_debt", "short_term_debt", "cash", "short_term_investments"]),
    "nopat": ("Operating income x (1 minus effective tax rate, kept within 0% to 35%)", ["operating_income", "income_tax", "pretax_income"]),
    "roic": ("NOPAT / average invested capital (equity + debt minus cash, this year and last)",
             ["operating_income", "income_tax", "pretax_income", "equity", "long_term_debt", "short_term_debt", "cash"]),
    "roic_normalized": ("Normalized operating income after tax / average invested capital",
                        ["operating_income", "amort_intangibles", "equity", "long_term_debt", "cash"]),
    "roe": ("Net income / average shareholders' equity (this year and last)", ["net_income", "equity"]),
    "roa": ("Net income / average total assets", ["net_income", "total_assets"]),
    "fy_end_price": ("Closing share price on the fiscal year-end date", []),
    "market_cap_hist": ("Year-end price x diluted weighted shares", ["shares_diluted"]),
    "pe_hist": ("Year-end market cap / net income", ["shares_diluted", "net_income"]),
    "ev_sales_hist": ("Year-end enterprise value / revenue", ["shares_diluted", "revenue", "long_term_debt", "cash"]),
    "ev_ebitda_hist": ("Year-end enterprise value / EBITDA", ["shares_diluted", "operating_income", "dna", "long_term_debt", "cash"]),
    "p_fcf_hist": ("Year-end market cap / free cash flow (CFO minus PP&E additions)", ["shares_diluted", "cfo", "capex"]),
}

GROWTH = {"revenue_growth": "revenue", "gross_profit_growth": "gross_profit", "rnd_growth": "rnd", "sga_growth": "sga",
          "core_opex_growth": "core_opex", "total_opex_growth": "total_opex", "operating_income_growth": "operating_income",
          "net_income_growth": "net_income", "eps_growth": "eps_diluted", "fcf_growth": "fcf"}


def describe(key, labels):
    """(formula or None, [input line items]) for a series key. labels maps concept key -> filing label."""
    if key in DERIVED:
        return DERIVED[key]
    if key in GROWTH:
        base = GROWTH[key]
        f, ins = DERIVED.get(base, (None, [base]))
        return (f"Year-on-year change in {labels.get(base, base).lower()}", ins)
    return (None, [key])


def filing_span(forms_by_period, periods):
    """'Form 10-K FY2021 to FY2025' from the forms that carried each period's values."""
    seen = [p for p in periods if forms_by_period.get(p)]
    if not seen:
        return None
    forms = sorted({forms_by_period[p] for p in seen})
    form = forms[0] if len(forms) == 1 else "/".join(forms)
    return f"Form {form} {seen[0]}" + (f" to {seen[-1]}" if len(seen) > 1 else "")
