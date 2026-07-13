from __future__ import annotations

import asyncio

from faststream import FastStream

from app.core.logging import configure_logging
from app.infrastructure.messaging import consumer  # noqa: F401  registers subscribers
from app.infrastructure.messaging.broker import broker
from app.infrastructure.messaging.outbox_relay import run_outbox_relay

configure_logging()

faststream_app = FastStream(broker)

_stop_event = asyncio.Event()
_relay_task: asyncio.Task[None] | None = None


@faststream_app.after_startup
async def _start_outbox_relay() -> None:
    global _relay_task
    _relay_task = asyncio.create_task(run_outbox_relay(_stop_event))


@faststream_app.on_shutdown
async def _stop_outbox_relay() -> None:
    _stop_event.set()
    if _relay_task is not None:
        await _relay_task


if __name__ == "__main__":
    asyncio.run(faststream_app.run())
