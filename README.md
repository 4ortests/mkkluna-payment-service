# Payment Processing Service

Асинхронный микросервис обработки платежей: FastAPI + PostgreSQL + RabbitMQ (FastStream), Outbox pattern, идемпотентность, retry + DLQ.

## Архитектура

Слои (DDD/clean architecture, без лишней абстракции):

```
app/
  domain/           сущность Payment, доменные исключения, интерфейс PaymentRepository
  application/      use cases (PaymentService, PaymentProcessingService), DTO, порты (UnitOfWork, OutboxRepository)
  infrastructure/   SQLAlchemy-репозитории, RabbitMQ (FastStream), эмулятор шлюза, webhook-клиент
  api/              FastAPI роуты, схемы, аутентификация по X-API-Key
```

Зависимости идут внутрь: `api` и `infrastructure` знают про `application`/`domain`, обратной зависимости нет. `PaymentRepository` и `UnitOfWork` — интерфейсы в domain/application, реализация — в infrastructure.

Два процесса поверх одной кодовой базы:
- `api` — HTTP, только пишет в БД (payment + outbox event в одной транзакции) и отвечает 202 сразу, не дожидаясь брокера.
- `worker` — фоновый процесс: outbox relay (публикует неотправленные события в RabbitMQ) + consumer очереди `payments.new` (эмуляция шлюза, обновление статуса, webhook).

## Outbox pattern

При создании платежа в одной транзакции пишутся строка в `payments` и событие в `outbox_events`. Отдельный relay-таск (внутри `worker`, `app/infrastructure/messaging/outbox_relay.py`) раз в секунду выбирает неопубликованные события (`SELECT ... FOR UPDATE SKIP LOCKED`), публикует в RabbitMQ и помечает `published_at`. Это даёт at-least-once доставку без риска "платёж создан, а событие потерялось при падении между записью в БД и публикацией".

## Идемпотентность

- API: `Idempotency-Key` обязателен, уникален в БД. Повторный запрос с тем же ключом возвращает уже созданный платёж (гонки ловятся через `IntegrityError` на commit, без предварительного `SELECT ... FOR UPDATE`).
- Consumer: перед обработкой и перед обновлением статуса заново читает платёж из БД и, если он уже в терминальном статусе (`succeeded`/`failed`), просто игнорирует сообщение. Это защищает от повторной доставки одного и того же события (at-least-once от outbox relay).

## Retry и Dead Letter Queue — пояснение к выбранному подходу

В задании два разных вида ретраев, которые легко перепутать:

1. **Отправка webhook** — сетевые ошибки при вызове клиентского URL. Обрабатывается прямо в `WebhookClient`: 3 попытки, экспоненциальная задержка (1с/2с/4с), без влияния на очередь.
2. **Обработка сообщения консьюмером** — если сам обработчик упал (не бизнес-исход "платёж не прошёл", а именно исключение: недоступна БД и т.п.). Здесь 3 попытки с backoff реализованы явно в `consumer.py` через заголовок `retry_count`: при ошибке хендлер сам публикует копию сообщения с increment retry_count и небольшой задержкой, а после 3-й неудачи — публикует сообщение в DLX/DLQ явно и логирует. Очередь `payments.new` при этом всё равно сконфигурирована с `x-dead-letter-exchange` — это защитная сетка на случай обрыва соединения до того, как наш `try/except` успел отработать (FastStream по умолчанию делает `reject` на необработанном исключении, и такое сообщение тоже уйдёт в DLQ автоматически).

Сознательно не стал городить классическую схему retry-очередей с TTL и bounce туда-обратно между exchange'ами — с одним консьюмером и async/await она не даёт ничего, кроме лишних сущностей в RabbitMQ.

## Технологии

FastAPI + Pydantic v2, SQLAlchemy 2.0 (async, asyncpg), Alembic, RabbitMQ через FastStream, uv для зависимостей, Docker Compose.

## Запуск

```bash
docker compose up --build
```

Поднимутся: `postgres`, `rabbitmq` (management UI на `:15672`, guest/guest), `migrate` (применяет alembic-миграции и выходит), `api` (`:8000`), `worker` (consumer + outbox relay).

API доступен на `http://localhost:8000`, документация — `http://localhost:8000/docs`.

### Локальный приёмник вебхуков для теста

```bash
python scripts/webhook_receiver.py
```

Поднимет `http://localhost:9000`, куда можно указать `webhook_url` в запросе — в консоли будет видно тело каждого вебхука.

### Пример запроса

```bash
curl -X POST http://localhost:8000/api/v1/payments \
  -H "X-API-Key: test-api-key" \
  -H "Idempotency-Key: order-123" \
  -H "Content-Type: application/json" \
  -d '{
        "amount": "1500.00",
        "currency": "RUB",
        "description": "Order #123",
        "metadata": {"order_id": 123},
        "webhook_url": "http://host.docker.internal:9000/"
      }'
```

Ответ `202 Accepted` с `payment_id`. Через 2-5 секунд (эмуляция шлюза) статус обновится и уйдёт webhook. Проверить статус:

```bash
curl http://localhost:8000/api/v1/payments/{payment_id} -H "X-API-Key: test-api-key"
```

Повторный POST с тем же `Idempotency-Key` вернёт тот же `payment_id`, не создавая новый платёж.

`webhook_url` из контейнера `worker` резолвится как обычный URL — если приёмник запущен на хосте (не в docker compose), используйте `http://host.docker.internal:9000/` (Linux: добавьте `extra_hosts: ["host.docker.internal:host-gateway"]` в сервис `worker`, если понадобится).

## Локальная разработка без Docker

```bash
uv sync
cp .env.example .env  # поднять postgres/rabbitmq локально и поправить хосты на localhost
uv run alembic upgrade head
uv run uvicorn app.main:app --reload   # терминал 1
uv run python -m app.worker            # терминал 2
```
