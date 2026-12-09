from contextlib import asynccontextmanager
from importlib import import_module

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.database.biometric_db import close_index
from backend.routes.admin import router as admin_router
from backend.routes.auth_routes import router as auth_router
from backend.routes.biometric_admin import router as biometric_admin_router
from backend.routes.checkin import router as checkin_router
from backend.routes.course import router as course_router
from backend.routes.face import router as face_router
from backend.routes.geofence import (
    router as geofence_router,
    restore_active_session,
)
from backend.services.biometric_security import BiometricUnavailable, single_worker
from biometrics.backend.api import router as biometric_router

try:
    InvalidTag = import_module("cryptography.exceptions").InvalidTag
except ImportError:
    class InvalidTag(Exception):
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    with single_worker():
        restore_active_session()
        try:
            yield
        finally:
            close_index()


app = FastAPI(
    title="UNT Biometric Attendance Backend",
    version="1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(face_router)
app.include_router(checkin_router)
app.include_router(geofence_router)
app.include_router(biometric_router)
app.include_router(course_router)
app.include_router(admin_router)
app.include_router(biometric_admin_router)


@app.exception_handler(BiometricUnavailable)
@app.exception_handler(InvalidTag)
async def biometric_unavailable(request: Request, error: Exception):
    return JSONResponse(
        status_code=503,
        content={"detail": "Biometric service unavailable."},
    )


@app.get("/")
def root():
    return {"message": "Backend is running"}