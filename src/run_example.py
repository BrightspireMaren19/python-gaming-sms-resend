import os

from verification_service import VerificationRequest, client_from_environment, example_models, resend_stuck_code


def main() -> None:
    message_id = os.environ.get("STUCK_MESSAGE_ID")
    if not message_id:
        raise RuntimeError("STUCK_MESSAGE_ID is required")
    asset, event, queue_item = example_models()
    result = resend_stuck_code(client_from_environment(), VerificationRequest(message_id))
    print({"asset": asset.asset_id, "event": event.title, "queue_reason": queue_item.reason, **result})


if __name__ == "__main__":
    main()
