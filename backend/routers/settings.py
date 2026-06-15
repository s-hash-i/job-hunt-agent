from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.database import get_config, set_config, get_conn

router = APIRouter()

class ConfigUpdate(BaseModel):
    value: str

@router.get("")
def get_all_settings():
    conn = get_conn()
    rows = conn.execute("SELECT key, value, updated_at FROM search_config").fetchall()
    conn.close()
    return {row["key"]: {"value": row["value"], "updated_at": row["updated_at"]} for row in rows}

@router.get("/{key}")
def get_setting(key: str):
    value = get_config(key)
    return {"key": key, "value": value}

@router.put("/{key}")
def update_setting(key: str, body: ConfigUpdate):
    set_config(key, body.value)
    return {"ok": True, "key": key, "value": body.value}
