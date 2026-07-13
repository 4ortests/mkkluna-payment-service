from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any


class Currency(str, enum.Enum):
    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass
class Payment:
    id: uuid.UUID
    idempotency_key: str
    amount: Decimal
    currency: Currency
    description: str
    metadata: dict[str, Any]
    webhook_url: str
    status: PaymentStatus
    created_at: datetime
    processed_at: datetime | None = None

    def mark_succeeded(self, processed_at: datetime) -> None:
        self.status = PaymentStatus.SUCCEEDED
        self.processed_at = processed_at

    def mark_failed(self, processed_at: datetime) -> None:
        self.status = PaymentStatus.FAILED
        self.processed_at = processed_at

    def is_terminal(self) -> bool:
        return self.status in (PaymentStatus.SUCCEEDED, PaymentStatus.FAILED)
