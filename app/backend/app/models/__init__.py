"""Import every model here so Base.metadata knows all tables. Others: add your imports below."""
from app.models.academy import Academy
from app.models.session_setting import SessionSetting
from app.models.tokens import Invitation, OtpCode, PasswordResetToken
from app.models.teacher_models import (ATTENDANCE_STATUSES, Attendance, AttendanceHistory, Class, ClassSession,
                                          Enrollment)
from app.models.user import ACADEMY_ROLES, Role, User, UserStatus

__all__ = ["Academy", "User", "Role", "UserStatus","ACADEMY_ROLES", "Invitation", "OtpCode",
           "PasswordResetToken", "SessionSetting", "Class", "ClassSession", "Enrollment",
           "Attendance", "AttendanceHistory", "ATTENDANCE_STATUSES"]
