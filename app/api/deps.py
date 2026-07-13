from __future__ import annotations

from app.application.services import PaymentService
from app.infrastructure.db.uow import SqlAlchemyUnitOfWork

_payment_service = PaymentService(uow_factory=SqlAlchemyUnitOfWork)


def get_payment_service() -> PaymentService:
    return _payment_service
