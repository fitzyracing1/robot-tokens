"""An append-only ledger of wallet credits, spends, and cap changes."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Iterable, Iterator, Mapping, Optional, TextIO

from .amount import format_amount, to_amount


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_time(value: object) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


@dataclass(frozen=True)
class Entry:
    """One ledger line."""

    kind: str
    amount: Decimal
    balance_after: Decimal
    reason: str = ""
    good: Optional[str] = None
    quantity: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None
    timestamp: datetime = field(default_factory=_utcnow)
    metadata: Mapping[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict:
        data = {
            "timestamp": self.timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "kind": self.kind,
            "amount": format_amount(self.amount),
            "balance_after": format_amount(self.balance_after),
            "reason": self.reason,
            "good": self.good,
            "quantity": None if self.quantity is None else format_amount(self.quantity),
            "unit_price": None if self.unit_price is None else format_amount(self.unit_price),
            "metadata": dict(self.metadata),
        }
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Entry:
        def optional_amount(key: str) -> Optional[Decimal]:
            raw = data.get(key)
            if raw is None or raw == "":
                return None
            return to_amount(str(raw), what=key)

        metadata = data.get("metadata") or {}
        if not isinstance(metadata, Mapping):
            raise ValueError("entry metadata must be a mapping")
        good = data.get("good")
        return cls(
            kind=str(data["kind"]),
            amount=to_amount(str(data["amount"]), what="amount"),
            balance_after=to_amount(str(data["balance_after"]), what="balance_after"),
            reason=str(data.get("reason") or ""),
            good=None if good is None else str(good),
            quantity=optional_amount("quantity"),
            unit_price=optional_amount("unit_price"),
            timestamp=_parse_time(data.get("timestamp") or _utcnow()),
            metadata=dict(metadata),
        )


class Ledger:
    """Append-only in-memory ledger, optionally persisted as JSONL."""

    def __init__(self, entries: Optional[Iterable[Entry]] = None) -> None:
        self._entries: list[Entry] = list(entries or ())

    def append(self, entry: Entry) -> Entry:
        self._entries.append(entry)
        return entry

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[Entry]:
        return iter(self._entries)

    def entries(self) -> tuple[Entry, ...]:
        return tuple(self._entries)

    def of_kind(self, kind: str) -> tuple[Entry, ...]:
        return tuple(entry for entry in self._entries if entry.kind == kind)

    def total_spent(self) -> Decimal:
        return sum((entry.amount for entry in self._entries if entry.kind == "spend"), Decimal(0))

    def total_credited(self) -> Decimal:
        return sum((entry.amount for entry in self._entries if entry.kind == "credit"), Decimal(0))

    def to_jsonl(self, dest: TextIO) -> None:
        for entry in self._entries:
            dest.write(json.dumps(entry.to_dict(), separators=(",", ":"), sort_keys=True))
            dest.write("\n")

    @classmethod
    def from_jsonl(cls, source: TextIO) -> Ledger:
        entries = []
        for line in source:
            text = line.strip()
            if not text:
                continue
            data = json.loads(text)
            if not isinstance(data, Mapping):
                raise ValueError("ledger line must be a JSON object")
            entries.append(Entry.from_dict(data))
        return cls(entries)

    def dumps(self) -> str:
        from io import StringIO

        buf = StringIO()
        self.to_jsonl(buf)
        return buf.getvalue()

    @classmethod
    def loads(cls, text: str) -> Ledger:
        from io import StringIO

        return cls.from_jsonl(StringIO(text))
