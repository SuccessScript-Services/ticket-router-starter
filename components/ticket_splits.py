import csv
import random

from lfx.custom.custom_component.component import Component
from lfx.io import IntInput, Output, StrInput
from lfx.schema.dataframe import Table

LABELS = ["billing", "technical", "account", "shipping", "cancellation"]


class TicketSplits(Component):
    display_name = "Ticket Splits"
    description = "Loads the labelled tickets and splits them into three fixed, class-balanced sets."
    icon = "table"
    name = "TicketSplits"

    inputs = [
        StrInput(name="csv_path", display_name="Tickets CSV", value="/Users/Shared/recorder/ticket-router-starter/tickets.csv"),
        IntInput(name="seed", display_name="Split seed", value=7),
    ]

    outputs = [
        Output(display_name="Feedback (60)", name="feedback", method="feedback_set", group_outputs=True),
        Output(display_name="Selection (60)", name="selection", method="selection_set", group_outputs=True),
        Output(display_name="Held-out (60)", name="heldout", method="heldout_set", group_outputs=True),
    ]

    def _split(self, part):
        with open(self.csv_path, newline="") as f:
            rows = list(csv.DictReader(f))
        rng = random.Random(self.seed)
        chosen = []
        for label in LABELS:
            items = [r for r in rows if r["category"] == label]
            rng.shuffle(items)
            chosen += items[part * 12:(part + 1) * 12]
        self.status = f"{len(chosen)} tickets"
        return Table(chosen)

    def feedback_set(self) -> Table:
        return self._split(0)

    def selection_set(self) -> Table:
        return self._split(1)

    def heldout_set(self) -> Table:
        return self._split(2)
