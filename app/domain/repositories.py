from __future__ import annotations

import abc
import uuid

from app.domain.entities import Payment


class PaymentRepository(abc.ABC):
    @abc.abstractmethod
    async def add(self, payment: Payment) -> None: ...

    @abc.abstractmethod
    async def get_by_id(self, payment_id: uuid.UUID) -> Payment | None: ...

    @abc.abstractmethod
    async def get_by_idempotency_key(self, key: str) -> Payment | None: ...

    @abc.abstractmethod
    async def update(self, payment: Payment) -> None: ...
