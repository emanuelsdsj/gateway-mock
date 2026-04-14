"""
Charges route — authorize and capture in a single call.

This is the most common flow: no need for two roundtrips when you know
you're going to capture 100% of the authorized amount.
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..models import AuthorizeRequest, ErrorResponse, TransactionStatus
from ..scenarios import ScenarioType, apply_delay, get_scenario
from ..store import Transaction, store

router = APIRouter()


@router.post("/charges", response_model=None, status_code=201)
async def create_charge(body: AuthorizeRequest):
    """
    Authorize and capture in a single call.

    Equivalent to doing authorize + capture immediately after.
    """
    scenario = get_scenario(body.card.number)

    await apply_delay(scenario)

    if scenario.type == ScenarioType.TIMEOUT:
        from fastapi import HTTPException
        raise HTTPException(status_code=504, detail="Gateway timeout")

    if scenario.type != ScenarioType.APPROVED:
        error = ErrorResponse.from_decline(
            code=scenario.decline_code or "card_declined",
            message=scenario.message or "Transaction not authorized",
        )
        return JSONResponse(status_code=402, content=error.model_dump())

    txn = Transaction(
        amount=body.amount,
        currency=body.currency,
        card=body.card,
        installments=body.installments,
        description=body.description,
        metadata=body.metadata,
    )
    txn.status = TransactionStatus.CAPTURED
    txn.captured_amount = body.amount
    await store.save(txn)

    return txn.to_response()
