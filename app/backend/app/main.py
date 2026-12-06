import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

import app.models  # noqa: F401  (registers tables)
from app.db.session import create_dev_schema, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Runs under uvicorn (not for plain TestClient use): refuse to serve a stale dev database (S1-19)."""
    from app.db.devdb import fix_hint, schema_problems
    problems = schema_problems(engine)
    if problems:
        raise RuntimeError("The database is out of date (" + "; ".join(problems) + "). " + fix_hint(engine))
    from app.core.config import DEV_SECRET_KEY, get_settings
    if get_settings().secret_key == DEV_SECRET_KEY:
        logging.getLogger("uvicorn.error").warning(
            "TUTOMAX_SECRET_KEY is not set: using the public dev key. Fine for dev, never for production.")
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Tutomax API", version="0.1.0", lifespan=lifespan)
    create_dev_schema(engine)

    api = APIRouter(prefix="/api")

    @api.get("/health")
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

    app.include_router(api)
    # Register further routers below, e.g. app.include_router(auth_router, prefix="/api")
    return app


app = create_app()
