from __future__ import annotations

import abc
from typing import Any

from app.domain.repositories import PaymentRepository


class OutboxRepository(abc.ABC):
    @abc.abstractmethod
    async def add_event(self, event_type: str, payload: dict[str, Any]) -> None: ...


class UnitOfWork(abc.ABC):
    payments: PaymentRepository
    outbox: OutboxRepository

    async def __aenter__(self) -> "UnitOfWork":
        raise NotImplementedError

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    async def commit(self) -> None: ...

    @abc.abstractmethod
    async def rollback(self) -> None: ...
