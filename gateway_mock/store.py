"""
In-memory transaction store.

Just a dict with an asyncio lock. State is gone when the server restarts,
which is the expected behavior for a mock.
"""

import asyncio
import random
import string
from datetime import datetime, timezone
from typing import Optional

from .models import (
    CardRequest,
    CardResponse,
    Currency,
    TransactionResponse,
    TransactionStatus,
)
from .cards import parse_card


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _gen_id(prefix: str = "txn") -> str:
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    return f"{prefix}_{suffix}"


def _gen_auth_code() -> str:
    return "".join(random.choices(string.digits, k=6))


def _gen_nsu() -> str:
    return "".join(random.choices(string.digits, k=12))


class Transaction:
    """Internal transaction state."""

    def __init__(
        self,
        amount: int,
        currency: Currency,
        card: CardRequest,
        installments: int,
        description: Optional[str],
        metadata: Optional[dict],
    ):
        card_info = parse_card(card.number)

        self.id = _gen_id()
        self.status = TransactionStatus.AUTHORIZED
        self.amount = amount
        self.currency = currency
        self.captured_amount = 0
        self.refunded_amount = 0
        self.installments = installments
        self.card = CardResponse(
            brand=card_info.brand,
            brand_display=card_info.brand_display,
            last4=card_info.last4,
            holder=card.holder,
            expiry_month=card.expiry_month,
            expiry_year=card.expiry_year,
        )
        self.authorization_code = _gen_auth_code()
        self.nsu = _gen_nsu()
        self.description = description
        self.metadata = metadata
        self.decline_code: Optional[str] = None
        self.decline_message: Optional[str] = None
        self.created_at = _now()
        self.updated_at = _now()

    def to_response(self) -> TransactionResponse:
        return TransactionResponse(
            id=self.id,
            status=self.status,
            amount=self.amount,
            currency=self.currency,
            captured_amount=self.captured_amount,
            refunded_amount=self.refunded_amount,
            installments=self.installments,
            card=self.card,
            authorization_code=self.authorization_code,
            nsu=self.nsu,
            description=self.description,
            metadata=self.metadata,
            decline_code=self.decline_code,
            decline_message=self.decline_message,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    def touch(self) -> None:
        self.updated_at = _now()


class TransactionStore:
    def __init__(self) -> None:
        self._transactions: dict[str, Transaction] = {}
        self._lock = asyncio.Lock()

    async def save(self, txn: Transaction) -> None:
        async with self._lock:
            self._transactions[txn.id] = txn

    async def get(self, txn_id: str) -> Optional[Transaction]:
        async with self._lock:
            return self._transactions.get(txn_id)

    async def list_all(self, limit: int = 50, offset: int = 0) -> list[Transaction]:
        async with self._lock:
            all_txns = sorted(
                self._transactions.values(),
                key=lambda t: t.created_at,
                reverse=True,
            )
            return all_txns[offset : offset + limit]

    async def count(self) -> int:
        async with self._lock:
            return len(self._transactions)


# Global instance — routes import from here
store = TransactionStore()
