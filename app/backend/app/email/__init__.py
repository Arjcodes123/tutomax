from . import templates
from .base import EmailBackend, EmailError, EmailMessage
from .brevo import BrevoEmailBackend
from .console import ConsoleEmailBackend
from .service import EmailService, build_backend, get_email_service, set_email_service

__all__ = ["EmailBackend", "EmailError", "EmailMessage", "BrevoEmailBackend", "ConsoleEmailBackend",
           "EmailService", "build_backend", "get_email_service", "set_email_service", "templates"]
