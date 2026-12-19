"""
YAQEEN notification hook — v2, team distribution list + PDF reports.

Sends real emails when configured with your own SENDING account's SMTP
credentials. The RECIPIENT list (the team) is read from local_config.py or the
YAQEEN_NOTIFY_EMAIL variable; no addresses are stored in the repository. The SENDER account is yours to configure: you need one real
mailbox (Gmail, Outlook, etc.) whose credentials go in environment
variables, never committed to the project.

Two notification types:
1. notify_new_incident(...)   — sent the moment a dispatch is created
   (fire team or maintenance crew): plain-text, says what/where/how bad.
2. notify_resolved_with_report(...) — sent when a ticket reaches
   "repaired": the full professional PDF (see report.py) attached.

Setup (do this yourself on the machine that runs `python app.py` —
a real send was not tested end-to-end during development, so test one
yourself once configured):

    export YAQEEN_SMTP_HOST="smtp.gmail.com"
    export YAQEEN_SMTP_PORT="587"
    export YAQEEN_SMTP_USER="your_sending_account@gmail.com"
    export YAQEEN_SMTP_PASSWORD="a 16-character Gmail App Password"

For Gmail: Google Account -> Security -> 2-Step Verification -> App
Passwords. Your normal Gmail password will NOT work with SMTP.

If these aren't set, every function here does nothing and returns
{"sent": False, "reason": "not_configured"} — it never crashes the
request that triggered it.
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

def _team_emails():
    """Recipient list. Read from src/local_config.py (TEAM_EMAILS = [...]) or
    from the YAQEEN_NOTIFY_EMAIL environment variable (comma-separated).
    No addresses are stored in the repository."""
    try:
        import local_config
        lst = getattr(local_config, "TEAM_EMAILS", None)
        if lst:
            return list(lst)
    except ImportError:
        pass
    env = os.environ.get("YAQEEN_NOTIFY_EMAIL", "")
    return [e.strip() for e in env.split(",") if e.strip()]


TEAM_EMAILS = _team_emails()


def _smtp_config():
    """Checks src/local_config.py first (your machine only, never shared —
    see local_config.py.example), then falls back to environment variables.
    This means: set it up once in local_config.py and you never have to
    type export commands again on this machine."""
    try:
        import local_config
        c = {
            "host": getattr(local_config, "SMTP_HOST", None),
            "port": getattr(local_config, "SMTP_PORT", None),
            "user": getattr(local_config, "SMTP_USER", None),
            "password": getattr(local_config, "SMTP_PASSWORD", None),
        }
        if all(c.values()):
            return c
    except ImportError:
        pass  # no local_config.py — fine, fall through to env vars

    return {
        "host": os.environ.get("YAQEEN_SMTP_HOST"),
        "port": os.environ.get("YAQEEN_SMTP_PORT"),
        "user": os.environ.get("YAQEEN_SMTP_USER"),
        "password": os.environ.get("YAQEEN_SMTP_PASSWORD"),
    }


def is_configured():
    c = _smtp_config()
    return all(c.values())


def _send(msg, recipients):
    c = _smtp_config()
    if not all(c.values()) or not recipients:
        return {"sent": False, "reason": "not_configured", "recipients": recipients}
    try:
        with smtplib.SMTP(c["host"], int(c["port"]), timeout=10) as server:
            server.starttls()
            server.login(c["user"], c["password"])
            server.sendmail(c["user"], recipients, msg.as_string())
        return {"sent": True, "recipients": recipients}
    except Exception as e:
        return {"sent": False, "reason": "send_failed", "error": str(e), "recipients": recipients}


def notify_new_incident(region, dispatch_type, risk_score, reading, ticket_id, isolation=None):
    """Sent the moment a problem is detected — what, where, how bad, ticket ID."""
    c = _smtp_config()
    if not all(c.values()) or not TEAM_EMAILS:
        return {"sent": False, "reason": "not_configured", "recipients": TEAM_EMAILS}

    location_line = f"Fault location: {isolation['fault_location']}\n" if isolation else ""
    subject = f"⚡ YAQEEN Alert — {dispatch_type.replace('_', ' ').title()} in {region.replace('_', ' ')}"
    body = (
        f"YAQEEN has detected a potential fault and dispatched a {dispatch_type.replace('_', ' ')}.\n\n"
        f"Location (region): {region.replace('_', ' ')}\n"
        f"{location_line}"
        f"Status: Request received (ticket opened)\n"
        f"Ticket ID: {ticket_id}\n"
        f"Risk score: {risk_score} (a calibrated probability only for the Gradient Boosting branch; "
        f"an uncalibrated anomaly indicator for the Isolation Forest branch — see the dashboard for which applies here)\n"
        f"Reading: voltage deviation {reading['voltage_dev_pct']}%, frequency {reading['frequency_hz']} Hz, "
        f"load ratio {reading['load_ratio']}, temperature {reading['temp']}°C, wind {reading['wind']}\n\n"
        f"This is a proof-of-concept demo alert (synthetic data) — see the project README, Section 4.4."
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = c["user"]
    msg["To"] = ", ".join(TEAM_EMAILS)
    return _send(msg, TEAM_EMAILS)


def notify_resolved_with_report(region, ticket_id, pdf_path):
    """Sent when a ticket reaches 'repaired' — full professional PDF attached."""
    c = _smtp_config()
    if not all(c.values()) or not TEAM_EMAILS:
        return {"sent": False, "reason": "not_configured", "recipients": TEAM_EMAILS}

    subject = f"✅ YAQEEN — Incident Resolved & Report — {region.replace('_', ' ')} ({ticket_id})"
    body = (
        f"The incident in {region.replace('_', ' ')} (ticket {ticket_id}) has been marked Repaired.\n\n"
        f"The full incident report is attached as a PDF.\n\n"
        f"This is a proof-of-concept demo report (synthetic data) — see the project README, Section 4.4."
    )
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = c["user"]
    msg["To"] = ", ".join(TEAM_EMAILS)
    msg.attach(MIMEText(body))

    with open(pdf_path, "rb") as f:
        part = MIMEApplication(f.read(), _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename=os.path.basename(pdf_path))
        msg.attach(part)

    return _send(msg, TEAM_EMAILS)
