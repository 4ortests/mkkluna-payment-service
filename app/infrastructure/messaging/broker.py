from __future__ import annotations

from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue

from app.core.config import settings

broker = RabbitBroker(settings.rabbitmq_url)

PAYMENTS_EXCHANGE = RabbitExchange("payments", type=ExchangeType.DIRECT, durable=True)
DLX_EXCHANGE = RabbitExchange("payments.dlx", type=ExchangeType.DIRECT, durable=True)

PAYMENT_NEW_ROUTING_KEY = "payment.new"
PAYMENT_DLQ_ROUTING_KEY = "payment.new.dlq"

PAYMENTS_NEW_QUEUE = RabbitQueue(
    "payments.new",
    durable=True,
    routing_key=PAYMENT_NEW_ROUTING_KEY,
    arguments={
        "x-dead-letter-exchange": DLX_EXCHANGE.name,
        "x-dead-letter-routing-key": PAYMENT_DLQ_ROUTING_KEY,
    },
)

PAYMENTS_DLQ_QUEUE = RabbitQueue(
    "payments.new.dlq",
    durable=True,
    routing_key=PAYMENT_DLQ_ROUTING_KEY,
)
