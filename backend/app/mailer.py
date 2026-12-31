"""Envoi des e-mails : code OTP et confirmations de réservation."""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from html import escape

from fastapi import HTTPException

from . import config

LOG = logging.getLogger("uvicorn.error")
OTP_TEXT = {
    "en": ("Your Appart3D code: {c}", "Hello {n},", "Enter this code to continue. It expires in {m} minutes.", "If you did not ask for it, ignore this email and change your password."),
    "fr": ("Votre code Appart3D : {c}", "Bonjour {n},", "Saisissez ce code pour continuer. Il expire dans {m} minutes.", "Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail et changez votre mot de passe."),
}


def layout(title: str, body: str) -> str:
    return (f'<div style="background:#dfe9f3;padding:40px 16px;font-family:Helvetica,Arial,sans-serif;color:#12303a">'
            f'<div style="max-width:460px;margin:auto;background:#fff;border-radius:22px;padding:36px">'
            f'<p style="font-size:19px;letter-spacing:.02em;margin:0 0 28px">APPART <b>3D</b></p>'
            f'<h1 style="font-size:22px;font-weight:500;margin:0 0 12px">{title}</h1>{body}</div></div>')


def deliver(to: str, subject: str, text: str, html: str) -> None:
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, f"Appart3D <{config.SMTP_FROM}>", to
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    context = ssl.create_default_context()
    if config.SMTP_USE_SSL:
        client = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, context=context, timeout=12)
    else:
        client = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=12)
    with client:
        if not config.SMTP_USE_SSL:
            client.starttls(context=context)
        if config.SMTP_USER:
            client.login(config.SMTP_USER, config.SMTP_PASSWORD)
        client.send_message(msg)


def send_code(to: str, name: str, code: str, language: str) -> bool:
    """Renvoie False en mode local sans SMTP : l'interface affiche alors le code."""
    if not config.SMTP_HOST:
        if config.APP_ENV == "development":
            LOG.warning("Code OTP local pour %s : %s", to, code)
            return False
        raise HTTPException(503, "email_not_configured")
    subject, hello, line, warn = OTP_TEXT["fr" if language in ("fr", "ee", "kbp") else "en"]
    line = line.format(m=config.OTP_MINUTES)
    html = layout(escape(hello.format(n=name)), f'<p style="line-height:1.5">{line}</p><p style="font-size:34px;letter-spacing:.28em;background:#eef4f9;border-radius:14px;'
                  f'padding:18px;text-align:center;margin:24px 0">{code}</p><p style="color:#5f7680;font-size:13px;line-height:1.5">{warn}</p>')
    try:
        deliver(to, subject.format(c=code), f"{hello.format(n=name)}\n\n{line}\n\n{code}\n\n{warn}", html)
    except (OSError, smtplib.SMTPException) as error:
        LOG.error("Envoi SMTP impossible : %s", type(error).__name__)
        raise HTTPException(502, "email_failed") from error
    return True


def send_receipt(to: str, name: str, booking: dict) -> None:
    """Confirmation envoyée en tâche de fond : un échec n'annule pas la réservation."""
    if not config.SMTP_HOST:
        return
    rows = [("Home", booking["property_name"]), ("Check-in", booking["start_date"]), ("Check-out", booking["end_date"]),
            ("Guests", booking["guests"]), ("Total", f"${booking['total_cents'] / 100:,.2f} (simulated payment)"), ("Reference", booking["reference"])]
    table = "".join(f'<tr><td style="padding:8px 0;color:#5f7680">{k}</td><td style="text-align:right">{escape(str(v))}</td></tr>' for k, v in rows)
    try:
        deliver(to, f"Booking confirmed: {booking['property_name']}", "\n".join(f"{k}: {v}" for k, v in rows),
                layout(f"See you soon, {escape(name)}", f'<table style="width:100%;border-collapse:collapse">{table}</table>'))
    except (OSError, smtplib.SMTPException) as error:
        LOG.error("Reçu non envoyé : %s", type(error).__name__)
