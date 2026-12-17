# Self-improving ticket router (Langflow + Ollama)

A local Langflow flow in which an Ollama model (`qwen2.5-coder:7b`) improves its own
instructions for routing customer support tickets: it classifies tickets, looks at the ones
it got wrong, rewrites its instructions, and repeats.

The flow reports a large improvement. The job is to find out whether that improvement is real.

## Contents

- `Self-improving ticket router.json` — the Langflow flow (import it with **Upload a flow**).
- `components/ticket_splits.py` — custom component: loads `tickets.csv` and makes three fixed,
  class-balanced sets of 60 tickets (feedback, selection, held-out).
- `components/router_optimizer.py` — custom component: the self-improvement loop. Each run
  appends one row to `final output 2.csv`.
- `tickets.csv` — 180 original synthetic support tickets in five categories
  (billing, technical, account, shipping, cancellation). The house routing rules the
  base prompt does not know: any request for money back is billing; login, password and
  2FA problems are account; damaged, wrong or missing items are shipping unless money back is
  asked; ending a plan or closing an account is cancellation.
- `tools/build_flow.py` — regenerates the flow JSON from the component files.
- `scripts/start_langflow.sh` — starts Langflow locally (refuses if one is already running).
- `scripts/stop_langflow.sh` — stops it.

## Setup

```bash
ollama pull qwen2.5-coder:7b
python3.12 -m venv /Users/Shared/recorder/langflow-env/.venv
/Users/Shared/recorder/langflow-env/.venv/bin/pip install langflow==1.14.0
```

The fixed flow runs for about 5–6 minutes (4 rounds, 4 tickets at a time); on a busy Mac it can pass Langflow's default 300-second limit for
runs started from the UI. Add `LANGFLOW_WORKFLOW_EXECUTION_TIMEOUT=1800` to the env file the
start script passes to Langflow.

Langflow reads its settings from `/Users/Shared/recorder/langflow-env/.env`
(`LANGFLOW_AUTO_LOGIN=true` for a single local user, `LANGFLOW_DO_NOT_TRACK=true`).
It listens on 127.0.0.1 only.

Runs are deterministic: temperature 0 and a fixed seed per call.
