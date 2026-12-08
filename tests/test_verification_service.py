import json

from src.verification_service import InfraiClient, VerificationRequest, resend_stuck_code


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.body


def test_resend_then_events_surfaces_delivered_state():
    calls = []

    def opener(request):
        calls.append((request.method, request.full_url))
        if request.full_url.endswith("/resend/msg-9"):
            return FakeResponse({"ok": True, "data": {}})
        return FakeResponse({"ok": True, "data": {"events": [{"status": "delivered"}]}})

    result = resend_stuck_code(InfraiClient("test-key", opener), VerificationRequest("msg-9"))

    assert result == {"message_id": "msg-9", "delivery_state": "delivered"}
    assert calls == [
        ("POST", "https://api.infrai.cc/v1/sms/resend/msg-9"),
        ("GET", "https://api.infrai.cc/v1/sms/events/msg-9"),
    ]
