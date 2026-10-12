import math
from typing import Optional
from config import config


class RiskManager:
    """
    Handles position sizing, maximum risk limits, and account balance scaling.
    """

    def __init__(
        self,
        mode: str = config.LOT_MODE,
        max_lot_cap: float = config.MAX_LOT_CAP,
        min_lot_cap: float = config.MIN_LOT_CAP,
        default_fixed_lot: float = config.DEFAULT_FIXED_LOT,
        risk_percent: float = config.RISK_PERCENT,
        balance_per_001_lot: float = config.BALANCE_PER_001_LOT,
    ):
        self.mode = mode
        self.max_lot_cap = max_lot_cap
        self.min_lot_cap = min_lot_cap
        self.default_fixed_lot = default_fixed_lot
        self.risk_percent = risk_percent
        self.balance_per_001_lot = balance_per_001_lot

    def clamp_lot(self, lot: float) -> float:
        """Clamps the calculated lot size between min and max allowed caps."""
        rounded = round(lot, 2)
        if rounded < self.min_lot_cap:
            return self.min_lot_cap
        if rounded > self.max_lot_cap:
            return self.max_lot_cap
        return rounded

    def calculate_lot(
        self,
        suggested_lot: Optional[float] = None,
        account_balance: Optional[float] = None,
        entry_price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        pip_value: float = 1.0,  # For 0.01 lot of Gold (1 pip = $0.10 or $1 depending on contract)
    ) -> float:
        """
        Calculates the safe lot size to execute based on configured mode:
        1. 'signal_with_cap': Uses suggested lot from channel, clamped to safety bounds.
        2. 'risk_percentage': Risk X% of equity based on stop loss distance.
        3. 'balance_scaled': Scales lot based on balance (e.g. 0.01 lot per $500).
        4. 'fixed': Fixed lot size.
        """
        # Mode 1: Signal with Cap
        if self.mode == "signal_with_cap" and suggested_lot is not None and suggested_lot > 0:
            return self.clamp_lot(suggested_lot)

        # Mode 2: Percentage Risk Model (Balance * Risk% / (SL distance * Pip Value))
        if self.mode == "risk_percentage" and account_balance and entry_price and stop_loss:
            sl_distance_points = abs(entry_price - stop_loss)
            if sl_distance_points > 0:
                risk_amount = account_balance * (self.risk_percent / 100.0)
                # For Gold (XAUUSD): 1 point = $1 per 1.0 lot.
                # So risk_amount = lot * sl_distance_points * contract_size (100)
                # Lot = risk_amount / (sl_distance_points * 100)
                # Since points = $ (e.g. 4170 - 4152 = 18.00):
                # 18.00 price move on 0.01 lot (1 oz) is $18.00.
                calculated_lot = risk_amount / (sl_distance_points * 100.0)
                return self.clamp_lot(calculated_lot)

        # Mode 3: Balance Scale Model (e.g. $500 = 0.01, $1000 = 0.02)
        if self.mode == "balance_scaled" and account_balance and account_balance > 0:
            units = math.floor(account_balance / self.balance_per_001_lot)
            calculated_lot = max(units * 0.01, self.min_lot_cap)
            return self.clamp_lot(calculated_lot)

        # Fallback / Fixed Mode
        if suggested_lot is not None and suggested_lot > 0:
            return self.clamp_lot(suggested_lot)
            
        return self.clamp_lot(self.default_fixed_lot)

