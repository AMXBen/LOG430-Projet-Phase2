"""API catalogue — GET /v1/catalog/plans."""

from __future__ import annotations

from fastapi import APIRouter
from cantelcox_common.errors import DomainError

from app.infrastructure.cache import cache_get, cache_set
from app.infrastructure.database import PlanModel, SessionLocal

router = APIRouter()


def _serialize(plan: PlanModel) -> dict:
    return {
        "id": plan.id,
        "code": plan.code,
        "name": plan.name,
        "description": plan.description,
        "monthly_price": float(plan.monthly_price),
        "voice_minutes": plan.voice_minutes,
        "sms_count": plan.sms_count,
        "data_mb": plan.data_mb,
        "plan_type": plan.plan_type,
        "version": plan.version,
    }


@router.get("/v1/catalog/plans")
def list_plans():
    cached = cache_get("catalog:plans:all")
    if cached:
        return {"plans": cached, "cached": True}
    with SessionLocal() as session:
        plans = session.query(PlanModel).all()
        data = [_serialize(p) for p in plans]
    cache_set("catalog:plans:all", data)
    return {"plans": data, "cached": False}


@router.get("/v1/catalog/plans/{plan_id}")
def get_plan(plan_id: str):
    cache_key = f"catalog:plan:{plan_id}"
    cached = cache_get(cache_key)
    if cached:
        return {**cached, "cached": True}
    with SessionLocal() as session:
        plan = session.get(PlanModel, plan_id)
        if not plan:
            raise DomainError("PLAN_NOT_FOUND", "Forfait introuvable", 404)
        data = _serialize(plan)
    cache_set(cache_key, data)
    return {**data, "cached": False}
