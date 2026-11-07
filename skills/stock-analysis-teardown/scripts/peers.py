#!/usr/bin/env python3
"""Build the peer comparison table and expose peer numbers as slide tokens.

usage:
  peers.py build RUN_DIR [--basis auto|ttm|FY2025]
  peers.py proforma RUN_DIR CVX --add HES --cik 4447 --close 2025-07-18 --source "Chevron 8-K, 18 Jul 2025"
  peers.py manual RUN_DIR TICKER --name "Alchip Technologies" --exchange TWSE --currency TWD \
          --set gross_margin=0.68 --set revenue_growth=2.05 --source S31 [--source-url URL]

Reads data/peers/<TICKER>/metrics.json for SEC-filing peers (built by collect.py) and
data/peers_manual.json for peers that do not file with the SEC (entered by the data-room agent,
each value with a source id). Writes data/peers.json and adds keys to the company's metrics.json:
  peer.<TICKER>.<metric>      e.g. peer.AVGO.gross_margin
  peer_median.<metric>        median across peers (company excluded)
Ticker and exchange for each peer are checked against SEC's list so a deck can't swap them.

Same period for everyone. Peers close their books on different dates and foreign filers (20-F) have no
quarterly XBRL, so their "TTM" is the last fiscal year. With basis "auto" (the default), when the trailing
periods end more than 45 days apart the whole table, the subject row included, moves to the latest fiscal
year every row has, and the multiples are today's market value over that year's numbers. The period sits
in every column label and in `peers.json["basis"]`. The subject's own row is exposed as `peer_subject.<col>`
so a slide compares like with like.

Pro forma. A peer that closed a large acquisition during the basis period reports only part of the
target's year while its market value holds all of it. `proforma` fetches the target's filings and adds
its numbers for the days before the close (the whole year when the close came after the period), and the
row is labelled "pro forma".
"""
import datetime as dt
import argparse
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import display_name, locked, log, read_json, run_paths, update_run, write_json  # noqa: E402

# metric -> (metrics.json key, unit, label)
COLUMNS = [
    ("market_cap_usd", None, "money_m", "Market cap (USD)"),
    ("revenue_ttm", "revenue@TTM", "money_m", "Revenue, TTM"),
    ("revenue_growth", "revenue_growth@TTM", "pct", "Revenue growth, TTM vs prior TTM"),
    ("revenue_cagr", "revenue_cagr", "pct", "Revenue CAGR, last 4 fiscal years"),
    ("gross_margin", "gross_margin@TTM", "pct", "Gross margin, TTM"),
    ("operating_margin", "operating_margin@TTM", "pct", "Operating margin, TTM"),
    ("net_margin", "net_margin@TTM", "pct", "Net margin, TTM"),
    ("fcf_margin", "fcf_margin@TTM", "pct", "FCF margin, TTM"),
    ("roic", "roic@LASTFY", "pct", "ROIC, last fiscal year"),
    ("net_debt_to_ebitda", "net_debt_to_ebitda@LATEST", "x", "Net debt / EBITDA"),
    ("pe_ttm", "pe_ttm", "x", "P/E, TTM"),
    ("ev_ebitda_ttm", "ev_ebitda_ttm", "x", "EV/EBITDA, TTM"),
    ("ev_sales_ttm", "ev_sales_ttm", "x", "EV/Sales, TTM"),
    ("p_fcf_ttm", "p_fcf_ttm", "x", "Price/FCF, TTM"),
    ("fcf_yield", "fcf_yield_ttm", "pct", "FCF yield, TTM"),
    ("sbc_pct_revenue", "sbc_pct_revenue@LASTFY", "pct", "SBC as % of revenue, last fiscal year"),
    ("p_cfo", None, "x", "Price/operating cash flow"),
]


def pick_basis(metrics_list, wanted="auto"):
    """'ttm' or the latest fiscal year label every company has."""
    if wanted and wanted != "auto":
        return wanted
    ends = [m["meta"].get("ttm_as_of") for m in metrics_list if m["meta"].get("ttm_as_of")]
    if ends:
        ds = [dt.date.fromisoformat(e[:10]) for e in ends]
        if (max(ds) - min(ds)).days <= 45:
            return "ttm"
    common = None
    for m in metrics_list:
        fys = set(m["meta"].get("periods") or [])
        common = fys if common is None else common & fys
    return max(common, key=lambda x: int("".join(c for c in x if c.isdigit()) or 0)) if common else "ttm"


def proforma_adds(target_m, fy_label, fy_end, close):
    """Target's numbers for the part of the peer's fiscal year before the close."""
    end = dt.date.fromisoformat(fy_end[:10])
    start = end - dt.timedelta(days=364)
    c = dt.date.fromisoformat(close)
    if c <= start:
        return None, "closed before the period; already fully in the reported numbers"
    share = 1.0 if c > end else (c - start).days / 365.0
    # the target's own fiscal year that overlaps most with the peer's year
    tfy = max(target_m["meta"].get("periods") or [], key=lambda p: -abs(
        (dt.date.fromisoformat(target_m["meta"]["fiscal_period_ends"][p][:10]) - end).days))
    adds = {it: (fy_value(target_m, it, tfy) or 0.0) * share for it in PF_ITEMS}
    return adds, f"{share:.0%} of its {tfy} figures for the days before the {close} close"


FY_FLOWS = {"revenue_ttm": "revenue", "gross_margin": "gross_margin", "operating_margin": "operating_margin",
            "net_margin": "net_margin", "fcf_margin": "fcf_margin", "revenue_growth": "revenue_growth"}
PF_ITEMS = ("revenue", "ebitda", "net_income", "fcf", "cfo", "gross_profit", "operating_income")


def fy_value(m, key, fy):
    v = m["values"].get(f"{key}@{fy}")
    return v["v"] if v else None


def row_from_metrics(m, ticker, basis="ttm", pf=None):
    """pf: {"items": {item: amount to add}} for a pro forma row on a fiscal-year basis."""
    vals = m["values"]
    last = m["meta"]["display_periods"][-1] if m["meta"].get("display_periods") else None
    fy = basis if basis != "ttm" else None
    row = {"ticker": ticker, "name": display_name(m["meta"].get("name")), "legal_name": m["meta"].get("name"), "currency": m["meta"].get("currency"),
           "source": "Company 10-K/10-Q/20-F filings (SEC XBRL) and closing share price",
           "as_of": fy or m["meta"].get("ttm_as_of"), "period": fy or f"TTM to {m['meta'].get('ttm_as_of')}"}
    for col, key, unit, _ in COLUMNS:
        if key is None:
            continue
        k = key.replace("@LASTFY", f"@{fy or last}") if (fy or last) else key
        v = vals.get(k)
        row[col] = v["v"] if v else None
    if fy:
        f = {it: fy_value(m, it, fy) for it in PF_ITEMS}
        if pf:
            for it, add in pf["items"].items():
                if f.get(it) is not None and add is not None:
                    f[it] += add
            row["pro_forma"] = pf["label"]
        rev = f["revenue"]
        for col, key in FY_FLOWS.items():
            row[col] = fy_value(m, key, fy)
        if rev:
            row["revenue_ttm"] = rev
            for col, num in (("gross_margin", "gross_profit"), ("operating_margin", "operating_income"),
                             ("net_margin", "net_income"), ("fcf_margin", "fcf")):
                if f.get(num) is not None:
                    row[col] = f[num] / rev
        mc = (vals.get("market_cap_reporting") or {}).get("v")
        ev = (vals.get("enterprise_value") or {}).get("v")
        div = lambda a, b: a / b if a is not None and b and b > 0 else None  # noqa: E731
        row["pe_ttm"] = div(mc, f["net_income"])
        row["ev_ebitda_ttm"] = div(ev, f["ebitda"])
        row["ev_sales_ttm"] = div(ev, rev)
        row["p_fcf_ttm"] = div(mc, f["fcf"])
        row["fcf_yield"] = f["fcf"] / mc if mc and f["fcf"] is not None else None
        row["p_cfo"] = div(mc, f["cfo"])
    else:
        row["p_cfo"] = (vals.get("p_cfo_ttm") or {}).get("v")
    mc = vals.get("market_cap")
    if mc:
        ccy = mc.get("ccy") or m["meta"].get("currency")
        fx_to_usd = 1.0 if ccy == "USD" else None
        row["market_cap_usd"] = mc["v"] * fx_to_usd if fx_to_usd else None
        row["market_cap_local"] = mc["v"]
        row["market_cap_currency"] = ccy
    return row


def build(run_dir, basis_wanted="auto"):
    paths = run_paths(run_dir)
    data = paths["data"]
    main = read_json(os.path.join(data, "metrics.json"))
    if not main:
        sys.exit("run metrics.py compute first")
    run = read_json(paths["run_json"], {})
    ticker = run.get("identity", {}).get("ticker")
    sec_list = read_json(os.path.join(os.path.expanduser("~"), ".cache", "stock-analysis-teardown",
                                      "company_tickers_exchange.json"), {}) or {}
    sec_map = {}
    if sec_list:
        f = sec_list["fields"]
        for r in sec_list["data"]:
            rec = dict(zip(f, r))
            sec_map[str(rec["ticker"]).upper()] = rec

    peers_dir = os.path.join(data, "peers")
    checks = []
    peer_ms = {}
    for t in sorted(os.listdir(peers_dir)) if os.path.isdir(peers_dir) else []:
        if t.startswith("_"):
            continue
        m = read_json(os.path.join(peers_dir, t, "metrics.json"))
        if m:
            peer_ms[t] = m
    basis = pick_basis([main, *peer_ms.values()], basis_wanted)
    if basis != "ttm":
        checks.append(f"Trailing periods end on different dates ({', '.join(sorted({(m['meta'].get('ttm_as_of') or '?') for m in [main, *peer_ms.values()]}))}), "
                      f"so the table uses {basis} for every company, the subject included. Multiples are today's value over {basis} numbers.")
    pf_cfg = read_json(os.path.join(data, "peers_proforma.json"), {}) or {}
    rows = [dict(row_from_metrics(main, ticker, basis), is_subject=True)]
    for t, m in peer_ms.items():
        pf = None
        cfg = pf_cfg.get(t)
        if cfg and basis != "ttm":
            tm = read_json(os.path.join(peers_dir, "_targets", cfg["add"], "metrics.json"))
            if tm:
                adds, how = proforma_adds(tm, basis, m["meta"]["fiscal_period_ends"].get(basis, ""), cfg["close"])
                if adds:
                    pf = {"items": adds, "label": f"includes {cfg['add']}, {how}. Source: {cfg.get('source', '')}"}
                    checks.append(f"{t} is pro forma for {cfg['add']}: {how}")
            else:
                checks.append(f"WARNING {t}: pro forma target {cfg['add']} has no metrics; run peers.py proforma again")
        elif cfg:
            checks.append(f"{t} has a pro forma entry but the table is on a TTM basis; the deal is inside the trailing numbers only from the close")
        r = row_from_metrics(m, t, basis, pf)
        sec = sec_map.get(t.upper())
        if sec:
            r["exchange"] = sec.get("exchange")
            r["sec_name"] = sec.get("name")
            checks.append(f"{t}: SEC lists '{sec.get('name')}' on {sec.get('exchange')}")
        rows.append(r)
    manual = read_json(os.path.join(data, "peers_manual.json"), {}) or {}
    for t, e in manual.items():
        r = {"ticker": t, "name": e.get("name"), "exchange": e.get("exchange"), "currency": e.get("currency"),
             "source": e.get("source"), "source_url": e.get("source_url"), "manual": True}
        for col, _, _, _ in COLUMNS:
            r[col] = e.get("values", {}).get(col)
        if t.upper() in sec_map and sec_map[t.upper()].get("name", "").lower()[:6] != (e.get("name") or "").lower()[:6]:
            checks.append(f"WARNING {t}: SEC says this ticker is '{sec_map[t.upper()]['name']}', manual entry says '{e.get('name')}'")
        rows.append(r)

    # medians across peers (subject excluded)
    med = {}
    base_ccy = rows[0].get("currency")
    for col, _, unit, label in COLUMNS:
        # money in different currencies cannot share a median (Alchip reports in TWD); ratios can
        same_ccy = unit != "money_m" or col == "market_cap_usd"
        xs = [r[col] for r in rows[1:] if isinstance(r.get(col), (int, float))
              and (same_ccy or r.get("currency") == base_ccy)]
        if xs:
            med[col] = statistics.median(xs)
    high_roic = sorted(r["ticker"] for r in rows if isinstance(r.get("roic"), (int, float)) and r["roic"] > 1.0)
    if high_roic:
        checks.append(f"ROIC is above 100% for {', '.join(high_roic)}. Invested capital is tiny next to profit (net "
                      f"cash, little equity), so ROIC does not compare with the others. Say so on any slide that shows it.")
    other = sorted(r["ticker"] for r in rows[1:] if r.get("currency") and r.get("currency") != base_ccy)
    if other:
        checks.append(f"{', '.join(other)} {'reports' if len(other) == 1 else 'report'} in another currency, so "
                      f"{'it is' if len(other) == 1 else 'they are'} left out of the revenue median "
                      f"(ratios and the USD market cap still count)")
    plabel = (lambda lbl: lbl.replace("TTM", basis).replace("last fiscal year", basis)) if basis != "ttm" else (lambda lbl: lbl)
    out = {"columns": [{"key": c, "unit": u, "label": plabel(lbl)} for c, _, u, lbl in COLUMNS], "rows": rows,
           "medians": med, "checks": checks, "basis": basis}
    write_json(os.path.join(data, "peers.json"), out)

    # expose as tokens in the company's metrics.json
    V = main["values"]
    for k in [k for k in V if k.startswith(("peer.", "peer_median.", "peer_subject."))]:
        del V[k]
    units = {c: u for c, _, u, _ in COLUMNS}
    labels = {c: plabel(lbl) for c, _, _, lbl in COLUMNS}
    for c in units:
        if isinstance(rows[0].get(c), (int, float)):
            V[f"peer_subject.{c}"] = {"v": rows[0][c], "unit": units[c], "label": f"{rows[0].get('name')}: {labels[c]} (peer-table basis)"}
    V["peer_basis"] = {"v": 0, "unit": "num", "label": basis}
    for r in rows[1:]:
        for c in units:
            if isinstance(r.get(c), (int, float)):
                ccy = "USD" if c == "market_cap_usd" else (r.get("currency") if units[c] == "money_m" else None)
                V[f"peer.{r['ticker']}.{c}"] = {"v": r[c], "unit": units[c], "label": f"{r.get('name') or r['ticker']}: {labels[c]}",
                                                **({"ccy": ccy} if ccy else {}),
                                                **({"source": r.get("source")} if r.get("manual") else {})}
    for c, v in med.items():
        V[f"peer_median.{c}"] = {"v": v, "unit": units[c], "label": f"Peer median: {labels[c]}",
                                 **({"ccy": "USD"} if c == "market_cap_usd" else {})}
    write_json(os.path.join(data, "metrics.json"), main)
    update_run(run_dir, phases={"peers": "done"})
    log(f"peers.json: {len(rows) - 1} peers; checks: {checks}")


def manual(args):
    paths = run_paths(args.run_dir)
    path = os.path.join(paths["data"], "peers_manual.json")
    data = read_json(path, {}) or {}
    e = data.get(args.ticker, {"values": {}})
    e.update({"name": args.name or e.get("name"), "exchange": args.exchange or e.get("exchange"),
              "currency": args.currency or e.get("currency"), "source": args.source or e.get("source"),
              "source_url": args.source_url or e.get("source_url")})
    for kv in args.set or []:
        k, _, v = kv.partition("=")
        e["values"][k.strip()] = float(v)
    data[args.ticker] = e
    write_json(path, data)
    print(f"saved manual peer {args.ticker}: {e}")


def proforma(args):
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    paths = run_paths(args.run_dir)
    dest = os.path.join(paths["data"], "peers", "_targets", args.add.upper())
    os.makedirs(dest, exist_ok=True)
    cmd = [sys.executable, os.path.join(here, "fetch_sec.py"), args.run_dir, "--ticker", args.add.upper(), "--dest", dest, "--what", "facts"]
    if args.cik:
        cmd += ["--cik", str(args.cik)]
    subprocess.run(cmd, check=True)
    subprocess.run([sys.executable, os.path.join(here, "metrics.py"), "compute", args.run_dir, "--dest", dest], check=False)
    path = os.path.join(paths["data"], "peers_proforma.json")
    cfg = read_json(path, {}) or {}
    cfg[args.ticker.upper()] = {"add": args.add.upper(), "close": args.close, "source": args.source}
    write_json(path, cfg)
    print(f"pro forma: {args.ticker.upper()} + {args.add.upper()} (closed {args.close})")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("run_dir"); b.add_argument("--basis", default="auto")
    pf = sub.add_parser("proforma"); pf.add_argument("run_dir"); pf.add_argument("ticker"); pf.add_argument("--add", required=True)
    pf.add_argument("--cik"); pf.add_argument("--close", required=True, help="closing date YYYY-MM-DD")
    pf.add_argument("--source", required=True)
    m = sub.add_parser("manual"); m.add_argument("run_dir"); m.add_argument("ticker")
    m.add_argument("--name"); m.add_argument("--exchange"); m.add_argument("--currency")
    m.add_argument("--set", action="append"); m.add_argument("--source"); m.add_argument("--source-url")
    args = ap.parse_args()
    if args.cmd == "build":
        with locked(os.path.join(run_paths(args.run_dir)["data"], "metrics.json")):
            build(args.run_dir, args.basis)
    elif args.cmd == "proforma":
        proforma(args)
        with locked(os.path.join(run_paths(args.run_dir)["data"], "metrics.json")):
            build(args.run_dir)
    else:
        with locked(os.path.join(run_paths(args.run_dir)["data"], "metrics.json")):
            manual(args)
            build(args.run_dir)   # refresh peers.json and the peer tokens straight away


if __name__ == "__main__":
    main()
