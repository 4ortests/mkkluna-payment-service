from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Callable

from app.application.ports import UnitOfWork
from app.infrastructure.gateway.emulator import PaymentGatewayEmulator
from app.infrastructure.webhook.client import WebhookClient

logger = logging.getLogger(__name__)


class PaymentProcessingService:
    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        gateway: PaymentGatewayEmulator,
        webhook_client: WebhookClient,
    ) -> None:
        self._uow_factory = uow_factory
        self._gateway = gateway
        self._webhook_client = webhook_client

    async def process(self, payment_id: uuid.UUID) -> None:
        async with self._uow_factory() as uow:
            payment = await uow.payments.get_by_id(payment_id)
            if payment is None:
                logger.warning("payment %s not found, skipping", payment_id)
                return
            if payment.is_terminal():
                logger.info("payment %s already processed, skipping", payment_id)
                return

        succeeded = await self._gateway.charge(payment_id)

        async with self._uow_factory() as uow:
            payment = await uow.payments.get_by_id(payment_id)
            if payment is None or payment.is_terminal():
                return

            now = datetime.now(timezone.utc)
            if succeeded:
                payment.mark_succeeded(now)
            else:
                payment.mark_failed(now)

            await uow.payments.update(payment)
            await uow.commit()

        await self._webhook_client.notify(payment)
