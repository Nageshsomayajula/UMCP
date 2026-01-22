import json
import httpx
from datetime import datetime
from typing import Dict, Any

class AuditLogger:
    def __init__(self, log_endpoint: str, api_key: str):
        self.url = log_endpoint
        self.headers = {"X-API-Key": api_key, "Content-Type": "application/json"}

    async def log_event(self, event_type: str, payload: Dict[str, Any]):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": event_type,
            "payload": payload
        }
        async with httpx.AsyncClient() as client:
            await client.post(self.url + "/logs", json=log_entry, headers=self.headers)