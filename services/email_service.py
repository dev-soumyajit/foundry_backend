"""
services/email_service.py
──────────────────────────
Email delivery via Resend API.
Handles OTP verification emails with branded HTML templates.
"""

from __future__ import annotations

import resend
from loguru import logger

from config.settings import get_settings


def _init_resend() -> None:
    """Set the Resend API key from settings."""
    settings = get_settings()
    resend.api_key = settings.RESEND_API_KEY


def _otp_email_html(name: str, otp: str) -> str:
    """Generate a beautiful branded HTML email for OTP verification."""
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
</head>
<body style="margin:0;padding:0;background-color:#0f0f14;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0f0f14;padding:40px 0;">
    <tr>
      <td align="center">
        <table width="480" cellpadding="0" cellspacing="0" style="background:linear-gradient(135deg,#1a1a2e 0%,#16213e 100%);border-radius:16px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,0.5);">
          <!-- Header -->
          <tr>
            <td style="padding:40px 40px 20px;text-align:center;">
              <div style="font-size:32px;font-weight:800;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;">
                🚀 Foundry
              </div>
              <p style="color:#8b8fa3;font-size:14px;margin:8px 0 0;">Where raw ideas become fundable startups</p>
            </td>
          </tr>
          <!-- Body -->
          <tr>
            <td style="padding:20px 40px;">
              <h1 style="color:#ffffff;font-size:22px;font-weight:600;margin:0 0 12px;">
                Verify your email
              </h1>
              <p style="color:#b0b3c5;font-size:15px;line-height:1.6;margin:0 0 28px;">
                Hey {name}! 👋 Use the code below to verify your email address and start validating your startup ideas.
              </p>
              <!-- OTP Box -->
              <div style="background:linear-gradient(135deg,#667eea20 0%,#764ba220 100%);border:1px solid #667eea40;border-radius:12px;padding:24px;text-align:center;margin:0 0 28px;">
                <div style="font-size:36px;font-weight:800;letter-spacing:12px;color:#ffffff;font-family:'Courier New',monospace;">
                  {otp}
                </div>
                <p style="color:#8b8fa3;font-size:13px;margin:12px 0 0;">
                  This code expires in <strong style="color:#667eea;">10 minutes</strong>
                </p>
              </div>
              <p style="color:#6b6e80;font-size:13px;line-height:1.5;margin:0;">
                If you didn't create an account on Foundry, you can safely ignore this email.
              </p>
            </td>
          </tr>
          <!-- Footer -->
          <tr>
            <td style="padding:20px 40px 32px;border-top:1px solid #2a2a3e;">
              <p style="color:#4a4c5c;font-size:12px;text-align:center;margin:0;">
                © 2026 Foundry · Built with ❤️ for founders
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""


async def send_otp_email(to_email: str, name: str, otp: str) -> bool:
    """
    Send a 6-digit OTP verification email via Resend.

    Returns True on success, False on failure (non-blocking — logs error).
    """
    settings = get_settings()

    if not settings.RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not set — skipping OTP email to {}", to_email)
        logger.info("OTP for {} (dev mode): {}", to_email, otp)
        return True  # Don't block registration in dev

    _init_resend()

    try:
        params: resend.Emails.SendParams = {
            "from": settings.RESEND_FROM_EMAIL,
            "to": [to_email],
            "subject": f"🔐 Your Foundry verification code: {otp}",
            "html": _otp_email_html(name, otp),
        }
        email_resp = resend.Emails.send(params)
        logger.info("OTP email sent to {} (Resend ID: {})", to_email, email_resp.get("id", "?"))
        return True
    except Exception as e:
        logger.error("Failed to send OTP email to {}: {}", to_email, e)
        return False
