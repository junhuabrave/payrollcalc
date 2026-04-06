from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import advances, companies, config, employees, leave, payroll, shops, uploads

app = FastAPI(title="PayrollCalc API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(companies.router, prefix="/api/v1")
app.include_router(shops.router, prefix="/api/v1")
app.include_router(employees.router, prefix="/api/v1")
app.include_router(payroll.router, prefix="/api/v1")
app.include_router(leave.router, prefix="/api/v1")
app.include_router(advances.router, prefix="/api/v1")
app.include_router(uploads.router, prefix="/api/v1")
app.include_router(config.router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}
