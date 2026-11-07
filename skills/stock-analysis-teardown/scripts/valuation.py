#!/usr/bin/env python3
"""Part 4 valuation: cost of capital, bull/base/bear DCF, reverse DCF, sensitivity, football field.

usage:
  valuation.py init RUN_DIR     write data/valuation_inputs.json pre-filled from metrics (the agent edits it)
  valuation.py run  RUN_DIR     compute data/valuation.json and add valuation tokens to metrics.json

Cash flow definition. Scenario margins are owner free cash flow = operating cash flow - capex -
stock-based compensation, as a share of revenue. SBC is treated as a real cost because it is
paid in shares. Operating cash flow is after interest paid, so before discounting at the WACC
the script adds back after-tax interest (cost of debt x debt x (1 - tax)) to get free cash flow
to the firm. Without that, interest would be counted twice: once in the cash flow and again
when debt is subtracted from enterprise value. Debt is held at its latest level unless the
inputs give `debt_path_m` (10 yearly balances) for a company that will borrow to build.
Scenario inputs are yearly revenue growth and owner-FCF margin paths (10 years; a shorter
list repeats its last value). Discounting is end of year. Terminal value is Gordon growth.

Three models (`model` in the inputs):
  simple  revenue growth x owner-FCF margin paths (the default for non-cyclical companies)
  driver  a segment model for commodity businesses: volume x (price deck x realization + offset)
          minus unit and fixed costs gives segment EBITDA; minus tax on EBIT, capex and working
          capital gives free cash flow to the firm. Price decks (Brent, gas, refining margin, a
          chemical margin) are per scenario, so the DCF moves with the commodity. Adds driver
          sensitivities, a volume sensitivity, a reverse DCF on the price deck and a SOTP.
  fcfe    owner FCF discounted at the cost of equity with no debt bridge (banks and insurers,
          where debt is raw material, not financing)

Equity bridge. Enterprise value minus net debt minus minority interests minus other claims
(unfunded pensions, preferred) gives equity value. Every item is in the output with its reason.

Probabilities. Each scenario needs `probability_reason`, tied to evidence such as where the
futures strip sits against each deck. The defaults 25/50/25 are only a starting point.

Equity floor. A shareholder cannot lose more than 100%. When a scenario's enterprise value is
below net debt, the equity is wiped out: the per-share value is floored at zero, the raw
negative residual is kept as `per_share_raw`, and the probability-weighted value uses the
floored numbers.

Cost of equity = risk-free + adjusted beta x equity risk premium.
Adjusted beta = 0.67 x raw beta + 0.33 (Blume), raw beta from fetch_market.py.
Cost of debt is what the company would pay to borrow today. Set `cost_of_debt` in the inputs
to the rate on its newest borrowing (or the straight-debt yield of its converts, since a
low coupon is paid for with an equity option). Without it, the fallback is last fiscal year
interest expense / average total debt, capped at risk-free + 6%. If that falls below the
risk-free rate (zero-coupon converts, capitalized interest, debt raised late in the year),
the run stops: no company borrows below the government, so the number is an artifact.
Weights use market cap and latest total debt.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import locked, log, read_json, run_paths, update_run, write_json  # noqa: E402

YEARS = 10


def V(m, key):
    v = m["values"].get(key)
    return v["v"] if v else None


def path(lst, n=YEARS):
    lst = list(lst or [])
    if not lst:
        return [0.0] * n
    return (lst + [lst[-1]] * n)[:n]


def fade(start, end, n=YEARS):
    return [start + (end - start) * i / (n - 1) for i in range(n)]


def init(run_dir):
    p = run_paths(run_dir)
    m = read_json(os.path.join(p["data"], "metrics.json"))
    last = m["meta"]["display_periods"][-1]
    g_ttm = V(m, "revenue_growth@TTM") or V(m, f"revenue_growth@{last}") or 0.08
    g0 = max(min(g_ttm, 0.40), -0.10)
    hist_margins = [v for k, v in ((k, x["v"]) for k, x in m["values"].items() if k.startswith("fcf_less_sbc_margin@FY"))]
    m_now = (V(m, "fcf@TTM") - (V(m, "sbc@TTM") or 0)) / V(m, "revenue@TTM") if V(m, "fcf@TTM") and V(m, "revenue@TTM") else (hist_margins[-1] if hist_margins else 0.10)
    m_best = max(hist_margins) if hist_margins else m_now
    tg = 0.03
    inputs = {
        "_read_me": "Edit every number and write the reason next to it. Growth and margins are fractions. "
                    "Margins are owner FCF (CFO - capex - SBC) / revenue, after interest; the script adds after-tax interest back "
                    "before discounting at WACC. Lists cover years 1-10; a short list repeats its last value.",
        "erp": 0.05, "erp_reason": "Long-run US equity risk premium assumption (Damodaran's implied ERP has ranged roughly 4-6%).",
        "beta_override": None, "beta_reason": "Leave null to use the adjusted 5-year weekly beta.",
        "extra_shares_m": 0, "extra_shares_reason": "Millions of shares to count on top of common, such as convertible "
                         "preferred as converted. Per-share values, market cap and the reverse DCF all use this basis.",
        "eps_key": "eps@TTM", "eps_key_reason": "EPS behind the peer P/E bar. If the TTM holds a one-off gain or loss, "
                  "record a clean EPS with metrics.py add and put its key here.",
        "terminal_growth": tg, "terminal_growth_reason": "Long-run nominal growth near GDP.",
        "cost_of_debt": None, "cost_of_debt_reason": "Pre-tax rate the company would pay to borrow today: the rate on "
                        "its newest loan or bond, or the straight-debt yield of its converts. Leave null to use "
                        "historical interest / debt, which stops the run if it is below the risk-free rate.",
        "tax_rate": 0.21,
        "debt_path_m": None, "debt_path_reason": "Leave null to hold debt at its latest level for the interest add-back. "
                        "Give 10 yearly balances ($M) when the company will borrow to fund a build.",
        "scenarios": {
            "bear": {"probability": 0.25, "revenue_growth": [round(x, 4) for x in fade(g0 * 0.4, tg)],
                     "fcf_margin": [round(x, 4) for x in fade(m_now, m_now * 0.8)],
                     "narrative": "TODO: what has to go wrong"},
            "base": {"probability": 0.5, "revenue_growth": [round(x, 4) for x in fade(g0 * 0.8, tg)],
                     "fcf_margin": [round(x, 4) for x in fade(m_now, max(m_now, (m_now + m_best) / 2))],
                     "narrative": "TODO: the central case and why"},
            "bull": {"probability": 0.25, "revenue_growth": [round(x, 4) for x in fade(g0 * 1.1, tg + 0.01)],
                     "fcf_margin": [round(x, 4) for x in fade(m_now, max(m_best, m_now) * 1.15)],
                     "narrative": "TODO: what has to go right"},
        },
        "reverse_dcf": {"terminal_fcf_margin": round(max(m_best, m_now), 4),
                        "reason": "Margin the business could plausibly reach at maturity (used when TTM owner FCF is too small)."},
        "analyst_targets": {"low": None, "mean": None, "high": None, "count": None, "source": None, "date": None},
        "exclude_from_football_field": [],
        "model": "simple", "model_reason": "simple for most companies; driver when the sector pack says so (commodity "
                 "producers); fcfe for banks and insurers",
        "minority_interest_m": 0, "other_claims_m": 0, "bridge_reason": "Minority interests and other claims on "
                 "enterprise value (unfunded pensions, preferred) from the latest balance sheet",
        "driver": None,
    }
    for sc in inputs["scenarios"].values():
        sc["probability_reason"] = "TODO: why this probability (futures strip, guidance, base rates)"
    pack = read_json(os.path.join(p["data"], "sector.json"), {}) or {}
    if pack.get("dcf_model") == "driver":
        inputs["model"] = "driver"
        inputs["driver"] = pack.get("driver_template")
    out = os.path.join(p["data"], "valuation_inputs.json")
    if os.path.exists(out):
        log(f"{out} already exists; not overwriting")
    else:
        write_json(out, inputs)
        log(f"wrote {out}")
    print(out)


def dcf(rev0, growth, margin, wacc, g, years=YEARS, addback=None):
    """addback: after-tax interest per year (millions) added to owner FCF to get FCF to the firm."""
    rev, pv, rows = rev0, 0.0, []
    addback = addback or [0.0] * years
    for t in range(1, years + 1):
        rev = rev * (1 + growth[t - 1])
        fcf = rev * margin[t - 1] + addback[t - 1]
        disc = (1 + wacc) ** t
        pv += fcf / disc
        rows.append({"year": t, "revenue": rev, "fcf": fcf, "pv": fcf / disc})
    tv = rows[-1]["fcf"] * (1 + g) / (wacc - g)
    pv_tv = tv / (1 + wacc) ** years
    return pv + pv_tv, rows, pv_tv


def solve(fn, target, lo, hi, iters=200):
    flo, fhi = fn(lo) - target, fn(hi) - target
    if flo * fhi > 0:
        return None
    for _ in range(iters):
        mid = (lo + hi) / 2
        fm = fn(mid) - target
        if abs(fm) < 1e-6 * max(1.0, abs(target)):
            return mid
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def seg_ebitda(seg, decks, scen, t, shift=None, vol_factor=1.0):
    """Segment EBITDA (millions) in year t (0-based) under a scenario. shift: {deck: multiplier}."""
    if seg.get("type") == "fixed":
        e = path(seg.get("ebitda_m") if not isinstance(seg.get("ebitda_m"), dict) else seg["ebitda_m"].get(scen))[t]
        return e
    vol = path(seg.get("volume") if not isinstance(seg.get("volume"), dict) else seg["volume"].get(scen))[t]
    vol *= vol_factor * (seg.get("volume_factor", {}) or {}).get(scen, 1.0)
    price = 0.0
    for drv in seg.get("drivers") or []:
        deck = path(decks.get(drv["deck"], {}).get(scen))[t] * ((shift or {}).get(drv["deck"], 1.0))
        price += deck * drv.get("realization", 1.0) * drv.get("weight", 1.0)
    price += seg.get("price_offset", 0.0)
    unit_cost = path(seg.get("unit_cost") or [0.0])[t]
    fixed = path(seg.get("fixed_cost_m") or [0.0])[t]
    return vol * (price - unit_cost) * seg.get("scale", 1.0) - fixed


def driver_model(drv, scen, wacc, g, years=YEARS, shift=None, vol_factor=1.0):
    """FCFF by segment. Returns ev, rows, pv_tv, per-segment PV, year-1 EBITDA by segment."""
    decks = drv.get("price_decks") or {}
    segs = drv.get("segments") or {}
    rows, pv, seg_pv = [], 0.0, {k: 0.0 for k in segs}
    prev_ebitda = None
    last_seg_fcf = {}
    for t in range(years):
        tot = {"ebitda": 0.0, "tax": 0.0, "capex": 0.0, "dwc": 0.0, "fcf": 0.0}
        seg_out = {}
        for name, seg in segs.items():
            e = seg_ebitda(seg, decks, scen, t, shift, vol_factor)
            da = path(seg.get("dna_m") or [0.0])[t]
            cap = path(seg.get("capex_m") if not isinstance(seg.get("capex_m"), dict) else seg["capex_m"].get(scen))[t]
            tax = max(e - da, 0.0) * seg.get("tax_rate", drv.get("tax_rate", 0.25))
            f = e - tax - cap
            seg_out[name] = {"ebitda": e, "tax": tax, "capex": cap, "fcf": f}
            for k, v in (("ebitda", e), ("tax", tax), ("capex", cap), ("fcf", f)):
                tot[k] += v
        corp = path(drv.get("corporate_cost_m") or [0.0])[t]
        tot["ebitda"] -= corp
        tot["fcf"] -= corp * (1 - drv.get("tax_rate", 0.25))
        if prev_ebitda is not None:
            tot["dwc"] = (tot["ebitda"] - prev_ebitda) * drv.get("wc_pct_of_ebitda_change", 0.0)
            tot["fcf"] -= tot["dwc"]
        prev_ebitda = tot["ebitda"]
        disc = (1 + wacc) ** (t + 1)
        pv += tot["fcf"] / disc
        for name in segs:
            seg_pv[name] += seg_out[name]["fcf"] / disc
        rows.append({"year": t + 1, **tot, "pv": tot["fcf"] / disc, "segments": seg_out})
        last_seg_fcf = {n: o["fcf"] for n, o in seg_out.items()}
    # terminal value on a normalized year: the average of the last three years, so a deck spike in year 10
    # does not become a perpetuity
    term = sum(r["fcf"] for r in rows[-3:]) / 3
    tv = term * (1 + g) / (wacc - g)
    pv_tv = tv / (1 + wacc) ** years
    tot_last = sum(last_seg_fcf.values()) or 1.0
    for n in seg_pv:
        seg_pv[n] += pv_tv * (last_seg_fcf.get(n, 0.0) / tot_last)
    y1 = {n: o["ebitda"] for n, o in rows[0]["segments"].items()}
    return pv + pv_tv, rows, pv_tv, seg_pv, y1


def run(run_dir):
    p = run_paths(run_dir)
    data = p["data"]
    m = read_json(os.path.join(data, "metrics.json"))
    inp = read_json(os.path.join(data, "valuation_inputs.json"))
    if not inp:
        sys.exit("run valuation.py init first and edit data/valuation_inputs.json")
    meta = m["meta"]
    last = meta["display_periods"][-1]
    fx = meta.get("fx_reporting_to_price") or 1.0
    adr = meta.get("adr_ratio") or 1.0

    rf = V(m, "risk_free_rate") or 0.045
    raw_beta = V(m, "beta")
    beta = inp.get("beta_override") or (0.67 * raw_beta + 0.33 if raw_beta is not None else 1.0)
    erp = inp.get("erp", 0.05)
    ke = rf + beta * erp
    debt = V(m, "total_debt@LATEST") or 0.0
    cash = V(m, "cash_and_investments@LATEST") or 0.0
    mcap = V(m, "market_cap_reporting")
    ie = V(m, f"interest_expense@{last}")
    prev = meta["display_periods"][-2] if len(meta["display_periods"]) > 1 else last
    avg_debt = ((V(m, f"total_debt@{last}") or 0) + (V(m, f"total_debt@{prev}") or 0)) / 2
    kd_hist = (ie / avg_debt) if ie and avg_debt else None
    kd_set = inp.get("cost_of_debt")
    if kd_set is not None:
        kd, kd_basis = float(kd_set), "set"
        if kd < rf:
            sys.exit(f"cost_of_debt {kd:.3f} is below the {rf:.3f} risk-free rate; no company borrows below "
                     f"the government. Use the rate on its newest borrowing")
    elif kd_hist is not None and kd_hist < rf:
        sys.exit(f"historical interest / average debt is {kd_hist:.3f}, below the {rf:.3f} risk-free rate. "
                 f"That is an artifact of low-coupon converts, capitalized interest or debt raised late in the "
                 f"year, not what the company pays to borrow. Set cost_of_debt in valuation_inputs.json to the "
                 f"rate on its newest borrowing (or the straight-debt yield of its converts) and say why in "
                 f"cost_of_debt_reason")
    else:
        kd = min(kd_hist, rf + 0.06) if kd_hist is not None else rf + 0.015
        kd_basis = "historical" if kd_hist is not None else "default"
        log(f"cost of debt {kd:.3f} from {kd_basis} interest / debt; set cost_of_debt if the company "
            f"borrows at a different rate today")
    t = inp.get("tax_rate", 0.21)
    # convertible preferred, or other shares that convert at no cost, counted as common (millions of shares)
    extra = float(inp.get("extra_shares_m") or 0.0)
    px_rep = (V(m, "price") or 0.0) / ((fx or 1.0) * (adr or 1.0))
    if extra and mcap:
        mcap = mcap + extra * px_rep
    E, D = (mcap or 0.0), debt
    wacc = (E / (E + D)) * ke + (D / (E + D)) * kd * (1 - t) if (E + D) > 0 else ke
    g = inp.get("terminal_growth", 0.03)
    if wacc <= g + 0.01:
        log(f"WACC {wacc:.3f} is too close to terminal growth {g}; raising WACC floor to g + 2%")
        wacc = g + 0.02
    shares = (V(m, "shares_outstanding@LATEST") or 0.0) + extra or None
    rev0 = V(m, "revenue@TTM") or V(m, f"revenue@{last}")
    net_debt = debt - cash
    price = V(m, "price")
    ev_now = V(m, "enterprise_value")
    if ev_now and extra:
        ev_now = ev_now + extra * px_rep   # same share basis as the per-share values

    minority = float(inp.get("minority_interest_m") or 0.0)
    other_claims = float(inp.get("other_claims_m") or 0.0)
    model = inp.get("model") or "simple"
    drv = inp.get("driver") or {}
    if model == "driver" and "TODO" in json.dumps(drv):
        log("WARNING: driver model still has TODO values, so this run uses the simple model to keep the tokens alive. "
            "part5-dcf must fill every TODO; validate.py fails the deck until then")
        model = "simple"
    if model == "driver" and not drv.get("segments"):
        sys.exit("model is 'driver' but driver.segments is empty; fill the segment model from the sector pack template")

    def per_share_raw(ev):
        if model == "fcfe":
            return ev / shares * fx * adr if shares else None
        return (ev - net_debt - minority - other_claims) / shares * fx * adr if shares else None

    def per_share(ev):
        # a shareholder's loss stops at 100%: equity worth less than nothing is worth nothing
        v = per_share_raw(ev)
        return max(v, 0.0) if v is not None else None

    debt_path = path(inp.get("debt_path_m") or [debt])
    addback = [kd * d * (1 - t) for d in debt_path]

    disc_rate = ke if model == "fcfe" else wacc
    if model == "fcfe":
        addback = [0.0] * YEARS

    scen_out = {}
    seg_values = {}
    for name, sc in inp["scenarios"].items():
        if model == "driver":
            ev, rows, pv_tv, seg_pv, y1 = driver_model(drv, name, wacc, g)
            ps, raw = per_share(ev), per_share_raw(ev)
            seg_values[name] = {"pv": seg_pv, "ebitda_y1": y1}
            scen_out[name] = {"probability": sc.get("probability"), "probability_reason": sc.get("probability_reason"),
                              "narrative": sc.get("narrative"), "ev": ev, "equity_value": ev - net_debt - minority - other_claims,
                              "per_share": ps, "per_share_raw": raw, "equity_wiped_out": raw is not None and raw < 0,
                              "upside": (ps / price - 1) if ps is not None and price else None,
                              "terminal_value_share_of_ev": pv_tv / ev if ev else None,
                              "revenue_cagr_10y": None, "year10_revenue": None, "year10_fcf_margin": None,
                              "ebitda_y1": rows[0]["ebitda"], "fcf_y1": rows[0]["fcf"], "projection": rows,
                              "decks_y1": {d: path(v.get(name))[0] for d, v in (drv.get("price_decks") or {}).items()}}
            continue
        gr, mg = path(sc["revenue_growth"]), path(sc["fcf_margin"])
        ev, rows, pv_tv = dcf(rev0, gr, mg, disc_rate, g, addback=addback)
        ps, raw = per_share(ev), per_share_raw(ev)
        scen_out[name] = {"probability": sc.get("probability"), "probability_reason": sc.get("probability_reason"),
                          "narrative": sc.get("narrative"), "ev": ev,
                          "equity_value": ev - net_debt - minority - other_claims, "per_share": ps, "per_share_raw": raw,
                          "equity_wiped_out": raw is not None and raw < 0,
                          "upside": (ps / price - 1) if ps is not None and price else None,
                          "terminal_value_share_of_ev": pv_tv / ev if ev else None,
                          "revenue_cagr_10y": (rows[-1]["revenue"] / rev0) ** (1 / YEARS) - 1,
                          "year10_revenue": rows[-1]["revenue"], "year10_fcf_margin": mg[-1], "projection": rows,
                          "inputs": {"revenue_growth": gr, "fcf_margin": mg}}
    probs = [s["probability"] or 0 for s in scen_out.values()]
    weighted = sum((s["probability"] or 0) * (s["per_share"] or 0) for s in scen_out.values()) / sum(probs) if sum(probs) else None

    # sensitivity on the base case
    sens = None
    if "base" in inp["scenarios"]:
        b = inp["scenarios"]["base"]
        # not rounded: a row label must print the same as the WACC token on the slide (10.75% rounded
        # first prints 10.8% in the table while the unrounded 10.749% prints 10.7% in the text)
        ws = [wacc + d for d in (-0.01, -0.005, 0, 0.005, 0.01)]
        gs = [round(g + d, 4) for d in (-0.01, -0.005, 0, 0.005, 0.01)]
        grid = []
        for w in ws:
            row = []
            for gg in gs:
                if w <= gg + 0.005:
                    row.append(None)
                else:
                    if model == "driver":
                        ev = driver_model(drv, "base", w, gg)[0]
                    else:
                        ev, _, _ = dcf(rev0, path(b["revenue_growth"]), path(b["fcf_margin"]), w, gg, addback=addback)
                    row.append(per_share(ev))
            grid.append(row)
        sens = {"wacc": ws, "terminal_growth": gs, "per_share": grid}

    # driver sensitivities: each price deck and volume moved on its own, base case
    driver_sens, sotp, rev_deck = {}, None, {}
    if model == "driver" and "base" in inp["scenarios"]:
        steps = drv.get("sensitivity_steps") or [-0.2, -0.1, 0.0, 0.1, 0.2]
        for d in (drv.get("price_decks") or {}):
            base_y1 = path(drv["price_decks"][d].get("base"))[0]
            driver_sens[d] = {"deck_y1": [base_y1 * (1 + x) for x in steps], "change": steps,
                              "per_share": [per_share(driver_model(drv, "base", wacc, g, shift={d: 1 + x})[0]) for x in steps]}
        vsteps = [-0.1, -0.05, 0.0, 0.05, 0.1]
        driver_sens["volume"] = {"change": vsteps,
                                 "per_share": [per_share(driver_model(drv, "base", wacc, g, vol_factor=1 + x)[0]) for x in vsteps]}
        # SOTP: each segment at its multiple of year-1 base EBITDA, and the DCF value by segment
        mult = drv.get("sotp_multiples") or {}
        y1 = seg_values["base"]["ebitda_y1"]
        parts, total = [], 0.0
        for n, e in y1.items():
            mx = (mult.get(n) or {}).get("ev_ebitda")
            v = e * mx if mx is not None else None
            total += v or 0.0
            parts.append({"segment": n, "ebitda_y1": e, "ev_ebitda": mx, "reason": (mult.get(n) or {}).get("reason"),
                          "value": v, "dcf_value": seg_values["base"]["pv"].get(n)})
        corp = path(drv.get("corporate_cost_m") or [0.0])[0]
        cm = (mult.get("corporate") or {}).get("ev_ebitda") or (sum(p_["ev_ebitda"] or 0 for p_ in parts) / max(1, len(parts)))
        total -= corp * cm
        sotp = {"parts": parts, "corporate_cost": corp, "corporate_multiple": cm, "ev": total,
                "equity_value": total - net_debt - minority - other_claims, "per_share": per_share(total),
                "upside": (per_share(total) / price - 1) if per_share(total) is not None and price else None}
        # reverse DCF on the price deck: the multiple of the base deck that today's EV implies
        main_deck = drv.get("reverse_deck") or next(iter(drv.get("price_decks") or {}), None)
        if main_deck and ev_now:
            x = solve(lambda k: driver_model(drv, "base", wacc, g, shift={main_deck: k})[0], ev_now + minority + other_claims, 0.2, 3.0)
            if x is not None:
                rev_deck = {"deck": main_deck, "scale": x,
                            "implied_y1": path(drv["price_decks"][main_deck].get("base"))[0] * x,
                            "implied_path": [v * x for v in path(drv["price_decks"][main_deck].get("base"))]}

    # reverse DCF: what does today's enterprise value assume?
    rev_out = {}
    fcf_ttm = V(m, "fcf@TTM")
    sbc_ttm = V(m, "sbc@TTM") or 0.0
    owner = (fcf_ttm - sbc_ttm) if fcf_ttm is not None else None
    firm_fcf = owner + addback[0] if owner is not None else None
    if ev_now and firm_fcf and firm_fcf > 0:
        def ev_for_growth(x):
            v, fcf = 0.0, firm_fcf
            for yr in range(1, YEARS + 1):
                fcf *= (1 + x)
                v += fcf / (1 + wacc) ** yr
            return v + fcf * (1 + g) / (wacc - g) / (1 + wacc) ** YEARS
        x = solve(ev_for_growth, ev_now, -0.5, 1.5)
        rev_out["implied_owner_fcf_cagr"] = x
        rev_out["owner_fcf_ttm"] = owner
    tm = (inp.get("reverse_dcf") or {}).get("terminal_fcf_margin")
    if ev_now and tm and rev0:
        m0 = owner / rev0 if owner is not None else tm
        def ev_for_rev_growth(x):
            ev, _, _ = dcf(rev0, [x] * YEARS, fade(m0, tm), wacc, g, addback=addback)
            return ev
        x = solve(ev_for_rev_growth, ev_now, -0.3, 1.5)
        rev_out["implied_revenue_cagr"] = x
        rev_out["terminal_fcf_margin"] = tm
        rev_out["implied_year10_revenue"] = rev0 * (1 + x) ** YEARS if x is not None else None
    hist_cagr = V(m, "revenue_cagr")
    rev_out["historical_revenue_cagr"] = hist_cagr

    # football field (price currency, per share)
    ff = []
    if V(m, "low_52w") and V(m, "high_52w"):
        ff.append({"label": "52-week range", "low": V(m, "low_52w"), "high": V(m, "high_52w"), "kind": "market"})
    if all(s in scen_out for s in ("bear", "bull")):
        ff.append({"label": "DCF bear to bull", "low": scen_out["bear"]["per_share"], "high": scen_out["bull"]["per_share"],
                   "mid": scen_out.get("base", {}).get("per_share"), "kind": "dcf"})
    if sotp and sotp.get("per_share") is not None:
        ff.append({"label": "Sum of the parts (segment EV/EBITDA)", "low": sotp["per_share"] * 0.9,
                   "high": sotp["per_share"] * 1.1, "mid": sotp["per_share"], "kind": "sotp"})
    peers = read_json(os.path.join(data, "peers.json"), {}) or {}
    prow = [r for r in peers.get("rows", [])[1:]]
    eps_key = inp.get("eps_key") or "eps@TTM"
    ebitda, eps, rev_ttm = V(m, "ebitda@TTM"), V(m, eps_key), V(m, "revenue@TTM")

    def rng(col):
        xs = [r[col] for r in prow if isinstance(r.get(col), (int, float)) and r[col] > 0]
        return (min(xs), max(xs)) if xs else None
    r = rng("ev_ebitda_ttm")
    if r and ebitda and ebitda > 0:
        ff.append({"label": f"Peer EV/EBITDA {r[0]:.0f}x to {r[1]:.0f}x", "low": per_share(r[0] * ebitda),
                   "high": per_share(r[1] * ebitda), "kind": "peers"})
    r = rng("ev_sales_ttm")
    if r and rev_ttm:
        ff.append({"label": f"Peer EV/Sales {r[0]:.1f}x to {r[1]:.1f}x", "low": per_share(r[0] * rev_ttm),
                   "high": per_share(r[1] * rev_ttm), "kind": "peers"})
    r = rng("pe_ttm")
    if r and eps and eps > 0:
        basis = "" if eps_key == "eps@TTM" else f" on {m['values'][eps_key].get('label', eps_key)}"
        ff.append({"label": f"Peer P/E {r[0]:.0f}x to {r[1]:.0f}x{basis}", "low": r[0] * eps * fx * adr,
                   "high": r[1] * eps * fx * adr, "kind": "peers"})
    hist = [x["v"] for k, x in m["values"].items() if k.startswith("ev_sales_hist@")]
    if len(hist) >= 3 and rev_ttm:
        ff.append({"label": f"Own EV/Sales history {min(hist):.1f}x to {max(hist):.1f}x",
                   "low": per_share(min(hist) * rev_ttm), "high": per_share(max(hist) * rev_ttm), "kind": "history"})
    at = inp.get("analyst_targets") or {}
    if at.get("low") and at.get("high"):
        ff.append({"label": "Analyst price targets", "low": at["low"], "high": at["high"], "mid": at.get("mean"),
                   "kind": "analysts", "source": at.get("source")})
    ff = [b for b in ff if b["label"] not in set(inp.get("exclude_from_football_field") or [])]

    out = {
        "as_of": meta.get("price_time"), "price": price, "price_currency": meta.get("price_currency"),
        "wacc": {"value": wacc, "cost_of_equity": ke, "cost_of_debt_pre_tax": kd, "cost_of_debt_basis": kd_basis, "cost_of_debt_historical": kd_hist, "risk_free": rf, "beta_raw": raw_beta,
                 "beta_used": beta, "erp": erp, "tax_rate": t, "equity_weight": E / (E + D) if E + D else None},
        "terminal_growth": g, "start_revenue": rev0, "net_debt": net_debt, "shares": shares,
        "scenarios": scen_out, "probability_weighted_per_share": weighted,
        "probability_weighted_upside": (weighted / price - 1) if weighted and price else None,
        "sensitivity": sens, "reverse_dcf": rev_out, "football_field": ff,
        "interest_addback": addback, "debt_path": debt_path,
        "model": model, "discount_rate": disc_rate,
        "bridge": {"enterprise_value_to_equity": "EV - net debt - minority interests - other claims" if model != "fcfe" else "FCFE model: value is equity",
                   "net_debt": net_debt, "minority_interest": minority, "other_claims": other_claims,
                   "reason": inp.get("bridge_reason")},
        "wacc_build": {"risk_free": rf, "risk_free_source": (m["values"].get("risk_free_rate") or {}).get("label"),
                       "beta_raw": raw_beta, "beta_used": beta, "beta_reason": inp.get("beta_reason"),
                       "erp": erp, "erp_reason": inp.get("erp_reason"), "cost_of_equity": ke,
                       "cost_of_debt_pre_tax": kd, "cost_of_debt_basis": kd_basis, "cost_of_debt_reason": inp.get("cost_of_debt_reason"),
                       "tax_rate": t, "equity_weight": E / (E + D) if E + D else None, "debt_weight": D / (E + D) if E + D else None,
                       "wacc": wacc},
        "driver_sensitivity": driver_sens or None,
        "deck_labels": {d: v.get("label") for d, v in (drv.get("price_decks") or {}).items() if isinstance(v, dict) and v.get("label")}, "sotp": sotp, "reverse_deck": rev_deck or None,
        "method": ("Segment driver model: volume x price deck minus costs gives EBITDA; minus tax, capex and working capital gives "
                   "FCF to the firm, discounted at WACC over 10 years, terminal value on the average of years 8-10, less net debt, "
                   "minorities and other claims." if model == "driver" else
                   "FCF to equity (owner FCF) discounted at the cost of equity, no debt bridge." if model == "fcfe" else None) or (
                  "FCF to the firm (owner FCF = CFO - capex - SBC, plus after-tax interest) discounted at WACC, 10 years, "
                  "end-of-year discounting, Gordon terminal value, less net debt, minorities and other claims; per-share value floored at zero."),
    }
    write_json(os.path.join(data, "valuation.json"), out)

    Vv = m["values"]
    def put(k, v, unit, label, ccy=None):
        if v is not None:
            Vv[k] = {"v": v, "unit": unit, "label": label, **({"ccy": ccy} if ccy else {})}
    pc = meta.get("price_currency") if meta.get("price_currency") != meta.get("currency") else None
    put("wacc", wacc, "pct", "Weighted average cost of capital")
    put("cost_of_equity", ke, "pct", "Cost of equity (CAPM)")
    put("cost_of_debt", kd, "pct", "Pre-tax cost of debt")
    put("cost_of_debt_after_tax", kd * (1 - t), "pct", "After-tax cost of debt")
    put("wacc_equity_weight", E / (E + D) if E + D else None, "pct", "Equity weight in WACC (market cap)")
    put("wacc_debt_weight", D / (E + D) if E + D else None, "pct", "Debt weight in WACC (latest total debt)")
    put("interest_addback_y1", addback[0], "money_m", "After-tax interest added back to owner FCF, year 1")
    if raw_beta is not None:
        put("beta_adjusted", 0.67 * raw_beta + 0.33, "ratio", "Adjusted beta (Blume: 0.67 x raw + 0.33)")
    put("beta_used", beta, "ratio", "Beta used in cost of equity" + (" (override)" if inp.get("beta_override") else ""))
    put("erp", erp, "pct", "Equity risk premium assumption")
    put("terminal_growth", g, "pct", "Terminal growth rate")
    for n, s in scen_out.items():
        put(f"dcf_{n}_per_share", s["per_share"], "ps", f"DCF value per share, {n} case", pc)
        put(f"dcf_{n}_per_share_raw", s["per_share_raw"], "ps", f"DCF equity residual per share before the zero floor, {n} case", pc)
        put(f"dcf_{n}_upside", s["upside"], "pct", f"DCF {n} case vs current price")
        put(f"dcf_{n}_revenue_cagr", s["revenue_cagr_10y"], "pct", f"10-year revenue CAGR assumed, {n} case")
        put(f"dcf_{n}_fcf_margin_y10", s["year10_fcf_margin"], "pct", f"Year-10 owner FCF margin assumed, {n} case")
        put(f"dcf_{n}_tv_share", s["terminal_value_share_of_ev"], "pct", f"Terminal value share of EV, {n} case")
    put("dcf_weighted_per_share", weighted, "ps", "Probability-weighted DCF value per share", pc)
    put("dcf_weighted_upside", out["probability_weighted_upside"], "pct", "Probability-weighted value vs current price")
    put("reverse_dcf_owner_fcf_cagr", rev_out.get("implied_owner_fcf_cagr"), "pct",
        "Owner FCF growth for 10 years implied by today's enterprise value")
    put("reverse_dcf_revenue_cagr", rev_out.get("implied_revenue_cagr"), "pct",
        "Revenue growth for 10 years implied by today's enterprise value")
    put("reverse_dcf_terminal_margin", rev_out.get("terminal_fcf_margin"), "pct", "Terminal owner FCF margin used in the reverse DCF")
    put("owner_fcf@TTM", owner, "money_m", "Owner FCF, TTM (CFO - capex - SBC)")
    put("discount_rate", disc_rate, "pct", "Discount rate used in the DCF (" + ("cost of equity, FCFE" if model == "fcfe" else "WACC, FCFF") + ")")
    put("bridge_minority_interest", minority, "money_m", "Minority interests subtracted from EV")
    put("bridge_other_claims", other_claims, "money_m", "Other claims subtracted from EV (pensions, preferred)")
    # returns against the cost of capital, every display year
    for per in meta["display_periods"]:
        roe_v, roic_v = V(m, f"roe@{per}"), V(m, f"roic@{per}")
        if roe_v is not None:
            put(f"roe_spread@{per}", roe_v - ke, "pp", f"ROE minus cost of equity, {per}")
        if roic_v is not None:
            put(f"roic_spread@{per}", roic_v - wacc, "pp", f"ROIC minus WACC, {per}")
    if sotp:
        put("sotp_per_share", sotp["per_share"], "ps", "Sum-of-the-parts value per share", pc)
        put("sotp_upside", sotp["upside"], "pct", "Sum-of-the-parts value vs current price")
        put("sotp_ev", sotp["ev"], "money_m", "Sum-of-the-parts enterprise value")
        for prt in sotp["parts"]:
            put(f"sotp_{prt['segment']}_value", prt["value"], "money_m", f"SOTP value, {prt['segment']}")
            put(f"sotp_{prt['segment']}_ev_ebitda", prt["ev_ebitda"], "x", f"SOTP EV/EBITDA multiple, {prt['segment']}")
            put(f"sotp_{prt['segment']}_ebitda_y1", prt["ebitda_y1"], "money_m", f"Base-case year-1 EBITDA, {prt['segment']}")
    for d, sv in (driver_sens or {}).items():
        if d == "volume":
            put("sens_volume_minus10_per_share", sv["per_share"][0], "ps", "Base value per share with volumes 10% lower", pc)
            put("sens_volume_plus10_per_share", sv["per_share"][-1], "ps", "Base value per share with volumes 10% higher", pc)
            continue
        put(f"sens_{d}_low_per_share", sv["per_share"][0], "ps", f"Base value per share with the {d} deck {sv['change'][0]:+.0%}", pc)
        put(f"sens_{d}_high_per_share", sv["per_share"][-1], "ps", f"Base value per share with the {d} deck {sv['change'][-1]:+.0%}", pc)
    if rev_deck:
        put("reverse_deck_scale", rev_deck["scale"], "x", f"Multiple of the base {rev_deck['deck']} deck that today's EV implies")
        put("reverse_deck_y1", rev_deck["implied_y1"], "num", f"Year-1 {rev_deck['deck']} implied by today's EV")
    for n, s_ in scen_out.items():
        put(f"dcf_{n}_probability", s_["probability"], "pct", f"Probability, {n} case")
        if s_.get("ebitda_y1") is not None:
            put(f"dcf_{n}_ebitda_y1", s_["ebitda_y1"], "money_m", f"Year-1 EBITDA, {n} case")
    write_json(os.path.join(data, "metrics.json"), m)
    update_run(run_dir, phases={"valuation_model": "done"})
    log(json.dumps({"wacc": round(wacc, 4), "ke": round(ke, 4), "beta": round(beta, 2),
                    "per_share": {n: round(s["per_share"], 2) if s["per_share"] is not None else None for n, s in scen_out.items()},
                    "per_share_raw": {n: round(s["per_share_raw"], 2) if s["per_share_raw"] is not None else None for n, s in scen_out.items()},
                    "weighted": round(weighted, 2) if weighted else None, "price": price,
                    "reverse": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rev_out.items()}}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["init", "run"])
    ap.add_argument("run_dir")
    a = ap.parse_args()
    if a.cmd == "init":
        init(a.run_dir)
    else:
        with locked(os.path.join(run_paths(a.run_dir)["data"], "metrics.json")):
            run(a.run_dir)


if __name__ == "__main__":
    main()
