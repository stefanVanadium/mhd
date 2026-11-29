"""Constante fizice și conductivitatea electrică a gazelor însămânțate (seeded).

Toate unitățile sunt SI. Valorile marcate PRESUPUNERE sunt estimări de ordin de mărime și trebuie
verificate înainte de orice concluzie fermă.
"""
import numpy as np

K_B = 1.380649e-23      # J/K
E = 1.602176634e-19     # C
M_E = 9.1093837e-31     # kg
H = 6.62607015e-34      # J s
MU0 = 1.25663706e-6     # H/m
AMU = 1.66053907e-27    # kg

# Energii de ionizare (eV), NIST
E_ION = {"K": 4.3407, "Cs": 3.8939}
MASA = {"K": 39.098, "Cs": 132.905, "Ar": 39.948, "He": 4.0026}

# Secțiuni eficace electron-neutru pentru transferul de impuls, la energii de ~0.2-0.5 eV (m²).
# PRESUPUNERE: ordin de mărime din literatură (Rosa, "Magnetohydrodynamic Energy Conversion", 1968;
# Frost & Phelps). H2O e mare din cauza momentului dipolar. Ar e în minimul Ramsauer.
Q_EN = {"H2O": 4e-19, "CO2": 1e-19, "CO": 1e-19, "O2": 3e-20, "N2": 1e-19,
        "OH": 1e-19, "H2": 1e-19, "Ar": 1e-20, "He": 5e-20, "_alt": 1e-19}


def saha_fractie_ionizata(T, n_seed, E_ion_eV):
    """Fracția ionizată a seed-ului (o singură ionizare, g_i/g_a = 1/2 pentru metale alcaline)."""
    S = (2 * np.pi * M_E * K_B * T / H**2) ** 1.5 * np.exp(-E_ion_eV * E / (K_B * T))
    # n_e = n_i = x n_seed ;  x² n_seed / (1-x) = S  ->  ecuație de gradul 2
    a = n_seed
    x = (-S + np.sqrt(S**2 + 4 * a * S)) / (2 * a)
    return np.clip(x, 0.0, 1.0)


def frecventa_coliziuni(Te, n_neutri_Q, n_e):
    """nu = sum(n_j Q_j) * v_th + nu_ei (Spitzer, ln Λ ≈ 10)."""
    v_th = np.sqrt(8 * K_B * Te / (np.pi * M_E))
    nu_en = n_neutri_Q * v_th
    T_eV = K_B * Te / E
    nu_ei = 2.91e-12 * n_e * 10.0 * T_eV ** -1.5
    return nu_en + nu_ei


def conductivitate(T, p, x_seed, seed="K", nQ_per_n=1e-19, Te=None):
    """Conductivitatea scalară σ (S/m) și parametrul Hall pe tesla, β/B.

    T        temperatura gazului (K)
    p        presiunea (Pa)
    x_seed   fracția molară a seed-ului
    nQ_per_n secțiunea eficace medie pe moleculă (m²), media ponderată a Q_EN
    Te       temperatura electronilor (K); None = echilibru (Te = T)
    """
    Te = T if Te is None else Te
    n = p / (K_B * T)
    n_seed = x_seed * n
    x = saha_fractie_ionizata(Te, n_seed, E_ION[seed])
    n_e = x * n_seed
    nu = frecventa_coliziuni(Te, n * nQ_per_n, n_e)
    sigma = n_e * E**2 / (M_E * nu)
    beta_per_T = E / (M_E * nu)
    return sigma, beta_per_T, x


def Q_mediu(fractii_molare):
    """Secțiunea eficace medie dintr-un dicționar {specie: fracție molară}."""
    tot = sum(fractii_molare.values())
    return sum(f * Q_EN.get(s, Q_EN["_alt"]) for s, f in fractii_molare.items()) / tot


def putere_specifica(sigma, u, B, k):
    """Puterea electrică extrasă pe m³ dintr-un canal Faraday ideal: σ u² B² k (1-k)."""
    return sigma * u**2 * B**2 * k * (1 - k)


def temperatura_electroni(Tg, p, x_seed, seed, nQ_per_n, u, B, k, m_gaz_amu,
                          delta=1.0, beta_max=None, iter_max=200):
    """Neechilibru termic (Kerrebrock): Te - Tg = m_a u² β_eff² (1-k)² / (3 k_B δ).

    Bilanțul energetic al electronilor într-un canal Faraday segmentat: încălzirea Joule pe
    electroni = pierderea prin ciocniri elastice cu atomii grei. beta_max limitează parametrul
    Hall efectiv, ca model brut al instabilității de ionizare Velikhov (experimental β_eff ≈ 2).
    """
    m_a = m_gaz_amu * AMU
    Te = Tg
    for _ in range(iter_max):
        sigma, bpt, x = conductivitate(Tg, p, x_seed, seed, nQ_per_n, Te=Te)
        beta = bpt * B
        b_eff = beta if beta_max is None else min(beta, beta_max)
        Te_nou = Tg + m_a * u**2 * b_eff**2 * (1 - k) ** 2 / (3 * K_B * delta)
        Te_nou = min(Te_nou, 6000.0)
        if abs(Te_nou - Te) < 0.5:
            Te = Te_nou
            break
        Te = 0.7 * Te + 0.3 * Te_nou
    sigma, bpt, x = conductivitate(Tg, p, x_seed, seed, nQ_per_n, Te=Te)
    return Te, sigma, bpt * B, x
