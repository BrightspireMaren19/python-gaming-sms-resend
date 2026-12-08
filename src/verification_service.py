"""A small game verification workflow with local domain models."""

from dataclasses import dataclass
import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class PlayerAsset:
    player_id: str
    asset_id: str
    kind: str


@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    title: str
    asset_id: str


@dataclass(frozen=True)
class ModerationItem:
    asset_id: str
    reason: str
    priority: int


@dataclass(frozen=True)
class VerificationRequest:
    message_id: str


class InfraiError(RuntimeError):
    def __init__(self, error: dict[str, Any], status: int):
        super().__init__(error.get("message", error.get("code", "request failed")))
        self.error = error
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, opener=urlopen):
        self.api_key = api_key
        self.opener = opener

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        request = Request(
            "https://api.infrai.cc" + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except HTTPError as exc:
                status = exc.code
                envelope = json.loads(exc.read().decode())
                if status == 429 and attempt < 2:
                    delay = int(exc.headers.get("Retry-After", "1"))
                    time.sleep(delay * (2**attempt))
                    continue
                if status >= 500:
                    raise InfraiError(envelope.get("error", {}), status)
                if not envelope.get("ok"):
                    raise InfraiError(envelope.get("error", {}), status)
                return envelope
            except URLError as exc:
                raise InfraiError({"message": str(exc)}, 503) from exc
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error", {}), status)
            return envelope
        raise InfraiError({"message": "retry limit reached"}, 429)

    def resend(self, message_id: str) -> dict[str, Any]:
        # The copied call-site idiom is infrai.sms.resend.
        return self._request("POST", f"/v1/sms/resend/{message_id}")

    def events(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/sms/events/{message_id}")


def delivery_state(events: list[dict[str, Any]]) -> str:
    """Choose the latest observable state, with a useful default for a new send."""
    if not events:
        return "queued"
    return str(events[-1].get("status", "queued"))


def resend_stuck_code(client: InfraiClient, request: VerificationRequest) -> dict[str, str]:
    client.resend(request.message_id)
    envelope = client.events(request.message_id)
    events = envelope.get("data", {}).get("events", [])
    return {"message_id": request.message_id, "delivery_state": delivery_state(events)}


def example_models() -> tuple[PlayerAsset, LiveEvent, ModerationItem]:
    asset = PlayerAsset("player-42", "skin-ember", "character-skin")
    return asset, LiveEvent("event-7", "Arena showcase", asset.asset_id), ModerationItem(asset.asset_id, "new upload", 2)


def client_from_environment() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiClient(key)
