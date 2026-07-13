from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.infrastructure.db.models import OutboxEventModel
from app.infrastructure.db.session import async_session_factory
from app.infrastructure.messaging.broker import PAYMENT_NEW_ROUTING_KEY, PAYMENTS_EXCHANGE, broker

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 1.0
BATCH_SIZE = 20


async def run_outbox_relay(stop_event: asyncio.Event) -> None:
    logger.info("outbox relay started")
    while not stop_event.is_set():
        try:
            published = await _publish_pending_events()
            if published:
                logger.info("outbox relay published %s event(s)", published)
        except Exception:
            logger.exception("outbox relay iteration failed")
        await asyncio.sleep(POLL_INTERVAL_SECONDS)


async def _publish_pending_events() -> int:
    async with async_session_factory() as session:
        result = await session.execute(
            select(OutboxEventModel)
            .where(OutboxEventModel.published_at.is_(None))
            .order_by(OutboxEventModel.created_at)
            .limit(BATCH_SIZE)
            .with_for_update(skip_locked=True)
        )
        events = result.scalars().all()
        if not events:
            return 0

        for event in events:
            await broker.publish(
                event.payload,
                exchange=PAYMENTS_EXCHANGE,
                routing_key=PAYMENT_NEW_ROUTING_KEY,
                headers={"retry_count": 0},
            )
            event.published_at = datetime.now(timezone.utc)

        await session.commit()
        return len(events)
