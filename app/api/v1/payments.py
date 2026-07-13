from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.api.auth import verify_api_key
from app.api.deps import get_payment_service
from app.api.v1.schemas import CreatePaymentRequest, CreatePaymentResponse, PaymentDetailResponse
from app.application.dto import CreatePaymentCommand
from app.application.services import PaymentService
from app.domain.exceptions import PaymentNotFoundError

router = APIRouter(prefix="/api/v1/payments", tags=["payments"], dependencies=[Depends(verify_api_key)])


@router.post("", response_model=CreatePaymentResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_payment(
    request: CreatePaymentRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    service: PaymentService = Depends(get_payment_service),
) -> CreatePaymentResponse:
    command = CreatePaymentCommand(
        idempotency_key=idempotency_key,
        amount=request.amount,
        currency=request.currency,
        description=request.description,
        metadata=request.metadata,
        webhook_url=request.webhook_url,
    )
    payment = await service.create_payment(command)
    return CreatePaymentResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )


@router.get("/{payment_id}", response_model=PaymentDetailResponse)
async def get_payment(
    payment_id: uuid.UUID,
    service: PaymentService = Depends(get_payment_service),
) -> PaymentDetailResponse:
    try:
        payment = await service.get_payment(payment_id)
    except PaymentNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="payment not found")

    return PaymentDetailResponse(
        payment_id=payment.id,
        idempotency_key=payment.idempotency_key,
        amount=payment.amount,
        currency=payment.currency,
        description=payment.description,
        metadata=payment.metadata,
        webhook_url=payment.webhook_url,
        status=payment.status,
        created_at=payment.created_at,
        processed_at=payment.processed_at,
    )
