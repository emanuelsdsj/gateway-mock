"""
Tests for the charges flow (authorize + capture in a single call).
"""

import pytest
from httpx import AsyncClient, ASGITransport

from gateway_mock.app import app


APPROVED_CARD = {
    "number": "4111111111111111",
    "holder": "JOHN DOE",
    "expiry_month": "12",
    "expiry_year": "2028",
    "cvv": "123",
}

DECLINED_CARD = {**APPROVED_CARD, "number": "4000000000000002"}
INSUFFICIENT_FUNDS_CARD = {**APPROVED_CARD, "number": "4000000000009995"}
EXPIRED_CARD = {**APPROVED_CARD, "number": "4000000000000069"}


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def make_charge(client, card=None, amount=10000, installments=1):
    return await client.post(
        "/v1/charges",
        json={
            "amount": amount,
            "currency": "BRL",
            "card": card or APPROVED_CARD,
            "installments": installments,
            "description": "test",
        },
    )


class TestChargeApproved:
    async def test_returns_201(self, client):
        r = await make_charge(client)
        assert r.status_code == 201

    async def test_status_is_captured(self, client):
        r = await make_charge(client)
        assert r.json()["status"] == "captured"

    async def test_amount_matches(self, client):
        r = await make_charge(client)
        data = r.json()
        assert data["amount"] == 10000
        assert data["captured_amount"] == 10000
        assert data["refunded_amount"] == 0

    async def test_card_info_masked(self, client):
        r = await make_charge(client)
        card = r.json()["card"]
        assert card["last4"] == "1111"
        assert card["brand"] == "visa"
        assert "number" not in card  # full number must never be returned

    async def test_has_auth_code_and_nsu(self, client):
        r = await make_charge(client)
        data = r.json()
        assert data["authorization_code"] is not None
        assert data["nsu"] is not None

    async def test_transaction_id_format(self, client):
        r = await make_charge(client)
        txn_id = r.json()["id"]
        assert txn_id.startswith("txn_")
        assert len(txn_id) > 10

    async def test_installments(self, client):
        r = await make_charge(client, installments=3)
        assert r.json()["installments"] == 3

    async def test_mastercard(self, client):
        mc_card = {**APPROVED_CARD, "number": "5500000000000004"}
        r = await make_charge(client, card=mc_card)
        assert r.status_code == 201
        assert r.json()["card"]["brand"] == "mastercard"

    async def test_amex(self, client):
        amex_card = {**APPROVED_CARD, "number": "378282246310005", "cvv": "1234"}
        r = await make_charge(client, card=amex_card)
        assert r.status_code == 201
        assert r.json()["card"]["brand"] == "amex"


class TestChargeDeclined:
    async def test_generic_decline_returns_402(self, client):
        r = await make_charge(client, card=DECLINED_CARD)
        assert r.status_code == 402

    async def test_error_structure(self, client):
        r = await make_charge(client, card=DECLINED_CARD)
        data = r.json()
        assert "error" in data
        assert "code" in data["error"]
        assert "message" in data["error"]

    async def test_insufficient_funds(self, client):
        r = await make_charge(client, card=INSUFFICIENT_FUNDS_CARD)
        assert r.status_code == 402
        assert r.json()["error"]["code"] == "insufficient_funds"

    async def test_expired_card(self, client):
        r = await make_charge(client, card=EXPIRED_CARD)
        assert r.status_code == 402
        assert r.json()["error"]["code"] == "expired_card"

    async def test_declined_not_saved(self, client):
        """Declined transactions must not appear in the history."""
        r = await make_charge(client, card=DECLINED_CARD)
        assert r.status_code == 402
        # No ID in the error response
        assert "id" not in r.json()
