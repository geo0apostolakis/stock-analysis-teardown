#!/usr/bin/env python3
"""Pick the sector pack for a company and write data/sector.json.

usage:
  sector.py detect RUN_DIR          match the SEC SIC code against references/sectors/*.json
  sector.py set    RUN_DIR PACK     force a pack (oil-gas), or "none"
  sector.py list                    show the packs and their SIC codes

A pack adds required sections (validate.py reads them as coverage), the KPIs the data-room agent must
record, writing rules, and the DCF model to use. With no matching pack, sector.json says "none" and the
standard playbook applies.
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import log, read_json, run_paths, update_run, write_json  # noqa: E402

PACK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "sectors")


def packs():
    return {os.path.splitext(os.path.basename(p))[0]: read_json(p) for p in sorted(glob.glob(os.path.join(PACK_DIR, "*.json")))}


def write(run_dir, name, sic=None, sic_desc=None, how="detected"):
    data = run_paths(run_dir)["data"]
    if name == "none":
        out = {"pack": "none", "sic": sic, "sic_description": sic_desc, "how": how}
    else:
        p = packs().get(name)
        if not p:
            sys.exit(f"no pack '{name}'; have {sorted(packs())}")
        out = {**p, "sic_code": sic, "sic_description": sic_desc, "how": how}
    write_json(os.path.join(data, "sector.json"), out)
    update_run(run_dir, sector=out["pack"])
    log(f"sector pack: {out['pack']} ({how}; SIC {sic} {sic_desc or ''})")
    if out["pack"] != "none":
        log(f"  adds sections {[s['id'] + ' ' + s['title'] for s in out.get('sections', [])]}")
        log(f"  DCF model: {out.get('dcf_model')}; makes core: {out.get('make_core')}")
    return out


def detect(run_dir):
    data = run_paths(run_dir)["data"]
    sub = read_json(os.path.join(data, "sec", "submissions.json"), {}) or {}
    sic = int(sub["sic"]) if str(sub.get("sic") or "").isdigit() else None
    for name, p in packs().items():
        if sic and sic in (p.get("sic") or []):
            return write(run_dir, name, sic, sub.get("sicDescription"))
    return write(run_dir, "none", sic, sub.get("sicDescription"))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect"); d.add_argument("run_dir")
    s = sub.add_parser("set"); s.add_argument("run_dir"); s.add_argument("pack")
    sub.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "detect":
        detect(a.run_dir)
    elif a.cmd == "set":
        sub_ = read_json(os.path.join(run_paths(a.run_dir)["data"], "sec", "submissions.json"), {}) or {}
        write(a.run_dir, a.pack, sub_.get("sic"), sub_.get("sicDescription"), how="set by hand")
    else:
        for n, p in packs().items():
            print(f"{n:12s} SIC {p.get('sic')}  {p.get('title')}")


if __name__ == "__main__":
    main()
