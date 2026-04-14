"""
Request/response models.

Loosely based on what Cielo and Rede do, but without the XML verbosity
and the fields nobody knows what they're for.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Currency(str, Enum):
    BRL = "BRL"
    USD = "USD"
    EUR = "EUR"


class TransactionStatus(str, Enum):
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    VOIDED = "voided"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"
    DECLINED = "declined"
    ERROR = "error"


# --- Requests ---

class CardRequest(BaseModel):
    number: str = Field(..., min_length=13, max_length=19)
    holder: str = Field(..., min_length=2, max_length=50)
    expiry_month: str = Field(..., pattern=r"^\d{2}$")
    expiry_year: str = Field(..., pattern=r"^\d{4}$")
    cvv: str = Field(..., min_length=3, max_length=4)

    @field_validator("number")
    @classmethod
    def validate_number(cls, v: str) -> str:
        n = v.replace(" ", "").replace("-", "")
        if not n.isdigit():
            raise ValueError("Card number must contain digits only")
        return n

    @field_validator("holder")
    @classmethod
    def normalize_holder(cls, v: str) -> str:
        return v.upper().strip()


class AuthorizeRequest(BaseModel):
    amount: int = Field(..., gt=0, description="Amount in cents")
    currency: Currency = Currency.BRL
    card: CardRequest
    installments: int = Field(default=1, ge=1, le=12)
    description: Optional[str] = Field(default=None, max_length=255)
    metadata: Optional[dict] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "amount": 15000,
                "currency": "BRL",
                "card": {
                    "number": "4111111111111111",
                    "holder": "JOHN DOE",
                    "expiry_month": "12",
                    "expiry_year": "2028",
                    "cvv": "123",
                },
                "installments": 1,
                "description": "Order #1234",
            }
        }
    }


class CaptureRequest(BaseModel):
    amount: Optional[int] = Field(
        default=None,
        gt=0,
        description="Amount to capture in cents. If omitted, captures the full authorized amount.",
    )


class RefundRequest(BaseModel):
    amount: Optional[int] = Field(
        default=None,
        gt=0,
        description="Amount to refund in cents. If omitted, refunds the full amount.",
    )
    reason: Optional[str] = Field(default=None, max_length=255)


# --- Responses ---

class CardResponse(BaseModel):
    brand: str
    brand_display: str
    last4: str
    holder: str
    expiry_month: str
    expiry_year: str


class TransactionResponse(BaseModel):
    id: str
    status: TransactionStatus
    amount: int
    currency: Currency
    captured_amount: int
    refunded_amount: int
    installments: int
    card: CardResponse
    authorization_code: Optional[str] = None
    nsu: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict] = None
    decline_code: Optional[str] = None
    decline_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ErrorResponse(BaseModel):
    error: dict

    @classmethod
    def from_decline(cls, code: str, message: str) -> "ErrorResponse":
        return cls(error={"code": code, "message": message})

    @classmethod
    def from_message(cls, message: str, code: str = "invalid_request") -> "ErrorResponse":
        return cls(error={"code": code, "message": message})
