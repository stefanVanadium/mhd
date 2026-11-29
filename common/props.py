"""Physical constants and the electrical conductivity of seeded gases.

All units are SI. Values marked ASSUMPTION are order-of-magnitude estimates and need checking before
any firm conclusion.
"""
import numpy as np

K_B = 1.380649e-23      # J/K
E = 1.602176634e-19     # C
M_E = 9.1093837e-31     # kg
H = 6.62607015e-34      # J s
MU0 = 1.25663706e-6     # H/m
AMU = 1.66053907e-27    # kg

# Ionization energies (eV), NIST
E_ION = {"K": 4.3407, "Cs": 3.8939}
MASS = {"K": 39.098, "Cs": 132.905, "Ar": 39.948, "He": 4.0026}  # amu

# Electron-neutral momentum-transfer cross sections at ~0.2-0.5 eV (m²).
# ASSUMPTION: order of magnitude from the literature (Rosa, "Magnetohydrodynamic Energy Conversion", 1968;
# Frost & Phelps). H2O is large because of its dipole moment. Ar sits in the Ramsauer minimum.
Q_EN = {"H2O": 4e-19, "CO2": 1e-19, "CO": 1e-19, "O2": 3e-20, "N2": 1e-19,
        "OH": 1e-19, "H2": 1e-19, "Ar": 1e-20, "He": 5e-20, "_other": 1e-19}


def saha_ionized_fraction(T, n_seed, E_ion_eV):
    """Ionized fraction of the seed (single ionization, g_i/g_a = 1/2 for alkali metals)."""
    S = (2 * np.pi * M_E * K_B * T / H**2) ** 1.5 * np.exp(-E_ion_eV * E / (K_B * T))
    # n_e = n_i = x n_seed ;  x² n_seed / (1-x) = S  ->  quadratic in x
    a = n_seed
    x = (-S + np.sqrt(S**2 + 4 * a * S)) / (2 * a)
    return np.clip(x, 0.0, 1.0)


def collision_frequency(Te, n_neutral_Q, n_e):
    """nu = sum(n_j Q_j) * v_th + nu_ei (Spitzer, ln Λ ≈ 10)."""
    v_th = np.sqrt(8 * K_B * Te / (np.pi * M_E))
    nu_en = n_neutral_Q * v_th
    T_eV = K_B * Te / E
    nu_ei = 2.91e-12 * n_e * 10.0 * T_eV ** -1.5
    return nu_en + nu_ei


def conductivity(T, p, x_seed, seed="K", nQ_per_n=1e-19, Te=None):
    """Scalar conductivity σ (S/m) and the Hall parameter per tesla, β/B.

    T        gas temperature (K)
    p        pressure (Pa)
    x_seed   seed mole fraction
    nQ_per_n mean cross section per molecule (m²), the weighted average of Q_EN
    Te       electron temperature (K); None = equilibrium (Te = T)
    """
    Te = T if Te is None else Te
    n = p / (K_B * T)
    n_seed = x_seed * n
    x = saha_ionized_fraction(Te, n_seed, E_ION[seed])
    n_e = x * n_seed
    nu = collision_frequency(Te, n * nQ_per_n, n_e)
    sigma = n_e * E**2 / (M_E * nu)
    beta_per_T = E / (M_E * nu)
    return sigma, beta_per_T, x


def mean_cross_section(mole_fractions):
    """Mean cross section from a {species: mole fraction} dictionary."""
    tot = sum(mole_fractions.values())
    return sum(f * Q_EN.get(s, Q_EN["_other"]) for s, f in mole_fractions.items()) / tot


def power_density(sigma, u, B, k):
    """Electric power extracted per m³ from an ideal Faraday channel: σ u² B² k (1-k)."""
    return sigma * u**2 * B**2 * k * (1 - k)


def electron_temperature(Tg, p, x_seed, seed, nQ_per_n, u, B, k, m_gas_amu,
                         delta=1.0, beta_max=None, iter_max=200):
    """Thermal nonequilibrium (Kerrebrock): Te - Tg = m_a u² β_eff² (1-k)² / (3 k_B δ).

    Energy balance of the electrons in a segmented Faraday channel: Joule heating of the electrons
    equals the loss through elastic collisions with the heavy atoms. beta_max caps the effective Hall
    parameter, as a crude model of the Velikhov ionization instability (experimental β_eff ≈ 2).
    """
    m_a = m_gas_amu * AMU
    Te = Tg
    for _ in range(iter_max):
        sigma, bpt, x = conductivity(Tg, p, x_seed, seed, nQ_per_n, Te=Te)
        beta = bpt * B
        b_eff = beta if beta_max is None else min(beta, beta_max)
        Te_new = Tg + m_a * u**2 * b_eff**2 * (1 - k) ** 2 / (3 * K_B * delta)
        Te_new = min(Te_new, 6000.0)
        if abs(Te_new - Te) < 0.5:
            Te = Te_new
            break
        Te = 0.7 * Te + 0.3 * Te_new
    sigma, bpt, x = conductivity(Tg, p, x_seed, seed, nQ_per_n, Te=Te)
    return Te, sigma, bpt * B, x
