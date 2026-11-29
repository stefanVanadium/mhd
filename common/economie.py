"""LCOE (cost nivelat al energiei) simplu, același pentru toate variantele.

LCOE [€/MWh] = (CAPEX·CRF + O&M fix) / ore_pe_an + combustibil/η + CO2 + O&M variabil + electrozi
"""
from dataclasses import dataclass


def crf(rata, ani):
    return rata * (1 + rata) ** ani / ((1 + rata) ** ani - 1)


@dataclass
class Piata:
    # PRESUPUNERI 2026, Europa. Se schimbă aici, nu în simulări.
    pret_gaz: float = 35.0          # €/MWh termic (LHV), TTF
    pret_co2: float = 80.0          # €/t, EU ETS
    ef_gaz: float = 0.202           # t CO2 / MWh termic (CH4, LHV)
    stocare_co2: float = 20.0       # €/t transport + stocare geologică
    rata: float = 0.07              # cost al capitalului
    ani: int = 25
    factor_capacitate: float = 0.60


def lcoe(eta, capex_kw, piata: Piata, fom_kw_an=25.0, vom=3.0, captura=0.0,
         cost_electrozi_mwh=0.0):
    ore = 8760 * piata.factor_capacitate
    capital = (capex_kw * crf(piata.rata, piata.ani) + fom_kw_an) * 1000 / ore  # €/MWh
    combustibil = piata.pret_gaz / eta
    t_co2 = piata.ef_gaz / eta
    co2 = t_co2 * ((1 - captura) * piata.pret_co2 + captura * piata.stocare_co2)
    return {"capital": capital, "combustibil": combustibil, "co2": co2, "vom": vom,
            "electrozi": cost_electrozi_mwh,
            "total": capital + combustibil + co2 + vom + cost_electrozi_mwh}


def capex_maxim(eta, piata, lcoe_tinta, **kw):
    """CAPEX-ul maxim (€/kW) la care varianta are același LCOE ca referința."""
    l0 = lcoe(eta, 0.0, piata, **kw)["total"]
    ore = 8760 * piata.factor_capacitate
    return (lcoe_tinta - l0) * ore / (1000 * crf(piata.rata, piata.ani))
