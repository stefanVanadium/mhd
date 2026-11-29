"""
Modele fizice 0D/1D pentru generatoare MHD pe metal lichid (LMMHD).

Include:
1. Proprietati termofizice pentru Pb (550°C, regim ALFRED), Na (550°C), Sn (1000°C), Li (1000°C).
2. Canal MHD monofazic / bifazic:
   - DC conductiv (Faraday, cu pierderi de capat Sutton si pierderi Hartmann)
   - AC inductiv (generator liniar de inductie, fara electrozi, cu R_m, slip si pierderi stator)
3. Cicluri termodinamice LMMHD:
   - Ciclu bifazic tip Ericsson (ANL/Petrick: Pb/Na/Sn/Li + He, cu alunecare bule S si sigma_eff(alpha))
   - Ciclu cu separator si coloana hidrostatica (Branover/Etgar: canal monofazic, fara pierdere de sigma din bule)
4. Referinte de comparatie: Rankine abur (~42% la 550°C) si sCO2 (~48% la 550°C / ~55% la 1000°C).
"""

from dataclasses import dataclass
import math
import numpy as np

MU_0 = 4.0 * math.pi * 1e-7  # H/m
G = 9.80665                  # m/s^2


@dataclass(frozen=True)
class LiquidMetal:
    name: str
    symbol: str
    T_K: float          # Temperatura de lucru [K]
    rho: float          # Densitate [kg/m^3]
    sigma: float        # Conductivitate electrica [S/m]
    mu: float           # Vascozitate dinamica [Pa*s]
    cp: float           # Capacitate termica specifica [J/(kg*K)]
    T_melt_K: float     # Punct de topire [K]
    T_boil_K: float     # Punct de fierbere [K]
    u_erosion_steel: float  # Limita viteza in otel [m/s]


def get_liquid_metals() -> dict[str, LiquidMetal]:
    """Proprietati din OECD/NEA 2015 (Pb) si Fink/Leibowitz (Na, Sn, Li)."""
    # Plumb la 550°C (823.15 K) - regim ALFRED
    T_pb = 823.15
    rho_pb = 11441.0 - 1.2795 * T_pb
    sigma_pb = 1.0 / ((67.0 + 0.0471 * T_pb) * 1e-8)
    mu_pb = 4.55e-4 * math.exp(1069.0 / T_pb)
    cp_pb = 176.2 - 4.923e-2 * T_pb + 1.544e-5 * T_pb**2 - 1.524e6 / (T_pb**2)

    return {
        "Pb_550": LiquidMetal(
            name="Plumb (ALFRED 550°C)",
            symbol="Pb",
            T_K=T_pb,
            rho=rho_pb,
            sigma=sigma_pb,
            mu=mu_pb,
            cp=cp_pb,
            T_melt_K=600.6,
            T_boil_K=2022.0,
            u_erosion_steel=2.0,
        ),
        "Na_550": LiquidMetal(
            name="Sodiu (SFR 550°C)",
            symbol="Na",
            T_K=823.15,
            rho=820.0,
            sigma=3.45e6,
            mu=2.27e-4,
            cp=1260.0,
            T_melt_K=371.0,
            T_boil_K=1156.0,
            u_erosion_steel=8.0,
        ),
        "Sn_1000": LiquidMetal(
            name="Staniu (ceramic 1000°C)",
            symbol="Sn",
            T_K=1273.15,
            rho=6510.0,
            sigma=1.47e6,
            mu=7.8e-4,
            cp=250.0,
            T_melt_K=505.0,
            T_boil_K=2875.0,
            u_erosion_steel=2.0,
        ),
        "Li_1000": LiquidMetal(
            name="Litiu (ceramic 1000°C)",
            symbol="Li",
            T_K=1273.15,
            rho=440.0,
            sigma=2.10e6,
            mu=2.0e-4,
            cp=4150.0,
            T_melt_K=454.0,
            T_boil_K=1615.0,
            u_erosion_steel=5.0,
        ),
    }


def sigma_two_phase(sigma_l: float, alpha: float, model: str = "petrick") -> float:
    """
    Conductivitatea electrica efectiva intr-un flux bifazic (metal lichid + bule gaz).
    alpha = fractia de gol (void fraction), 0 <= alpha < 1.
    - 'petrick': corelatie empirica ANL pentru LMMHD: sigma_L * exp(-3.8 * alpha)
    - 'maxwell': limita teoretica optimista pentru sfere izolate: (1 - alpha) / (1 + 0.5 * alpha)
    """
    alpha = max(0.0, min(0.95, alpha))
    if model == "maxwell":
        return sigma_l * (1.0 - alpha) / (1.0 + 0.5 * alpha)
    return sigma_l * math.exp(-3.8 * alpha)


def simulate_dc_channel(
    metal: LiquidMetal,
    u: float = 5.0,
    B: float = 2.0,
    a: float = 0.10,
    h: float = 0.25,
    L: float = 1.50,
    k: float = 0.80,
    alpha: float = 0.0,
    n_vanes: int = 3,
    eta_inverter: float = 0.88,
) -> dict:
    """
    Model 0D pentru canal MHD DC conductiv (Faraday).
    a = latimea de-a lungul lui B [m]
    h = distanta intre electrozi [m]
    L = lungimea canalului [m]
    k = factor de sarcina (0 < k < 1), tipic 0.75-0.85 pentru randament bun
    """
    sig = sigma_two_phase(metal.sigma, alpha) if alpha > 0 else metal.sigma
    rho_eff = metal.rho * (1.0 - alpha)
    area = a * h
    vol = area * L
    dh = 2.0 * a * h / (a + h)

    # Numere adimensionale
    Ha = B * (a / 2.0) * math.sqrt(sig / metal.mu)
    Re = rho_eff * u * dh / metal.mu
    Rm = MU_0 * sig * u * L

    # Pierderi de capat (Sutton) atenuate cu lamele izolatoare (n_vanes)
    f_end = (2.0 * math.log(2.0) / math.pi) * (h / L) / (1.0 + n_vanes)
    f_end = min(0.45, f_end)

    # Tensiune si curent
    V_dc = k * u * B * h
    J = sig * u * B * (1.0 - k)
    I_dc = J * (a * L)

    # Putere electrica bruta (cu penalizare end-effects) si neta (dupa invertor DC-AC)
    P_elec_dc = V_dc * I_dc * (1.0 - f_end)
    P_elec_ac = P_elec_dc * eta_inverter
    p_density_MW_m3 = (P_elec_dc / vol) / 1e6

    # Caderi de presiune: Lorentz + Hartmann + frecare turbulenta reziduala
    dp_em = sig * u * (B**2) * (1.0 - k) * L * (1.0 + f_end)
    dp_ha = (2.0 * B * u / a) * math.sqrt(sig * metal.mu) * L
    # In camp magnetic puternic (Ha mare), turbulenta e suprimata daca Re/Ha < 250
    f_turb = 0.015 if (Re / max(Ha, 1.0)) > 250.0 else 0.002
    dp_turb = f_turb * (L / dh) * 0.5 * rho_eff * (u**2)
    dp_tot = dp_em + dp_ha + dp_turb

    P_hyd = dp_tot * u * area
    eta_ch_dc = P_elec_dc / P_hyd if P_hyd > 0 else 0.0
    eta_ch_ac = P_elec_ac / P_hyd if P_hyd > 0 else 0.0

    return {
        "mode": "DC_conductiv",
        "metal": metal.symbol,
        "T_C": metal.T_K - 273.15,
        "u_m_s": u,
        "B_T": B,
        "alpha": alpha,
        "sigma_eff": sig,
        "Ha": Ha,
        "Rm": Rm,
        "f_end": f_end,
        "V_dc": V_dc,
        "I_kA": I_dc / 1e3,
        "P_elec_dc_kW": P_elec_dc / 1e3,
        "P_elec_ac_kW": P_elec_ac / 1e3,
        "p_density_MW_m3": p_density_MW_m3,
        "dp_tot_bar": dp_tot / 1e5,
        "eta_ch_dc": eta_ch_dc,
        "eta_ch_ac": eta_ch_ac,
    }


def simulate_inductive_channel(
    metal: LiquidMetal,
    u: float = 12.0,
    B0: float = 1.5,
    a: float = 0.05,
    w: float = 0.30,
    tau_p: float = 0.25,
    n_poles: int = 8,
    slip_g: float = 0.20,
    alpha: float = 0.0,
    wall_thickness: float = 0.006,
    stator_type: str = "copper",
) -> dict:
    """
    Model 1D unda calatoare pentru generator MHD liniar inductiv (AC, fara electrozi).
    slip_g = (u - u_s) / u_s > 0 in regim de generator.
    wall_thickness = grosimea peretelui ceramic/SiC izolator (fara curenti turbionari in perete).
    stator_type = 'copper' sau 'rebco' (supraconductor).
    """
    sig = sigma_two_phase(metal.sigma, alpha) if alpha > 0 else metal.sigma
    rho_eff = metal.rho * (1.0 - alpha)
    L = n_poles * tau_p
    area = a * w
    vol = area * L
    dh = 2.0 * a * w / (a + w)

    u_s = u / (1.0 + slip_g)
    freq_Hz = u_s / (2.0 * tau_p)

    # Numarul Reynolds magnetic pe pas polar
    Rm_pole = MU_0 * sig * u_s * tau_p / math.pi
    Rm_s = Rm_pole * slip_g

    # Atenuarea campului prin reactia indusului
    B_eff_sq = (B0**2) / (1.0 + Rm_s**2)

    # Densitati de putere in fluid (model unda calatoare 1D)
    p_mech_em = 0.5 * sig * u * (u - u_s) * B_eff_sq
    p_elec_em = 0.5 * sig * u_s * (u - u_s) * B_eff_sq

    # Pierderi de capat finite-length (unda de intrare/iesire)
    eta_end = n_poles / (n_poles + 1.2)
    P_elec_gross = p_elec_em * vol * eta_end

    # Pierderi in bobinajul statorului (curent de magnetizare prin intrefier g_eff)
    g_eff = a + 2.0 * wall_thickness + 0.004  # intrefier magnetic total
    # Amper-spire echivalente pe metru: J_s ~ B0 * g_eff / (MU_0 * tau_p / pi)
    K_mag = (B0 * g_eff * math.pi) / (MU_0 * tau_p)  # A/m (curent linear de magnetizare)
    if stator_type == "rebco":
        # Pierderi AC + criogenie REBCO (~5% din echivalentul Cu)
        P_stator_loss = 0.05 * (2.0 * w * L) * (2.0e-8 / 0.04) * (K_mag**2)
    else:
        # Bobinaj de cupru (rho_cu = 2.0e-8 Ohm*m, grosime efectiva Cu 0.04 m, 2 fete)
        P_stator_loss = (2.0 * w * L) * (2.0e-8 / 0.04) * (K_mag**2)

    P_elec_net = P_elec_gross - P_stator_loss

    # Pierderi hidraulice (Hartmann + frecare turbulenta)
    B_rms = math.sqrt(B_eff_sq / 2.0)
    Ha = B_rms * (a / 2.0) * math.sqrt(sig / metal.mu)
    Re = rho_eff * u * dh / metal.mu
    dp_ha = (2.0 * B_rms * u / a) * math.sqrt(sig * metal.mu) * L
    f_turb = 0.015 if (Re / max(Ha, 1.0)) > 250.0 else 0.003
    dp_turb = f_turb * (L / dh) * 0.5 * rho_eff * (u**2)
    P_fric = (dp_ha + dp_turb) * u * area

    P_hyd = p_mech_em * vol + P_fric
    eta_ind = max(0.0, P_elec_net / P_hyd) if P_hyd > 0 else 0.0
    power_factor = Rm_s / math.sqrt(1.0 + Rm_s**2)

    return {
        "mode": f"AC_inductiv_{stator_type}",
        "metal": metal.symbol,
        "T_C": metal.T_K - 273.15,
        "u_m_s": u,
        "B0_T": B0,
        "freq_Hz": freq_Hz,
        "Rm_pole": Rm_pole,
        "Rm_s": Rm_s,
        "cos_phi": power_factor,
        "P_elec_net_kW": P_elec_net / 1e3,
        "P_stator_loss_kW": P_stator_loss / 1e3,
        "p_density_MW_m3": (P_elec_net / vol) / 1e6,
        "dp_tot_bar": (P_hyd / (u * area)) / 1e5,
        "eta_ind": eta_ind,
    }


def simulate_thermodynamic_cycle(
    metal: LiquidMetal,
    T_C_K: float = 303.15,
    r_p: float = 5.0,
    P_low_Pa: float = 1.0e6,
    slip_ratio: float = 1.35,
    eta_mhd: float = 0.72,
    eps_reg: float = 0.92,
    eta_comp: float = 0.85,
    n_comp_stages: int = 3,
    eta_diffuser_recov: float = 0.82,
    architecture: str = "two_phase_anl",
    dT_metal_K: float = 15.0,
) -> dict:
    """
    Model termodinamic pentru ciclu LMMHD cu Heliu (tip Ericsson izoterm):
    - 'two_phase_anl': destindere bifazica direct in canalul MHD (cu penalizare slip S)
    - 'etgar_column': coloana hidrostatica cu separator (canal monofazic, fara scadere sigma, dar pierderi separator)
    """
    T_H = metal.T_K
    R_he = 2077.0     # J/(kg*K)
    gamma = 5.0 / 3.0
    cp_he = R_he * gamma / (gamma - 1.0)  # ~5192.5 J/(kg*K)

    eta_carnot = 1.0 - T_C_K / T_H

    # Lucru ideal de destindere izoterma a gazului (per kg He)
    w_exp_ideal = R_he * T_H * math.log(r_p)

    # Eficienta de cuplaj bifazic (alunecarea bulelor S = u_gas / u_liq)
    if architecture == "etgar_column":
        # In coloana verticala (riser), alunecarea e ceva mai mica la viteze mici,
        # dar separatorul + frecarea in coloana costa ~12%
        eta_hyd_coupling = (1.0 / (slip_ratio**0.55)) * 0.88
    else:
        eta_hyd_coupling = 1.0 / (slip_ratio**0.65)

    w_hyd_delivered = w_exp_ideal * eta_hyd_coupling
    w_mhd_elec = w_hyd_delivered * eta_mhd

    # Lucrul compresorului de He (cu racire intermediara in n_comp_stages trepte)
    exp_stage = (gamma - 1.0) / (gamma * n_comp_stages)
    T_comp_out = T_C_K * (1.0 + ((r_p**exp_stage) - 1.0) / eta_comp)
    w_comp = n_comp_stages * cp_he * (T_comp_out - T_C_K)

    # Lucrul net de recirculare a metalului lichid (nerecuperat de difuzor/coloana)
    # Raportul de masa m_L / m_g necesar ca metalul sa nu se raceasca cu mai mult de dT_metal_K
    m_ratio = w_exp_ideal / (metal.cp * dT_metal_K)
    dP = P_low_Pa * (r_p - 1.0)
    w_pump_ideal = m_ratio * dP / metal.rho
    if architecture == "etgar_column":
        # Coloana gravitationala asigura recircularea naturala; ramane doar frecarea in bucla (~12%)
        w_pump_net = 0.12 * w_pump_ideal
    else:
        w_pump_net = (1.0 - eta_diffuser_recov) * w_pump_ideal / 0.85

    w_net = w_mhd_elec - w_comp - w_pump_net

    # Bilant termic: caldura adaugata in reactor/schimbator
    # Disiparea ohmica + alunecare ramane ca caldura in metalul fierbinte (reheat)
    q_reheat = w_exp_ideal - w_mhd_elec
    q_reg_loss = (1.0 - eps_reg) * cp_he * (T_H - T_comp_out)
    q_in = max(1e-6, w_exp_ideal - 0.85 * q_reheat + q_reg_loss)

    eta_net = max(0.0, w_net / q_in)

    return {
        "architecture": architecture,
        "metal": metal.symbol,
        "T_C": T_H - 273.15,
        "r_p": r_p,
        "slip_S": slip_ratio,
        "eta_mhd": eta_mhd,
        "eta_carnot": eta_carnot,
        "eta_net": eta_net,
        "carnot_fraction": eta_net / eta_carnot if eta_carnot > 0 else 0.0,
        "w_mhd_MJ_kg": w_mhd_elec / 1e6,
        "w_comp_MJ_kg": w_comp / 1e6,
        "w_pump_net_MJ_kg": w_pump_net / 1e6,
        "w_net_MJ_kg": w_net / 1e6,
        "m_ratio_L_g": m_ratio,
    }


def simulate_steam_lmmhd_cycle(
    metal: LiquidMetal,
    T_C_K: float = 313.15,
    P_high_Pa: float = 6.0e6,
    P_low_Pa: float = 0.05e6,
    slip_ratio: float = 1.25,
    eta_mhd: float = 0.76,
    eps_reg: float = 0.85,
) -> dict:
    """
    Ciclu Rankine-LMMHD cu abur (tip Branover / Etgar cu condensare):
    Apa lichida e pompata la P_high (lucru de pompare ~0!), vaporizeaza in metalul lichid
    la T_H si se destinde cvasi-izoterm in canal/coloana, apoi se condenseaza la T_C.
    Elimina compresorul de gaz care distrugea randamentul la 550°C cu Heliu.
    """
    T_H = metal.T_K
    eta_carnot = 1.0 - T_C_K / T_H

    # Proprietati medii abur supraincalzit (550°C)
    R_steam = 461.5     # J/(kg*K)
    cp_steam = 2150.0   # J/(kg*K)
    h_fg_cond = 2.40e6  # J/kg (caldura latenta la condensare ~40°C)
    cp_water = 4186.0   # J/(kg*K)

    r_p = P_high_Pa / P_low_Pa
    # Lucru ideal de destindere cvasi-izoterma a aburului
    w_exp_ideal = R_steam * T_H * math.log(r_p)

    # Pierdere de cuplaj bifazic + coloana/separator
    eta_hyd = (1.0 / (slip_ratio**0.55)) * 0.90
    w_mhd_elec = w_exp_ideal * eta_hyd * eta_mhd

    # Pomparea apei lichide (aproape zero fata de compresorul de Heliu!)
    w_water_pump = (P_high_Pa - P_low_Pa) / (1000.0 * 0.85)
    # Recirculare metal lichid (coloana Etgar / frecare bucla)
    m_ratio = w_exp_ideal / (metal.cp * 15.0)
    w_metal_pump = 0.08 * m_ratio * (P_high_Pa - P_low_Pa) / metal.rho

    w_net = w_mhd_elec - w_water_pump - w_metal_pump

    # Caldura necesara: incalzire apa + vaporizare + supraincalzire + destindere izoterma
    # Regeneratorul recupereaza o parte din supraincalzirea aburului iesit la T_H, P_low
    T_sat_low = 354.0  # K (~81°C la 0.5 bar)
    q_superheat_recov = eps_reg * cp_steam * (T_H - T_sat_low)
    q_heating = cp_water * (T_sat_low - T_C_K) + h_fg_cond + cp_steam * (T_H - T_sat_low) - q_superheat_recov
    q_reheat = 0.85 * (w_exp_ideal - w_mhd_elec)
    q_in = max(1e-6, q_heating + w_exp_ideal - q_reheat)

    eta_net = max(0.0, w_net / q_in)
    return {
        "architecture": "steam_rankine_lmmhd",
        "metal": metal.symbol,
        "T_C": T_H - 273.15,
        "r_p": r_p,
        "slip_S": slip_ratio,
        "eta_mhd": eta_mhd,
        "eta_carnot": eta_carnot,
        "eta_net": eta_net,
        "carnot_fraction": eta_net / eta_carnot if eta_carnot > 0 else 0.0,
        "w_mhd_MJ_kg": w_mhd_elec / 1e6,
        "w_comp_MJ_kg": w_water_pump / 1e6,
        "w_pump_net_MJ_kg": w_metal_pump / 1e6,
        "w_net_MJ_kg": w_net / 1e6,
        "m_ratio_L_g": m_ratio,
    }


def lcoe_comparison_300mwth(
    eta_net: float,
    capex_per_kwe: float,
    channel_replace_eur_per_kwe: float = 0.0,
    channel_life_hours: float = 40000.0,
    q_th_mw: float = 300.0,
    fuel_eur_per_mwhth: float = 12.0,
    capacity_factor: float = 0.88,
    wacc: float = 0.07,
    plant_life_years: int = 30,
) -> dict:
    """
    Estimare simplificata LCOE (€/MWh) pentru o unitate nucleara de 300 MWth (scara ALFRED).
    """
    p_e_mw = q_th_mw * eta_net
    if p_e_mw <= 0:
        return {"P_e_MW": 0.0, "LCOE_eur_MWh": float("inf")}

    hours_yr = 8760.0 * capacity_factor
    mwh_yr = p_e_mw * hours_yr

    crf = (wacc * (1.0 + wacc) ** plant_life_years) / ((1.0 + wacc) ** plant_life_years - 1.0)
    capex_total = capex_per_kwe * (p_e_mw * 1e3)
    annual_capex = capex_total * crf

    # Inlocuire canal / electrozi
    replacements_per_yr = hours_yr / channel_life_hours if channel_life_hours > 0 else 0.0
    annual_channel_om = channel_replace_eur_per_kwe * (p_e_mw * 1e3) * replacements_per_yr

    # O&M fix (3% din capex) + combustibil nuclear (~12 €/MWh_th)
    annual_fixed_om = 0.03 * capex_total
    annual_fuel = q_th_mw * hours_yr * fuel_eur_per_mwhth

    lcoe = (annual_capex + annual_channel_om + annual_fixed_om + annual_fuel) / mwh_yr
    return {
        "P_e_MW": p_e_mw,
        "LCOE_eur_MWh": lcoe,
        "annual_capex_Meur": annual_capex / 1e6,
        "annual_channel_Meur": annual_channel_om / 1e6,
    }
