"""Cross-check matrix references with observed Python calls in a fresh test process."""
import json
import re
import sys
import unittest
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from apex.storage import Storage, configure, publish
from .check_matrix import audit, ROOT


class Track(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        self.owner = f"tests/{test.__module__.split('.')[-1]}.py"

    def stopTest(self, test):
        self.owner = None
        super().stopTest(test)


def classify(row, calls):
    code,_,status,sources,tests,_ = (v.strip() for v in row.strip("|").split("|"))
    py = {p for p in re.findall(r"`([^`]+)`",sources) if p.endswith(".py")}
    linked = set(re.findall(r"`([^`]+)`",tests))
    covered = {p for t in linked for p in calls.get(t,())} & py
    level = ("manual" if not linked else "non_python" if not py else
             "all" if covered==py else "some" if covered else "unobserved")
    return code,dict(status=status,evidence=level,called=sorted(covered),unseen=sorted(py-covered))


def reconcile(inventory,windows,linux):
    """Require two independently collected call maps for the current tree."""
    for expected,report in (("win32",windows),("linux",linux)):
        if (report["platform"]!=expected or report["inventory"]!=inventory
                or report["summary"]["skipped"] or report["summary"]["tests"]<1
                or len(report["rows"])!=inventory["requirements"]):
            raise ValueError("Incomplete or stale platform evidence")
    if windows["rows"]!=linux["rows"] or windows["summary"]!=linux["summary"]:
        raise ValueError("Different platform evidence")
    sections = {}
    for code,row in windows["rows"].items():
        section = code.split("-")[0].split(".")[0]
        if row["evidence"] in ("some","unobserved"):
            raise ValueError("Unexercised linked Python module "+code)
        sections.setdefault(section,{}).setdefault(row["status"],[]).append(code)
    if set(sections)!={str(i) for i in range(1,41)}:
        raise ValueError("Missing section evidence")
    return sections


def main():
    configure()
    store = Storage()
    store.admit()
    inventory = audit()
    if sys.argv[1:]==["--compare"]:
        reports = [json.loads((ROOT/"reports"/f"evidence-{p}.json").read_text())
                   for p in ("win32","linux")]
        sections = reconcile(inventory,*reports)
        print(json.dumps(dict(sections=len(sections),**inventory["statuses"],snapshot=inventory["snapshot"])))
        return
    suite = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    files = {str(p):p.relative_to(ROOT).as_posix() for d in ("scripts","apex")
             for p in (ROOT/d).glob("*.py")}
    calls = defaultdict(set)
    hits = defaultdict(set)
    tool = sys.monitoring.COVERAGE_ID
    runner = unittest.TextTestRunner(resultclass=Track)
    result = runner._makeResult()
    result.owner = None

    @lru_cache(maxsize=2048)
    def locate(file):
        if file.startswith("<"):
            return None
        return files.get(file) or files.get(str(Path(file).resolve()))

    def trace(code, offset):
        if (name:=locate(code.co_filename)) is not None:
            if result.owner:
                calls[result.owner].add(name)
                hits[name].add(code.co_qualname)
        else:
            return sys.monitoring.DISABLE

    sys.monitoring.use_tool_id(tool,"apex-evidence")
    try:
        sys.monitoring.register_callback(tool,sys.monitoring.events.PY_START,trace)
        sys.monitoring.set_events(tool,sys.monitoring.events.PY_START)
        suite.run(result)
    finally:
        sys.monitoring.set_events(tool,0)
        sys.monitoring.register_callback(tool,sys.monitoring.events.PY_START,None)
        sys.monitoring.free_tool_id(tool)
    if not result.wasSuccessful() or not result.testsRun:
        result.printErrors()
        raise SystemExit("Invalid evidence suite")
    lines = (ROOT/"REQUIREMENTS_MATRIX.md").read_text(encoding="utf8").splitlines()
    rows = dict(classify(row,calls) for row in lines if re.match(r"^\| [0-9]",row))
    if len(rows)!=inventory["requirements"]:
        raise ValueError("Incomplete matrix")
    counts = {key:sum(v["evidence"]==key for v in rows.values())
              for key in ("manual","non_python","all","some","unobserved")}
    summary = dict(tests=result.testsRun,skipped=len(result.skipped),groups=counts,
                   unobserved=[k for k,v in rows.items() if v["evidence"]=="unobserved"])
    if inventory!=audit():
        raise ValueError("Source changed during evidence run")
    report = dict(summary=summary,inventory=inventory,rows=rows,platform=sys.platform,
                  functions={k:sorted(v) for k,v in hits.items()})
    dest = ROOT/"reports"/("evidence-"+sys.platform+".json")
    dest.parent.mkdir(exist_ok=True)
    publish(dest,json.dumps(report,sort_keys=True).encode())
    print(json.dumps(summary))


if __name__=="__main__":
    main()
