#!/usr/bin/env python3
"""Génère le fichier Excel de synthèse à partir de results.json."""
import json, os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "results", "results.json")) as f:
    R = json.load(f)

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

wb = Workbook()

# --- styles ----------------------------------------------------------
BOLD      = Font(bold=True)
BOLD_W    = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="305496")
ALT_FILL  = PatternFill("solid", fgColor="E8EEF7")
THIN      = Side(style="thin", color="888888")
BORDER    = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER    = Alignment(horizontal="center", vertical="center", wrap_text=True)

def hdr(ws, row, headers):
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=j, value=h)
        c.font = BOLD_W
        c.fill = HEAD_FILL
        c.alignment = CENTER
        c.border = BORDER

def fit(ws, widths):
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w

def banded(ws, first_row, last_row, ncols):
    for i in range(first_row, last_row + 1):
        if (i - first_row) % 2 == 1:
            for j in range(1, ncols + 1):
                ws.cell(row=i, column=j).fill = ALT_FILL
        for j in range(1, ncols + 1):
            ws.cell(row=i, column=j).border = BORDER
            ws.cell(row=i, column=j).alignment = Alignment(
                horizontal="center", vertical="center")

# =====================================================================
# 1. FEUILLE — Radiateurs
# =====================================================================
ws = wb.active
ws.title = "Radiateurs"

ws.cell(row=1, column=1, value="Projet GE — Dimensionnement des radiateurs").font = Font(bold=True, size=14)
ws.merge_cells("A1:H1")

ws.cell(row=3, column=1, value=f"Régime nominal : T_in = 70 °C, T_out = 50 °C, T_int = 20 °C, n = 1,3").font = Font(italic=True)
ws.cell(row=4, column=1, value=f"U = {R['Q2_2']['U']:.3f} W/(m²·K^1.3)   |   h_r = {R['Q2_2']['h_r_exact']:.3f} W/(m²·K)").font = Font(italic=True)

hdr(ws, 6, ["Radiateur", "P (kW)", "ṁ (g/s)", "ṁ (kg/s)", "Q (L/s)", "Q (m³/h)", "U·ΔT^n (W/m²)", "Surface A (m²)"])

m_dot = R["Q2_1"]["m_dot_kg_s"]
P_kW  = [4.49, 5.44, 3.67, 1.09, 1.46, 4.74, 12.0, 2.4, 9.6]
A_rad = R["Q2_2"]["A_m2"]
U     = R["Q2_2"]["U"]
DT    = 40.0
flux_surface = U * DT**1.3
for i in range(9):
    ws.cell(row=7+i, column=1, value=f"Rad {i+1}")
    ws.cell(row=7+i, column=2, value=round(P_kW[i], 3))
    ws.cell(row=7+i, column=3, value=round(m_dot[i]*1000, 3))
    ws.cell(row=7+i, column=4, value=round(m_dot[i], 5))
    ws.cell(row=7+i, column=5, value=round(m_dot[i]/983.2*1000, 4))
    ws.cell(row=7+i, column=6, value=round(R["Q2_1"]["Q_m3_h"][i], 4))
    ws.cell(row=7+i, column=7, value=round(flux_surface, 2))
    ws.cell(row=7+i, column=8, value=round(A_rad[i], 3))

# total row
ws.cell(row=16, column=1, value="TOTAL").font = BOLD
ws.cell(row=16, column=2, value=round(sum(P_kW), 3)).font = BOLD
ws.cell(row=16, column=3, value=round(R["Q2_1"]["m_tot_kg_s"]*1000, 2)).font = BOLD
ws.cell(row=16, column=4, value=round(R["Q2_1"]["m_tot_kg_s"], 5)).font = BOLD
ws.cell(row=16, column=5, value=round(R["Q2_1"]["m_tot_kg_s"]/983.2*1000, 3)).font = BOLD
ws.cell(row=16, column=6, value=round(R["Q2_1"]["Q_tot_m3_h"], 4)).font = BOLD
ws.cell(row=16, column=8, value=round(sum(A_rad), 3)).font = BOLD

banded(ws, 7, 16, 8)
fit(ws, [12, 10, 10, 12, 10, 11, 14, 14])

# =====================================================================
# 2. FEUILLE — Tronçons (format annexe énoncé)
# =====================================================================
ws2 = wb.create_sheet("Tronçons")
ws2.cell(row=1, column=1, value="Tableau récapitulatif du dimensionnement des canalisations").font = Font(bold=True, size=14)
ws2.merge_cells("A1:I1")

ws2.cell(row=2, column=1, value="v_max = 0,5 m/s — rugosité ε = 0,2 mm — eau à 60 °C (ρ=983,2 ; μ=4,66·10⁻⁴)").font = Font(italic=True)

headers = ["Tronçon", "L (m)", "Débit (kg/s)", "Ø_th (mm)", "DN", "v réelle (m/s)",
           "Re", "λ", "ΔP (kPa)", "Z (kg/m⁷)"]
hdr(ws2, 4, headers)
for k, name in enumerate(SECTION_ORDER, start=5):
    d = R["Q3_1_sections"][name]
    ws2.cell(row=k, column=1, value=name)
    ws2.cell(row=k, column=2, value=d["L"])
    ws2.cell(row=k, column=3, value=round(d["m"], 5))
    ws2.cell(row=k, column=4, value=round(d["D_th_mm"], 2))
    ws2.cell(row=k, column=5, value=d["DN"])
    ws2.cell(row=k, column=6, value=round(d["v"], 3))
    ws2.cell(row=k, column=7, value=round(d["Re"], 0))
    ws2.cell(row=k, column=8, value=round(d["lam"], 4))
    ws2.cell(row=k, column=9, value=round(d["dP"]/1000, 4))
    ws2.cell(row=k, column=10, value=round(d["Z"], 2))

banded(ws2, 5, 4+len(SECTION_ORDER), len(headers))
fit(ws2, [10, 8, 14, 12, 8, 14, 12, 10, 12, 18])

# =====================================================================
# 3. FEUILLE — Branches (Q3.2 - Q3.6)
# =====================================================================
ws3 = wb.create_sheet("Branches")
ws3.cell(row=1, column=1, value="Analyse des branches — équilibrage").font = Font(bold=True, size=14)
ws3.merge_cells("A1:H1")

hdr(ws3, 3, [
    "Branche (radiateur)",
    "ΔP_nominal (kPa)",
    "Z_branche (kg/m⁷)",
    "ṁ réel (g/s)",
    "ratio ṁ_réel/ṁ_nom",
    "P réelle (kW)",
    "ΔP_vanne (kPa)",
    "Z_vanne (kg/m⁷)",
])

br_dP   = R["Q3_branches"]["branch_dP_Pa"]
br_Z    = R["Q3_branches"]["branch_Z"]
i_unfav = R["Q3_branches"]["i_unfav"]
m_real  = R["Q3_5"]["m_real_kg_s"]
ratio   = R["Q3_5"]["ratio"]
P_real  = R["Q3_5"]["P_real_kW"]
dPv     = R["Q3_6"]["dP_valve_Pa"]
Zv      = R["Q3_6"]["Z_valve"]

for i in range(1, 10):
    r = 3 + i
    ws3.cell(row=r, column=1, value=f"Branche {i}")
    ws3.cell(row=r, column=2, value=round(br_dP[str(i)]/1000, 3))
    ws3.cell(row=r, column=3, value=round(br_Z[str(i)], 2))
    ws3.cell(row=r, column=4, value=round(m_real[str(i)]*1000, 2))
    ws3.cell(row=r, column=5, value=round(ratio[str(i)], 3))
    ws3.cell(row=r, column=6, value=round(P_real[str(i)], 2))
    ws3.cell(row=r, column=7, value=round(dPv[str(i)]/1000, 3))
    ws3.cell(row=r, column=8, value=round(Zv[str(i)], 2))
    if i == i_unfav:
        for j in range(1, 9):
            ws3.cell(row=r, column=j).font = Font(bold=True, color="C00000")

banded(ws3, 4, 12, 8)
fit(ws3, [18, 18, 22, 14, 18, 14, 18, 22])

ws3.cell(row=14, column=1,
         value=f"Branche la plus défavorable : Rad {i_unfav} (ΔP_max = {br_dP[str(i_unfav)]/1000:.2f} kPa)").font = BOLD
ws3.cell(row=15, column=1,
         value=f"Z_global non équilibré = {R['Q3_5']['Z_global']:.3e}").font = BOLD
ws3.cell(row=16, column=1,
         value=f"Z_global équilibré = {R['Q3_6']['Z_global_bal']:.3e}").font = BOLD

# =====================================================================
# 4. FEUILLE — Synthèse
# =====================================================================
ws4 = wb.create_sheet("Synthèse")
ws4.cell(row=1, column=1, value="Synthèse du dimensionnement").font = Font(bold=True, size=14)
ws4.merge_cells("A1:D1")

rows = [
    ("Grandeur", "Valeur", "Unité", "Source / commentaire"),
    ("Puissance thermique totale",      f"{44.89:.2f}",  "kW",     "Σ P_i"),
    ("Débit massique total",            f"{R['Q2_1']['m_tot_kg_s']:.4f}", "kg/s", "Q2.1"),
    ("Débit volumique total",           f"{R['Q2_1']['Q_tot_m3_h']:.3f}", "m³/h", "Q2.1"),
    ("Coefficient global U",            f"{R['Q2_2']['U']:.3f}", "W/(m²·K^1,3)", "Q2.2"),
    ("h_r linéarisé",                   f"{R['Q2_2']['h_r_exact']:.3f}", "W/(m²·K)", "Q2.2"),
    ("Surface totale des radiateurs",   f"{sum(R['Q2_2']['A_m2']):.2f}", "m²", "Q2.2"),
    ("Branche la plus défavorable",     f"Rad {R['Q3_branches']['i_unfav']}", "—", "Q3.2"),
    ("ΔP_max (branche défavorable)",    f"{R['Q3_branches']['DP_max']/1000:.2f}", "kPa", "Q3.2-Q3.7"),
    ("ΔP_min (branche favorable)",      f"{R['Q3_branches']['DP_min']/1000:.2f}", "kPa", "Q3.2"),
    ("Z_global non équilibré",          f"{R['Q3_5']['Z_global']:.3e}", "kg/m⁷", "Q3.5"),
    ("Débit total auto-équilibré",      f"{R['Q3_5']['m_tot_real']/983.2*3600:.3f}", "m³/h", "Q3.5"),
    ("Z_global équilibré",              f"{R['Q3_6']['Z_global_bal']:.3e}", "kg/m⁷", "Q3.6"),
    ("HMT pompe (équilibré)",           f"{R['Q3_7']['HMT_kPa']:.2f}", "kPa", "Q3.7"),
    ("Débit pompe",                     f"{R['Q3_7']['Q_m3_h']:.3f}", "m³/h", "Q3.7"),
    ("Puissance hydraulique pompe",     f"{R['Q3_7']['P_hyd_W']:.2f}", "W", "Q3.7"),
    ("Modèle de pompe recommandé",      "Grundfos Alpha1 25-60 130", "—", "Q3.7 — fonctionne à environ 25% de la HMT max."),
    ("T_chaud_in échangeur",            f"{80:.1f}", "°C", "Donnée"),
    ("T_chaud_out échangeur",           f"{R['Q3_8']['T_ch_out']:.2f}", "°C", "Q3.8 — pincement 1,5 °C"),
    ("Débit côté chaud",                f"{R['Q3_8']['m_hot_kg_s']:.4f}", "kg/s", "Q3.8"),
    ("Cr = C_min/C_max",                f"{R['Q3_8']['Cr']:.3f}", "—", "Q3.8 — C_min côté chaud"),
    ("Efficacité E de l'échangeur",     f"{R['Q3_8']['E']*100:.2f}", "%", "Q3.8"),
]
hdr(ws4, 3, rows[0])
for i, row in enumerate(rows[1:], start=4):
    for j, v in enumerate(row, start=1):
        c = ws4.cell(row=i, column=j, value=v)
        c.border = BORDER
        c.alignment = Alignment(horizontal="left" if j in (1, 4) else "center",
                                vertical="center", wrap_text=True)
    if i % 2 == 0:
        for j in range(1, 5):
            ws4.cell(row=i, column=j).fill = ALT_FILL
fit(ws4, [42, 18, 14, 60])

# =====================================================================
# 5. FEUILLE — Données / paramètres
# =====================================================================
ws5 = wb.create_sheet("Données")
ws5.cell(row=1, column=1, value="Constantes et paramètres").font = Font(bold=True, size=14)
data = [
    ("Eau à T_m = 60 °C", "", ""),
    ("Masse volumique ρ", "983,2", "kg/m³"),
    ("Viscosité dynamique μ", "4,66·10⁻⁴", "Pa·s"),
    ("Chaleur massique cp", "4185", "J/(kg·K)"),
    ("", "", ""),
    ("Régime hydraulique", "", ""),
    ("v_max (acoustique)", "0,5", "m/s"),
    ("Rugosité acier ε", "0,2", "mm"),
    ("ΔP radiateur", "220", "Pa"),
    ("", "", ""),
    ("Régime thermique", "", ""),
    ("T_in / T_out radiateur", "70 / 50", "°C"),
    ("T_consigne intérieure", "20", "°C"),
    ("n (exposant convection-rayt.)", "1,3", "—"),
    ("Émissivité radiateur ε", "0,92", "—"),
    ("σ (Stefan-Boltzmann)", "5,67·10⁻⁸", "W/(m²·K⁴)"),
    ("Fraction radiative (EN 442-2)", "30", "%"),
    ("", "", ""),
    ("Échangeur de chaleur", "", ""),
    ("T réseau urbain entrée", "80", "°C"),
    ("Pincement", "1,5", "°C"),
]
hdr(ws5, 3, ["Paramètre", "Valeur", "Unité"])
for i, row in enumerate(data, start=4):
    for j, v in enumerate(row, start=1):
        c = ws5.cell(row=i, column=j, value=v)
        c.border = BORDER
        c.alignment = Alignment(horizontal="left" if j == 1 else "center")
    if row[0] and not row[1]:  # section title
        ws5.cell(row=i, column=1).font = Font(bold=True, color="305496")
fit(ws5, [38, 16, 14])

# =====================================================================
out = os.path.join(ROOT, "results", "dimensionnement.xlsx")
wb.save(out)
print(f"✓ Fichier Excel généré : {out}")
print(f"  Feuilles : {wb.sheetnames}")
