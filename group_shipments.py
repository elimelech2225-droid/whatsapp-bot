
import re
from urllib.parse import quote


def normalize_phone(phone):
    digits = re.sub(r"\D", "", str(phone or ""))

    if digits.startswith("00"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = "972" + digits[1:]

    if re.fullmatch(r"9725\d{8}", digits):
        return digits

    return ""


def extract_price(text):
    patterns = [
        r"(?:מחיר|תשלום|שכר)\s*[:\-]?\s*(\d{2,5})",
        r"(?<!\d)(\d{2,5})\s*(?:₪|שח|ש״ח|ש\"ח|שקל)",
        r"(?<!\d)(\d{2,4})(?!\d)",
    ]

    clean = re.sub(r"0(?:5\d[- ]?){0}", "", text)

    # מסירים מספרי טלפון כדי שלא יזוהו כמחיר
    clean = re.sub(r"0(?:5\d)[\d\s-]{7,12}", " ", clean)
    clean = re.sub(r"9725\d{8}", " ", clean)

    for pattern in patterns:
        for match in re.finditer(pattern, clean):
            amount = int(match.group(1))
            if 30 <= amount <= 10000:
                return amount

    return None


def find_cities(text, city_aliases):
    """
    city_aliases:
    מילון שבו המפתח הוא שם או קיצור,
    והערך הוא שם העיר הרשמי.
    """
    matches = []
    occupied = []

    entries = sorted(
        city_aliases.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )

    for alias, city in entries:
        if not alias or not city:
            continue

        pattern = rf"(?<!\w){re.escape(alias)}(?!\w)"

        for match in re.finditer(
            pattern, text, re.IGNORECASE
        ):
            start, end = match.span()

            if any(
                start < b and end > a
                for a, b in occupied
            ):
                continue

            occupied.append((start, end))
            matches.append((start, city))

    return sorted(matches)


def parse_group_shipment(
    text,
    sender_phone,
    city_aliases
):
    text = str(text or "").strip()

    if not text:
        return None

    price = extract_price(text)

    if price is None:
        return None

    matches = find_cities(text, city_aliases)

    unique_cities = []
    for _, city in matches:
        if city not in unique_cities:
            unique_cities.append(city)

    # אם המסלול אינו ברור, לא שולחים התראה
    if len(unique_cities) != 2:
        return None

    origin, destination = unique_cities

    # מספר המפרסם מגיע ממקור ההודעה;
    # אם אינו זמין, מנסים מספר שמופיע בטקסט.
    publisher_phone = normalize_phone(sender_phone)

    if not publisher_phone:
        phones = re.findall(
            r"(?:\+?972|0)5\d[\d\s-]{7,12}",
            text
        )
        for phone in phones:
            publisher_phone = normalize_phone(phone)
            if publisher_phone:
                break

    contact_link = ""

    if publisher_phone:
        message = (
            "שלום, אני שליח פנוי. "
            f"ראיתי את המשלוח מ{origin} "
            f"ל{destination} במחיר {price} ₪. "
            "האם הוא עדיין רלוונטי?"
        )

        contact_link = (
            f"https://wa.me/{publisher_phone}"
            f"?text={quote(message)}"
        )

    return {
        "origin_city": origin,
        "destination_city": destination,
        "price": price,
        "publisher_phone": publisher_phone,
        "original_text": text,
        "contact_link": contact_link,
    }

