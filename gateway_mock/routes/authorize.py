from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from ..models import AuthorizeRequest, ErrorResponse, TransactionStatus
from ..scenarios import ScenarioType, apply_delay, get_scenario
from ..store import Transaction, store

router = APIRouter()


@router.post("/authorize", response_model=None, status_code=201)
async def authorize(body: AuthorizeRequest):
    """
    Authorize a transaction without capturing.

    Follow up with POST /authorize/{id}/capture to settle the charge,
    or /authorize/{id}/void to cancel it.
    """
    scenario = get_scenario(body.card.number)

    # Apply delay first (simulates gateway timeout)
    await apply_delay(scenario)

    if scenario.type == ScenarioType.TIMEOUT:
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
    await store.save(txn)
    return txn.to_response()


@router.post("/authorize/{txn_id}/capture", response_model=None)
async def capture(txn_id: str, body: None = None):
    """
    Capture an existing authorization.

    No body captures the full amount. For partial capture, send
    {"amount": <amount_in_cents>} — must be <= the authorized amount.
    """
    txn = await store.get(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.status != TransactionStatus.AUTHORIZED:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot capture a transaction with status '{txn.status}'",
        )

    # Full capture by default
    capture_amount = txn.amount

    txn.captured_amount = capture_amount
    txn.status = TransactionStatus.CAPTURED
    txn.touch()

    return txn.to_response()


@router.post("/authorize/{txn_id}/void", response_model=None)
async def void_authorization(txn_id: str):
    """Voids an authorization that hasn't been captured yet."""
    txn = await store.get(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.status != TransactionStatus.AUTHORIZED:
        raise HTTPException(
            status_code=422,
            detail=f"Can only void pending authorizations. Current status: '{txn.status}'",
        )

    txn.status = TransactionStatus.VOIDED
    txn.touch()

    return txn.to_response()
