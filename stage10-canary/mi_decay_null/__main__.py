# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name. MV2, Munim, Inc., mv2@munimtech.com
"""Command line: python -m mi_decay_null INPUT [options]

INPUT formats
  tsv   (default) one sequence per line: "individual<TAB>tok tok tok ..."; a line without a tab is
        a sequence with no individual label (all such lines are pooled into one model)
  jsonl one JSON object per line: {"individual": "...", "sequence": [tok, tok, ...]}
"""
import argparse
import json
import sys

from .calibration import DEFAULT_ORDERS, DEFAULT_SURROGATES, calibrate, summary_text


def read_input(path, fmt):
    seqs, groups = [], []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n").rstrip("\r")
            if not line.strip():
                continue
            if fmt == "jsonl":
                obj = json.loads(line)
                seq = obj["sequence"]
                g = obj.get("individual")
            elif "\t" in line:
                g, rest = line.split("\t", 1)
                seq = rest.split()
            else:
                g, seq = None, line.split()
            if seq:
                seqs.append(list(seq))
                groups.append(g)
    labelled = [g for g in groups if g is not None]
    if not labelled:
        return seqs, None
    return seqs, ["__unlabelled__" if g is None else str(g) for g in groups]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mi_decay_null", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--format", choices=("tsv", "jsonl"), default="tsv")
    ap.add_argument("--orders", type=int, nargs="+", default=list(DEFAULT_ORDERS))
    ap.add_argument("--surrogates", type=int, default=DEFAULT_SURROGATES)
    ap.add_argument("--max-distance", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--backend", choices=("auto", "stdlib", "numpy", "scipy"), default="auto")
    ap.add_argument("--out", help="write the full JSON report here")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    seqs, groups = read_input(a.input, a.format)
    if not seqs:
        print("no sequences in input", file=sys.stderr)
        return 2
    prog = None if a.quiet else (lambda m: print(m, file=sys.stderr, flush=True))
    rep = calibrate(seqs, groups, orders=a.orders, n_surrogates=a.surrogates,
                    distances=range(1, a.max_distance + 1), seed=a.seed, alpha=a.alpha,
                    backend=a.backend, progress=prog)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=1)
    print(summary_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
