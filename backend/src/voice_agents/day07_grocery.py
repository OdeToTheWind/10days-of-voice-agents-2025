"""Day 7 - Blink Basket food and grocery ordering assistant.

The Day 7 branch handled transcripts with hand-written keyword rules attached to
session events that LiveKit Agents 1.x never emits, so the cart never worked.
Here the same cart logic (fuzzy item search, recipes, delivery charge, saved
orders) is exposed to the LLM as tools.
"""

import json
import logging
from datetime import datetime, timezone
from difflib import get_close_matches
from typing import ClassVar, Optional

from livekit.agents import Agent, JobContext, RunContext, function_tool

from .common import build_session, load_json, runtime_path, start_session

logger = logging.getLogger("voice_agents.day07")

FUZZY_CUTOFF = 0.55
DELIVERY_CHARGE = 20.0
# Dish -> items from the catalog.
RECIPES = {
    "sandwich": ["Whole Wheat Bread", "Butter", "Cheese Slices", "Tomato", "Onion"],
    "cheese toast": ["White Bread", "Cheese Slices", "Butter"],
    "fruit salad": ["Apple (Red)", "Banana", "Orange", "Grapes (Black)", "Curd"],
    "aloo sabzi": ["Potato", "Onion", "Tomato"],
    "breakfast": ["Toned Milk", "Whole Wheat Bread", "Butter", "Banana"],
    "movie night snacks": [
        "Potato Chips",
        "Nachos",
        "Salted Peanuts",
        "Chocolate Cookies",
    ],
}


class Cart:
    def __init__(self, catalog: dict[str, list[dict]]):
        self.catalog = catalog
        self.items: list[dict] = []

    def all_items(self) -> list[dict]:
        return [
            dict(it, category=cat)
            for cat, items in self.catalog.items()
            for it in items
        ]

    def find_item(self, query: str) -> Optional[dict]:
        items = self.all_items()
        names = [it["name"] for it in items]
        q = (query or "").strip().lower()
        for it in items:
            if it["name"].lower() == q:
                return it
        lower_names = [n.lower() for n in names]
        match = get_close_matches(q, lower_names, n=1, cutoff=FUZZY_CUTOFF)
        if match:
            return items[lower_names.index(match[0])]
        for it in items:
            if q and (
                q in it["name"].lower() or it["name"].lower().split(" (")[0] in q
            ):
                return it
        return None

    ALIASES: ClassVar[dict[str, str]] = {
        "veg": "Fresh Vegetables",
        "dairy": "Milk and Dairy Products",
        "bread": "Bakery Items",
    }

    def find_category(self, query: str) -> Optional[str]:
        cats = list(self.catalog)
        q = (query or "").strip().lower()
        for alias, cat in self.ALIASES.items():
            if alias in q and cat in self.catalog:
                return cat
        match = get_close_matches(
            q, [c.lower() for c in cats], n=1, cutoff=FUZZY_CUTOFF
        )
        if match:
            return cats[[c.lower() for c in cats].index(match[0])]
        return next(
            (c for c in cats if q and (q in c.lower() or c.lower().split()[0] in q)),
            None,
        )

    def _entry(self, item_id: str) -> Optional[dict]:
        return next((e for e in self.items if e["id"] == item_id), None)

    def add(self, item: dict, qty: int = 1) -> dict:
        qty = max(1, int(qty))
        entry = self._entry(item["id"])
        if entry:
            entry["quantity"] += qty
        else:
            entry = {
                "id": item["id"],
                "name": item["name"],
                "pack_size": item.get("quantity"),
                "unit_price": float(item["price"]),
                "quantity": qty,
                "category": item.get("category"),
            }
            self.items.append(entry)
        entry["total_price"] = round(entry["unit_price"] * entry["quantity"], 2)
        return entry

    def set_quantity(self, query: str, qty: int) -> Optional[dict]:
        item = self.find_item(query)
        entry = self._entry(item["id"]) if item else None
        if not entry:
            return None
        if qty <= 0:
            self.items.remove(entry)
            entry = dict(entry, quantity=0, total_price=0.0)
        else:
            entry["quantity"] = int(qty)
            entry["total_price"] = round(entry["unit_price"] * entry["quantity"], 2)
        return entry

    def total(self) -> float:
        return round(sum(e["total_price"] for e in self.items), 2)

    def summary(self) -> dict:
        return {
            "items": [
                {
                    "name": e["name"],
                    "pack_size": e["pack_size"],
                    "quantity": e["quantity"],
                    "total_price": e["total_price"],
                }
                for e in self.items
            ],
            "items_total_rupees": self.total(),
        }


def save_order(cart: Cart, customer_name: str, address: str) -> dict:
    now = datetime.now(timezone.utc)
    items_total = cart.total()
    order = {
        "order_id": f"BB-{now:%Y%m%d%H%M%S}",
        "timestamp": now.isoformat(),
        "customer": {"name": customer_name, "address": address},
        "items": cart.items,
        "bill_summary": {
            "items_total": items_total,
            "delivery_charge": DELIVERY_CHARGE,
            "grand_total": round(items_total + DELIVERY_CHARGE, 2),
        },
        "status": "placed",
    }
    path = runtime_path("day07_grocery_orders", f"{order['order_id']}.json")
    path.write_text(json.dumps(order, indent=2, ensure_ascii=False), encoding="utf-8")
    return order


class GroceryAgent(Agent):
    def __init__(self, cart: Cart) -> None:
        self.cart = cart
        categories = ", ".join(cart.catalog)
        super().__init__(
            instructions=(
                "You are Blink Basket, a friendly voice-first food and grocery ordering assistant in India. Prices are in rupees. "
                f"Categories: {categories}. "
                "Help the user browse categories, add items, change quantities, remove items, add ingredients for simple dishes, "
                "and place the order. Always use the tools to change or read the cart; never guess prices. "
                "Ask a short clarifying question when an item or quantity is unclear. "
                "Before placing the order, read back the cart and total, and ask for the customer's name and delivery address. "
                "Use short conversational replies suitable for speech, without lists or symbols."
            )
        )

    @function_tool
    async def browse_category(self, context: RunContext, category: str) -> dict:
        """List the items and prices in a category.

        Args:
            category: Category name, for example fruits or snacks
        """
        cat = self.cart.find_category(category)
        if not cat:
            return {"ok": False, "categories": list(self.cart.catalog)}
        return {
            "ok": True,
            "category": cat,
            "items": [
                {"name": i["name"], "pack_size": i["quantity"], "price": i["price"]}
                for i in self.cart.catalog[cat]
            ],
        }

    @function_tool
    async def add_to_cart(
        self, context: RunContext, item_name: str, quantity: int = 1
    ) -> dict:
        """Add an item to the cart.

        Args:
            item_name: Name of the item
            quantity: Number of packs to add
        """
        item = self.cart.find_item(item_name)
        if not item:
            return {"ok": False, "message": f"'{item_name}' is not in the catalog."}
        entry = self.cart.add(item, quantity)
        return {
            "ok": True,
            "added": entry["name"],
            "quantity_in_cart": entry["quantity"],
            "cart": self.cart.summary(),
        }

    @function_tool
    async def update_quantity(
        self, context: RunContext, item_name: str, quantity: int
    ) -> dict:
        """Set the quantity of an item already in the cart. Quantity 0 removes it.

        Args:
            item_name: Name of the item in the cart
            quantity: New number of packs
        """
        entry = self.cart.set_quantity(item_name, quantity)
        if not entry:
            return {"ok": False, "message": f"'{item_name}' is not in the cart."}
        return {
            "ok": True,
            "item": entry["name"],
            "quantity": entry["quantity"],
            "cart": self.cart.summary(),
        }

    @function_tool
    async def remove_from_cart(self, context: RunContext, item_name: str) -> dict:
        """Remove an item from the cart.

        Args:
            item_name: Name of the item in the cart
        """
        entry = self.cart.set_quantity(item_name, 0)
        if not entry:
            return {"ok": False, "message": f"'{item_name}' is not in the cart."}
        return {"ok": True, "removed": entry["name"], "cart": self.cart.summary()}

    @function_tool
    async def add_recipe_ingredients(
        self, context: RunContext, dish: str, servings: int = 1
    ) -> dict:
        """Add all the ingredients for a simple dish.

        Args:
            dish: The dish, for example sandwich or fruit salad
            servings: How many packs of each ingredient to add
        """
        keys = list(RECIPES)
        match = get_close_matches(dish.lower().strip(), keys, n=1, cutoff=0.5)
        key = match[0] if match else next((k for k in keys if k in dish.lower()), None)
        if not key:
            return {"ok": False, "known_dishes": keys}
        added = []
        for name in RECIPES[key]:
            item = self.cart.find_item(name)
            if item:
                self.cart.add(item, servings)
                added.append(item["name"])
        return {"ok": True, "dish": key, "added": added, "cart": self.cart.summary()}

    @function_tool
    async def view_cart(self, context: RunContext) -> dict:
        """Read the current cart and total."""
        return self.cart.summary()

    @function_tool
    async def place_order(
        self, context: RunContext, customer_name: str, address: str
    ) -> dict:
        """Place the order and save it. Call only after the user confirms the cart.

        Args:
            customer_name: Customer's name
            address: Delivery address
        """
        if not self.cart.items:
            return {"ok": False, "message": "The cart is empty."}
        order = save_order(self.cart, customer_name, address)
        self.cart.items = []
        return {
            "ok": True,
            "order_id": order["order_id"],
            "bill": order["bill_summary"],
        }


async def run(ctx: JobContext) -> None:
    session = build_session(ctx)
    await start_session(
        ctx,
        session,
        GroceryAgent(Cart(load_json("grocery_catalog.json"))),
        greeting_instructions="Welcome the user to Blink Basket and ask what groceries they need today. Mention you can also add ingredients for a dish.",
    )
