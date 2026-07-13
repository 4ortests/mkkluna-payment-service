from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports import OutboxRepository
from app.domain.entities import Payment
from app.domain.repositories import PaymentRepository
from app.infrastructure.db.models import OutboxEventModel, PaymentModel


def _to_entity(model: PaymentModel) -> Payment:
    return Payment(
        id=model.id,
        idempotency_key=model.idempotency_key,
        amount=model.amount,
        currency=model.currency,
        description=model.description,
        metadata=model.payment_metadata,
        webhook_url=model.webhook_url,
        status=model.status,
        created_at=model.created_at,
        processed_at=model.processed_at,
    )


class SqlAlchemyPaymentRepository(PaymentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, payment: Payment) -> None:
        model = PaymentModel(
            id=payment.id,
            idempotency_key=payment.idempotency_key,
            amount=payment.amount,
            currency=payment.currency,
            description=payment.description,
            payment_metadata=payment.metadata,
            webhook_url=payment.webhook_url,
            status=payment.status,
            created_at=payment.created_at,
            processed_at=payment.processed_at,
        )
        self._session.add(model)

    async def get_by_id(self, payment_id: uuid.UUID) -> Payment | None:
        model = await self._session.get(PaymentModel, payment_id)
        return _to_entity(model) if model else None

    async def get_by_idempotency_key(self, key: str) -> Payment | None:
        result = await self._session.execute(
            select(PaymentModel).where(PaymentModel.idempotency_key == key)
        )
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def update(self, payment: Payment) -> None:
        model = await self._session.get(PaymentModel, payment.id)
        if model is None:
            return
        model.status = payment.status
        model.processed_at = payment.processed_at


class SqlAlchemyOutboxRepository(OutboxRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_event(self, event_type: str, payload: dict[str, Any]) -> None:
        model = OutboxEventModel(
            event_type=event_type,
            payload=payload,
            created_at=datetime.now(timezone.utc),
        )
        self._session.add(model)
