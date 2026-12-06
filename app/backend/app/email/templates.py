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


def join_approved_email(to: str, name: str, academy_name: str, login_link: str) -> EmailMessage:
    """CR-01 rule 11. After approval the academy may be named."""
    return EmailMessage(
        to=to,
        subject="Your Tutomax application was approved",
        body_text=(
            f"Hi {name},\n\n{academy_name} approved your application as a tutor.\n"
            f"You can now sign in: {login_link}\n"
        ),
        kind="join_approved",
        meta={"login_link": login_link, "academy": academy_name},
    )


def join_rejected_email(to: str, academy_id: int | None = None) -> EmailMessage:
    """CR-01 rule 12: neutral. It takes no academy and no name, so it cannot leak one."""
    return EmailMessage(
        to=to,
        subject="Your Tutomax application",
        body_text=(
            "Your application for a Tutomax tutor account was not accepted, and the account was removed.\n"
            "If you think this is a mistake, contact the academy you applied to. You can sign up again.\n"
        ),
        kind="join_rejected",
        # Not part of the text and never sent to a provider: it only lets the demo outbox page show this message to the
        # academy that rejected, because the person no longer has an account to match the address with.
        meta={"academy_id": academy_id} if academy_id is not None else {},
    )


def signup_unfinished_email(to: str, signup_link: str) -> EmailMessage:
    """PO decision 6 (Day 3): asked for a reset while the sign-up was never confirmed with the code. No reset link, no
    academy name and nothing the person typed."""
    return EmailMessage(
        to=to,
        subject="Finish your Tutomax sign-up",
        body_text=(
            "Someone, maybe you, asked to reset the password for this email address.\n"
            "The sign-up for this address was never finished, so there is no password to reset yet.\n"
            "To finish, sign up again with your academy code. You will get a new verification code by email.\n"
            f"Sign up: {signup_link}\n"
            "If this was not you, you can ignore this email.\n"
        ),
        kind="signup_unfinished",
        meta={"signup_link": signup_link},
    )


def invoice_reminder_email(to: str, name: str, academy_name: str, number: str, total: str, currency: str,
                           due_date: str, overdue: bool, login_link: str,
                           student_name: str | None = None) -> EmailMessage:
    """S2-14 reminder (contract 13.4) and the automatic one (S2-19). Only what the invoice itself shows.
    `student_name` is given when the mail goes to a parent."""
    state = "was due on" if overdue else "is due on"
    whose = f" for {student_name}" if student_name else ""
    return EmailMessage(
        to=to,
        subject=f"Reminder: invoice {number} from {academy_name}",
        body_text=(
            f"Hi {name},\n\nInvoice {number}{whose} from {academy_name} for {total} {currency} {state} {due_date} "
            "and is not paid yet.\n"
            f"Sign in to see it: {login_link}\n"
        ),
        kind="invoice_reminder",
        meta={"invoice": number, "academy": academy_name, "login_link": login_link},
    )


def attendance_alert_email(to: str, name: str, academy_name: str, class_name: str, day: str, start: str,
                           login_link: str, student_name: str | None = None) -> EmailMessage:
    """Absence alert (S2-19, FR-6.1). `student_name` is given when the mail goes to a parent."""
    who = f"{student_name} was" if student_name else "You were"
    return EmailMessage(
        to=to,
        subject=f"Absence recorded: {class_name}, {day}",
        body_text=(
            f"Hi {name},\n\n{who} marked absent in {class_name} on {day} (class at {start}).\n"
            f"If you think this is a mistake, please contact {academy_name}.\n"
            f"Sign in: {login_link}\n"
        ),
        kind="attendance_alert",
        meta={"academy": academy_name, "class": class_name, "date": day, "login_link": login_link},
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


def report_ready_email(to: str, name: str, academy_name: str, what: str, link: str) -> EmailMessage:
    """FR-6.3: a report is ready. `what` reads like "reports for 2026-11" or "attendance report, 2026-11-01 to 2026-11-30"."""
    return EmailMessage(
        to=to,
        subject=f"Your {what} are ready" if what.startswith("reports") else f"Your {what} is ready",
        body_text=f"Hi {name},\n\nYour {what} for {academy_name} can be opened now.\nOpen it: {link}\n",
        kind="report_ready",
        meta={"academy": academy_name, "link": link},
    )


def payment_receipt_email(to: str, name: str, academy_name: str, number: str, amount: str, currency: str, paid_on: str,
                          reference: str, login_link: str, student_name: str | None = None) -> EmailMessage:
    """Receipt to the payer once a payment succeeded (FR-4.5). `student_name` is given when a parent paid."""
    whose = f" for {student_name}" if student_name else ""
    return EmailMessage(
        to=to,
        subject=f"Payment received: invoice {number}",
        body_text=(f"Hi {name},\n\nWe received your payment of {amount} {currency} for invoice {number}{whose} "
                   f"from {academy_name} on {paid_on}.\n"
                   f"Payment reference: {reference}\n"
                   f"Your invoices: {login_link}\n"),
        kind="payment_receipt",
        meta={"invoice": number, "reference": reference, "login_link": login_link},
    )
