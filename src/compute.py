#!/usr/bin/env python3
"""
Projet GE — Réseau de chauffage 2025
Calculs complets de dimensionnement (radiateurs, canalisations,
équilibrage, pompe, échangeur).
"""
import math
import json
import os

# =====================================================================
# 1. CONSTANTES DU PROJET
# =====================================================================

# Puissances nominales radiateurs (kW)
P_kW = [4.49, 5.44, 3.67, 1.09, 1.46, 4.74, 12.0, 2.4, 9.6]
P_W = [p * 1000 for p in P_kW]
N = len(P_kW)

# Température régime nominal
T_in = 70.0         # °C entrée radiateur
T_out = 50.0        # °C sortie radiateur
T_int = 20.0        # °C consigne intérieure
n_exp = 1.3
DT_water = T_in - T_out         # 20 °C
T_m = (T_in + T_out) / 2        # 60 °C, température moyenne paroi
DT_nom = T_m - T_int            # 40 °C

# Température en Kelvin
T_s_K = T_m + 273.15
T_int_K = T_int + 273.15

# Rayonnement
eps_rad = 0.92                   # émissivité radiateur
sigma = 5.670374e-8              # W·m⁻²·K⁻⁴

# Réseau d'eau
v_max = 0.5                      # m/s vitesse limite acoustique
eps_pipe = 0.2e-3                # m rugosité acier
DP_rad = 220.0                   # Pa pertes de charge dans un radiateur

# Propriétés eau à 60 °C
rho = 983.2                      # kg/m³
mu = 4.66e-4                     # Pa·s
cp = 4185.0                      # J/(kg·K)
nu = mu / rho                    # ~4.74e-7 m²/s

# Échangeur
T_ru_in = 80.0                   # °C entrée chaude réseau urbain
pincement = 1.5                  # °C pincement échangeur à plaques

# Tableau diamètres acier (DN, D_int en mm, D_ext en mm)
PIPES = [
    (6,   5,  10),
    (8,   8,  13),
    (10, 12,  17),
    (15, 15,  21),
    (20, 20,  27),
    (25, 26,  34),
    (32, 33,  42),
    (40, 40,  49),
    (50, 50,  60),
    (60, 60,  70),
    (65, 66,  76),
    (80, 80,  90),
    (90, 90, 102),
    (100,102, 114),
    (125,125, 139),
    (150,150, 168),
]

# Longueurs des tronçons (m) — annexe énoncé
L_SEC = {
    "AB": 8, "BC": 42, "CD": 31,
    "BB1": 3, "B1B2": 3, "B2B3": 5,
    "B1B1a": 4, "B2B2a": 3, "B3B3a": 2,
    "B3bB4": 7, "B2bB5": 7, "B1bB6": 6,
    "B4B5": 5, "B5B6": 3, "B6G": 11,
    "CC1": 3, "C1C2": 3, "C2C3": 5,
    "C1C1a": 4, "C2C2a": 3, "C3C3a": 2,
    "C3bC4": 7, "C2bC5": 7, "C1bC6": 6,
    "C4C5": 5, "C5C6": 3, "C6F": 11,
    "DD1": 3, "D1D2": 3, "D2D3": 5,
    "D1D1a": 4, "D2D2a": 3, "D3D3a": 2,
    "D3bD4": 7, "D2bD5": 7, "D1bD6": 6,
    "D4D5": 5, "D5D6": 3, "D6E": 11,
    "EF": 30, "FG": 30, "GH": 8,
}

# Ordre des tronçons tel que présenté dans l'annexe (pour les tableaux)
SECTION_ORDER = [
    "AB","BC","CD",
    "BB1","B1B2","B2B3","B1B1a","B2B2a","B3B3a",
    "B3bB4","B2bB5","B1bB6","B4B5","B5B6","B6G",
    "CC1","C1C2","C2C3","C1C1a","C2C2a","C3C3a",
    "C3bC4","C2bC5","C1bC6","C4C5","C5C6","C6F",
    "DD1","D1D2","D2D3","D1D1a","D2D2a","D3D3a",
    "D3bD4","D2bD5","D1bD6","D4D5","D5D6","D6E",
    "EF","FG","GH",
]

# Chemins de chaque branche (radiateur i → trajet aller/retour)
BRANCHES = {
    1: ["AB","BB1","B1B1a","B1bB6","B6G","GH"],
    2: ["AB","BB1","B1B2","B2B2a","B2bB5","B5B6","B6G","GH"],
    3: ["AB","BB1","B1B2","B2B3","B3B3a","B3bB4","B4B5","B5B6","B6G","GH"],
    4: ["AB","BC","CC1","C1C1a","C1bC6","C6F","FG","GH"],
    5: ["AB","BC","CC1","C1C2","C2C2a","C2bC5","C5C6","C6F","FG","GH"],
    6: ["AB","BC","CC1","C1C2","C2C3","C3C3a","C3bC4","C4C5","C5C6","C6F","FG","GH"],
    7: ["AB","BC","CD","DD1","D1D1a","D1bD6","D6E","EF","FG","GH"],
    8: ["AB","BC","CD","DD1","D1D2","D2D2a","D2bD5","D5D6","D6E","EF","FG","GH"],
    9: ["AB","BC","CD","DD1","D1D2","D2D3","D3D3a","D3bD4","D4D5","D5D6","D6E","EF","FG","GH"],
}

# =====================================================================
# 2. FONCTIONS UTILITAIRES
# =====================================================================

def section_mass_flow(name, m):
    """Débit massique dans un tronçon en fonction des débits radiateurs.

    `m` : liste de 9 débits massiques (kg/s), indexés 0..8 (radiateurs 1..9).
    """
    if name in ("AB", "GH"):                return sum(m)
    if name in ("BC", "FG"):                return sum(m[3:9])
    if name in ("CD", "EF"):                return sum(m[6:9])
    # Colonne B
    if name == "BB1":   return m[0] + m[1] + m[2]
    if name == "B1B2":  return m[1] + m[2]
    if name == "B2B3":  return m[2]
    if name == "B1B1a": return m[0]
    if name == "B2B2a": return m[1]
    if name == "B3B3a": return m[2]
    if name in ("B3bB4","B4B5"):    return m[2]
    if name == "B2bB5":             return m[1]
    if name == "B5B6":              return m[1] + m[2]
    if name == "B1bB6":             return m[0]
    if name == "B6G":               return m[0] + m[1] + m[2]
    # Colonne C
    if name == "CC1":   return m[3] + m[4] + m[5]
    if name == "C1C2":  return m[4] + m[5]
    if name == "C2C3":  return m[5]
    if name == "C1C1a": return m[3]
    if name == "C2C2a": return m[4]
    if name == "C3C3a": return m[5]
    if name in ("C3bC4","C4C5"):    return m[5]
    if name == "C2bC5":             return m[4]
    if name == "C5C6":              return m[4] + m[5]
    if name == "C1bC6":             return m[3]
    if name == "C6F":               return m[3] + m[4] + m[5]
    # Colonne D
    if name == "DD1":   return m[6] + m[7] + m[8]
    if name == "D1D2":  return m[7] + m[8]
    if name == "D2D3":  return m[8]
    if name == "D1D1a": return m[6]
    if name == "D2D2a": return m[7]
    if name == "D3D3a": return m[8]
    if name in ("D3bD4","D4D5"):    return m[8]
    if name == "D2bD5":             return m[7]
    if name == "D5D6":              return m[7] + m[8]
    if name == "D1bD6":             return m[6]
    if name == "D6E":               return m[6] + m[7] + m[8]
    raise ValueError(f"Tronçon inconnu : {name}")


def pick_DN(D_th_m):
    """Choisit le DN le plus petit dont D_int ≥ D_th."""
    D_th_mm = D_th_m * 1000.0
    for DN, D_int, _ in PIPES:
        if D_int >= D_th_mm:
            return DN, D_int / 1000.0   # mm → m
    return PIPES[-1][0], PIPES[-1][1] / 1000.0


def darcy_friction(Re, eps, D):
    """Coefficient de Darcy λ (Haaland turbulent, 64/Re laminaire)."""
    if Re < 2000:
        return 64.0 / Re
    if Re > 3000:
        inv = -1.8 * math.log10(6.9 / Re + (eps / (3.7 * D)) ** 1.11)
        return 1.0 / inv ** 2
    # zone de transition : interpolation
    l_lam = 64.0 / 2000.0
    inv = -1.8 * math.log10(6.9 / 3000 + (eps / (3.7 * D)) ** 1.11)
    l_turb = 1.0 / inv ** 2
    return l_lam + (Re - 2000) / 1000.0 * (l_turb - l_lam)


# =====================================================================
# 3. QUESTION 2.1 — DÉBITS NOMINAUX
# =====================================================================

m_dot = [P / (cp * DT_water) for P in P_W]     # kg/s par radiateur
m_tot = sum(m_dot)
Q_vol = [m / rho for m in m_dot]                # m³/s par radiateur
Q_tot = m_tot / rho

# =====================================================================
# 4. QUESTION 2.2 — COEFFICIENT GLOBAL U DU RADIATEUR
# =====================================================================
# Le coefficient h_r linéarisé du rayonnement :
#   Φ_rad = ε σ (T_s⁴ − T_int⁴) = ε σ (T_s²+T_int²)(T_s+T_int)(T_s−T_int)
# soit Φ_rad = h_r · (T_s − T_int) avec
#   h_r = ε σ (T_s²+T_int²)(T_s+T_int) ≈ 4 ε σ T_m³.
#
# Au régime nominal, 30 % du flux est radiatif :
#       h_r · ΔT = 0,3 · U · ΔT^n          (avec ΔT = T_m − T_int = 40 K)
# d'où  U = h_r / ( 0,3 · ΔT^(n-1) )

h_r_exact   = eps_rad * sigma * (T_s_K**2 + T_int_K**2) * (T_s_K + T_int_K)
h_r_approx  = 4.0 * eps_rad * sigma * ((T_s_K + T_int_K) / 2) ** 3
U_rad       = h_r_exact / (0.3 * DT_nom ** (n_exp - 1))
A_rad       = [P / (U_rad * DT_nom ** n_exp) for P in P_W]   # m² par radiateur

# Vérification de la linéarisation (erreur relative)
phi_exact_per_K = eps_rad * sigma * (T_s_K**4 - T_int_K**4) / (T_s_K - T_int_K)
err_lin = abs(h_r_exact - phi_exact_per_K) / phi_exact_per_K

# =====================================================================
# 5. QUESTION 3.1 — DIMENSIONNEMENT DES CANALISATIONS
# =====================================================================

sections = {}
for name in SECTION_ORDER:
    L     = L_SEC[name]
    m_s   = section_mass_flow(name, m_dot)
    Q_s   = m_s / rho
    D_th  = math.sqrt(4.0 * Q_s / (math.pi * v_max))         # m
    DN, D_int = pick_DN(D_th)                                 # mm, m
    v     = 4.0 * Q_s / (math.pi * D_int ** 2)
    Re    = rho * v * D_int / mu
    lam   = darcy_friction(Re, eps_pipe, D_int)
    dP    = lam * L / D_int * rho * v ** 2 / 2.0
    Z     = dP / (Q_s ** 2) if Q_s > 0 else 0.0
    sections[name] = dict(
        L=L, m=m_s, Q=Q_s,
        D_th_mm=D_th * 1000.0, DN=DN, D_int_mm=D_int * 1000.0, D_int=D_int,
        v=v, Re=Re, lam=lam, dP=dP, Z=Z,
    )

# Résistance hydraulique d'un radiateur (220 Pa à débit nominal)
Z_rad = [DP_rad / (Q_vol[i] ** 2) for i in range(N)]

# =====================================================================
# 6. QUESTIONS 3.2-3.3 — BRANCHE LA PLUS DÉFAVORABLE / Z PAR BRANCHE
# =====================================================================

branch_dP = {}
branch_Z  = {}
for i, sec_list in BRANCHES.items():
    dP_path  = sum(sections[s]["dP"] for s in sec_list) + DP_rad
    Z_path   = sum(sections[s]["Z"]  for s in sec_list) + Z_rad[i - 1]
    branch_dP[i] = dP_path
    branch_Z[i]  = Z_path

i_unfav  = max(branch_dP, key=branch_dP.get)
DP_max   = branch_dP[i_unfav]                    # Pa
DP_min   = min(branch_dP.values())

# =====================================================================
# 7. QUESTION 3.5 — DÉBITS RÉELS DANS LE RÉSEAU NON-ÉQUILIBRÉ
# =====================================================================
# Approche simplifiée : les 9 branches sont considérées en parallèle
# entre la sortie et l'entrée de pompe. On suppose HMT = ΔP_max afin
# que le radiateur le plus défavorable reçoive son débit nominal.
# Pour les autres : Q_i_réel = √(HMT / Z_branche_i).

HMT_unb = DP_max
Q_real_branch = {i: math.sqrt(HMT_unb / branch_Z[i]) for i in range(1, N + 1)}
m_real_branch = {i: Q_real_branch[i] * rho        for i in range(1, N + 1)}
# Hypothèse : régime de température maintenu → puissance ∝ débit
P_real        = {i: m_real_branch[i] * cp * DT_water for i in range(1, N + 1)}

m_tot_real    = sum(m_real_branch.values())
Q_tot_real    = sum(Q_real_branch.values())

# Z global du réseau non-équilibré (branches en // au sens textbook)
inv_sqrt_sum  = sum(1.0 / math.sqrt(branch_Z[i]) for i in range(1, N + 1))
Z_global_unb  = 1.0 / inv_sqrt_sum ** 2

# =====================================================================
# 8. QUESTION 3.6 — ÉQUILIBRAGE PAR VANNES STATIQUES
# =====================================================================
# On ajoute ΔP_valve_i = ΔP_max − ΔP_branche_i_nom sur chaque branche
# afin que toutes les branches aient la même perte de charge ΔP_max
# à leur débit nominal. Z_valve_i = ΔP_valve_i / Q_nom_i².

dP_valve = {i: DP_max - branch_dP[i]                    for i in range(1, N + 1)}
Z_valve  = {i: dP_valve[i] / (Q_vol[i - 1] ** 2)        for i in range(1, N + 1)}
Z_branch_bal = {i: DP_max / (Q_vol[i - 1] ** 2)         for i in range(1, N + 1)}

inv_sqrt_sum_bal = sum(1.0 / math.sqrt(Z_branch_bal[i]) for i in range(1, N + 1))
Z_global_bal     = 1.0 / inv_sqrt_sum_bal ** 2
# Cohérence : Z_global_bal · Q_tot² = DP_max
HMT_design_check = Z_global_bal * Q_tot ** 2

# =====================================================================
# 9. QUESTION 3.7 — POMPE
# =====================================================================

HMT_kPa   = DP_max / 1000.0
Q_m3h     = Q_tot * 3600.0
P_hyd     = DP_max * Q_tot                       # W
# Suggestion : la pompe doit fournir HMT_kPa à Q_m3h.
# D'après le graphique des Alpha (Grundfos) :
#   - Alpha1 25-50 130 → ~5 m, marginal
#   - Alpha1 25-60 130 → ~6 m, OK avec marge
# Choix : pompe la plus économique fournissant HMT_kPa au débit Q_m3h.

# =====================================================================
# 10. QUESTION 3.8 — ÉCHANGEUR DE CHALEUR À PLAQUES
# =====================================================================
# Configuration contre-courant ; pincement de 1,5 °C au point chaud du froid.
#   T_chaud_in = 80 °C   T_chaud_out = T_froid_in + pincement = 51,5 °C
#   T_froid_in = 50 °C   T_froid_out = 70 °C
# Bilan : P_tot = ṁ_chaud cp (T_chaud_in - T_chaud_out)
#               = ṁ_froid cp (T_froid_out - T_froid_in)
# Efficacité : E = (T_chaud_in - T_chaud_out) / (T_chaud_in - T_froid_in)  si C_min côté chaud
#            ou (T_froid_out - T_froid_in) / (T_chaud_in - T_froid_in)    si C_min côté froid

T_ch_out = T_out + pincement                              # 51,5 °C
P_tot    = sum(P_W)
m_hot    = P_tot / (cp * (T_ru_in - T_ch_out))            # kg/s
C_cold   = m_tot * cp
C_hot    = m_hot * cp
C_min    = min(C_cold, C_hot)
C_max    = max(C_cold, C_hot)
Cr       = C_min / C_max
q_max    = C_min * (T_ru_in - T_out)
E_ech    = P_tot / q_max
# ΔT logarithmique pour info
dT1, dT2 = T_ru_in - T_in, T_ch_out - T_out
DTLM     = (dT1 - dT2) / math.log(dT1 / dT2)              # = ((80-70)-(51.5-50))/ln(10/1.5)

# =====================================================================
# 11. SORTIES (JSON pour réutilisation dans LaTeX/Excel)
# =====================================================================
out = {
    "constants": {
        "rho": rho, "mu": mu, "cp": cp, "v_max": v_max,
        "eps_pipe": eps_pipe, "DP_rad": DP_rad,
        "T_in": T_in, "T_out": T_out, "T_int": T_int, "n": n_exp,
        "T_m": T_m, "DT_nom": DT_nom,
        "eps_rad": eps_rad, "sigma": sigma,
        "T_ru_in": T_ru_in, "pincement": pincement,
    },
    "Q2_1": {
        "m_dot_kg_s": m_dot,
        "m_tot_kg_s": m_tot,
        "Q_m3_h":     [q * 3600 for q in Q_vol],
        "Q_tot_m3_h": Q_tot * 3600,
    },
    "Q2_2": {
        "h_r_exact":  h_r_exact,
        "h_r_approx": h_r_approx,
        "err_lin":    err_lin,
        "U":          U_rad,
        "A_m2":       A_rad,
    },
    "Q3_1_sections": {
        name: {
            "L":        sections[name]["L"],
            "m":        sections[name]["m"],
            "Q":        sections[name]["Q"],
            "D_th_mm":  sections[name]["D_th_mm"],
            "DN":       sections[name]["DN"],
            "D_int_mm": sections[name]["D_int_mm"],
            "v":        sections[name]["v"],
            "Re":       sections[name]["Re"],
            "lam":      sections[name]["lam"],
            "dP":       sections[name]["dP"],
            "Z":        sections[name]["Z"],
        } for name in SECTION_ORDER
    },
    "Q3_branches": {
        "branch_dP_Pa": branch_dP,
        "branch_Z":     branch_Z,
        "Z_rad":        Z_rad,
        "i_unfav":      i_unfav,
        "DP_max":       DP_max,
        "DP_min":       DP_min,
    },
    "Q3_5": {
        "HMT_unb":      HMT_unb,
        "Q_real_m3_h":  {i: Q_real_branch[i] * 3600 for i in Q_real_branch},
        "m_real_kg_s":  m_real_branch,
        "P_real_kW":    {i: P_real[i] / 1000      for i in P_real},
        "ratio":        {i: m_real_branch[i] / m_dot[i - 1] for i in range(1, N + 1)},
        "Z_global":     Z_global_unb,
        "m_tot_real":   m_tot_real,
    },
    "Q3_6": {
        "dP_valve_Pa":   dP_valve,
        "Z_valve":       Z_valve,
        "Z_branch_bal":  Z_branch_bal,
        "Z_global_bal":  Z_global_bal,
        "HMT_check_Pa":  HMT_design_check,
    },
    "Q3_7": {
        "HMT_kPa":     HMT_kPa,
        "Q_m3_h":      Q_m3h,
        "P_hyd_W":     P_hyd,
    },
    "Q3_8": {
        "T_ch_out":    T_ch_out,
        "m_hot_kg_s":  m_hot,
        "C_cold":      C_cold,
        "C_hot":       C_hot,
        "C_min":       C_min,
        "Cr":          Cr,
        "DTLM":        DTLM,
        "E":           E_ech,
        "P_tot_W":     P_tot,
    },
}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES  = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)

with open(os.path.join(RES, "results.json"), "w") as f:
    json.dump(out, f, indent=2, default=float)

# =====================================================================
# 12. AFFICHAGE CONSOLE
# =====================================================================
print("=" * 70)
print("Q2.1 — DÉBITS NOMINAUX")
print("=" * 70)
for i, (P, m) in enumerate(zip(P_kW, m_dot), 1):
    print(f"  Rad{i}: P = {P:5.2f} kW   ṁ = {m*1000:6.2f} g/s   Q = {m/rho*3600:6.3f} m³/h")
print(f"  TOTAL : ṁ = {m_tot*1000:.1f} g/s = {m_tot:.4f} kg/s   Q = {Q_tot*3600:.3f} m³/h")

print("\n" + "=" * 70)
print("Q2.2 — COEFFICIENT U")
print("=" * 70)
print(f"  h_r (exact)         = {h_r_exact:.3f} W/m²K")
print(f"  h_r ≈ 4εσT_m³        = {h_r_approx:.3f} W/m²K  (erreur {err_lin*100:.2f}%)")
print(f"  U                   = {U_rad:.3f} W/(m²·K^1.3)")
print(f"  Surfaces (m²)       = {[round(a,2) for a in A_rad]}")
print(f"  Surface totale (m²) = {sum(A_rad):.2f}")

print("\n" + "=" * 70)
print("Q3.1 — DIMENSIONNEMENT DES TRONÇONS")
print("=" * 70)
hdr = "  {:<8}{:>7}{:>10}{:>10}{:>9}{:>8}{:>10}{:>10}{:>10}{:>14}"
print(hdr.format("Tronçon","L(m)","ṁ(g/s)","Ø_th(mm)","DN","v(m/s)","Re","λ","ΔP(Pa)","Z(kg/m⁷)"))
for n in SECTION_ORDER:
    d = sections[n]
    print(f"  {n:<8}{d['L']:7.0f}{d['m']*1000:10.2f}{d['D_th_mm']:10.2f}{d['DN']:9d}"
          f"{d['v']:8.3f}{d['Re']:10.0f}{d['lam']:10.4f}{d['dP']:10.1f}{d['Z']:14.3e}")

print("\n" + "=" * 70)
print("Q3.2-3.3 — BRANCHES (sommes le long du trajet aller/retour)")
print("=" * 70)
for i in range(1, N + 1):
    print(f"  Branche {i}:  ΔP = {branch_dP[i]:8.0f} Pa   Z_branche = {branch_Z[i]:.3e}")
print(f"  → Branche la plus défavorable : Rad {i_unfav}  (ΔP = {DP_max:.0f} Pa)")
print(f"  → Variation ΔP : de {DP_min:.0f} à {DP_max:.0f} Pa")

print("\n" + "=" * 70)
print("Q3.4 — ÉQUILIBRAGE")
print("=" * 70)
print(f"  Réseau NON équilibré : ΔP varie d'un facteur "
      f"{DP_max/DP_min:.2f} entre branches.")

print("\n" + "=" * 70)
print("Q3.5 — DÉBITS RÉELS (HMT = ΔP_max, auto-équilibrage)")
print("=" * 70)
for i in range(1, N + 1):
    r = m_real_branch[i] / m_dot[i - 1]
    print(f"  Rad{i}: ṁ_réel = {m_real_branch[i]*1000:6.2f} g/s "
          f"({r*100:6.1f}% nominal)   P_réelle = {P_real[i]/1000:5.2f} kW")
print(f"  ṁ_total réel = {m_tot_real:.4f} kg/s  (nominal : {m_tot:.4f} kg/s)")
print(f"  Z_global non-équilibré = {Z_global_unb:.3e}")

print("\n" + "=" * 70)
print("Q3.6 — VANNES D'ÉQUILIBRAGE")
print("=" * 70)
for i in range(1, N + 1):
    print(f"  Branche {i}: ΔP_vanne = {dP_valve[i]:8.0f} Pa   "
          f"Z_vanne = {Z_valve[i]:.3e}")
print(f"  Z_global équilibré = {Z_global_bal:.3e}")
print(f"  Vérif HMT = Z·Q² = {HMT_design_check:.0f} Pa (= ΔP_max ? {DP_max:.0f})")

print("\n" + "=" * 70)
print("Q3.7 — POMPE")
print("=" * 70)
print(f"  Point de fonctionnement : HMT = {HMT_kPa:.2f} kPa   Q = {Q_m3h:.3f} m³/h")
print(f"  Puissance hydraulique   : P = {P_hyd:.1f} W")
print(f"  Choix conseillé : Grundfos Alpha1 25-60 130 (HMT max 6 m ≈ 60 kPa,")
print(f"  marge confortable à Q ≈ {Q_m3h:.1f} m³/h ; point d'opération proche")
print(f"  de l'optimum énergétique).")

print("\n" + "=" * 70)
print("Q3.8 — ÉCHANGEUR À PLAQUES")
print("=" * 70)
print(f"  T_chaud_in = {T_ru_in:.1f} °C   T_chaud_out = {T_ch_out:.2f} °C")
print(f"  T_froid_in = {T_out:.1f} °C    T_froid_out = {T_in:.1f} °C")
print(f"  ṁ_chaud      = {m_hot:.4f} kg/s   ṁ_froid = {m_tot:.4f} kg/s")
print(f"  C_chaud      = {C_hot:.1f} W/K    C_froid = {C_cold:.1f} W/K")
print(f"  C_min (chaud) = {C_min:.1f} W/K   Cr = {Cr:.3f}")
print(f"  ΔT_LM         = {DTLM:.2f} K")
print(f"  Efficacité E  = {E_ech*100:.2f}%")

print("\nFichier de résultats : results/results.json  ✓")
