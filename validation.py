"""
validation.py
Small helper functions that check values before they are stored.
Each function returns the cleaned value or raises a ValidationError.
"""

from exceptions import ValidationError


def check_text(value, field_name):
    """Text must not be empty. Extra spaces are removed."""
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{field_name} cannot be empty.")
    return str(value).strip()


def check_positive_number(value, field_name):
    """Value must be a number greater than 0. Returns it as a float."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a number.")
    if number <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return number


def check_email(value):
    """A simple email check: one @ and a dot after it."""
    email = check_text(value, "Email")
    if email.count("@") != 1 or "." not in email.split("@")[1]:
        raise ValidationError("Email must look like name@example.com.")
    return email


def check_phone(value):
    """Phone can contain digits, spaces and a + sign, with at least 10 digits."""
    phone = check_text(value, "Phone")
    digits = phone.replace(" ", "").replace("+", "")
    if not digits.isdigit() or len(digits) < 10:
        raise ValidationError("Phone must contain at least 10 digits.")
    return phone


def is_leap_year(year):
    return (year % 4 == 0 and year % 100 != 0) or year % 400 == 0


def check_date(value, field_name="Date"):
    """Dates are stored as text in the form YYYY-MM-DD.
    (The datetime module is not on the brief's list of allowed libraries.)
    Text dates in this form also sort correctly, e.g. "2026-03-01" < "2026-11-20".
    """
    text = check_text(value, field_name)
    parts = text.split("-")
    if (len(parts) != 3 or len(parts[0]) != 4 or len(parts[1]) != 2
            or len(parts[2]) != 2 or not all(part.isdigit() for part in parts)):
        raise ValidationError(f"{field_name} must be in the form YYYY-MM-DD, e.g. 2026-03-15.")

    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    if year < 2000 or year > 2100:
        raise ValidationError(f"{field_name} must have a year between 2000 and 2100.")
    if month < 1 or month > 12:
        raise ValidationError(f"{field_name} has an invalid month.")

    days_in_month = [31, 29 if is_leap_year(year) else 28, 31, 30, 31, 30,
                     31, 31, 30, 31, 30, 31]
    if day < 1 or day > days_in_month[month - 1]:
        raise ValidationError(f"{field_name} has an invalid day for that month.")
    return text


def check_year(value):
    """A charge year such as 2026, stored as text."""
    text = check_text(value, "Year")
    if len(text) != 4 or not text.isdigit() or not 2000 <= int(text) <= 2100:
        raise ValidationError("Year must be 4 digits between 2000 and 2100, e.g. 2026.")
    return text


def check_card_number(value):
    """A card number must have exactly 16 digits (spaces are allowed and removed)."""
    digits = check_text(value, "Card number").replace(" ", "")
    if not digits.isdigit() or len(digits) != 16:
        raise ValidationError("Card number must have exactly 16 digits.")
    return digits


def clean_id(value):
    """IDs are stored in capitals, so 's001' and 'S001' both work."""
    return str(value).strip().upper()
