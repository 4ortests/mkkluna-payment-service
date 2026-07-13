from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from faststream.rabbit import RabbitMessage

from app.application.payment_processing import PaymentProcessingService
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork
from app.infrastructure.gateway.emulator import PaymentGatewayEmulator
from app.infrastructure.messaging.broker import (
    DLX_EXCHANGE,
    PAYMENT_DLQ_ROUTING_KEY,
    PAYMENT_NEW_ROUTING_KEY,
    PAYMENTS_DLQ_QUEUE,
    PAYMENTS_EXCHANGE,
    PAYMENTS_NEW_QUEUE,
    broker,
)
from app.infrastructure.webhook.client import WebhookClient

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3

_processing_service = PaymentProcessingService(
    uow_factory=SqlAlchemyUnitOfWork,
    gateway=PaymentGatewayEmulator(),
    webhook_client=WebhookClient(),
)


@broker.subscriber(queue=PAYMENTS_NEW_QUEUE, exchange=PAYMENTS_EXCHANGE)
async def handle_payment_new(body: dict[str, Any], message: RabbitMessage) -> None:
    payment_id = uuid.UUID(body["payment_id"])
    attempt = int(message.headers.get("retry_count", 0)) + 1

    try:
        await _processing_service.process(payment_id)
    except Exception:
        logger.exception("failed to process payment %s (attempt %s/%s)", payment_id, attempt, MAX_ATTEMPTS)
        if attempt < MAX_ATTEMPTS:
            await _requeue_with_backoff(body, attempt)
        else:
            await _send_to_dlq(body)


async def _requeue_with_backoff(body: dict[str, Any], attempt: int) -> None:
    backoff_seconds = 2**attempt
    await asyncio.sleep(backoff_seconds)
    await broker.publish(
        body,
        exchange=PAYMENTS_EXCHANGE,
        routing_key=PAYMENT_NEW_ROUTING_KEY,
        headers={"retry_count": attempt},
    )


async def _send_to_dlq(body: dict[str, Any]) -> None:
    logger.error("payment %s exceeded retry limit, routing to DLQ", body.get("payment_id"))
    await broker.publish(
        body,
        exchange=DLX_EXCHANGE,
        routing_key=PAYMENT_DLQ_ROUTING_KEY,
        headers={"retry_count": MAX_ATTEMPTS, "failure_reason": "processing_error"},
    )


@broker.subscriber(queue=PAYMENTS_DLQ_QUEUE, exchange=DLX_EXCHANGE)
async def handle_payment_dlq(body: dict[str, Any]) -> None:
    logger.error("dead letter received for payment %s: %s", body.get("payment_id"), body)
