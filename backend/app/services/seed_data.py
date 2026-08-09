"""Canonical starter catalog definitions for new households.

These records are normal household-owned entities — rename, reorder, move,
and deactivate via the usual CRUD APIs. The seed service only inserts missing
rows (household_id + name).
"""

from __future__ import annotations

from typing import TypedDict


class StarterCategory(TypedDict):
    name: str
    sort_order: int


class StarterLocationNode(TypedDict, total=False):
    name: str
    sort_order: int
    children: list["StarterLocationNode"]


STARTER_CATEGORIES: list[StarterCategory] = [
    {"name": "Produce", "sort_order": 0},
    {"name": "Meat & Seafood", "sort_order": 1},
    {"name": "Dairy", "sort_order": 2},
    {"name": "Frozen", "sort_order": 3},
    {"name": "Pantry", "sort_order": 4},
    {"name": "Baking", "sort_order": 5},
    {"name": "Bread & Bakery", "sort_order": 6},
    {"name": "Snacks", "sort_order": 7},
    {"name": "Beverages", "sort_order": 8},
    {"name": "Condiments", "sort_order": 9},
    {"name": "Other", "sort_order": 10},
]

STARTER_LOCATION_TREE: list[StarterLocationNode] = [
    {
        "name": "House",
        "sort_order": 0,
        "children": [
            {"name": "Pantry", "sort_order": 0},
            {"name": "Refrigerator", "sort_order": 1},
            {"name": "Kitchen Freezer", "sort_order": 2},
            {
                "name": "Garage",
                "sort_order": 3,
                "children": [
                    {"name": "Chest Freezer", "sort_order": 0},
                    {"name": "Shelves", "sort_order": 1},
                ],
            },
        ],
    }
]

STARTER_CATEGORY_NAMES = [item["name"] for item in STARTER_CATEGORIES]
EXPECTED_STARTER_LOCATION_COUNT = 7
