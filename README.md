# Projet GE — Réseau de chauffage 2025

Dossier de rendu structuré pour l'étude d'un réseau de distribution
et de production de chauffage d'un bâtiment d'habitation.

## Contenu

```
ProjetGE_rendu/
├── rapport.tex            # rapport scientifique au format LaTeX
├── src/
│   ├── compute.py         # script de calcul (Python pur, aucune dépendance lourde)
│   └── make_xlsx.py       # génération du tableur de synthèse (openpyxl)
└── results/
    ├── results.json       # résultats numériques bruts
    └── dimensionnement.xlsx  # classeur Excel (5 feuilles)
```

## Rapport LaTeX

`rapport.tex` est un document autonome (français, A4, 11 pt). Aucune image
externe ; aucune dépendance bibtex.

### Compilation

LaTeX n'étant pas installé localement, deux options :

**1. Overleaf** (le plus simple)
- Créer un nouveau projet vierge
- Uploader `rapport.tex`
- Compiler avec pdfLaTeX

**2. Installer TeX Live** (Ubuntu/Debian)
```bash
sudo apt install texlive-latex-recommended texlive-fonts-recommended \
                 texlive-lang-french texlive-latex-extra
pdflatex rapport.tex
pdflatex rapport.tex   # double-passe pour la table des matières
```

**3. Tectonic** (compilateur portable sans sudo)
```bash
curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh
./tectonic rapport.tex
```

## Refaire les calculs

```bash
python3 src/compute.py        # console + results.json
python3 src/make_xlsx.py      # dimensionnement.xlsx
```

`compute.py` n'utilise que la bibliothèque standard (math, json) et
`make_xlsx.py` requiert seulement `openpyxl` (déjà installé).

## Vérifier les résultats clés

| Grandeur                        | Valeur                |
| ------------------------------- | --------------------- |
| Débit massique total            | 0,5363 kg/s           |
| Débit volumique total           | 1,964 m³/h            |
| Coefficient global U            | 7,092 W/(m²·K¹·³)     |
| Surface d'émetteurs totale      | 52,33 m²              |
| Branche la plus défavorable     | Rad. 9 (17,30 kPa)    |
| Variation ΔP entre branches     | × 3,28                |
| Z_global équilibré              | 5,81·10¹⁰ kg/m⁷       |
| HMT de la pompe                 | 17,30 kPa @ 1,96 m³/h |
| Puissance hydraulique           | 9,44 W                |
| Modèle de pompe recommandé      | Grundfos Alpha1 25-60 |
| Efficacité de l'échangeur       | 0,95                  |
