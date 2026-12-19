"""
YAQEEN professional incident report (PDF).

Generates a one-file PDF summarizing a single incident/ticket from
creation to resolution — reading values, real grid-code context,
model prediction, dispatch decision, isolation outcome, and the full
status timeline. Uses reportlab (pip install reportlab — already in
requirements.txt).

Honesty note carried into every report: a footer states plainly that
this is a synthetic proof-of-concept reading, not a recorded real utility
event — so the report itself never overclaims what generated it.
"""
import os
import time
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

GOLD = colors.HexColor("#9C7A24")
DARK = colors.HexColor("#0D211F")


def build_incident_report(ticket, reading, prediction, dispatch, isolation, explanation, out_path, diagnosis=None, similar_incidents=None):
    doc = SimpleDocTemplate(out_path, pagesize=A4,
                             topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                             leftMargin=1.8 * cm, rightMargin=1.8 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Title"], textColor=DARK, fontSize=20)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=GOLD, spaceBefore=14, spaceAfter=6)
    body = styles["BodyText"]

    story = []
    story.append(Paragraph("YAQEEN — Incident Report", title_style))
    story.append(Paragraph(
        f"Region: <b>{ticket['region'].replace('_',' ')}</b> &nbsp;|&nbsp; Ticket ID: <b>{ticket['id']}</b> "
        f"&nbsp;|&nbsp; Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}", body))
    story.append(Spacer(1, 10))

    # Status timeline
    story.append(Paragraph("Status Timeline", h2))
    hist_rows = [["Stage", "Timestamp"]] + [
        [h["stage"].replace("_", " ").title(), h["timestamp_readable"]] for h in ticket["history"]
    ]
    t = Table(hist_rows, colWidths=[8 * cm, 8 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

    # Human-in-the-loop verification (per external review): a critical
    # thermal alert is not the same as a confirmed fire dispatch — this
    # records whichever an operator actually decided, if applicable.
    if ticket.get("human_verification"):
        hv = ticket["human_verification"]
        decision = "CONFIRMED — Fire Team Dispatched" if hv["confirmed"] else "DOWNGRADED — Maintenance Crew Only"
        story.append(Paragraph("Operator Verification (Human-in-the-Loop)", h2))
        story.append(Paragraph(f"Decision: <b>{decision}</b> at {hv['timestamp_readable']}", body))
        story.append(Paragraph(
            "<i>A critical thermal alert is a thermal-risk indicator (from the IEEE 738 estimate), "
            "not an automatic fire confirmation. This system requires explicit operator sign-off "
            "before any fire-team dispatch is recorded.</i>", styles["Italic"]))

    # Reading details with real grid-code context
    story.append(Paragraph("Sensor Reading &amp; Grid-Code Context", h2))
    flags = prediction.get("grid_code_flags", {})
    reading_rows = [
        ["Measurement", "Value", "Normal range (real SAGC standard)"],
        ["Voltage deviation", f"{reading['voltage_dev_pct']}%",
         "±5% (SAGC Sec. 2.4.3)" + ("" if flags.get("voltage_within_normal_band") else "  [OUTSIDE NORMAL]")],
        ["Grid frequency", f"{reading['frequency_hz']} Hz",
         "59.9–60.1 Hz (SAGC Sec. 2.4.2)" + ("" if flags.get("frequency_within_normal_band") else "  [OUTSIDE NORMAL]")],
        ["Load ratio", f"{reading['load_ratio']}", "synthetic baseline: 0.3–0.8"],
        ["Temperature", f"{reading['temp']}°C", "synthetic baseline: 24–40°C"],
        ["Wind speed", f"{reading['wind']}", "synthetic baseline: 1.8–10.2"],
    ]
    t2 = Table(reading_rows, colWidths=[4 * cm, 3.2 * cm, 8.8 * cm])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t2)

    # Prediction & dispatch
    story.append(Paragraph("Model Prediction &amp; Dispatch Decision", h2))
    story.append(Paragraph(
        f"Branch: <b>{prediction['branch']}</b> &nbsp;|&nbsp; {prediction['score_label']}: <b>{prediction['risk_score']}</b> "
        f"(alert threshold: <b>{prediction['threshold']}</b> — thresholds are tuned per branch to maximize F1 on a rare-fault dataset, so they sit well below 0.5) "
        f"&nbsp;|&nbsp; Risk tier: <b>{prediction['risk_tier'].upper()}</b>", body))
    story.append(Paragraph(f"Dispatch: <b>{dispatch['type'].replace('_',' ').title()}</b> — {dispatch['reason']}", body))

    # Isolation outcome
    if isolation:
        story.append(Paragraph("Isolation Outcome", h2))
        story.append(Paragraph(f"<b>Fault location:</b> {isolation.get('fault_location', 'N/A')}", body))
        story.append(Paragraph(f"<b>{isolation.get('isolation_zone_description', '')}</b>", body))
        story.append(Paragraph(
            f"Consumers affected with YAQEEN: <b>{isolation['affected_with_yaqeen']}</b> vs. "
            f"<b>{isolation['affected_without_automation']}</b> without automation — "
            f"<b>{isolation['consumers_saved']} consumers ({isolation['consumers_saved_pct']}%) kept in service.</b>",
            body))

    # AI explanation
    if explanation:
        story.append(Paragraph("Why the AI Flagged This", h2))
        story.append(Paragraph(explanation["plain_language_summary"], body))
        story.append(Paragraph(f"<i>{explanation['caveat']}</i>", styles["Italic"]))

    # Fault diagnosis
    if diagnosis:
        story.append(Paragraph("Fault Type Diagnosis (Rule-Based)", h2))
        story.append(Paragraph(f"<b>Type: {diagnosis['type']}</b>", body))
        story.append(Paragraph(diagnosis["description"], body))
        story.append(Paragraph(f"<i>Likely cause: {diagnosis['likely_cause']}</i>", styles["Italic"]))

    # Similar past incidents
    if similar_incidents:
        story.append(Paragraph("Similar Past Incidents in This Region", h2))
        past_rows = [["Ticket ID", "Dispatch", "Status", "Resolution Time"]]
        for inc in similar_incidents:
            status = "Repaired" if inc["resolved"] else inc["current_stage"].replace("_", " ").title()
            res_time = f"{inc['resolution_minutes']} min" if inc.get("resolved") else "—"
            past_rows.append([inc["id"], inc["dispatch_type"].replace("_", " ").title(), status, res_time])
        t3 = Table(past_rows, colWidths=[5.5 * cm, 3.5 * cm, 3 * cm, 3.5 * cm])
        t3.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), DARK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t3)
    elif diagnosis:
        story.append(Paragraph("Similar Past Incidents in This Region", h2))
        story.append(Paragraph("No prior incident of this same diagnosed fault type is on record for this region.", body))

    story.append(Spacer(1, 16))
    story.append(Paragraph(
        "<i>This report was generated from a synthetic proof-of-concept reading "
        "(YAQEEN, Energy Hackathon Track 1) — not a recorded real utility event. "
        "Voltage and frequency normal ranges are the real Saudi Arabian Grid Code "
        "standards (Sections 2.4.2/2.4.3); other baselines are this project's synthetic "
        "assumptions. See the project README and proposal Section 4.4.</i>",
        ParagraphStyle("footer", parent=styles["Italic"], fontSize=7.5, textColor=colors.grey)))

    doc.build(story)
    return out_path
