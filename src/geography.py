"""
YAQEEN regional map data.

Approximate relative positions of the 13 regions on a schematic map of
Saudi Arabia, used to draw a clickable map in the dashboard instead of
a plain dropdown. Coordinates are a SCHEMATIC LAYOUT approximating each
region's real relative position (north/south/east/west of the others)
on a 0-100 x/y grid — NOT precise cartographic boundaries or centroids.
Label this as schematic wherever it's shown; it is meant to be
recognizable, not survey-accurate.
"""

REGION_POSITIONS = {
    "Tabuk": {"x": 18, "y": 12, "label": "Tabuk"},
    "Northern_Borders": {"x": 45, "y": 8, "label": "Northern Borders"},
    "Al-Jouf": {"x": 32, "y": 20, "label": "Al-Jouf"},
    "Hail": {"x": 42, "y": 32, "label": "Hail"},
    "Madinah": {"x": 22, "y": 42, "label": "Madinah"},
    "Riyadh": {"x": 52, "y": 48, "label": "Riyadh"},
    "Eastern": {"x": 75, "y": 42, "label": "Eastern"},
    "Al-Baha": {"x": 22, "y": 62, "label": "Al-Baha"},
    "Asir": {"x": 28, "y": 72, "label": "Asir"},
    "Najran": {"x": 42, "y": 78, "label": "Najran"},
    "Jazan": {"x": 25, "y": 85, "label": "Jazan"},
    "Makkah": {"x": 17, "y": 52, "label": "Makkah"},
    "Qassim": {"x": 40, "y": 41, "label": "Qassim"},
}
