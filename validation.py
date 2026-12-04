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


def clean_id(value):
    """IDs are stored in capitals, so 's001' and 'S001' both work."""
    return str(value).strip().upper()
