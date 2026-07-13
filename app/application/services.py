from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Callable

from sqlalchemy.exc import IntegrityError

from app.application.dto import CreatePaymentCommand
from app.application.ports import UnitOfWork
from app.domain.entities import Payment, PaymentStatus
from app.domain.exceptions import PaymentNotFoundError

PAYMENT_NEW_EVENT = "payments.new"


class PaymentService:
    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def create_payment(self, command: CreatePaymentCommand) -> Payment:
        async with self._uow_factory() as uow:
            existing = await uow.payments.get_by_idempotency_key(command.idempotency_key)
            if existing is not None:
                return existing

            payment = Payment(
                id=uuid.uuid4(),
                idempotency_key=command.idempotency_key,
                amount=command.amount,
                currency=command.currency,
                description=command.description,
                metadata=command.metadata,
                webhook_url=command.webhook_url,
                status=PaymentStatus.PENDING,
                created_at=datetime.now(timezone.utc),
            )
            await uow.payments.add(payment)
            await uow.outbox.add_event(
                event_type=PAYMENT_NEW_EVENT,
                payload={"payment_id": str(payment.id)},
            )

            try:
                await uow.commit()
            except IntegrityError:
                await uow.rollback()
                return await self._get_by_idempotency_key_or_raise(command.idempotency_key)

            return payment

    async def _get_by_idempotency_key_or_raise(self, key: str) -> Payment:
        async with self._uow_factory() as uow:
            existing = await uow.payments.get_by_idempotency_key(key)
            if existing is None:
                raise RuntimeError("idempotency conflict without a matching payment")
            return existing

    async def get_payment(self, payment_id: uuid.UUID) -> Payment:
        async with self._uow_factory() as uow:
            payment = await uow.payments.get_by_id(payment_id)
            if payment is None:
                raise PaymentNotFoundError(payment_id)
            return payment
