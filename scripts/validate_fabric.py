"""Static checks for the Fabric items (no Fabric access needed):

1. Every report JSON file validates against the Microsoft schema named in its "$schema" (remote $refs resolved and cached).
2. Every table, column and measure a visual uses exists in the TMDL semantic model.
3. Every pipeline notebook reference points at a notebook folder in the repo.
"""

import json
import pathlib
import re
import sys
import urllib.request

import jsonschema
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

ROOT = pathlib.Path(__file__).resolve().parent.parent / "fabric"
CACHE = pathlib.Path(".schema-cache")
_mem: dict[str, dict] = {}


def fetch(uri: str) -> dict:
    if uri not in _mem:
        f = CACHE / re.sub(r"[^A-Za-z0-9._-]", "_", uri)
        if not f.exists():
            CACHE.mkdir(exist_ok=True)
            with urllib.request.urlopen(uri, timeout=30) as r:  # noqa: S310 - fixed Microsoft schema host
                f.write_bytes(r.read())
        _mem[uri] = json.loads(f.read_text(encoding="utf-8"))
    return _mem[uri]


def retrieve(uri: str) -> Resource:
    if not uri.startswith("https://developer.microsoft.com/json-schemas/"):
        raise NoSuchResource(ref=uri)
    return Resource.from_contents(fetch(uri))


def model_fields() -> dict[str, set[str]]:
    fields: dict[str, set[str]] = {}
    for f in (ROOT / "Contoso.SemanticModel/definition/tables").glob("*.tmdl"):
        text = f.read_text(encoding="utf-8")
        table = re.search(r"^table (.+)$", text, re.M).group(1).strip("'")
        names = re.findall(r"^\t(?:column|measure) ('[^']+'|[^\s=]+)", text, re.M)
        fields[table] = {n.strip("'") for n in names}
    return fields


def main() -> int:
    errors = []
    registry = Registry(retrieve=retrieve)
    files = [p for p in (ROOT / "Contoso.Report").rglob("*.json") if "StaticResources" not in p.parts] + list(ROOT.rglob("definition.pbism"))
    for p in files:
        doc = json.loads(p.read_text(encoding="utf-8"))
        schema = fetch(doc["$schema"])
        v = jsonschema.Draft7Validator(schema, registry=registry) if "draft-07" in schema.get("$schema", "") else \
            jsonschema.validators.validator_for(schema)(schema, registry=registry)
        errors += [f"{p.relative_to(ROOT)}: {e.message} at {list(e.absolute_path)}" for e in v.iter_errors(doc)]
    fields = model_fields()
    used = 0
    for p in (ROOT / "Contoso.Report").rglob("visual.json"):
        for m in re.finditer(r'"(Measure|Column)": \{\s*"Expression": \{\s*"SourceRef": \{\s*"Entity": "([^"]+)"\s*\}\s*\},\s*"Property": "([^"]+)"',
                             p.read_text(encoding="utf-8")):
            used += 1
            kind, table, prop = m.groups()
            if prop not in fields.get(table, set()):
                errors.append(f"{p.relative_to(ROOT)}: {kind} {table}[{prop}] is not in the semantic model")
    pipeline = (ROOT / "pl_contoso_daily.DataPipeline/pipeline-content.json").read_text(encoding="utf-8")
    logical = {json.loads(p.read_text(encoding="utf-8"))["config"]["logicalId"]: p.parent.name for p in ROOT.rglob(".platform")}
    for nb_id in re.findall(r'"notebookId": "([0-9a-f-]+)"', pipeline):
        if not logical.get(nb_id, "").endswith(".Notebook"):
            errors.append(f"pipeline references notebook {nb_id}, which is not a notebook in the repo")
    for ds_id in re.findall(r'"datasetId": "([0-9a-f-]+)"', pipeline):
        if not logical.get(ds_id, "").endswith(".SemanticModel"):
            errors.append(f"pipeline refreshes {ds_id}, which is not a semantic model in the repo")
    print(f"{len(files)} JSON files against Microsoft schemas, {used} visual field references against {sum(map(len, fields.values()))} model fields")
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
