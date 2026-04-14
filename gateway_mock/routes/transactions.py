from fastapi import APIRouter, HTTPException, Query

from ..store import store

router = APIRouter()


@router.get("/transactions")
async def list_transactions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """List all transactions. Order: most recent first."""
    txns = await store.list_all(limit=limit, offset=offset)
    total = await store.count()

    return {
        "data": [t.to_response() for t in txns],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/transactions/{txn_id}")
async def get_transaction(txn_id: str):
    """Fetch a transaction by ID."""
    txn = await store.get(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn.to_response()
