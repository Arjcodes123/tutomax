import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

import app.models  # noqa: F401  (registers tables)
from app.db.session import create_dev_schema, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Runs under uvicorn (not for plain TestClient use): refuse to serve a stale dev database (S1-19)."""
    from app.core.config import DEV_SECRET_KEY, get_settings, is_production, production_problems, production_warnings
    if is_production():  # TUTOMAX_ENV=production: refuse to start on unsafe settings (S2-25)
        bad = production_problems()
        if bad:
            raise RuntimeError("Unsafe production settings: " + "; ".join(bad) + ".")
        for warning in production_warnings():
            logging.getLogger("uvicorn.error").warning("Production: %s.", warning)
    from app.db.devdb import fix_hint, schema_problems
    problems = schema_problems(engine)
    if problems:
        raise RuntimeError("The database is out of date (" + "; ".join(problems) + "). " + fix_hint(engine))
    if get_settings().secret_key == DEV_SECRET_KEY:
        logging.getLogger("uvicorn.error").warning(
            "TUTOMAX_SECRET_KEY is not set: using the public dev key. Fine for dev, never for production.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Tutomax API", version="0.1.0", lifespan=lifespan)
    create_dev_schema(engine)

    api = APIRouter(prefix="/api")

    @api.api_route("/health", methods=["GET", "HEAD"])  # HEAD: some uptime monitors and load balancers use it
    def health():
        return {"status": "ok"}

    # Javeria: invitations (S1-05) and OTP (S1-06)
    from app.invites.router import router as invites_router
    from app.otp.router import router as otp_router
    api.include_router(invites_router)
    api.include_router(otp_router)
    # Javeria: forgot / reset password (S1-07)
    from app.password_reset.router import router as reset_router
    api.include_router(reset_router)
    # Javeria: tutor sign-up with an academy code (S2-05)
    from app.signup.router import router as signup_router
    api.include_router(signup_router)
    # Javeria: join requests and the academy code (S2-07)
    from app.join_requests.router import router as join_requests_router
    api.include_router(join_requests_router)

    # Abdul Rehman Javaid: shared error format (core.errors) and auth (S1-03). Installed after Javeria's handlers so the
    # validation messages come from core.errors; her own ApiError class keeps its handler.
    from app.auth import router as auth_router
    from app.core.errors import install_error_handlers
    install_error_handlers(app)
    api.include_router(auth_router)

    # Qurat ul Ain: tutor API (S1-13)
    from app.teacher_api import router as tutor_router
    api.include_router(tutor_router)
    # Qurat ul Ain: tutor grade entry and history (S2-18, contract 15.3, 15.4)
    from app.teacher_grades import router as tutor_grades_router
    api.include_router(tutor_grades_router)

    # Abdul Rehman Javaid: Platform Admin (S2-04)
    from app.platform.router import router as platform_router
    api.include_router(platform_router)
    # Abdul Rehman Javaid: enrollment and transfer (S2-09)
    from app.enrollment.router import router as enrollment_router
    api.include_router(enrollment_router)
    # Abdul Rehman Javaid: academy terms (S2-18)
    from app.terms.router import router as terms_router
    api.include_router(terms_router)
    # Abdul Rehman Javaid: admin grade history (S2-18, contract 15.4)
    from app.grades.router import router as grades_router
    api.include_router(grades_router)
    # Abdul Rehman Javaid: attendance and revenue reports, CSV (S2-12, contract 17)
    from app.reports.router import router as reports_router
    api.include_router(reports_router)
    # Qurat ul Ain: admin dashboard and classes (S2-10, S2-09)
    from app.admin.router import router as admin_router
    api.include_router(admin_router)
    # Javeria: fee structures and invoices (S2-14)
    from app.billing.router import router as billing_router
    api.include_router(billing_router)
    # Javeria: paying an invoice in test mode, gateway webhook (S2-15)
    from app.payments.router import router as payments_router
    api.include_router(payments_router)
    # Qurat ul Ain: student dashboard (S2-11, contract 19)
    from app.student.router import router as student_router
    api.include_router(student_router)

    # Abdul Rehman Javaid: audit trail and academy settings (S2-21, contract 24)
    from app.audit import install as install_audit_trail
    install_audit_trail()  # the session listener that writes the trail
    from app.audit.router import router as audit_router
    api.include_router(audit_router)
    # Abdul Rehman Javaid: platform users and system health (S2-22, contract 25)
    from app.platform.users_router import router as platform_users_router
    api.include_router(platform_users_router)

    # Javeria: parent links and the parent dashboard (S2-08, S2-17, contract 20)
    from app.parent.router import admin_router as parent_links_router
    from app.parent.router import parent_router
    api.include_router(parent_links_router)
    api.include_router(parent_router)
    # Javeria: delivery status, retry, report-ready (S2-19, contract 22) and the demo outbox page (contract 21)
    from app.email.outbox_router import router as outbox_router
    from app.notifications.router import router as notifications_router
    api.include_router(notifications_router)
    from app.notifications.inbox import router as alerts_router
    api.include_router(alerts_router)
    api.include_router(outbox_router)

    app.include_router(api)
    from app.core.static import mount_frontend  # the built pages, when TUTOMAX_STATIC_DIR names a folder (S2-25)
    mount_frontend(app)
    # Register further routers below, e.g. app.include_router(auth_router, prefix="/api")
    return app


app = create_app()
