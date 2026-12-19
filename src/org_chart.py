"""
Real Saudi Energy Company (formerly Saudi Electricity Company)
organizational structure. The company changed its legal and trading
name from "Saudi Electricity Company" to "Saudi Energy Company"
(السعودية للطاقة) in February 2026, per its Tadawul disclosure; this
project uses the current name, Saudi Energy, throughout.

Verified from public sources at build time (Saudi Energy's own site se.com.sa,
Wikipedia, and public company records — Tadawul ticker 5110). This
replaces the earlier "illustrative design" org view with the company's
actual known leadership and business-segment structure.

IMPORTANT — what's real here and what isn't:
- Real: company name, stock ticker, chairman and CEO names, the
  National Grid SA subsidiary (Saudi Energy's transmission arm, unbundled as a
  separate company) and its CEO, and the well-documented top-level
  business segments (Generation, Transmission via National Grid SA,
  Distribution, Customer Service).
- NOT real / not public: granular internal department names below this
  level, headcounts, internal reporting lines, or which specific team
  would receive a YAQEEN alert in practice. Saudi Energy does not publish that
  level of detail. The escalation routing below (which tier sees what)
  is YAQEEN's own design proposal for how such a system COULD plug into
  a structure like this — not a documented Saudi Energy process.

This should be described to viewers exactly that way: real top-level
structure, illustrative escalation routing on top of it.
"""

REAL_LEADERSHIP = {
    "company": "Saudi Energy Company (formerly Saudi Electricity Company; company and trading name officially changed to \"Saudi Energy Company\" / السعودية للطاقة in February 2026)",
    "stock_ticker": "Tadawul: 5110",
    "ceo": "Khalid bin Hamad Al-Ghonon",
    "source_note": "Publicly reported as of the last verified check (name change confirmed via 2026 Tadawul disclosure). Verify current officeholders and company name at se.com.sa before citing in a formal document, as both can change.",
}

REAL_BUSINESS_SEGMENTS = [
    {
        "segment": "Generation",
        "description": "Power generation plants across the Kingdom.",
    },
    {
        "segment": "Transmission — National Grid SA",
        "description": "Saudi Energy's transmission business was unbundled into a separate wholly-owned subsidiary, National Grid SA, which owns and operates the high-voltage transmission network and enforces the Saudi Arabian Grid Code.",
        "subsidiary_ceo": "Waleed bin Abdullah Alsaadi",
    },
    {
        "segment": "Distribution",
        "description": "Regional distribution networks — the layer YAQEEN's regional SAIDI/SAIFI analysis and feeder-isolation logic targets.",
    },
    {
        "segment": "Customer Service",
        "description": "Consumer-facing operations: billing, connections, outage reporting.",
    },
]

REGULATOR = {
    "name": "Water and Electricity Regulatory Authority (WERA)",
    "formerly": "Electricity & Cogeneration Regulatory Authority (ECRA), renamed under SAGC Amendment 21A079",
    "role": "Independent regulator — sets and enforces the Saudi Arabian Grid Code and reliability/service standards (SAIDI/SAIFI targets) that this proposal's problem statement is built on.",
}


def get_org_structure():
    return {
        "leadership": REAL_LEADERSHIP,
        "business_segments": REAL_BUSINESS_SEGMENTS,
        "regulator": REGULATOR,
        "escalation_design_note": (
            "The tiers below (Field Crew / Regional Operations / Executive) are YAQEEN's own "
            "proposed escalation routing — a design for how an alert would plug into a "
            "distribution-company structure like Saudi Energy's. They are not a documented Saudi Energy internal "
            "process; Saudi Energy does not publish that level of internal detail."
        ),
    }
