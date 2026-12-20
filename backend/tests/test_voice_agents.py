"""Offline tests for the ten agents' tools and the agent dispatcher.

These call the tool functions directly, so they need no API keys.
The LLM-judged evals live in test_agent.py.
"""

import json
from types import SimpleNamespace

import pytest

from voice_agents import AGENTS, DEFAULT_AGENT, agent_key_from_room, load_agent_module
from voice_agents.common import load_json


def ctx_with(userdata):
    return SimpleNamespace(userdata=userdata)


# ---------- dispatcher ----------
@pytest.mark.parametrize("key", list(AGENTS))
def test_room_name_selects_agent(key):
    assert agent_key_from_room(f"va-{key}-1234") == key
    module = load_agent_module(key)
    assert callable(module.run)


@pytest.mark.parametrize("room", ["voice_assistant_room_42", "va-unknown-1", "", "va-"])
def test_unknown_room_uses_default_agent(room):
    assert agent_key_from_room(room) == DEFAULT_AGENT


# ---------- day 2 ----------
async def test_barista_saves_only_complete_orders():
    from voice_agents.day02_barista import CoffeeBaristaAgent

    agent = CoffeeBaristaAgent()
    ctx = ctx_with(None)
    assert "Still need" in await agent.save_order(ctx)
    await agent.set_drink_type(ctx, "latte")
    await agent.set_size(ctx, "large")
    await agent.set_milk(ctx, "oat")
    await agent.add_extra(ctx, "vanilla syrup")
    await agent.set_customer_name(ctx, "Asha")
    assert "saved successfully" in await agent.save_order(ctx)
    assert agent.order_state["drinkType"] is None


# ---------- day 3 ----------
def test_wellness_mood_detection():
    from voice_agents.day03_wellness import detect_moods

    assert detect_moods("I'm feeling tired and a bit stressed") == ["stressed", "tired"]
    assert detect_moods("The weather is nice") == []


# ---------- day 4 ----------
async def test_tutor_flow():
    from voice_agents.day04_tutor import (
        TutorData,
        evaluate_teaching,
        load_topics,
        select_topic,
        set_learning_mode,
    )

    data = TutorData(topics=load_topics())
    ctx = ctx_with(data)
    topic = data.topics[0]
    assert (await select_topic(ctx, topic["id"]))["success"]
    assert "QUIZ" in (await set_learning_mode(ctx, "quiz"))["message"]
    result = await evaluate_teaching(ctx, topic["summary"])
    assert result["score"] == 1.0
    assert data.mastery[topic["id"]]["attempts"] == 1


# ---------- day 5 ----------
@pytest.mark.parametrize(
    "question,expected",
    [
        ("how long do settlements take", "T+2"),
        ("how do I test my integration", "sandbox"),
        ("do you support international payments", "international"),
        ("can I pay with crypto", "not covered"),
    ],
)
def test_sdr_faq_lookup(question, expected):
    from voice_agents.day05_sdr import find_faq_answer

    assert expected in find_faq_answer(load_json("razorpay_faq.json"), question)


# ---------- day 6 ----------
async def test_fraud_flow_requires_verification():
    from voice_agents import day06_fraud as f

    ctx = ctx_with(f.FraudData())
    assert "Found a pending alert" in await f.load_fraud_case_for_user(ctx, "John")
    assert "Not verified" in await f.get_transaction_details(ctx)
    assert "Cannot update" in await f.mark_transaction_status(ctx, user_confirmed=False)
    assert "verified" in await f.verify_customer_identity(ctx, "2345")
    assert "ABC Electronics" in await f.get_transaction_details(ctx)
    assert "Marked as fraud" in await f.mark_transaction_status(ctx, user_confirmed=False)
    saved = json.loads(f.FRAUD_DB_FILE.read_text())
    assert saved[0]["status"] == "confirmed_fraud"


# ---------- day 7 ----------
async def test_grocery_cart_and_order():
    from voice_agents.day07_grocery import RECIPES, Cart, GroceryAgent

    cart = Cart(load_json("grocery_catalog.json"))
    for names in RECIPES.values():  # every recipe ingredient exists in the catalog
        assert all(cart.find_item(n)["name"] == n for n in names)
    agent = GroceryAgent(cart)
    ctx = ctx_with(None)
    assert (await agent.add_to_cart(ctx, "tomatoes", 2))["ok"]
    assert (await agent.update_quantity(ctx, "tomato", 3))["quantity"] == 3
    assert (await agent.add_recipe_ingredients(ctx, "cheese toast"))["ok"]
    total = (await agent.view_cart(ctx))["items_total_rupees"]
    assert total == 3 * 45 + 45 + 95 + 55
    order = await agent.place_order(ctx, "Asha", "MG Road")
    assert order["bill"]["grand_total"] == total + 20
    assert cart.items == []


# ---------- day 8 ----------
@pytest.mark.parametrize(
    "action,choice",
    [
        ("search the ruins", "search_ruins"),
        ("pick up the opal", "examine_opal"),
        ("follow the footprints", "follow_prints"),
    ],
)
async def test_game_master_understands_actions(action, choice):
    from voice_agents import day08_game_master as g

    data = g.Userdata()
    await g.player_action(ctx_with(data), action)
    assert data.choices_made == [choice]


def test_game_world_links_are_valid():
    from voice_agents.day08_game_master import WORLD

    for scene in WORLD.values():
        for choice in scene.get("choices", {}).values():
            assert choice.get("result_scene", "intro") in WORLD


# ---------- day 9 ----------
async def test_ecommerce_search_cart_checkout():
    from voice_agents.day09_ecommerce import EcommerceAgent, Merchant, ShopperData

    merchant = Merchant(load_json("ecommerce_catalog.json"))
    hoodies = merchant.search("hoodie", max_price=40)
    assert hoodies and all(p["price"] <= 40 for p in hoodies)
    data = ShopperData()
    ctx = ctx_with(data)
    agent = EcommerceAgent(merchant)
    bad = await agent.add_to_cart(ctx, "Classic Fleece Hoodie", color="pink")
    assert not bad["ok"]
    ok = await agent.add_to_cart(ctx, "Classic Fleece Hoodie", 2, color="black", size="M")
    assert ok["cart"]["total"] == 69.98
    result = await agent.checkout(ctx, "Asha")
    assert result["order"]["total"] == 69.98
    assert (await agent.last_order(ctx))["order"]["id"] == result["order"]["id"]


# ---------- day 10 ----------
async def test_improv_show_runs_all_rounds():
    from voice_agents import day10_improv as d

    data = d.ShowData()
    ctx = ctx_with(data)
    await d.begin_show(ctx, name="Asha", rounds=2)
    await d.submit_performance(ctx, "I am a dragon who fears fire")
    assert "Round 2" in await d.next_scene(ctx)
    final = await d.submit_performance(ctx, "end scene")
    assert "Final recap for Asha" in final
    assert data.phase == "done" and len(data.rounds) == 2
