"""
core/checklist_receipt.py — Checklist-style receipt.

A Receipt subclass whose body renders as a bulleted task list
instead of word-wrapped description text.
"""

import textwrap

from core.receipt import BODY_LINES, CHAR_WIDTH, Receipt, Priority

_ITEM_WIDTH = CHAR_WIDTH - 2  # "• " prefix takes 2 chars


class ChecklistReceipt(Receipt):
    """A receipt whose body is a bulleted checklist instead of wrapped text."""

    def __init__(
        self,
        title: str,
        tasks: list[str],
        priority: int = Priority.HIGH,
        printer_name: str = "POS-80",
        subtitle: str | None = None,
    ) -> None:
        super().__init__(title, "", priority, printer_name, subtitle=subtitle)
        self.tasks  = tasks
        self.bullet = "•"

    def _body_lines(self) -> list[str]:
        flat = []
        for i, task in enumerate(self.tasks):
            if i > 0:
                flat.append("")
            lines = textwrap.wrap(task, width=_ITEM_WIDTH) or [""]
            flat.append(f"{self.bullet} {lines[0]}")
            for cont in lines[1:]:
                flat.append(f"  {cont}")

        if len(flat) > BODY_LINES:
            flat = flat[:BODY_LINES]
            flat[-1] = "  ..."

        blank      = BODY_LINES - len(flat)
        top_pad    = blank // 3
        bottom_pad = blank - top_pad
        return [""] * top_pad + flat + [""] * bottom_pad
