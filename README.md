# gateway-mock

A local payment gateway mock for testing integrations. Useful when you need to test payment flows without hitting a real sandbox, setting up credentials, or waiting for gateway support to respond.

The idea came from the frustration of working with gateways that have unstable sandboxes, outdated documentation, and require signup before you can even start developing. With this you spin up an API in 30 seconds and already have every scenario you need.

## What's included

- Full flow: authorize → capture → refund/void
- Charge shortcut (authorize and capture in one call)
- Magic cards that trigger specific scenarios (declined, insufficient funds, timeout, fraud...)
- `/v1/scenarios` endpoint that lists all test cards — because nobody remembers the numbers
- Card brand detection by BIN (Visa, Mastercard, Amex, Elo, Hipercard, Diners)

## Running

```bash
pip install -e ".[dev]"
uvicorn gateway_mock.app:app --reload
```

Open `http://localhost:8000/docs` for interactive documentation.

## Test cards

The `/v1/scenarios` endpoint lists everything, but here are the most commonly used ones:

| Number | Brand | Result |
|--------|-------|--------|
| `4111111111111111` | Visa | Approved |
| `5500000000000004` | Mastercard | Approved |
| `378282246310005` | Amex | Approved |
| `6362970000457013` | Elo | Approved |
| `4000000000000002` | Visa | Declined (generic) |
| `4000000000009995` | Visa | Insufficient funds |
| `4000000000000069` | Visa | Expired card |
| `4000000000000127` | Visa | Incorrect CVV |
| `4000000000000259` | Visa | Fraud detected |
| `4000000000000341` | Visa | Timeout (30s) |
| `4000000000000010` | Visa | Fast timeout (5s) |

Any number not in the list gets approved by default.

## Examples

### Simple charge (authorize + capture)

```bash
curl -X POST http://localhost:8000/v1/charges \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 15000,
    "currency": "BRL",
    "card": {
      "number": "4111111111111111",
      "holder": "JOHN DOE",
      "expiry_month": "12",
      "expiry_year": "2028",
      "cvv": "123"
    },
    "installments": 1,
    "description": "Order #1234"
  }'
```

Response:
```json
{
  "id": "txn_abc123xyz",
  "status": "captured",
  "amount": 15000,
  "currency": "BRL",
  "captured_amount": 15000,
  "refunded_amount": 0,
  "installments": 1,
  "card": {
    "brand": "visa",
    "brand_display": "Visa",
    "last4": "1111",
    "holder": "JOHN DOE",
    "expiry_month": "12",
    "expiry_year": "2028"
  },
  "authorization_code": "847291",
  "nsu": "038291847560"
}
```

### Declined card

```bash
curl -X POST http://localhost:8000/v1/charges \
  -H "Content-Type: application/json" \
  -d '{"amount": 5000, "currency": "BRL", "card": {"number": "4000000000009995", "holder": "TEST", "expiry_month": "12", "expiry_year": "2028", "cvv": "123"}}'
```

Response (HTTP 402):
```json
{
  "error": {
    "code": "insufficient_funds",
    "message": "Insufficient funds"
  }
}
```

### Authorize → capture → refund flow

```bash
# 1. Authorize
TXN=$(curl -s -X POST http://localhost:8000/v1/authorize \
  -H "Content-Type: application/json" \
  -d '{"amount": 10000, "currency": "BRL", "card": {"number": "4111111111111111", "holder": "TEST", "expiry_month": "12", "expiry_year": "2028", "cvv": "123"}}' \
  | jq -r .id)

# 2. Capture
curl -X POST http://localhost:8000/v1/authorize/$TXN/capture

# 3. Partial refund
curl -X POST http://localhost:8000/v1/charges/$TXN/refund \
  -H "Content-Type: application/json" \
  -d '{"amount": 3000}'
```

## Routes

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/v1/charges` | Authorize and capture |
| POST | `/v1/authorize` | Authorize only |
| POST | `/v1/authorize/{id}/capture` | Capture an authorization |
| POST | `/v1/authorize/{id}/void` | Void an authorization |
| POST | `/v1/charges/{id}/refund` | Refund (full or partial) |
| GET | `/v1/transactions` | List transactions |
| GET | `/v1/transactions/{id}` | Fetch by ID |
| GET | `/v1/scenarios` | List test cards |

## Tests

```bash
pytest
```

## Notes

State is in-memory — restarting the server wipes everything. This is intentional: each test session starts clean.

The simulated timeout (`4000000000000341`) actually waits 30 seconds before responding. Useful for testing whether your code handles slow gateways properly.
