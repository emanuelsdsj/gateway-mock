"""
Magic card numbers and what each one triggers.

The logic is simple: the card number determines the behavior.
Inspired by what Stripe does, but with the scenarios I've actually needed
in the projects I've worked on.

Any number not in the list gets approved by default.
"""

import asyncio
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ScenarioType(str, Enum):
    APPROVED = "approved"
    DECLINED = "declined"
    INSUFFICIENT_FUNDS = "insufficient_funds"
    EXPIRED_CARD = "expired_card"
    INVALID_CVV = "invalid_cvv"
    FRAUD = "fraud"
    TIMEOUT = "timeout"
    PROCESSING_ERROR = "processing_error"
    DO_NOT_HONOR = "do_not_honor"
    LOST_CARD = "lost_card"
    STOLEN_CARD = "stolen_card"
    BLOCKED_CARD = "blocked_card"


@dataclass
class Scenario:
    type: ScenarioType
    description: str
    decline_code: Optional[str] = None
    message: str = ""
    delay_seconds: float = 0.0  # to simulate timeout


# Test cards. I've used Luhn-valid numbers to avoid breaking frontend validations.
SCENARIOS: dict[str, Scenario] = {
    # --- Approvals ---
    "4111111111111111": Scenario(
        type=ScenarioType.APPROVED,
        description="Visa — approved",
    ),
    "5500000000000004": Scenario(
        type=ScenarioType.APPROVED,
        description="Mastercard — approved",
    ),
    "5105105105105100": Scenario(
        type=ScenarioType.APPROVED,
        description="Mastercard — approved (alternative)",
    ),
    "378282246310005": Scenario(
        type=ScenarioType.APPROVED,
        description="Amex — approved",
    ),
    "6362970000457013": Scenario(
        type=ScenarioType.APPROVED,
        description="Elo — approved",
    ),
    "6062826786276634": Scenario(
        type=ScenarioType.APPROVED,
        description="Hipercard — approved",
    ),

    # --- Common declines ---
    "4000000000000002": Scenario(
        type=ScenarioType.DECLINED,
        decline_code="generic_decline",
        description="Declined — generic reason (issuer didn't specify)",
        message="Transaction not authorized",
    ),
    "4000000000009995": Scenario(
        type=ScenarioType.INSUFFICIENT_FUNDS,
        decline_code="insufficient_funds",
        description="Insufficient funds",
        message="Insufficient funds",
    ),
    "4000000000000069": Scenario(
        type=ScenarioType.EXPIRED_CARD,
        decline_code="expired_card",
        description="Expired card",
        message="Card expired",
    ),
    "4000000000000127": Scenario(
        type=ScenarioType.INVALID_CVV,
        decline_code="incorrect_cvc",
        description="Incorrect CVV",
        message="Invalid security code",
    ),
    "4000000000000036": Scenario(
        type=ScenarioType.DO_NOT_HONOR,
        decline_code="do_not_honor",
        description="Do not honor — issuer declined without explanation",
        message="Transaction not authorized by issuer",
    ),
    "4000000000000044": Scenario(
        type=ScenarioType.BLOCKED_CARD,
        decline_code="card_velocity_exceeded",
        description="Card blocked due to too many attempts",
        message="Card temporarily blocked",
    ),

    # --- Fraud ---
    "4000000000000259": Scenario(
        type=ScenarioType.FRAUD,
        decline_code="fraudulent",
        description="Fraud detected by issuer",
        message="Transaction blocked due to suspected fraud",
    ),
    "4000000000001235": Scenario(
        type=ScenarioType.LOST_CARD,
        decline_code="lost_card",
        description="Card reported as lost",
        message="Card cancelled",
    ),
    "4000000000009235": Scenario(
        type=ScenarioType.STOLEN_CARD,
        decline_code="stolen_card",
        description="Card reported as stolen",
        message="Card cancelled",
    ),

    # --- Technical issues ---
    "4000000000000119": Scenario(
        type=ScenarioType.PROCESSING_ERROR,
        decline_code="processing_error",
        description="Processing error at issuer",
        message="Error processing transaction. Please try again.",
    ),
    "4000000000000341": Scenario(
        type=ScenarioType.TIMEOUT,
        decline_code="timeout",
        description="Timeout — gateway takes 30s to respond",
        message="Timeout communicating with issuer",
        delay_seconds=30.0,
    ),
    "4000000000000010": Scenario(
        type=ScenarioType.TIMEOUT,
        decline_code="timeout",
        description="Fast timeout — 5s (good for testing retry logic)",
        message="Timeout communicating with issuer",
        delay_seconds=5.0,
    ),
}

DEFAULT_SCENARIO = Scenario(
    type=ScenarioType.APPROVED,
    description="Unmapped card — approved by default",
)


def get_scenario(card_number: str) -> Scenario:
    n = card_number.replace(" ", "").replace("-", "")
    return SCENARIOS.get(n, DEFAULT_SCENARIO)


async def apply_delay(scenario: Scenario) -> None:
    """Applies the configured delay for a scenario (to simulate timeouts)."""
    if scenario.delay_seconds > 0:
        await asyncio.sleep(scenario.delay_seconds)


def list_scenarios() -> list[dict]:
    """Lists all available scenarios, formatted for the API response."""
    result = []
    for number, scenario in SCENARIOS.items():
        result.append({
            "card_number": number,
            "type": scenario.type,
            "description": scenario.description,
            "decline_code": scenario.decline_code,
            "delay_seconds": scenario.delay_seconds if scenario.delay_seconds > 0 else None,
        })
    return sorted(result, key=lambda x: (x["type"], x["card_number"]))
