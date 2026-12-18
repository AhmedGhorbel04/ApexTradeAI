"""Validate evidence references, inventory local source and check narrow paper-only invariants."""
import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = {"Done","Research","Partial","Missing","Deferred","Waiting","Failed"}
PAPER = {"guard","paper","risk","replay"}
LIVE_NAMES = {"createorder","createmarketorder","createlimitorder","cancelorder",
              "withdraw","transfer","setleverage","fetchbalance"}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def static_check(path):
    tree = ast.parse(path.read_text(encoding="utf8"),filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            body = node.body[1:] if ast.get_docstring(node) is not None else node.body
            empty = not body or all(isinstance(v,ast.Pass) or
                (isinstance(v,ast.Expr) and isinstance(v.value,ast.Constant)
                 and v.value.value is Ellipsis) for v in body)
            require(not empty,f"Empty implementation {path.name}.{node.name}")
        if isinstance(node,ast.Raise):
            exc = node.exc.func if isinstance(node.exc,ast.Call) else node.exc
            require(getattr(exc,"id",None)!="NotImplementedError",
                    f"Unimplemented branch in {path.name} at {node.lineno}")
        if isinstance(node,ast.Call):
            name = getattr(node.func,"attr",getattr(node.func,"id",""))
            require(name.lower().replace("_","") not in LIVE_NAMES|{"eval","exec"},
                    f"Review prohibited call in {path.name} at {node.lineno}")
        if path.stem in PAPER and isinstance(node,(ast.Import,ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node,ast.ImportFrom) else [a.name for a in node.names]
            for name in names:
                require(name.split(".")[-1] not in {"ccxt","requests","council","forecast","discovery","lab"},
                        f"Review direct dependency in {path.name}")
    if path.name=="guard.py":
        assignments = [a.value for a in tree.body if isinstance(a,ast.Assign)
                       and any(isinstance(t,ast.Name) and t.id=="APPROVED" for t in a.targets)]
        require(len(assignments)==1 and ast.unparse(assignments[0])=="frozenset()",
                "Review changed active policy")


def audit(root=ROOT):
    rows = (root/"REQUIREMENTS_MATRIX.md").read_text(encoding="utf8").splitlines()
    ids,refs = set(),set()
    counts = Counter()
    for line in rows:
        if not line.startswith("| ") or line.startswith("| ID "):
            continue
        fields = [v.strip() for v in line.strip("|").split("|")]
        require(len(fields)==6 and all(fields),"Malformed evidence row")
        code,_,status,sources,tests,_ = fields
        require(status!="Done" or tests!="None",code+" needs verification")
        require(code not in ids and re.fullmatch(r"[1-9][0-9]?(?:[.][0-9]+)?-[0-9]{2}",code),code)
        ids.add(code)
        require(status in STATES,code)
        counts[status] += 1
        for column in (sources,tests):
            if column in ("Manual","None") and column==tests:
                continue
            for ref in column.split(", "):
                require(ref.startswith("`") and ref.endswith("`"),code+" invalid reference")
                name = ref[1:-1]
                file = root/name
                require(file.resolve().is_relative_to(root) and file.is_file(),code+" missing "+name)
                if column==tests:
                    require(name.startswith("tests/test_") and name.endswith(".py"),code)
                refs.add(name)
    expected = {str(i) for i in range(1,41)}
    sections = {code.split("-")[0] for code in ids}
    # Protect individual rows against accidental loss within a still-present section.
    minimum = (1,3,4,1,2,4,6,6,3,4,3,3,3,2,3,3,5,2,2,6,4,4,3,2,5,4,3,2,1,2,9,2,1,1,4,0,2,3,2,6)
    groups = {str(i):n for i,n in enumerate(minimum,1)}
    groups.update({f"36.{i}":n for i,n in enumerate((1,2,2,1,2,1,2,1,1,2,1,1,2),1)})
    for group,n in groups.items():
        for i in range(1,n+1):
            require(f"{group}-{i:02}" in ids,f"Missing requirement {group}-{i:02}")
    require(len(ids)==sum(groups.values()),"Unregistered requirement ID")
    require({s.split(".")[0] for s in sections}==expected,"Missing or unexpected section")
    require({s for s in sections if "." in s}=={f"36.{i}" for i in range(1,14)},"Missing AODE clause")
    files = set()
    for folder in ("apex","scripts","tests","configs"):
        for path in (root/folder).rglob("*"):
            if not path.is_file() or path.suffix not in {".py",".toml",".html",".cmd",".sh"}:
                continue
            if path.suffix==".py":
                if folder=="tests":
                    ast.parse(path.read_text(encoding="utf8"))
                else:
                    static_check(path)
            if path.name!="__init__.py":
                files.add(path.relative_to(root).as_posix())
    require(not files-refs,f"Missing inventory {sorted(files-refs)}")
    snapshot = hashlib.sha256()
    for name in sorted(files|{"REQUIREMENTS_MATRIX.md"}):
        snapshot.update(name.encode()+b"\0"+hashlib.sha256((root/name).read_bytes()).digest())
    return dict(sections=len(expected),aode=13,requirements=len(ids),inventory=len(files),
                statuses=dict(sorted(counts.items())),snapshot=snapshot.hexdigest())


if __name__=="__main__":
    print(json.dumps(audit()))
