#!/bin/bash
# Build ~/Documents/Deliverables.zip after the recording, in one command:
#     bash scripts/make_deliverables.sh
#
# Deliverables/
#   input 1/             the repo exactly as committed (git HEAD): the starter flow and components
#   final output 1/      the same repo with the flow you exported from Langflow at the end of the
#                        recording, and the component code taken from that exported flow
#   final output 2.csv   the CSV the Router Optimizer wrote during the recording
#
# Optional first argument: the exported flow JSON (default: newest
# "Self-improving ticket router*.json" in ~/Downloads).
set -euo pipefail

PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
CSV_NAME="final output 2.csv"
FLOW_NAME="Self-improving ticket router.json"
OUT="${OUT:-$HOME/Documents/Deliverables.zip}"
OLD="$HOME/Documents/Deliverables-old"

cd "$PROJECT"
EXPORTED="${1:-$(ls -t "$HOME/Downloads/Self-improving ticket router"*.json 2>/dev/null | head -1 || true)}"
[ -f "$CSV_NAME" ] || { echo "Missing '$CSV_NAME'. Run the flow in Langflow first."; exit 1; }
[ -n "$EXPORTED" ] && [ -f "$EXPORTED" ] || { echo "No exported flow found in ~/Downloads. In Langflow use Share > Export first."; exit 1; }
git rev-parse --git-dir >/dev/null 2>&1 || { echo "This folder is not a git repo."; exit 1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
D="$WORK/Deliverables"
mkdir -p "$D/input 1" "$D/final output 1"

# input 1: the committed starting state
git archive HEAD | tar -x -C "$D/input 1"

# final output 1: the same files, with the exported flow and the code inside it
git archive HEAD | tar -x -C "$D/final output 1"
cp -p "$EXPORTED" "$D/final output 1/$FLOW_NAME"
python3 - "$D/final output 1" <<'EOF'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
flow = json.loads((root / "Self-improving ticket router.json").read_text())
files = {"TicketSplits": "ticket_splits.py", "RouterOptimizer": "router_optimizer.py"}
for node in flow["data"]["nodes"]:
    kind = node["data"].get("type")
    if kind in files:
        (root / "components" / files[kind]).write_text(node["data"]["node"]["template"]["code"]["value"])
        print("code from exported flow ->", "components/" + files[kind])
EOF

# final output 2: the CSV, keeping its original timestamp
cp -p "$CSV_NAME" "$D/$CSV_NAME"

if [ -f "$OUT" ]; then
  mkdir -p "$OLD"
  mv "$OUT" "$OLD/Deliverables-$(date +%Y%m%d-%H%M%S).zip"
fi
(cd "$WORK" && COPYFILE_DISABLE=1 zip -qrX "$OUT" Deliverables)

echo "input 1 = commit $(git rev-parse --short HEAD) ($(git log -1 --format=%s HEAD))"
echo "final output 1 flow = $(basename "$EXPORTED")"
echo "Changed files (input 1 -> final output 1):"
diff -rq "$D/input 1" "$D/final output 1" | sed "s#$D/##g" || true
echo
unzip -l "$OUT" | grep -v '/$'
echo
echo "Created $(basename "$OUT")"
