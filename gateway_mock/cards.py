"""
Card brand detection by BIN.

Nothing fancy — just the main ranges that everyone actually uses.
Elo has the weirdest BIN ranges out there, but I've covered the most common ones.
"""

from dataclasses import dataclass


@dataclass
class CardInfo:
    brand: str
    brand_display: str
    last4: str


def detect_brand(number: str) -> str:
    """Detects the card brand from the card number (BIN)."""
    n = number.replace(" ", "").replace("-", "")

    # Amex — starts with 34 or 37
    if n[:2] in ("34", "37"):
        return "amex"

    # Diners — starts with 300-305, 36 or 38
    if n[:3] in ("300", "301", "302", "303", "304", "305") or n[:2] in ("36", "38"):
        return "diners"

    # Hipercard
    if n[:6] in ("606282", "384100", "384140", "384160") or n[:4] == "3841":
        return "hipercard"

    # Elo — this brand has the most chaotic BIN ranges in the universe
    elo_prefixes_6 = {
        "401178", "401179", "431274", "438935", "451416", "457393",
        "457631", "457632", "504175", "627780", "636297", "636368",
        "650031", "650032", "650033", "650035", "650036", "650037",
        "650038", "650039", "650050", "650051", "650405", "650406",
        "650407", "650408", "650439", "650485", "650486", "650487",
        "650488", "650489", "650490", "650491", "650492", "650493",
        "650494", "650495", "650496", "650497", "650498", "650499",
        "650500", "650501", "650502", "650503", "650504", "650505",
        "650506", "650507", "650508", "650509", "650510", "650511",
        "650512", "650513", "650514", "650515", "650516", "650517",
        "650518", "650519", "650520", "650521", "650522", "650523",
        "650524", "650525", "650526", "650527", "650528", "650529",
        "650530", "650531", "650532", "650533", "650534", "650535",
        "650536", "650537", "650538", "650539", "650540", "650541",
        "650542", "650543", "651652", "651653", "651654", "651655",
        "651656", "651657", "651658", "651659", "651660", "651661",
        "651662", "651663", "651664", "651665", "651666", "651667",
        "651668", "651669", "655000", "655001", "655002", "655003",
        "655004", "655005", "655006", "655007",
    }
    if n[:6] in elo_prefixes_6:
        return "elo"

    # Mastercard — 51-55 and the newer 2221-2720 range
    if n[:2] in ("51", "52", "53", "54", "55"):
        return "mastercard"
    mc_prefix = int(n[:4])
    if 2221 <= mc_prefix <= 2720:
        return "mastercard"

    # Visa — starts with 4 (checked after Elo to avoid false positives)
    if n[0] == "4":
        return "visa"

    return "unknown"


def parse_card(number: str) -> CardInfo:
    n = number.replace(" ", "").replace("-", "")
    brand = detect_brand(n)
    last4 = n[-4:]
    brand_display = {
        "visa": "Visa",
        "mastercard": "Mastercard",
        "amex": "American Express",
        "elo": "Elo",
        "hipercard": "Hipercard",
        "diners": "Diners Club",
        "unknown": "Unknown",
    }.get(brand, brand.title())

    return CardInfo(brand=brand, brand_display=brand_display, last4=last4)


def mask_number(number: str) -> str:
    """Returns the masked number like 4111 **** **** 1111."""
    n = number.replace(" ", "").replace("-", "")
    if len(n) == 15:  # Amex
        return f"{n[:4]} ****** {n[-5:]}"
    return f"{n[:4]} **** **** {n[-4:]}"
