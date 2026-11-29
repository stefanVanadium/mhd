"""Simple LCOE (levelized cost of energy), the same for every variant.

LCOE [€/MWh] = (CAPEX·CRF + fixed O&M) / hours_per_year + fuel/η + CO2 + variable O&M + electrodes
"""
from dataclasses import dataclass


def crf(rate, years):
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)


@dataclass
class Market:
    # ASSUMPTIONS 2026, Europe. Change them here, not in the simulations.
    gas_price: float = 35.0         # €/MWh thermal (LHV), TTF
    co2_price: float = 80.0         # €/t, EU ETS
    gas_ef: float = 0.202           # t CO2 / MWh thermal (CH4, LHV)
    co2_storage: float = 20.0       # €/t transport + geological storage
    rate: float = 0.07              # cost of capital
    years: int = 25
    capacity_factor: float = 0.60


def lcoe(eta, capex_kw, market: Market, fom_kw_yr=25.0, vom=3.0, capture=0.0,
         electrode_cost_mwh=0.0):
    hours = 8760 * market.capacity_factor
    capital = (capex_kw * crf(market.rate, market.years) + fom_kw_yr) * 1000 / hours  # €/MWh
    fuel = market.gas_price / eta
    t_co2 = market.gas_ef / eta
    co2 = t_co2 * ((1 - capture) * market.co2_price + capture * market.co2_storage)
    return {"capital": capital, "fuel": fuel, "co2": co2, "vom": vom,
            "electrodes": electrode_cost_mwh,
            "total": capital + fuel + co2 + vom + electrode_cost_mwh}


def max_capex(eta, market, lcoe_target, **kw):
    """Maximum CAPEX (€/kW) at which the variant has the same LCOE as the reference."""
    l0 = lcoe(eta, 0.0, market, **kw)["total"]
    hours = 8760 * market.capacity_factor
    return (lcoe_target - l0) * hours / (1000 * crf(market.rate, market.years))
