"""Region table. Source tags:
  OFFICIAL : SERA Annual Statistical Booklet 2024 / reliability dataset (SAIDI, SAIFI;
             CAIDI = SAIDI/SAIFI derived, IEEE Std 1366: SAIDI = SAIFI x CAIDI).
  ASSUMED  : our modelling assumption (no public per-region data was available to us).
"""
# name: (arabic, SAIDI_2022, SAIDI_2023, SAIDI_2024, SAIFI_2024)   -- OFFICIAL (SERA)
_SERA = {
    "Jazan":            ("جازان",            98.49, 151.85, 146.47, 4.41),
    "Najran":           ("نجران",            75.28,  60.49,  79.91, 2.85),
    "Asir":             ("عسير",             93.51,  85.20,  91.77, 2.65),
    "Al-Baha":          ("الباحة",           80.18,  93.38,  89.57, 2.20),
    "Al-Jouf":          ("الجوف",           167.91, 160.77, 120.45, 2.23),
    "Hail":             ("حائل",            122.24, 138.47, 114.22, 2.06),
    "Northern Borders": ("الحدود الشمالية", 154.57, 129.47, 101.04, 2.16),
    "Riyadh":           ("الرياض",           78.07,  77.35,  53.87, 0.96),
    "Tabuk":            ("تبوك",             54.38,  36.21,  58.22, 1.07),
    "Eastern Province": ("المنطقة الشرقية",  76.95,  69.54,  57.21, 1.09),
    "Madinah":          ("المدينة المنورة",  62.80,  60.27,  39.35, 1.24),
    "Makkah":           ("مكة المكرمة",      70.77,  71.02,  82.59, 1.67),
    "Qassim":           ("القصيم",          165.95, 128.42,  80.67, 1.31),
}
NATIONAL_2024 = dict(saidi=72.98, saifi=1.58)

# ASSUMED per-region parameters:
#   auto     : share of feeders with automation (SERA publishes the national figure only:
#              24.49% in 2023). Low-automation regions use 0.10, others 0.245, and the three
#              largest load centres (Riyadh, Makkah, Eastern Province) 0.35. These are assumptions, not data.
#   tx_km    : representative transmission distance generation -> bulk substation
#   feeder_km: representative primary feeder length
#   conductor: key into ieee738.CONDUCTOR_TYPES (same assignment as the main project)
#   t_mean/t_amp: approximate annual mean / amplitude of daily temperature (deg C)
#   storm    : relative weather-stress scale; storm_peak: day of year of the seasonal peak
_ASSUMED = {
    "Jazan":            dict(auto=0.10, tx_km=300, feeder_km=8, conductor="Merlin",  t_mean=30, t_amp=5,  storm=1.3, storm_peak=240),
    "Najran":           dict(auto=0.245, tx_km=400, feeder_km=10, conductor="Merlin", t_mean=26, t_amp=9,  storm=1.0, storm_peak=120),
    "Asir":             dict(auto=0.245, tx_km=250, feeder_km=10, conductor="Merlin", t_mean=18, t_amp=6,  storm=1.5, storm_peak=150),
    "Al-Baha":          dict(auto=0.245, tx_km=250, feeder_km=10, conductor="Merlin", t_mean=20, t_amp=7,  storm=1.2, storm_peak=130),
    "Al-Jouf":          dict(auto=0.10, tx_km=400, feeder_km=10, conductor="Merlin",  t_mean=20, t_amp=11, storm=0.6, storm_peak=360),
    "Hail":             dict(auto=0.10, tx_km=300, feeder_km=10, conductor="Merlin",  t_mean=22, t_amp=11, storm=0.6, storm_peak=360),
    "Northern Borders": dict(auto=0.10, tx_km=450, feeder_km=10, conductor="Merlin",  t_mean=21, t_amp=11, storm=0.6, storm_peak=360),
    "Riyadh":           dict(auto=0.35, tx_km=150, feeder_km=8,  conductor="Merlin",   t_mean=26, t_amp=11, storm=0.7, storm_peak=90),
    "Tabuk":            dict(auto=0.245, tx_km=350, feeder_km=10, conductor="Merlin", t_mean=21, t_amp=10, storm=0.6, storm_peak=360),
    "Eastern Province": dict(auto=0.35, tx_km=120, feeder_km=8,  conductor="Merlin",   t_mean=27, t_amp=10, storm=0.8, storm_peak=330),
    "Madinah":          dict(auto=0.245, tx_km=200, feeder_km=10, conductor="Merlin",   t_mean=28, t_amp=10, storm=0.7, storm_peak=330),
    "Makkah":           dict(auto=0.35, tx_km=150, feeder_km=8,  conductor="Merlin",   t_mean=30, t_amp=7,  storm=0.9, storm_peak=330),
    "Qassim":           dict(auto=0.245, tx_km=250, feeder_km=10, conductor="Merlin", t_mean=25, t_amp=11, storm=0.6, storm_peak=360),
}

REGIONS = {}
for _k, (_ar, _s22, _s23, _s24, _f24) in _SERA.items():
    REGIONS[_k] = dict(name=_k, ar=_ar, saidi_hist=(_s22, _s23, _s24), saidi=_s24, saifi=_f24,
                       caidi=round(_s24 / _f24, 2), **_ASSUMED[_k])
REGION_NAMES = list(REGIONS)
