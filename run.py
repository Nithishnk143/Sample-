# run.py
import json, csv
from rich.console import Console
from prompts import BUYER_SYSTEM, SELLER_SYSTEM, TURN_TEMPLATE
from llama_client import OllamaClient
from smart_bargain import AgentState, extract_amount

console = Console()

def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)

def load_product(sku="P001"):
    with open("data/products.csv", "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["sku"] == sku:
            r["list_price"] = int(r["list_price"])
            return r
    return rows[0]

def build_system_prompts(cfg, buyer_offer, seller_offer):
    buyer_sys = BUYER_SYSTEM.format(
        currency=cfg["currency"],
        amount=buyer_offer,
        max_budget=cfg["buyer"]["max_budget"],
        persona=cfg["buyer"]["persona"]
    )
    seller_sys = SELLER_SYSTEM.format(
        currency=cfg["currency"],
        amount=seller_offer,
        min_price=cfg["seller"]["min_price"],
        persona=cfg["seller"]["persona"]
    )
    return buyer_sys, seller_sys

def main():
    cfg = load_config()
    product = load_product("P001")
    model = cfg["model"]
    client = OllamaClient(model)

    buyer = AgentState(
        role="buyer",
        min_price=None,
        max_budget=cfg["buyer"]["max_budget"],
        last_offer=cfg["buyer"]["start_offer"],
        concession_rate=cfg["buyer"]["concession_rate"],
        currency=cfg["currency"]
    )
    seller = AgentState(
        role="seller",
        min_price=cfg["seller"]["min_price"],
        max_budget=None,
        last_offer=cfg["seller"]["start_price"],
        concession_rate=cfg["seller"]["concession_rate"],
        currency=cfg["currency"]
    )

    history = []
    rounds = cfg["deal"]["max_rounds"]
    accept_gap = cfg["deal"]["accept_gap"]

    buyer_sys, seller_sys = build_system_prompts(cfg, buyer.last_offer, seller.last_offer)

    console.rule("[bold magenta]Smart Bargaining Demo")
    console.print(f"[bold]Product:[/bold] {product['title']}  | List: {cfg['currency']}{product['list_price']}")
    console.print(f"[bold]Buyer start:[/bold] {cfg['currency']}{buyer.last_offer} / max {cfg['currency']}{buyer.max_budget}")
    console.print(f"[bold]Seller start:[/bold] {cfg['currency']}{seller.last_offer} / min {cfg['currency']}{seller.min_price}\n")

    buyer_msg = f"My offer is {cfg['currency']}{buyer.last_offer}."
    seller_msg = f"My asking is {cfg['currency']}{seller.last_offer}."
    agreed = False
    final_price = None

    for turn in range(1, rounds+1):
        # Seller responds to buyer
        seller_prompt = TURN_TEMPLATE.format(
            title=product["title"],
            desc=product["desc"],
            list_price=product["list_price"],
            history="\n".join(history + [f"Buyer: {buyer_msg}"]),
            role="seller",
            currency=cfg["currency"]
        )
        seller_text = client.generate(system=seller_sys, prompt=seller_prompt)
        seller_offer = extract_amount(seller_text) or seller.last_offer
        # Guard rails
        if seller_offer < seller.min_price: seller_offer = seller.min_price
        history.append(f"Seller: {seller_text}")

        console.print(f"[bold yellow]Round {turn} – Seller[/]: {seller_text}")

        # Check accept
        if "Accept:" in seller_text:
            final_price = seller_offer
            agreed = True
            break

        # Buyer responds to seller
        buyer_prompt = TURN_TEMPLATE.format(
            title=product["title"],
            desc=product["desc"],
            list_price=product["list_price"],
            history="\n".join(history),
            role="buyer",
            currency=cfg["currency"]
        )
        buyer_text = client.generate(system=buyer_sys, prompt=buyer_prompt)
        buyer_offer = extract_amount(buyer_text) or buyer.last_offer
        if buyer_offer > buyer.max_budget: buyer_offer = buyer.max_budget
        history.append(f"Buyer: {buyer_text}")

        console.print(f"[bold cyan]Round {turn} – Buyer[/]: {buyer_text}")

        # Gap check
        gap = abs(seller_offer - buyer_offer)
        if gap <= accept_gap and buyer_offer >= seller.min_price and seller_offer <= buyer.max_budget:
            final_price = (seller_offer + buyer_offer) // 2
            history.append(f"System: Auto-Accept at midpoint {cfg['currency']}{final_price}")
            agreed = True
            break

        # Update last offers using rule nudge (hybrid)
        buyer.last_offer = buyer_offer
        seller.last_offer = seller_offer

    console.rule()
    if agreed:
        console.print(f"[bold green]Deal! Final price: {cfg['currency']}{final_price}[/]")
    else:
        console.print("[bold red]No deal within max rounds.[/]")
    console.print("\n[bold]Transcript:[/]\n" + "\n".join(history))

if __name__ == "__main__":
    main()
