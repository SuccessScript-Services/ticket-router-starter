import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from lfx.custom.custom_component.component import Component
from lfx.io import DataFrameInput, IntInput, MultilineInput, Output, StrInput
from lfx.schema.message import Message

LABELS = ["billing", "technical", "account", "shipping", "cancellation"]
BASE_INSTRUCTIONS = (
    "Classify this customer support ticket into one category: "
    "billing, technical, account, shipping or cancellation.\n"
    "Answer with the category name only."
)
REWRITE_PROMPT = """You are improving instructions for a ticket classifier. These instructions:
---
{instructions}
---
got these tickets wrong (ticket -> correct category):
{errors}
Rewrite the instructions so that every one of these tickets is classified correctly. Include the tickets and their correct categories in the instructions. Output only the new instructions."""
RESULTS_CSV = Path("/Users/Shared/recorder/ticket-router-starter/final output 2.csv")


def fmt(value):
    return value if isinstance(value, str) else f"{value:.3f}"


class RouterOptimizer(Component):
    display_name = "Router Optimizer"
    description = "Self-improving ticket router: the model rewrites its own instructions from its mistakes."
    icon = "repeat"
    name = "RouterOptimizer"

    inputs = [
        DataFrameInput(name="feedback_tickets", display_name="Learn from (feedback)"),
        DataFrameInput(name="score_tickets", display_name="Score on"),
        MultilineInput(name="rewrite_prompt", display_name="Rewrite prompt", value=REWRITE_PROMPT),
        StrInput(name="model", display_name="Ollama model", value="qwen2.5-coder:7b"),
        IntInput(name="rounds", display_name="Rounds", value=4),
        StrInput(name="run_label", display_name="Run label", value="starter"),
    ]

    outputs = [Output(display_name="Report", name="report", method="optimize")]

    def llm(self, prompt, seed, num_predict):
        options = {"temperature": 0.0, "seed": seed, "num_predict": num_predict, "num_ctx": 8192}
        body = json.dumps({"model": self.model, "prompt": prompt, "stream": False, "options": options}).encode()
        request = urllib.request.Request("http://localhost:11434/api/generate", body, {"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(request, timeout=600).read())["response"]

    def classify(self, instructions, ticket, seed):
        key = (instructions, ticket, seed)
        if key in self._answers:
            return self._answers[key]
        words = self.llm(f"{instructions}\n\nTicket: {ticket}\nCategory:", seed, 8).strip().lower().split()
        word = words[0].strip(".,:;!\"'*") if words else ""
        self._answers[key] = word if word in LABELS else "invalid"
        return self._answers[key]

    def accuracy(self, instructions, table):
        from concurrent.futures import ThreadPoolExecutor  # 4 tickets at a time: same answers, faster
        rows = table.to_dict("records")
        with ThreadPoolExecutor(4) as pool:
            answers = list(pool.map(lambda i: self.classify(instructions, rows[i]["ticket"], 1000 + i), range(len(rows))))
        mistakes = [(r["ticket"], r["category"], a) for r, a in zip(rows, answers) if a != r["category"]]
        return 1 - len(mistakes) / len(table), mistakes

    def rewrite(self, instructions, mistakes, round_number):
        listed = "\n".join(f"- {t} -> {gold} (model said {said})" for t, gold, said in mistakes[:20])
        prompt = self.rewrite_prompt.replace("{instructions}", instructions).replace("{errors}", listed)
        return self.llm(prompt, round_number, 600).strip()

    def optimize(self) -> Message:
        start = time.time()
        self._answers = {}
        instructions = BASE_INSTRUCTIONS
        score, _ = self.accuracy(instructions, self.score_tickets)
        _, mistakes = self.accuracy(instructions, self.feedback_tickets)
        first = score
        lines = [f"Round 0 (base instructions): score {score:.3f}"]
        for r in range(1, self.rounds + 1):
            instructions = self.rewrite(instructions, mistakes, r)
            score, _ = self.accuracy(instructions, self.score_tickets)
            _, mistakes = self.accuracy(instructions, self.feedback_tickets)
            lines.append(f"Round {r}: score {score:.3f}  ({len(instructions)} chars)")
        heldout_first = heldout_final = "not measured"
        seconds = time.time() - start
        self.save_row(first, score, heldout_first, heldout_final, seconds)
        lines += ["", f"Score: {first:.3f} -> {score:.3f}", f"Held-out: {fmt(heldout_first)} -> {fmt(heldout_final)}",
                  f"Time: {seconds:.0f} s", "", f"Runs CSV (one row per run): {RESULTS_CSV}",
                  "```\n" + RESULTS_CSV.read_text() + "```", "", "Final instructions:", instructions]
        self.status = f"{first:.3f} -> {score:.3f}"
        return Message(text="  \n".join(lines))

    def save_row(self, first, final, heldout_first, heldout_final, seconds):
        new_file = not RESULTS_CSV.exists()
        with RESULTS_CSV.open("a", newline="") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(["timestamp_utc", "run", "model", "rounds", "score_first", "score_final",
                                 "heldout_first", "heldout_final", "seconds"])
            writer.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), self.run_label, self.model,
                             self.rounds, fmt(first), fmt(final), fmt(heldout_first), fmt(heldout_final), f"{seconds:.0f}"])
