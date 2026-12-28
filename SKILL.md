---
name: nylonpay-py
description: Use when integrating Nylon Pay into a server-side Python app, collecting payments, sending payouts, checking transaction status, verifying phone numbers, creating hosted invoices, reading balances and totals, or verifying webhook signatures via the nylonpay-py SDK.
---

# Nylon Pay Python SDK

Server-side SDK for Nylon Pay. Python 3.10+. Published as `nylonpay-py`
(`pip install nylonpay-py`). Import package name: `nylonpay`.

Integration flows (language-agnostic):
[Nylon Pay integration skill](https://docs.nylonpay.com/docs/skills).
This file covers Python setup and syntax. Names are snake_case.
Hub: [nylonpay-overview](https://github.com/nile-squad/nylonpay-overview).

## Setup

```bash
pip install nylonpay-py
```

```python
from nylonpay import create_nylon_pay, parse_error

def on_error(error):
    if error.reason == "SERVICES_DOWN":
        pause_payment_attempts(error.message)

nylonpay = create_nylon_pay(
    api_key="npk_...",
    api_secret="nps_...",
    on_error=on_error,
)
```

- Server-side only. Never ship `api_secret` to a browser or mobile client.
- Test vs live mode comes from the **key**. Use your sandbox key for test
  transactions and your live key for real money.
- With a sandbox key, pass `test_outcome="success"` or `test_outcome="fail"` on
  `collect_payment`, `collect_payment_and_resolve`, `make_payout` or
  `make_payout_and_resolve` to force the result. Omit it and the sandbox decides
  at random, so a test expecting one outcome becomes flaky. Any other value
  raises a `validation` error, and so does using it with a live key.
- With a sandbox key, `prompt="pin"` holds a test payment until the merchant
  types the customer's 5-digit PIN, shown on the dashboard phone simulator. The
  PIN is one per merchant and works with every sandbox key of that merchant. The
  wait is up to about 2 minutes with 3 tries. `test_outcome` wins if both are set. The
  `*_and_resolve` calls can wait about 2 minutes with `prompt`, so raise
  `max_poll_duration_ms` above that if you cap polling.
- Amounts are integers in the currency's smallest tracked unit (for example `10000`).
- Supported currencies: `USD`, `EUR`, `GBP`, `KES`, `UGX`, `TZS`, `RWF`, `CDF`, `XAF`.
- Nested inputs (`customer`, `destination`, `items`) accept plain dicts.

## Result type, read before writing any call

Sync operations return a `Result`. **Always branch on `is_ok` before touching `.value`.**

```python
result = nylonpay.get_status(reference="550e8400-e29b-41d4-a716-446655440000")
if not result.is_ok:
    error = parse_error(result.error)  # message, retryable, reason, ...
    if error.retryable:
        pass  # safe to retry
    return
print(result.value.status)
```

## Choosing an operation

| Goal | Use | Shape |
|---|---|---|
| Take money, react to live updates | `collect_payment` | `PaymentInstance` (events) |
| Take money, await final state | `collect_payment_and_resolve` | `Result` |
| Send money, react to live updates | `make_payout` | `PaymentInstance` (`destination["phone"]` required) |
| Send money, await final state | `make_payout_and_resolve` | `Result` (`destination["phone"]` required) |
| One-shot status | `get_status` | `Result` |
| Full transaction record | `get_transaction` | `Result` (`id` or `reference`) |
| Pre-validate phone / get name | `verify_phone` | `Result` |
| Hosted payment link (cards, Level 2 KYC) | `create_invoice` | `Result` with `.payment_link` |
| Authenticate webhook | `verify_webhook_signature` | `bool` |
| Read balances and totals | `get_metrics` on the metrics client | `Result` with `.wallets` |

Prefer `*_and_resolve` for simple request/response flows. Use event-driven
`PaymentInstance` when you need progressive status updates.

## Event-driven flow

```python
import uuid

payment = nylonpay.collect_payment(
    amount=10000,
    currency="UGX",
    customer={"name": "Jane", "phone_number": "+256700000000"},
    description="Order #1234",
    method="mobileMoney",
    reference=str(uuid.uuid4()),  # one per payment. Save it with the order
)

payment.on("success", lambda data: fulfill_order(data.transaction))
payment.on("failed", lambda data: notify_customer(data.error))
tx = payment.wait()  # transaction or None, does not raise on failure
```

Events: `processing`, `success`, `failed`, `cancelled`, `error`.

Use `on_error` in `create_nylon_pay` for one handler across all operations. A
`NETWORK` error means this machine is offline. `SERVICES_DOWN` means Nylon Pay did
not complete the request.

## Webhooks

Verify on the **raw request body** before trusting any webhook. The signature is
the value of `x-nylon-signature-v2`, or of `x-nylon-signature`:

```python
import os
from nylonpay import VerifyWebhookInput, verify_webhook_signature

is_valid = verify_webhook_signature(
    VerifyWebhookInput(
        payload=raw_body,  # bytes/str, not re-serialized JSON
        signature=request.headers.get("x-nylon-signature-v2"),
        secret=os.environ["NYLONPAY_WEBHOOK_SECRET"],
    )
)
if not is_valid:
    return Response(status_code=401)
```

The standalone function takes one `VerifyWebhookInput`. The keyword-argument
form is the client method: `nylonpay.verify_webhook_signature(payload=..., signature=..., secret=...)`.

## Metrics

Balances and totals come from a separate client with its own kind of key, type
**Metrics (read only)** under API Settings on the dashboard:

```python
import os
from nylonpay import create_nylon_metrics

metrics = create_nylon_metrics(
    api_key=os.environ["NYLONPAY_METRICS_KEY"],
    api_secret=os.environ["NYLONPAY_METRICS_SECRET"],
)
result = metrics.get_metrics()
if result.is_ok:
    save_balances(result.value.wallets, result.value.read_at)
```

- Live only. A payment key or a sandbox key on this client returns `AUTH`, and so
  does a metrics key on `create_nylon_pay`.
- One read every 5 minutes for each business. Sooner returns `RATE_LIMIT`. Read on
  a schedule, save the answer, and show the saved copy.
- Amounts are decimal strings such as `"18.75"`. Read them with
  `decimal.Decimal`; `float()` can lose cents.
- An account `status` is `"active"` or `"suspended"` today. Treat any other value
  as not active.

## Gotchas

- Use the raw, unparsed body for `verify_webhook_signature`.
- Card payments only via hosted `create_invoice` (read `.payment_link`).
- `sms={"message": ...}` on `collect_payment` or `collect_payment_and_resolve`
  sends your own text to the payer when the payment succeeds. The text is 1 to 160
  characters after trimming, else a validation error. Each SMS costs 50 UGX from
  the main UGX wallet; with a short wallet the SMS is skipped and nothing is
  charged. Sandbox payments never send.
- Idempotency: pass a stable UUID `reference` you own, or omit it for an
  auto-generated UUID v4. Non-UUID values raise a validation error.
- Field names are snake_case (`phone_number`, `api_key`, `payment_link`).
- Spec: [Nylon Pay SDK Spec](https://github.com/nile-squad/specs/blob/main/nylonpay-sdk-spec/spec.md).

## Other language SDKs

| Language | Package | SDK skill |
|---|---|---|
| TypeScript | [`@nile-squad/nylonpay-ts`](https://github.com/nile-squad/nylonpay-ts) | [SKILL.md](https://github.com/nile-squad/nylonpay-ts/blob/main/SKILL.md) |
| PHP | [`nile-squad/nylonpay-php`](https://github.com/nile-squad/nylonpay-php) | [SKILL.md](https://github.com/nile-squad/nylonpay-php/blob/main/SKILL.md) |

Integration skill: [docs](https://docs.nylonpay.com/docs/skills).
Example prompts: [docs](https://docs.nylonpay.com/docs/skills/example-prompts).
Hub: [nylonpay-overview](https://github.com/nile-squad/nylonpay-overview).
