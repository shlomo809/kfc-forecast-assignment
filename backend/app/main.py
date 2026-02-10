from datetime import datetime, timedelta, date
from typing import Annotated

import asyncio
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, delete
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db, init_db, SessionLocal
from .models import Forecast, Product, Sale, Store
from .seed_data import ensure_stores_and_products, seed_sales_history
from . import schemas


app = FastAPI(title="KFC Forecast API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DbDep = Annotated[Session, Depends(get_db)]


@app.on_event("startup")
async def on_startup() -> None:
    init_db()
    # Seed demo data if the DB is empty to make the UI usable right away.
    with SessionLocal() as session:
        ensure_stores_and_products(session)
        seed_sales_history(session, days=settings.forecast.history_window_days)
        target_date = datetime.utcnow().date() + timedelta(days=1)
        existing = session.scalar(
            select(Forecast).where(Forecast.date == target_date).limit(1)
        )
        if not existing:
            _generate_forecasts_for_date(session, target_date)

    asyncio.create_task(_forecast_scheduler())


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.get("/api/stores", response_model=list[schemas.StoreRead])
def list_stores(db: DbDep) -> list[Store]:
    return db.scalars(select(Store)).all()


@app.post("/api/stores", response_model=schemas.StoreRead, status_code=201)
def create_store(payload: schemas.StoreCreate, db: DbDep) -> Store:
    store = Store(name=payload.name, location=payload.location)
    db.add(store)
    db.commit()
    db.refresh(store)
    return store


@app.get(
    "/api/stores/{store_id}/products",
    response_model=list[schemas.ProductRead],
)
def list_products(store_id: int, db: DbDep) -> list[Product]:
    store = db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return db.scalars(select(Product).where(Product.store_id == store_id)).all()


@app.post(
    "/api/stores/{store_id}/products",
    response_model=schemas.ProductRead,
    status_code=201,
)
def create_product(
    store_id: int,
    payload: schemas.ProductBase,
    db: DbDep,
) -> Product:
    store = db.get(Store, store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    product = Product(
        store_id=store_id,
        name=payload.name,
        category=payload.category,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.post("/api/sales/bulk", status_code=201)
def create_sales_bulk(payload: schemas.SalesBulkCreate, db: DbDep) -> dict:
    if not payload.sales:
        raise HTTPException(status_code=400, detail="No sales provided")
    for sale_in in payload.sales:
        sale = Sale(
            store_id=sale_in.store_id,
            product_id=sale_in.product_id,
            date=sale_in.date,
            hour=sale_in.hour,
            quantity=sale_in.quantity,
        )
        db.add(sale)
    db.commit()
    return {"inserted": len(payload.sales)}


@app.get("/api/forecasts", response_model=list[schemas.ForecastRead])
def get_forecasts(
    forecast_date: date,
    db: DbDep,
    store_id: int | None = None,
) -> list[schemas.ForecastRead]:
    query = (
        select(Forecast, Product, Store)
        .select_from(Forecast)
        .join(Product, Forecast.product_id == Product.id)
        .join(Store, Forecast.store_id == Store.id)
        .where(Forecast.date == forecast_date)
    )
    if store_id is not None:
        query = query.where(Forecast.store_id == store_id)

    rows = db.execute(query).all()
    result: list[schemas.ForecastRead] = []
    for forecast, product, store in rows:
        result.append(
            schemas.ForecastRead(
                store_id=store.id,
                store_name=store.name,
                product_id=product.id,
                product_name=product.name,
                date=forecast.date,
                hour=forecast.hour,
                predicted_quantity=forecast.predicted_quantity,
            )
        )
    return result


@app.post("/api/forecasts/generate")
def generate_forecasts_endpoint(
    db: DbDep,
    target_date: date | None = None,
) -> dict:
    if target_date is None:
        target_date = datetime.utcnow().date() + timedelta(days=1)
    _generate_forecasts_for_date(db, target_date)
    return {"status": "ok", "generated_for": str(target_date)}


def _generate_forecasts_for_date(db: Session, target_date: date) -> None:
    window_days = settings.forecast.history_window_days
    start_date = target_date - timedelta(days=window_days)

    # aggregate average quantity per store/product/hour in history window
    agg_stmt = (
        select(
            Sale.store_id,
            Sale.product_id,
            Sale.hour,
            func.avg(Sale.quantity).label("avg_qty"),
        )
        .where(Sale.date >= start_date, Sale.date < target_date)
        .group_by(Sale.store_id, Sale.product_id, Sale.hour)
    )
    aggregates = db.execute(agg_stmt).all()

    # clear existing forecasts for that date
    db.execute(delete(Forecast).where(Forecast.date == target_date))

    now = datetime.utcnow()
    for store_id, product_id, hour, avg_qty in aggregates:
        forecast = Forecast(
            store_id=store_id,
            product_id=product_id,
            date=target_date,
            hour=hour,
            predicted_quantity=int(round(avg_qty or 0)),
            generated_at=now,
        )
        db.add(forecast)

    db.commit()


async def _forecast_scheduler() -> None:
    """
    Simple daily scheduler that runs forecast generation for the next day.
    Uses UTC hour from config; not production-grade but sufficient for assignment.
    """
    while True:
        now = datetime.utcnow()
        target_hour = settings.forecast.generation_hour_utc
        if now.hour == target_hour:

            with next(get_db()) as db:
                _generate_forecasts_for_date(db, now.date() + timedelta(days=1))
            # sleep 1 hour to avoid double-run within same hour
            await asyncio.sleep(3600)
        else:
            # check again in 5 minutes
            await asyncio.sleep(300)

