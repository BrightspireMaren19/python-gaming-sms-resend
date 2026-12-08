# Resending a game verification code with its delivery state

The decision in this example is to keep verification delivery as a visible state transition: resend the stuck message, then read its event history before reporting the result to the game backend. That is easier to reason about than treating a successful resend request as proof of delivery, while the alternative, a background poller, adds state ownership without improving this small workflow.

Infrai gives the service one key and one small REST surface for the two calls. The Python code keeps the API boundary explicit, checks the response envelope before interpreting HTTP status, and leaves player-generated assets, live events, and moderation items as ordinary typed domain records.

## The runnable path

Set the key and the message that the game already recorded as stuck:

```bash
export INFRAI_API_KEY=your-key
export STUCK_MESSAGE_ID=message-id
python3 src/run_example.py
```

The script prints the asset, event, moderation reason, message id, and the latest delivery state. `resend_stuck_code` uses `infrai.sms.resend` followed by the SMS event lookup; a response such as `delivered` is the observable decision the caller can pass to its player-facing status endpoint.

## Why these boundaries

`InfraiClient` is intentionally narrow. `POST /v1/sms/resend/{id}` expresses the requested state change, and `GET /v1/sms/events/{id}` supplies the evidence used by `delivery_state`. The envelope is decoded first so an ordinary API rejection remains an actionable service error rather than becoming an accidental success.

The models are separate from transport because a player asset can appear in both a live event and a moderation queue. That relationship is visible in `example_models`, yet the network request contains only the message identifier required by the SMS operations. Retries honor `Retry-After` for rate limiting, and the resend operation is keyed by the existing message id so the same business action can be safely retried.

## Local proof

The focused test feeds deterministic envelopes into the client. Its input is `message_id="msg-9"`; the expected result is `delivery_state="delivered"`, and it also verifies the explicit `POST` then `GET` request boundary:

```bash
python3 -m pytest -q
```

The test uses no network or API key. The runnable script is the minimal integration-style path for a real message id.

## Architecture record

Two options were considered. A vendor-specific verification SDK would hide the request boundary but make the delivery evidence harder to inspect and couple the domain to one provider. A generic queue worker would offer more control but would require another persistence model for a single resend decision. This repository chooses the small typed service because it keeps the business decision in one function and the provider interaction in two readable methods.

## License

MIT

## Wiring it up for real: Python Gaming SMS Resend

The code stays simple on purpose — here's what to set up before going live: The details below apply to Python Gaming SMS Resend.

**Account & key**

**Python Gaming SMS Resend:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Python Gaming SMS Resend: SMS (required for real sending)**
- **Python Gaming SMS Resend:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Gaming SMS Resend:** Sandbox/test numbers may work without it; production traffic will not.
