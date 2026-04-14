"""
Tests for the authorization flow (no immediate capture).

authorize → capture
authorize → void
authorize → capture → refund
"""

import pytest
from httpx import AsyncClient, ASGITransport

from gateway_mock.app import app


CARD = {
    "number": "4111111111111111",
    "holder": "JANE DOE",
    "expiry_month": "06",
    "expiry_year": "2027",
    "cvv": "456",
}


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def authorize(client, amount=5000):
    r = await client.post(
        "/v1/authorize",
        json={"amount": amount, "currency": "BRL", "card": CARD, "installments": 1},
    )
    assert r.status_code == 201
    return r.json()


class TestAuthorizeAndCapture:
    async def test_authorize_status(self, client):
        txn = await authorize(client)
        assert txn["status"] == "authorized"
        assert txn["captured_amount"] == 0

    async def test_capture_full_amount(self, client):
        txn = await authorize(client)
        r = await client.post(f"/v1/authorize/{txn['id']}/capture")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "captured"
        assert data["captured_amount"] == 5000

    async def test_cannot_capture_twice(self, client):
        txn = await authorize(client)
        await client.post(f"/v1/authorize/{txn['id']}/capture")
        r = await client.post(f"/v1/authorize/{txn['id']}/capture")
        assert r.status_code == 422

    async def test_capture_nonexistent(self, client):
        r = await client.post("/v1/authorize/txn_doesnotexist/capture")
        assert r.status_code == 404


class TestVoid:
    async def test_void_authorized(self, client):
        txn = await authorize(client)
        r = await client.post(f"/v1/authorize/{txn['id']}/void")
        assert r.status_code == 200
        assert r.json()["status"] == "voided"

    async def test_cannot_void_captured(self, client):
        txn = await authorize(client)
        await client.post(f"/v1/authorize/{txn['id']}/capture")
        r = await client.post(f"/v1/authorize/{txn['id']}/void")
        assert r.status_code == 422


class TestRefund:
    async def test_full_refund(self, client):
        txn = await authorize(client, amount=10000)
        await client.post(f"/v1/authorize/{txn['id']}/capture")

        r = await client.post(f"/v1/charges/{txn['id']}/refund")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "refunded"
        assert data["refunded_amount"] == 10000

    async def test_partial_refund(self, client):
        txn = await authorize(client, amount=10000)
        await client.post(f"/v1/authorize/{txn['id']}/capture")

        r = await client.post(
            f"/v1/charges/{txn['id']}/refund",
            json={"amount": 3000},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "partially_refunded"
        assert data["refunded_amount"] == 3000

    async def test_multiple_partial_refunds(self, client):
        txn = await authorize(client, amount=10000)
        await client.post(f"/v1/authorize/{txn['id']}/capture")

        await client.post(f"/v1/charges/{txn['id']}/refund", json={"amount": 3000})
        r = await client.post(f"/v1/charges/{txn['id']}/refund", json={"amount": 3000})
        assert r.status_code == 200
        assert r.json()["refunded_amount"] == 6000

    async def test_refund_exceeds_captured(self, client):
        txn = await authorize(client, amount=10000)
        await client.post(f"/v1/authorize/{txn['id']}/capture")

        r = await client.post(
            f"/v1/charges/{txn['id']}/refund",
            json={"amount": 15000},
        )
        assert r.status_code == 422

    async def test_cannot_refund_authorized_only(self, client):
        """Can only refund what has been captured."""
        txn = await authorize(client)
        r = await client.post(f"/v1/charges/{txn['id']}/refund")
        assert r.status_code == 422


class TestTransactionLookup:
    async def test_get_existing(self, client):
        txn = await authorize(client)
        r = await client.get(f"/v1/transactions/{txn['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == txn["id"]

    async def test_get_nonexistent(self, client):
        r = await client.get("/v1/transactions/txn_ghost")
        assert r.status_code == 404

    async def test_list_transactions(self, client):
        await authorize(client)
        await authorize(client)
        r = await client.get("/v1/transactions")
        assert r.status_code == 200
        data = r.json()
        assert "data" in data
        assert "total" in data
        assert len(data["data"]) >= 2
