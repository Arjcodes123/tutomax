"""Plain-text email builders used by invites (S1-05), OTP (S1-06) and password reset (S1-07)."""
from __future__ import annotations

from .base import EmailMessage


def otp_email(to: str, code: str, minutes_valid: int = 10) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject="Your Tutomax verification code",
        body_text=(
            f"Your Tutomax verification code is {code}.\n"
            f"It expires in {minutes_valid} minutes. If you did not request it, ignore this email."
        ),
        kind="otp",
        meta={"otp": code, "minutes_valid": minutes_valid},
    )


def invite_email(to: str, name: str, academy_name: str, role: str, link: str) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject=f"You are invited to join {academy_name} on Tutomax",
        body_text=(
            f"Hi {name},\n\n{academy_name} has invited you to Tutomax as {role}.\n"
            f"Open this link to set your password: {link}\n"
        ),
        kind="invite",
        meta={"link": link, "role": role, "academy": academy_name},
    )


def signup_notice_email(to: str, login_link: str, forgot_link: str) -> EmailMessage:
    """Someone used the tutor sign-up form with an address that already has an account (CR-01 rule 9). Names no
    academy and repeats nothing the sender typed."""
    return EmailMessage(
        to=to,
        subject="You already have a Tutomax account",
        body_text=(
            "Someone, maybe you, used the tutor sign-up form with this email address.\n"
            "An account with this address already exists, so nothing was created or changed.\n"
            f"Sign in: {login_link}\n"
            f"Forgot your password: {forgot_link}\n"
            "If this was not you, you can ignore this email.\n"
        ),
        kind="signup_notice",
        meta={"login_link": login_link, "forgot_link": forgot_link},
    )


def password_reset_email(to: str, link: str, hours_valid: int = 24) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject="Reset your Tutomax password",
        body_text=(
            f"We received a request to reset your password.\nOpen this link: {link}\n"
            f"It works once and expires in {hours_valid} hours. If this was not you, ignore this email."
        ),
        kind="password_reset",
        meta={"link": link, "hours_valid": hours_valid},
    )
