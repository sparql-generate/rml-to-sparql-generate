"""Compare a conformance run of the translator with the baseline.

    python ci/check_conformance.py BASELINE RESULTS [--suites pinned|latest]

BASELINE: ci/conformance-baseline.csv (suite, case, format, status), the statuses
of the cases with the suites pinned by kgc-bench. RESULTS: the conformance.csv
that kgc-bench writes (python -m harness.conformance --modes translated
--engines sg-java); only its rows of mode "translated" and engine "sg-java" count.

Fails (exit status 1) on a regression, a case of the baseline that passed and no
longer passes, and on a new case that does not pass; with the pinned suites, also
on a case of the baseline that is missing. Writes a Markdown report to standard
output and, under GitHub Actions, to the job summary.
"""
import argparse
import collections
import csv
import os
import sys


def load(path, results=False):
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if results and (r.get("mode") != "translated" or r.get("engine") != "sg-java"):
                continue
            out[(r["suite"], r["case"], r["format"])] = r["status"]
    return out


def compare(baseline, results, suites="pinned"):
    """(report lines, failed)"""
    regressions = sorted(k for k, s in baseline.items()
                         if s == "PASS" and k in results and results[k] != "PASS")
    fixed = sorted(k for k, s in baseline.items()
                   if s != "PASS" and results.get(k) == "PASS")
    missing = sorted(k for k in baseline if k not in results)
    new = sorted(k for k in results if k not in baseline)
    new_failing = [k for k in new if results[k] != "PASS"]

    per_suite = collections.defaultdict(lambda: [0, 0])
    for (suite, _, fmt), s in results.items():
        name = suite + (" " + fmt if suite.endswith("-sql") else "")
        per_suite[name][1] += 1
        per_suite[name][0] += s == "PASS"

    lines = ["## Conformance of the translator (%s suites)" % suites, "",
             "| Suite | Passed |", "|---|---:|"]
    lines += ["| %s | %d / %d |" % (n, p, t) for n, (p, t) in sorted(per_suite.items())]

    def section(title, keys, show_status=True):
        if keys:
            lines.extend(["", "### %s (%d)" % (title, len(keys)), ""])
            lines.extend("- %s %s%s%s" % (s, c, " (%s)" % f if f else "",
                                         ": " + results[(s, c, f)] if show_status else "")
                         for s, c, f in keys)

    section("Regressions: passed in the baseline, not now", regressions)
    section("New cases that do not pass", new_failing)
    section("Fixed: failed in the baseline, pass now (update the baseline)", fixed)
    section("New cases that pass", [k for k in new if results[k] == "PASS"])
    section("Cases of the baseline not run", missing, show_status=False)

    failed = bool(regressions or new_failing or (suites == "pinned" and missing))
    lines.extend(["", "**%s**" % ("Failed" if failed else "Passed")])
    return lines, failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("baseline")
    ap.add_argument("results")
    ap.add_argument("--suites", choices=["pinned", "latest"], default="pinned")
    args = ap.parse_args(argv)
    lines, failed = compare(load(args.baseline), load(args.results, results=True), args.suites)
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(text)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
