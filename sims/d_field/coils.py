"""Magnet for the disc generator: a split pair of REBCO pancake coils above and below the disc.

Axisymmetric magnetostatics, computed exactly (sum of circular current loops, elliptic integrals).
No mesh is needed for this geometry. A FEM solver only becomes useful once there is iron or a
non-axisymmetric part (cryostat supports, the inlet duct).
"""
from dataclasses import dataclass

import numpy as np
from scipy.special import ellipe, ellipk

MU0 = 4e-7 * np.pi


def loop_field(a, z0, r, z):
    """Br, Bz (T per ampere) of a circular loop with radius a at height z0, evaluated at (r, z)."""
    r = np.maximum(r, 1e-9)
    dz = z - z0
    s = (a + r) ** 2 + dz**2
    m = 4 * a * r / s
    K, E = ellipk(m), ellipe(m)
    d = (a - r) ** 2 + dz**2
    bz = MU0 / (2 * np.pi) / np.sqrt(s) * (K + (a**2 - r**2 - dz**2) / d * E)
    br = MU0 / (2 * np.pi * r) * dz / np.sqrt(s) * (-K + (a**2 + r**2 + dz**2) / d * E)
    return br, bz


@dataclass
class SplitPair:
    r_in: float = 0.35      # m, coil inner radius
    r_out: float = 3.0      # m, coil outer radius; past the disc edge (2.0 m) so Bz does not sag there
    z_lo: float = 0.15      # m, distance from mid-plane to the coil face
    thick: float = 0.20     # m, axial build of each coil
    n_r: int = 48           # filaments across the radial build
    n_z: int = 12           # filaments across the axial build
    grading: float = 2.5    # turns density ∝ r^grading; > 0 puts more turns at large radius to flatten Bz

    def filaments(self):
        """(radius, height, share of the total current) for the upper coil; the lower one is mirrored."""
        rs = np.linspace(self.r_in, self.r_out, self.n_r)
        zs = np.linspace(self.z_lo, self.z_lo + self.thick, self.n_z)
        R, Z = np.meshgrid(rs, zs)
        w = (R ** self.grading).ravel()
        w = w / w.sum()
        return R.ravel(), Z.ravel(), w


def field(coil: SplitPair, NI, r, z, which="both"):
    """Field of the pair (or one coil) carrying NI ampere-turns per coil."""
    R, Z, w = coil.filaments()
    br = np.zeros_like(np.asarray(r, dtype=float))
    bz = np.zeros_like(br)
    signs = {"both": (1, -1), "upper": (1,), "lower": (-1,)}[which]
    for s in signs:
        for a, z0, wi in zip(R, s * Z, w):
            dbr, dbz = loop_field(a, z0, r, z)
            br += NI * wi * dbr
            bz += NI * wi * dbz
    return br, bz


def ampere_turns_for(coil: SplitPair, B_target, r_disc=(0.5, 2.0)):
    """NI per coil so that the mean Bz on the disc mid-plane equals B_target."""
    r = np.linspace(*r_disc, 60)
    _, bz1 = field(coil, 1.0, r, np.zeros_like(r))
    return B_target / np.mean(bz1)


def axial_force(coil: SplitPair, NI):
    """Force pulling the two coils together (N). Lorentz force on the upper coil in the lower coil's field."""
    R, Z, w = coil.filaments()
    br, _ = field(coil, NI, R, Z, which="lower")
    # dF_z = I dl x B ; for an azimuthal current, F_z = -I * 2*pi*a * Br
    return float(np.sum(-NI * w * 2 * np.pi * R * br))


def stored_energy(coil: SplitPair, NI, extent=10.0, n=220):
    """Magnetic energy (J) by integrating B²/2μ0 on an (r, z) grid. Truncated at 'extent' metres."""
    r = np.linspace(0.005, extent, n)
    z = np.linspace(-extent, extent, 2 * n)
    Rg, Zg = np.meshgrid(r, z)
    br, bz = field(coil, NI, Rg, Zg)
    dens = (br**2 + bz**2) / (2 * MU0)
    return float(np.trapezoid(np.trapezoid(dens * 2 * np.pi * Rg, r, axis=1), z))


def conductor_kAm(coil: SplitPair, NI):
    """Superconductor needed, in kA·m: ampere-turns times the current-weighted turn length, both coils."""
    R, _, w = coil.filaments()
    return 2 * NI * 2 * np.pi * float(np.sum(w * R)) / 1e3


def peak_on_conductor(coil: SplitPair, NI, gap=0.02):
    """Largest |B| on the winding surface, sampled 'gap' metres outside it.

    Sampling inside a winding made of discrete filaments does not converge (each filament is a 1/d
    singularity), so the surface value is used. For a thick coil the peak sits on its surface.
    """
    r = np.linspace(coil.r_in - gap, coil.r_out + gap, 200)
    z = np.linspace(coil.z_lo - gap, coil.z_lo + coil.thick + gap, 60)
    faces = [(r, np.full_like(r, coil.z_lo - gap)), (r, np.full_like(r, coil.z_lo + coil.thick + gap)),
             (np.full_like(z, coil.r_in - gap), z), (np.full_like(z, coil.r_out + gap), z)]
    return float(max(np.max(np.hypot(*field(coil, NI, fr, fz))) for fr, fz in faces))
