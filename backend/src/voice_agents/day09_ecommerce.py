"""Day 9 - NovaCart voice shopping assistant (lite Agentic Commerce Protocol flow).

The conversation layer (the agent and its tools) is kept apart from a small
merchant layer (`Merchant`) that owns the catalog, carts and orders.
Orders are saved as JSON under the runtime data folder.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from livekit.agents import Agent, JobContext, RunContext, function_tool

from .common import build_session, load_json, runtime_path, start_session

logger = logging.getLogger("voice_agents.day09")

CURRENCY = "USD"
ORDERS_FILE = runtime_path("day09_orders.json")


# ---------------- Merchant layer ----------------
class Merchant:
    def __init__(self, catalog: list[dict[str, Any]]):
        self.catalog = catalog

    def product(self, query: str) -> Optional[dict]:
        q = (query or "").strip().lower()
        if not q:
            return None
        for item in self.catalog:
            if q in (item["id"].lower(), item["name"].lower()):
                return item
        for item in self.catalog:
            if q in item["id"].lower() or q in item["name"].lower():
                return item
        words = [w.rstrip("s") for w in q.split() if len(w) > 2]
        best, best_score = None, 0
        for item in self.catalog:
            text = " ".join(
                [item["name"], item.get("category", ""), *item.get("tags", [])]
            ).lower()
            score = sum(1 for w in words if w in text)
            if score > best_score:
                best, best_score = item, score
        return best

    def search(
        self,
        query: str = "",
        category: str = "",
        max_price: Optional[float] = None,
        color: str = "",
        size: str = "",
        limit: int = 5,
    ) -> list[dict]:
        results = []
        words = [w.rstrip("s") for w in query.lower().split() if len(w) > 2]
        for item in self.catalog:
            text = " ".join(
                [
                    item["name"],
                    item.get("category", ""),
                    item.get("description", ""),
                    *item.get("tags", []),
                ]
            ).lower()
            variants = item.get("variants", {})
            if (
                category
                and category.lower().rstrip("s") not in item.get("category", "").lower()
            ):
                continue
            if max_price is not None and item["price"] > max_price:
                continue
            if color and color.lower() not in [
                c.lower() for c in variants.get("colors", [])
            ]:
                continue
            if size and size.upper() not in [
                s.upper() for s in variants.get("sizes", [])
            ]:
                continue
            if words and not any(w in text for w in words):
                continue
            results.append(item)
        return [self.public_view(i) for i in results[:limit]]

    @staticmethod
    def public_view(item: dict) -> dict:
        return {
            "id": item["id"],
            "name": item["name"],
            "price": item["price"],
            "currency": CURRENCY,
            "brand": item.get("brand"),
            "category": item.get("category"),
            "colors": item.get("variants", {}).get("colors", []),
            "sizes": item.get("variants", {}).get("sizes", []),
            "in_stock": item.get("stock", 0) > 0,
        }

    def create_order(self, line_items: list[dict], buyer_name: str = "") -> dict:
        items = []
        for li in line_items:
            unit = float(li["unit_price"])
            items.append({**li, "line_total": round(unit * li["quantity"], 2)})
        order = {
            "id": f"ord_{uuid4().hex[:10]}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "buyer": {"name": buyer_name},
            "items": items,
            "total": round(sum(i["line_total"] for i in items), 2),
            "currency": CURRENCY,
            "status": "confirmed",
        }
        orders = self.all_orders()
        orders.append(order)
        ORDERS_FILE.write_text(
            json.dumps(orders, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return order

    @staticmethod
    def all_orders() -> list[dict]:
        try:
            return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []


# ---------------- Conversation layer ----------------
@dataclass
class ShopperData:
    cart: list[dict] = field(default_factory=list)
    last_order_id: Optional[str] = None


def cart_summary(cart: list[dict]) -> dict:
    total = round(sum(c["unit_price"] * c["quantity"] for c in cart), 2)
    return {
        "items": cart,
        "total": total,
        "currency": CURRENCY,
        "item_count": sum(c["quantity"] for c in cart),
    }


class EcommerceAgent(Agent):
    def __init__(self, merchant: Merchant) -> None:
        self.merchant = merchant
        categories = sorted({i.get("category", "") for i in merchant.catalog})
        super().__init__(
            instructions=(
                "You are the NovaCart voice shopping assistant. Prices are in US dollars. "
                f"Product categories: {', '.join(categories)}. "
                "Use search_products to browse with any filters the user mentions (category, max price, colour, size), "
                "then mention two or three products with name and price, numbered in the order you said them so the user can say 'the second one'. "
                "Use describe_product for details and available colours and sizes. "
                "Use add_to_cart, update_cart_quantity, remove_from_cart and view_cart to manage the cart, including colour and size when the product has them. "
                "Before checkout, read back the cart and total and get a yes from the user, then call checkout. "
                "Never invent products or prices. Keep replies short and spoken-friendly, without lists or symbols."
            )
        )

    @function_tool
    async def search_products(
        self,
        context: RunContext[ShopperData],
        query: str = "",
        category: str = "",
        max_price: Optional[float] = None,
        color: str = "",
        size: str = "",
    ) -> dict:
        """Search the catalog. All filters are optional.

        Args:
            query: Words describing the product, for example hoodie or running shoes
            category: Apparel, Footwear, Accessories, Bags or Electronics
            max_price: Highest price in dollars
            color: Required colour
            size: Required size, for example M
        """
        results = self.merchant.search(query, category, max_price, color, size)
        return {"count": len(results), "products": results}

    @function_tool
    async def describe_product(
        self, context: RunContext[ShopperData], product: str
    ) -> dict:
        """Get the full details of one product.

        Args:
            product: Product name or id
        """
        item = self.merchant.product(product)
        if not item:
            return {"ok": False, "message": f"No product matches '{product}'."}
        return {
            "ok": True,
            **self.merchant.public_view(item),
            "description": item.get("description"),
            "rating": item.get("rating"),
        }

    @function_tool
    async def add_to_cart(
        self,
        context: RunContext[ShopperData],
        product: str,
        quantity: int = 1,
        color: str = "",
        size: str = "",
    ) -> dict:
        """Add a product to the cart.

        Args:
            product: Product name or id
            quantity: How many
            color: Chosen colour, if the product has colours
            size: Chosen size, if the product has sizes
        """
        item = self.merchant.product(product)
        if not item:
            return {"ok": False, "message": f"No product matches '{product}'."}
        variants = item.get("variants", {})
        if (
            color
            and variants.get("colors")
            and color.lower() not in [c.lower() for c in variants["colors"]]
        ):
            return {
                "ok": False,
                "message": f"{item['name']} comes in {', '.join(variants['colors'])}.",
            }
        if (
            size
            and variants.get("sizes")
            and size.upper() not in [s.upper() for s in variants["sizes"]]
        ):
            return {
                "ok": False,
                "message": f"{item['name']} comes in sizes {', '.join(variants['sizes'])}.",
            }
        cart = context.userdata.cart
        key = (item["id"], color.lower(), size.upper())
        entry = next(
            (c for c in cart if (c["product_id"], c["color"], c["size"]) == key), None
        )
        if entry:
            entry["quantity"] += max(1, quantity)
        else:
            cart.append(
                {
                    "product_id": item["id"],
                    "name": item["name"],
                    "color": key[1],
                    "size": key[2],
                    "quantity": max(1, quantity),
                    "unit_price": float(item["price"]),
                }
            )
        return {"ok": True, "cart": cart_summary(cart)}

    def _cart_entries(self, cart: list[dict], product: str) -> list[dict]:
        item = self.merchant.product(product)
        return [c for c in cart if item and c["product_id"] == item["id"]]

    @function_tool
    async def update_cart_quantity(
        self, context: RunContext[ShopperData], product: str, quantity: int
    ) -> dict:
        """Change the quantity of a product in the cart. Quantity 0 removes it.

        Args:
            product: Product name or id
            quantity: New quantity
        """
        cart = context.userdata.cart
        entries = self._cart_entries(cart, product)
        if not entries:
            return {"ok": False, "message": f"'{product}' is not in the cart."}
        if quantity <= 0:
            for e in entries:
                cart.remove(e)
        else:
            entries[0]["quantity"] = quantity
        return {"ok": True, "cart": cart_summary(cart)}

    @function_tool
    async def remove_from_cart(
        self, context: RunContext[ShopperData], product: str
    ) -> dict:
        """Remove a product from the cart.

        Args:
            product: Product name or id
        """
        cart = context.userdata.cart
        entries = self._cart_entries(cart, product)
        for e in entries:
            cart.remove(e)
        return {"ok": bool(entries), "cart": cart_summary(cart)}

    @function_tool
    async def view_cart(self, context: RunContext[ShopperData]) -> dict:
        """Read the cart and its total."""
        return cart_summary(context.userdata.cart)

    @function_tool
    async def checkout(
        self, context: RunContext[ShopperData], buyer_name: str = ""
    ) -> dict:
        """Create the order from the cart. Call only after the user confirms.

        Args:
            buyer_name: The buyer's name, if given
        """
        cart = context.userdata.cart
        if not cart:
            return {"ok": False, "message": "The cart is empty."}
        order = self.merchant.create_order([dict(c) for c in cart], buyer_name)
        cart.clear()
        context.userdata.last_order_id = order["id"]
        return {"ok": True, "order": order}

    @function_tool
    async def last_order(self, context: RunContext[ShopperData]) -> dict:
        """Read back the most recent order placed in this conversation."""
        oid = context.userdata.last_order_id
        order = next((o for o in self.merchant.all_orders() if o["id"] == oid), None)
        return {"ok": bool(order), "order": order}


async def run(ctx: JobContext) -> None:
    merchant = Merchant(load_json("ecommerce_catalog.json"))
    session = build_session(ctx, voice="en-US-natalie", userdata=ShopperData())
    await start_session(
        ctx,
        session,
        EcommerceAgent(merchant),
        greeting_instructions="Welcome the user to NovaCart in one sentence and ask what they are shopping for today.",
    )
