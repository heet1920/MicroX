from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple

from models import Order, OrderType, Side, Trade
from order_book import OrderBook


@dataclass
class MarketMakerConfig:
    half_spread: float = 0.50       # base quote distance from mid
    quote_qty: int = 10
    max_inventory: int = 60         # hard risk limit
    inventory_skew: float = 0.01    # shifts quotes to reduce inventory
    fee_per_share: float = 0.005    # transaction cost per share (realistic-ish)
    widen_when_risky: float = 0.003 # widens spread when inventory is large
    unwind_threshold: int = 70      # if abs(inv) >= this, we actively reduce inventory


class MarketMaker:
    """
    Market maker with:
    - inventory-aware quoting (skew)
    - dynamic spread widening when inventory is risky
    - transaction costs
    - optional inventory unwind (market order to reduce exposure)
    """

    def __init__(self, cfg: MarketMakerConfig) -> None:
        self.cfg = cfg
        self.resting: Dict[int, Tuple[Side, float, int]] = {}  # order_id -> (side, price, qty)
        self.inventory: int = 0

    def on_step(self, t: int, ob: OrderBook, oid_fn: Callable[[], int]) -> List[Order]:
        mid = ob.mid_price()
        if mid is None:
            return []

        inv = self.inventory
        inv_ratio = min(1.0, abs(inv) / max(1, self.cfg.max_inventory))

        # Wider quotes when inventory is risky
        half_spread = self.cfg.half_spread * (1.0 + self.cfg.widen_when_risky * inv_ratio * 100)

        # Skew quotes to push inventory back toward 0
        # If inv > 0 (long), we want to sell more: lower ask, raise bid less aggressively
        # If inv < 0 (short), we want to buy more: raise bid, raise ask less aggressively
        skew = inv * self.cfg.inventory_skew

        bid_price = round(mid - half_spread - skew, 2)
        ask_price = round(mid + half_spread - skew, 2)

        orders: List[Order] = []

        # Risk control: if too long, stop bidding; if too short, stop asking
        if inv < self.cfg.max_inventory:
            bid_id = oid_fn()
            orders.append(Order(order_id=bid_id, side=Side.BUY, qty=self.cfg.quote_qty,
                                order_type=OrderType.LIMIT, price=bid_price))
            self.resting[bid_id] = (Side.BUY, bid_price, self.cfg.quote_qty)

        if inv > -self.cfg.max_inventory:
            ask_id = oid_fn()
            orders.append(Order(order_id=ask_id, side=Side.SELL, qty=self.cfg.quote_qty,
                                order_type=OrderType.LIMIT, price=ask_price))
            self.resting[ask_id] = (Side.SELL, ask_price, self.cfg.quote_qty)

       
        if abs(inv) >= self.cfg.unwind_threshold:
            unwind_qty = min(self.cfg.quote_qty * 2, abs(inv))
            if inv > 0:
                # long -> sell to reduce
                orders.append(Order(order_id=oid_fn(), side=Side.SELL, qty=unwind_qty, order_type=OrderType.MARKET))
            else:
                # short -> buy to reduce
                orders.append(Order(order_id=oid_fn(), side=Side.BUY, qty=unwind_qty, order_type=OrderType.MARKET))

        return orders

    def on_trades(self, trades: List[Trade], cash: float, inv: int):
        # Apply fills where our order was maker
        for tr in trades:
            if tr.maker_order_id in self.resting:
                side, _, _ = self.resting[tr.maker_order_id]

                fee = self.cfg.fee_per_share * tr.qty  # transaction cost
                if side == Side.BUY:
                    cash -= tr.price * tr.qty
                    cash -= fee
                    inv += tr.qty
                else:
                    cash += tr.price * tr.qty
                    cash -= fee
                    inv -= tr.qty

        self.inventory = inv
        return cash, inv
