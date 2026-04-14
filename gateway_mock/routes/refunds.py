from fastapi import APIRouter, HTTPException

from ..models import RefundRequest, TransactionStatus
from ..store import store

router = APIRouter()


@router.post("/charges/{txn_id}/refund", response_model=None)
async def refund(txn_id: str, body: RefundRequest = RefundRequest()):
    """
    Refund a captured charge.

    Partial refund: send {"amount": <value>}.
    Full refund: omit amount or send the full captured value.

    Multiple partial refunds are supported up to the total captured amount.
    """
    txn = await store.get(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.status not in (TransactionStatus.CAPTURED, TransactionStatus.PARTIALLY_REFUNDED):
        raise HTTPException(
            status_code=422,
            detail=f"Cannot refund a transaction with status '{txn.status}'",
        )

    refund_amount = body.amount or txn.captured_amount
    remaining = txn.captured_amount - txn.refunded_amount

    if refund_amount > remaining:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Refund amount ({refund_amount}) exceeds available balance ({remaining}). "
                f"Already refunded: {txn.refunded_amount}"
            ),
        )

    txn.refunded_amount += refund_amount
    txn.touch()

    if txn.refunded_amount >= txn.captured_amount:
        txn.status = TransactionStatus.REFUNDED
    else:
        txn.status = TransactionStatus.PARTIALLY_REFUNDED

    return txn.to_response()
