from __future__ import annotations

from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import charting, services
from .database import Base, SessionLocal, engine
from .database import get_db
from .models import Alert
from .schemas import AlertCreate, AlertOut, History, Overview
from .sources import ASSETS


scheduler = BackgroundScheduler(timezone="UTC")


def scheduled_refresh() -> None:
    """هر REFRESH_INTERVAL_SECONDS ثانیه اجرا می‌شود."""
    db = SessionLocal()
    try:
        services.ensure_seed(db)
        result = services.refresh_market(db, force=True)
        services.evaluate_alerts(db)
        print(f"[scheduler] refresh ok — mode={result['mode']} updated={result['updated']}")
    except Exception as exc:  # noqa: BLE001
        print(f"[scheduler] refresh failed: {exc}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # جدول‌ها را می‌سازد (در پروژه واقعی بهتر است از Alembic استفاده کنی)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        services.ensure_seed(db)
        services.refresh_market(db, force=True)
    finally:
        db.close()

    from .config import get_settings

    scheduler.add_job(
        scheduled_refresh,
        "interval",
        seconds=get_settings().refresh_interval_seconds,
        id="refresh_prices",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="قیمت‌یاب API",
    description="ربات رصد قیمت طلا، سکه، دلار و ارز دیجیتال — نمونه‌کار Python/FastAPI",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["info"])
def root() -> dict:
    return {
        "name": "Ghimat-Yab (قیمت‌یاب)",
        "docs": "/docs",
        "endpoints": [
            "GET  /api/overview            — وضعیت بازار + قیمت لحظه‌ای + اسپارک‌لاین",
            "GET  /api/history/{symbol}    — تاریخچه + SMA20/50 + RSI14",
            "GET  /api/chart/{symbol}.png  — نمودار matplotlib",
            "POST /api/refresh             — رفرش دستی قیمت‌ها",
            "GET  /api/alerts              — فهرست هشدارها",
            "POST /api/alerts              — ثبت هشدار قیمت",
            "DELETE /api/alerts/{id}       — حذف هشدار",
        ],
        "assets": [a["symbol"] for a in ASSETS],
    }


@app.get("/api/overview", response_model=Overview, tags=["market"])
def overview(db: Session = Depends(get_db)) -> Overview:
    return services.get_overview(db)


@app.get("/api/history/{symbol}", response_model=History, tags=["market"])
def history(symbol: str, days: int = Query(default=30, alias="days"), db: Session = Depends(get_db)) -> History:
    data = services.get_history(db, symbol.upper(), days)
    if data is None:
        raise HTTPException(status_code=404, detail="دارایی یافت نشد")
    return data


@app.get("/api/chart/{symbol}.png", tags=["market"])
def chart_png(symbol: str, days: int = Query(default=30, alias="days"), db: Session = Depends(get_db)) -> Response:
    png = charting.render_chart_png(db, symbol.upper(), days)
    if png is None:
        raise HTTPException(status_code=404, detail="دارایی یافت نشد")
    return Response(content=png, media_type="image/png")


@app.post("/api/refresh", tags=["market"])
def refresh(db: Session = Depends(get_db)) -> dict:
    result = services.refresh_market(db, force=True)
    fired = services.evaluate_alerts(db)
    return {
        "mode": result["mode"],
        "fetched_at": result["fetched_at"].isoformat(),
        "updated": result["updated"],
        "fired_alerts": [f.model_dump(mode="json") for f in fired],
    }


@app.get("/api/alerts", response_model=list[AlertOut], tags=["alerts"])
def alerts_list(db: Session = Depends(get_db)) -> list[AlertOut]:
    return services.list_alerts(db)


@app.post("/api/alerts", response_model=AlertOut, tags=["alerts"])
def alerts_create(payload: AlertCreate, db: Session = Depends(get_db)) -> AlertOut:
    alert = services.create_alert(db, payload.symbol.upper(), payload.direction, payload.threshold)
    if alert is None:
        raise HTTPException(status_code=404, detail="دارایی یافت نشد")
    return alert


@app.delete("/api/alerts/{alert_id}", tags=["alerts"])
def alerts_delete(alert_id: int, db: Session = Depends(get_db)) -> dict:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="هشدار یافت نشد")
    db.delete(alert)
    db.commit()
    return {"ok": True}
