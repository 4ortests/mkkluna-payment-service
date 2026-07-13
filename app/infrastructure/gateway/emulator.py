from __future__ import annotations

import asyncio
import logging
import random
import uuid

logger = logging.getLogger(__name__)


class PaymentGatewayEmulator:
    MIN_DELAY_SECONDS = 2
    MAX_DELAY_SECONDS = 5
    SUCCESS_RATE = 0.9

    async def charge(self, payment_id: uuid.UUID) -> bool:
        delay = random.uniform(self.MIN_DELAY_SECONDS, self.MAX_DELAY_SECONDS)
        await asyncio.sleep(delay)
        succeeded = random.random() < self.SUCCESS_RATE
        logger.info(
            "gateway processed payment %s: succeeded=%s (delay=%.2fs)",
            payment_id,
            succeeded,
            delay,
        )
        return succeeded
