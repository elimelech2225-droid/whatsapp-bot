
import re
from urllib.parse import quote


def normalize_phone(phone):
    digits = re.sub(r"\D", "", str(phone or ""))

    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):
        digits = "972" + digits[1:]

    if re.fullmatch(r"9725\d{8}", digits):
        return digits

    return ""


def extract_price(text):
    patterns = [
        r"(?:מחיר|תשלום|שכר)\s*[:\-]?\s*(\d{2,5})",
        r"(\d{2,5})\s*(?:₪|שקל|שח|ש״ח)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))

    return None


def parse_group_shipment(text, sender_phone, cities):
    text = str(text or "").strip()
    sender_phone = normalize_phone(sender_phone)

    if not text or not sender_phone:
        return None

    price = extract_price(text)

    if price is None:
        return None

    found_cities = []

    for city in sorted(cities, key=len, reverse=True):
        match = re.search(
            rf"(?<!\w){re.escape(city)}(?!\w)",
            text
        )
        if match:
            found_cities.append((match.start(), city))

    found_cities.sort()

    if len(found_cities) < 2:
        return None

    origin = found_cities[0][1]
    destination = next(
        (city for _, city in found_cities if city != origin),
        None
    )

    if not destination:
        return None

    message = (
        f"שלום, אני שליח פנוי ב{origin}. "
        f"ראיתי שפרסמת משלוח מ{origin} "
        f"ל{destination} במחיר {price} ₪. "
        "האם המשלוח עדיין רלוונטי?"
    )

    return {
        "origin_city": origin,
        "destination_city": destination,
        "price": price,
        "publisher_phone": sender_phone,
        "original_text": text,
        "contact_link": (
            f"https://wa.me/{sender_phone}"
            f"?text={quote(message)}"
        ),
    }
