from order_book import OrderBook
from simulator import Simulator
from strategies import MarketMaker, MarketMakerConfig

import matplotlib.pyplot as plt


def main():
    ob = OrderBook()
    sim = Simulator(steps=400, seed=42, base_qty=12, taker_prob=0.7)
    sim.seed_book(ob, mid=100.0)

    mm = MarketMaker(
        MarketMakerConfig(
            half_spread=0.5,
            quote_qty=10,
            max_inventory=60,
            inventory_skew=0.01,
            fee_per_share=0.005,
            widen_when_risky=0.003,
            unwind_threshold=70,
        )
    )

    result = sim.run(ob, mm, start_cash=0.0)

    print("Final equity:", round(result.equity[-1], 2))
    print("Final inventory:", result.inventory[-1])
    print("Saved plots: equity_curve.png, inventory.png, spread.png")

    # 1) Equity curve
    plt.figure()
    plt.plot(result.equity)
    plt.title("MicroX — Market Maker Equity Curve")
    plt.xlabel("Step")
    plt.ylabel("Equity (Cash + Inventory * Mid)")
    plt.tight_layout()
    plt.savefig("equity_curve.png")

    # 2) Inventory over time
    plt.figure()
    plt.plot(result.inventory)
    plt.title("MicroX — Inventory Over Time")
    plt.xlabel("Step")
    plt.ylabel("Inventory (shares)")
    plt.tight_layout()
    plt.savefig("inventory.png")

    # 3) Spread over time
    plt.figure()
    plt.plot(result.spreads)
    plt.title("MicroX — Spread Over Time")
    plt.xlabel("Step")
    plt.ylabel("Spread (Ask - Bid)")
    plt.tight_layout()
    plt.savefig("spread.png")

     # 4) PnL attribution: cash vs inventory value
    inv_value = [inv * mp for inv, mp in zip(result.inventory, result.mid_prices)]
    plt.figure()
    plt.plot(result.cash, label="Cash")
    plt.plot(inv_value, label="Inventory Value (Inv * Mid)")
    plt.title("MicroX — PnL Attribution")
    plt.xlabel("Step")
    plt.ylabel("Value")
    plt.legend()
    plt.tight_layout()
    plt.savefig("pnl_attribution.png")

if __name__ == "__main__":
    main()
