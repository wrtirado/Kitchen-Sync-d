"""Shared user-facing validation and feedback copy."""

from decimal import Decimal


REQUIRED = "This field is required."
QTY_POSITIVE = "Quantity must be greater than zero."
INVALID_DATE = "Enter a valid date."
NO_FIELDS = "Nothing to update."
NOT_AUTHENTICATED = "Sign in to continue."
INVALID_PERIOD = "Period must be current, last_month, or last_week."

PURCHASE_RECORDED = "Purchase recorded. FIFO lots were created from this trip."
ADJUSTED = "Inventory adjusted. Actual remaining lots changed."
PLANNED = "Meal planned. Allocated quantities now reduce Available."
PLANNED_EDITED = "Planned meal updated. Allocations and the shopping list were recalculated."
COOKED = "Meal marked cooked. FIFO lots were issued and Actual cost is stored."
CORRECTED = "Cooked meal corrected. Inventory and cost history were updated."
WASTE_RECORDED = "Waste recorded. FIFO cost of discarded stock was written off."
SHOPPING_OPEN = "Shopping list shows Shortfall plus any manual items."


def insufficient_available(shortfall: Decimal) -> str:
    return f"Not enough Available. Shortfall {format(shortfall, 'f')}."


def invalid_period(value: str) -> str:
    return f"'{value}' is not a valid period. Use current, last_month, or last_week."
