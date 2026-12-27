from __future__ import annotations
import re
from .errors import ValidationError
from .utils import parse_date

REGO_RE = re.compile(r"^[A-Z0-9]{2,8}$")
VEHICLE_TYPES = {"ute","van","truck","sedan","suv","bus","trailer","other"}
VEHICLE_STATUSES = {"active","maintenance","retired"}
PRIORITIES = {"low","medium","high","critical"}
SEVERITIES = {"minor","major","critical"}
LICENCE_CLASSES = {"C","LR","MR","HR","HC","MC","R"}

def require_text(value, field, max_len=200):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required")
    value = value.strip()
    if len(value) > max_len:
        raise ValidationError(f"{field} is too long")
    return value

def normalise_registration(value):
    rego = require_text(value, "registration", 20).upper().replace(" ", "").replace("-", "")
    if not REGO_RE.match(rego):
        raise ValidationError("registration must be 2-8 letters/digits")
    return rego

def validate_year(year):
    year = int(year)
    if not 1980 <= year <= 2100:
        raise ValidationError("year out of range")
    return year

def validate_non_negative(value, field):
    value = float(value)
    if value < 0:
        raise ValidationError(f"{field} cannot be negative")
    return value

def validate_positive(value, field):
    value = float(value)
    if value <= 0:
        raise ValidationError(f"{field} must be positive")
    return value

def validate_choice(value, choices, field):
    value = require_text(value, field, 50).lower()
    if value not in choices:
        raise ValidationError(f"{field} must be one of {sorted(choices)}")
    return value

def validate_date(value, field):
    try:
        return parse_date(value)
    except Exception as exc:
        raise ValidationError(f"{field} must be YYYY-MM-DD") from exc
