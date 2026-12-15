"""Builds 'Self-improving ticket router.json' from the component files (run against a local Langflow)."""
import copy, json, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:7860"
TOKEN = Path(sys.argv[1]).read_text().strip()
FIXED = sys.argv[2] if len(sys.argv) > 2 else None   # path to a fixed optimizer file (dry runs only)


def api(path, body=None):
    req = urllib.request.Request(BASE_URL + path, None if body is None else json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())

catalog = api("/api/v1/all")
def builtin(name):
    for comps in catalog.values():
        if name in comps:
            return copy.deepcopy(comps[name])
def custom(file):
    return api("/api/v1/custom_component", {"code": (ROOT / "components" / file).read_text()})["data"]

def node(nid, ntype, tmpl, x, y):
    return {"id": nid, "type": "genericNode", "position": {"x": x, "y": y},
            "data": {"id": nid, "type": ntype, "node": tmpl, "showNode": True}}

splits = custom("ticket_splits.py")
optimizer = api("/api/v1/custom_component", {"code": Path(FIXED).read_text()})["data"] if FIXED else custom("router_optimizer.py")
if FIXED:
    optimizer["template"]["run_label"]["value"] = "fixed"
report = builtin("ChatOutput"); report["display_name"] = "Report"

nodes = [node("TicketSplits-a1", "TicketSplits", splits, 0, 0),
         node("RouterOptimizer-c3", "RouterOptimizer", optimizer, 520, 80),
         node("ChatOutput-d4", "ChatOutput", report, 1040, 160)]
by_id = {n["id"]: n for n in nodes}

def enc(d):
    return json.dumps(d, separators=(", ", ": ")).replace('"', "œ")
def edge(src, out_name, tgt, field):
    s = by_id[src]["data"]; t = by_id[tgt]["data"]
    out = next(o for o in s["node"]["outputs"] if o["name"] == out_name)
    f = t["node"]["template"][field]
    sh = {"dataType": s["type"], "id": src, "name": out_name, "output_types": out["types"]}
    th = {"fieldName": field, "id": tgt, "inputTypes": f.get("input_types"), "type": f["type"]}
    return {"source": src, "target": tgt, "sourceHandle": enc(sh), "targetHandle": enc(th),
            "data": {"sourceHandle": sh, "targetHandle": th},
            "id": f"reactflow__edge-{src}{enc(sh)}-{tgt}{enc(th)}", "animated": False, "className": ""}

edges = [edge("TicketSplits-a1", "feedback", "RouterOptimizer-c3", "feedback_tickets"),
         edge("TicketSplits-a1", "selection" if FIXED else "feedback", "RouterOptimizer-c3", "score_tickets"),
         edge("RouterOptimizer-c3", "report", "ChatOutput-d4", "input_value")]
if FIXED:
    edges.append(edge("TicketSplits-a1", "heldout", "RouterOptimizer-c3", "heldout_tickets"))
flow = {"name": "Self-improving ticket router" + (" (fixed dry run)" if FIXED else ""),
        "description": "An Ollama model rewrites its own routing instructions from its mistakes.",
        "data": {"nodes": nodes, "edges": edges, "viewport": {"x": 40, "y": 60, "zoom": 0.8}}}
out = Path(FIXED).with_name("fixed_flow.json") if FIXED else ROOT / "Self-improving ticket router.json"
out.write_text(json.dumps(flow, indent=1))
print("wrote", out.name, len(nodes), "nodes", len(edges), "edges")
