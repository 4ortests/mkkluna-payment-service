from __future__ import annotations

import asyncio
import logging

import httpx

from app.domain.entities import Payment

logger = logging.getLogger(__name__)


class WebhookClient:
    MAX_ATTEMPTS = 3
    TIMEOUT_SECONDS = 5.0

    async def notify(self, payment: Payment) -> None:
        payload = {
            "payment_id": str(payment.id),
            "status": payment.status.value,
            "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
        }

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                async with httpx.AsyncClient(timeout=self.TIMEOUT_SECONDS) as client:
                    response = await client.post(payment.webhook_url, json=payload)
                    response.raise_for_status()
                logger.info("webhook delivered for payment %s (attempt %s)", payment.id, attempt)
                return
            except httpx.HTTPError:
                logger.warning(
                    "webhook delivery failed for payment %s (attempt %s/%s)",
                    payment.id,
                    attempt,
                    self.MAX_ATTEMPTS,
                )
                if attempt < self.MAX_ATTEMPTS:
                    await asyncio.sleep(2 ** (attempt - 1))

        logger.error("webhook delivery permanently failed for payment %s", payment.id)
