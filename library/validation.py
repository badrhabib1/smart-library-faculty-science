"""Input validation for the book form. Returns (clean_data, errors)."""
import re
from datetime import date

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

LIMITS = {
    "title": 200, "author": 200, "description": 2000, "category": 100,
    "subject": 100, "library_section": 100, "shelf_number": 20, "keywords": 500,
}


def clean_text(value):
    return _CONTROL_CHARS.sub("", (value or "")).strip()


def validate_book(form):
    """errors maps field name -> translation key."""
    data, errors = {}, {}
    for field, max_len in LIMITS.items():
        value = clean_text(form.get(field))
        if not value and field != "keywords":
            errors[field] = "err_required"
        elif len(value) > max_len:
            errors[field] = "err_too_long"
        data[field] = value

    year_raw = clean_text(form.get("publication_year"))
    if year_raw:
        try:
            year = int(year_raw)
            if not 1000 <= year <= date.today().year + 1:
                raise ValueError
            data["publication_year"] = year
        except ValueError:
            errors["publication_year"] = "err_year"
            data["publication_year"] = None
    else:
        data["publication_year"] = None

    data["available"] = 1 if form.get("available") == "1" else 0
    return data, errors
