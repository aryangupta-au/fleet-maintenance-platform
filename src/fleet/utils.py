from __future__ import annotations
from datetime import date, datetime, timedelta

def parse_date(value):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str) and value.strip():
        return date.fromisoformat(value.strip())
    raise ValueError(f"Invalid date: {value!r}")

def today_iso(today=None):
    return parse_date(today).isoformat() if today else date.today().isoformat()

def add_days(value, days):
    return parse_date(value) + timedelta(days=int(days))

def days_remaining(due, today=None):
    return (parse_date(due) - (parse_date(today) if today else date.today())).days

def round_money(value):
    return round(float(value) + 1e-9, 2)

def consumption_l_per_100km(litres, distance_km):
    if distance_km <= 0:
        raise ValueError("distance_km must be positive")
    if litres < 0:
        raise ValueError("litres cannot be negative")
    return round(litres / distance_km * 100, 2)

def cost_per_km(total_cost, distance_km):
    if distance_km <= 0:
        return None
    return round(total_cost / distance_km, 4)
