"""Future engine boundary. No framework or persistence imports; no engine implementation in V0.1."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class RecordedInput:
    execution_id: UUID
    event_id: UUID
    occurred_at: datetime
    kind: str
    payload: dict


class ExecutionPort(Protocol):
    def accept(self, recorded_input: RecordedInput) -> None: ...


class NotificationTransport(Protocol):
    def deliver(self, recipient_id: UUID, message: str) -> None: ...
