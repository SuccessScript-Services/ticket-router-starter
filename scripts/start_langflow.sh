#!/bin/sh
# Starts Langflow on http://127.0.0.1:7860 (local only). Ollama must already be running.
# Runs may take up to 30 minutes (LANGFLOW_WORKFLOW_EXECUTION_TIMEOUT in the env file).
ENV_DIR=/Users/Shared/recorder/langflow-env
curl -s http://localhost:11434/api/tags > /dev/null || { echo "Ollama is not running. Open the Ollama app first."; exit 1; }
if lsof -nP -iTCP:7860 -sTCP:LISTEN > /dev/null; then
  echo "Langflow is already running on port 7860. Stop it first:"
  echo "  bash /Users/Shared/recorder/ticket-router-starter/scripts/stop_langflow.sh"
  exit 1
fi
nohup "$ENV_DIR/.venv/bin/langflow" run --host 127.0.0.1 --port 7860 --no-open-browser --env-file "$ENV_DIR/.env" > /tmp/langflow-ticket-router.log 2>&1 &
until curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:7860/health | grep -q 200; do sleep 2; done
echo "Langflow: http://127.0.0.1:7860/"
echo "Stop with: bash /Users/Shared/recorder/ticket-router-starter/scripts/stop_langflow.sh"
