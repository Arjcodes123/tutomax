"""Import every model here so Base.metadata knows all tables. Others: add your imports below."""
from app.models.academy import Academy
from app.models.audit import AuditLog
from app.models.billing import BILLING_CYCLES, FeeStructure, Invoice, InvoiceLine
from app.models.family import ParentChild
from app.models.grades import GradeRecord, Term, term_for_date
from app.models.login_failures import LoginFailure
from app.models.notifications import Notification
from app.models.rate_hits import RateHit
from app.models.payments import (PAYMENT_FAILED, PAYMENT_PENDING, PAYMENT_STATUSES, PAYMENT_SUCCEEDED, Payment,
                                PaymentEvent)
from app.models.session_setting import SessionSetting
from app.models.tokens import Invitation, OtpCode, PasswordResetToken
from app.models.teacher_models import (ATTENDANCE_STATUSES, Attendance, AttendanceHistory, Class, ClassSession,
                                          Enrollment, TutorSubject)
from app.models.user import ACADEMY_ROLES, Role, User, UserStatus

__all__ = ["Academy", "User", "Role", "UserStatus","ACADEMY_ROLES", "Invitation", "OtpCode",
           "PasswordResetToken", "SessionSetting", "Class", "ClassSession", "Enrollment",
           "Attendance", "AttendanceHistory", "ATTENDANCE_STATUSES",
           "TutorSubject", "FeeStructure", "Invoice", "InvoiceLine", "BILLING_CYCLES", "Term", "GradeRecord", "term_for_date",
           "LoginFailure", "ParentChild", "Payment", "PaymentEvent", "PAYMENT_PENDING", "PAYMENT_SUCCEEDED", "PAYMENT_FAILED",
           "PAYMENT_STATUSES", "Notification", "AuditLog", "RateHit"]
