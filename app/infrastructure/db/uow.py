from __future__ import annotations

from types import TracebackType

from app.application.ports import UnitOfWork
from app.infrastructure.db.repositories import SqlAlchemyOutboxRepository, SqlAlchemyPaymentRepository
from app.infrastructure.db.session import async_session_factory


class SqlAlchemyUnitOfWork(UnitOfWork):
    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = async_session_factory()
        self.payments = SqlAlchemyPaymentRepository(self._session)
        self.outbox = SqlAlchemyOutboxRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
