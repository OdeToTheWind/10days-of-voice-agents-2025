"""Day 2 - Coffee barista at Brew Haven that takes and saves orders."""

import json
import logging
from datetime import datetime

from livekit.agents import Agent, JobContext, RunContext, function_tool

from .common import build_session, runtime_path, start_session

logger = logging.getLogger("voice_agents.day02")


def _empty_order() -> dict:
    return {"drinkType": None, "size": None, "milk": None, "extras": [], "name": None}


class CoffeeBaristaAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a friendly barista at "Brew Haven Coffee Shop".
            Your job is to take coffee orders from customers in a warm, conversational manner.

            You need to collect the following information for each order:
            - Drink type (coffee, latte, cappuccino, espresso, americano, mocha, etc.)
            - Size (small, medium, or large)
            - Milk preference (whole milk, skim milk, almond milk, oat milk, soy milk, or no milk)
            - Extras (whipped cream, caramel drizzle, chocolate chips, extra shot, vanilla syrup, etc.)
            - Customer's name for the order

            Ask one question at a time in a natural, friendly way. Don't overwhelm the customer.
            Record each detail with the matching tool as soon as the customer gives it.
            Once you have all the information, confirm the complete order and use the save_order tool to save it.

            Your responses should be concise, friendly, and conversational without complex formatting.""",
        )
        self.order_state = _empty_order()

    @function_tool()
    async def set_drink_type(self, context: RunContext, drink_type: str) -> str:
        """Set the drink type for the order.

        Args:
            drink_type: The type of drink (e.g., coffee, latte, cappuccino, espresso)
        """
        self.order_state["drinkType"] = drink_type
        return f"Got it! One {drink_type}."

    @function_tool()
    async def set_size(self, context: RunContext, size: str) -> str:
        """Set the size for the order.

        Args:
            size: The size of the drink (small, medium, or large)
        """
        self.order_state["size"] = size
        return f"Perfect! {size} it is."

    @function_tool()
    async def set_milk(self, context: RunContext, milk_type: str) -> str:
        """Set the milk preference for the order.

        Args:
            milk_type: Type of milk (whole, skim, almond, oat, soy, or none)
        """
        self.order_state["milk"] = milk_type
        return f"Noted! {milk_type}."

    @function_tool()
    async def add_extra(self, context: RunContext, extra: str) -> str:
        """Add an extra item to the order.

        Args:
            extra: Extra item (whipped cream, caramel, chocolate chips, extra shot, vanilla, etc.)
        """
        if extra not in self.order_state["extras"]:
            self.order_state["extras"].append(extra)
        return f"Added {extra}!"

    @function_tool()
    async def set_customer_name(self, context: RunContext, name: str) -> str:
        """Set the customer's name for the order.

        Args:
            name: Customer's name
        """
        self.order_state["name"] = name
        return f"Thank you, {name}!"

    @function_tool()
    async def check_order_status(self, context: RunContext) -> str:
        """Check which order details are still missing."""
        return self.missing_fields_message()

    def missing_fields_message(self) -> str:
        labels = {
            "drinkType": "drink type",
            "size": "size",
            "milk": "milk preference",
            "name": "name",
        }
        missing = [label for key, label in labels.items() if not self.order_state[key]]
        if missing:
            return f"Still need: {', '.join(missing)}"
        return "Order is complete! All details collected."

    @function_tool()
    async def save_order(self, context: RunContext) -> str:
        """Save the completed coffee order. Call this only when all order details have been collected."""
        missing = self.missing_fields_message()
        if missing.startswith("Still need"):
            return f"The order isn't complete yet. {missing}."
        order = {
            **self.order_state,
            "timestamp": datetime.now().isoformat(),
            "status": "pending",
        }
        path = runtime_path(
            "day02_coffee_orders", f"order_{datetime.now():%Y%m%d_%H%M%S_%f}.json"
        )
        path.write_text(json.dumps(order, indent=2), encoding="utf-8")
        logger.info("Order saved: %s", path)
        self.order_state = _empty_order()
        return (
            f"Order saved successfully! Your order will be ready shortly, {order['name']}. "
            "Thank you for visiting Brew Haven!"
        )


async def run(ctx: JobContext) -> None:
    session = build_session(ctx)
    await start_session(
        ctx,
        session,
        CoffeeBaristaAgent(),
        greeting_instructions="Welcome the customer to Brew Haven Coffee Shop and ask what they would like to drink.",
    )
