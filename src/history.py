"""
Real regional SAIDI history for all 13 regions, 2022-2024 — Saudi Electricity Regulatory
Authority (now Water and Electricity Regulatory Authority), Annual
Statistical Booklet for Electricity, 2024 edition. Same source already
used throughout the proposal (Section 1.1). The dataset covers
2022-2024 only.
"""

SAIDI_HISTORY = {
    "Jazan": {2022: 98.49, 2023: 151.85, 2024: 146.47},
    "Najran": {2022: 75.28, 2023: 60.49, 2024: 79.91},
    "Asir": {2022: 93.51, 2023: 85.2, 2024: 91.77},
    "Al-Baha": {2022: 80.18, 2023: 93.38, 2024: 89.57},
    "Al-Jouf": {2022: 167.91, 2023: 160.77, 2024: 120.45},
    "Hail": {2022: 122.24, 2023: 138.47, 2024: 114.22},
    "Northern_Borders": {2022: 154.57, 2023: 129.47, 2024: 101.04},
    "Riyadh": {2022: 78.07, 2023: 77.35, 2024: 53.87},
    "Tabuk": {2022: 54.38, 2023: 36.21, 2024: 58.22},
    "Eastern": {2022: 76.95, 2023: 69.54, 2024: 57.21},
    "Madinah": {2022: 62.8, 2023: 60.27, 2024: 39.35},
    "Makkah": {2022: 70.77, 2023: 71.02, 2024: 82.59},
    "Qassim": {2022: 165.95, 2023: 128.42, 2024: 80.67},
}

NATIONAL_AVERAGE = {2022: 84.21, 2023: 82.16, 2024: 72.98}


def get_history(region):
    return {
        "region": region,
        "years": [2022, 2023, 2024],
        "saidi": [SAIDI_HISTORY[region][y] for y in (2022, 2023, 2024)],
        "national_average": [NATIONAL_AVERAGE[y] for y in (2022, 2023, 2024)],
        "note": "Real SERA data, 2022-2024. The dataset covers 2022-2024 only.",
    }
