class FleetError(Exception):
    """Base error for domain failures."""
class ValidationError(FleetError, ValueError):
    pass
class NotFoundError(FleetError, LookupError):
    pass
class ConflictError(FleetError):
    pass
