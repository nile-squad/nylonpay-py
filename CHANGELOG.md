# Changelog

## 0.9.0

Upgrading from 0.8.0.

### Added

- `create_nylon_metrics(api_key=..., api_secret=...)` returns a client with one operation, `get_metrics()`: every wallet in your business with its balance, totals, average processing times, monthly limit and accounts, the same figures as the balance card on your dashboard. It takes a key of the type **Metrics (read only)**, created under API Settings. Nylon Pay answers once every 5 minutes for each business; sooner returns `RATE_LIMIT`. Amounts are decimal strings. New exported types: `NylonMetrics`, `NylonMetricsConfig`, `MerchantMetrics`, `WalletMetrics`, `AccountBalance`, `MonthlyLimit` and `AverageProcessingTime`.
- `verify_webhook_signature` accepts the longer HMAC-SHA-512 signature (128 lowercase hex characters) that every webhook carries in `x-nylon-signature-v2`, beside the one in `x-nylon-signature`.

### Fixed

- `verify_webhook_signature` returns `False` when the signature header is missing or holds characters outside ASCII. It raised `TypeError` before.
- `verify_webhook_signature` returns `False` when `secret` is empty or `None`, so a webhook secret you forgot to set never accepts a webhook.
- README: the webhook examples say to use your webhook secret, which is separate from your API secret.

## 0.8.0

Upgrading from 0.7.0.

### Added

- `sms={"message": ...}` on `collect_payment` and `collect_payment_and_resolve` sends your own text to the payer when the payment succeeds. The text is 1 to 160 characters after trimming, else a `validation` error. Each SMS costs 50 UGX from your main UGX wallet. If the wallet is short or SMS is unavailable for your account, the SMS is skipped and nothing is charged. With SMS Notifications on, your text replaces the standard success SMS. Sandbox payments never send. New exported type `CollectSms`.
- `"XAF"` in `Currency` for the Republic of Congo, on MTN and Airtel. Amounts are whole francs. `XAF` has no Nylon minimum, the same as `KES`, `TZS`, `RWF` and `CDF`.

### Fixed

- `py.typed` now ships inside the package, so type checkers read the SDK's types. It sat outside the package folder and was missing from the wheel.
- Keys in your `metadata` are sent exactly as you wrote them. `order_id` used to arrive as `orderId`, here and in the webhook that came back.
- A `200` answer that is not valid JSON is now an `INTERNAL` error after one try, with `retryable=False`. Before, `send` raised `JSONDecodeError`.
- `test_outcome` accepts `pin_invalid` and `prompt_expired`, the two sandbox outcomes the server already accepted. `FAILURE_CODES` and `SANDBOX_TEST_OUTCOMES` list them, so a transaction that failed with either now has a code your types know.
- `collect_payment_and_resolve` with `sms` now sends the text. The server ignored it before (needs the matching Nylon Pay server release).

- `normalize_phone` gives a local `XAF` number the Republic of Congo dial code `242` and keeps its leading `0`: `06 123 4567` becomes `242061234567`. `+242 06 123 4567` passes through as `242061234567`.

## 0.7.0

Upgrading from 0.6.2.

### Added

- Sandbox-only `prompt="pin"` on `collect_payment`, `collect_payment_and_resolve`, `make_payout` and `make_payout_and_resolve`. With a sandbox key the payment waits until the merchant types the customer's 5-digit PIN on the dashboard phone simulator (up to about 2 minutes, 3 tries). The PIN is one per merchant and works with every sandbox key of that merchant. Order when several sandbox options are set: `test_outcome` forces the result and `prompt` is ignored; `prompt` alone waits for the PIN; neither lets the sandbox decide on its own.

## 0.6.2

Upgrading from 0.6.1.

### Fixed

- Documentation only: removed em dashes from the README and the source docstrings, and reworded the few sentences that punctuation left awkward. No behavior change.

## 0.6.1

Upgrading from 0.6.0.

### Fixed

- The README's `on_hold` payout status no longer names internal review reasons or claims `status_text` explains why a payout is held. It now matches what a merchant sees: a payout on `on_hold` is waiting on review and completes on its own, and `status_text` carries the review sentence, for example "This payout is being reviewed and will complete shortly."
- The README's `processing` payout status no longer describes provider internals.

## 0.6.0

Upgrading from 0.5.1.

### Added

- `SdkError` uses ALL-CAPS `reason` (`AUTH`, `NETWORK`, `SERVICES_DOWN`, …). `NETWORK` means this machine is offline. `SERVICES_DOWN` means Nylon Pay did not complete the request. `category` and string `code` remain deprecated aliases this release.
- `on_error` in `create_nylon_pay` receives final structured operation errors for the SDK instance. A successful call skips further down-checks for about 5 minutes. If the last check is older than that, it checks again rather than treating Nylon as still down. After a failure, the next operation is checked before it is attempted.
- `get_status` now returns `id`, `operator_tid`, `failure_reason`, `failure_category`, `failure_code`, `status_text`, and `delayed`.
- Transaction and webhook snapshots carry Nylon failure fields. Webhook collections send `type: "collection"` plus `legacyType: "charge"`.
- `test_outcome` accepts Nylon failure-code literals. `parse_error` reads an optional `-- error-code:` suffix.
- Requests now send `x-nylon-features`, declaring what this client can parse. The backend withholds wire additions from clients that do not list them, so older releases keep receiving the message shape they were built against.
- `InvoiceResponse.invoice_number` may be `None`; `url` is a deprecated alias of `payment_link`.
- `on_hold` is a non-terminal status. Review-stage payouts keep polling; `status_text` explains why.

### Changed

- The default API address is now `https://api.nylonpay.com/api/services`. The original address, `https://api.nylonpay.nilesquad.com/api/services`, is still served; pass it as `base_url` to keep using it. Both are exported as `DEFAULT_BASE_URL` and `LEGACY_BASE_URL`. Earlier releases keep working unchanged.
- `normalize_phone` gives a 9-digit local number typed without its leading `0` the dial code for the payment currency (`712345678` with `TZS` becomes `255712345678`).
- `wait()` `on_delayed="return"` now fires when the backend marks a pending payment delayed (default remains `"wait"`).

### Fixed

- Client-side `test_outcome` validation now accepts the same Nylon failure codes the backend does. Types already listed them; the runtime check still rejected anything except `"success"` and `"fail"`.

### Notes

- Invoices need Level 2 verification in every currency. Below Level 2, creating an invoice returns an `account` error that a retry cannot fix.

## 0.5.1

Upgrading from 0.5.0. **Upgrade if your metadata keys are not plain ASCII.**

### Fixed, critical

- **Requests with non-Latin metadata keys failed authentication.** The canonical
  payload sorted object keys by UTF-16 **little-endian** bytes, which is not
  UTF-16 code-unit order: little-endian compares the low byte first, so `"Ā"`
  (U+0100) sorted before `"Z"` (U+005A) where the correct order is the reverse.
  Any sibling key set containing a character whose low byte is below `0x20`, Cyrillic, CJK, Latin Extended, emoji, was canonicalized differently from the
  server, so a correctly-formed request was rejected as an authentication
  failure. Sorting is now by UTF-16 **big-endian** bytes, which is equivalent to
  code-unit order.

  Pure-ASCII payloads were never affected, so most integrations saw nothing. If
  you passed metadata keys such as `{"Ярлык": ...}` or `{"一括": ...}` alongside
  another key, those calls failed and now succeed.

### Added

- The spec's canonical signing conformance vectors V1–V7 now ship as a unit test
  (spec requirement S19). They are generated from the reference implementation
  and verified against the backend's verifier, so this SDK is now pinned to the
  backend rather than only to itself. V7 covers the ordering bug above.

## 0.5.0

Upgrading from 0.4.0, the previously published release.

### Fixed, critical

- **Webhook verification failed for every genuine webhook on Python 3.10.**
  Nylon Pay stamps deliveries with an ISO 8601 timestamp ending in `Z`.
  `datetime.fromisoformat` only accepts that suffix from Python 3.11 onward, so
  on 3.10 the freshness check could not read the timestamp and fell through to
  its fail-closed branch, `verify_webhook_signature` returned `False` for
  authentic webhooks. If you are on Python 3.10 and worked around this with
  `tolerance_seconds=0`, you can now remove that workaround and get replay
  protection back.

### Security

- **Signed responses are now bound to the request that asked for them.** The
  backend echoes the request's nonce inside the signed payload and the SDK
  requires it to match. Previously any response the backend had ever produced
  stayed validly signed forever and could be replayed onto a later call for the
  same reference. **Requires a backend that echoes the nonce; it is deployed
  first.**
- **`tolerance_seconds=0` no longer disables webhook replay protection.** It now
  means a tolerance of zero seconds, maximum strictness. Reaching for `0` to
  mean "strictest" previously turned the freshness check off entirely, silently.
  Pass `DISABLE_FRESHNESS_CHECK` to opt out deliberately.
- **The response body size cap is enforced while reading.** The transport now
  streams the response and aborts once the cap is exceeded; the old check read
  `Content-Length` after httpx had already buffered the whole body, so it never
  bounded peak memory and did nothing at all for a chunked response.
- **`reference` validation now uses whole-string matching.** Python's `$` also
  matches before a trailing newline, so `"<uuid>\n"` was accepted here while the
  TypeScript SDK rejected it, the reference is a cross-language contract and an
  idempotency key.

### Breaking

- **`InvoiceItem.amount` renamed to `unit_price`** (`unitPrice` on the wire).
  The backend has always required it under that name; the SDK dataclass and the
  spec both said `amount`, so `create_invoice` with line items failed
  validation for every merchant who followed the documented shape. Rename the
  field in your item objects, the value is unchanged (price per unit, smallest
  currency unit).
- **`tolerance_seconds=0` flips meaning** (see Security above).
- **`WebhookTransactionSnapshot` field types now match what the backend
  actually sends.** `amount` and `currency` are `str | None`; `type`, `method`,
  and `mode` are `T | None`. These fields could always arrive null.
  `transactionId` and `status` are always present, so use them to reconcile with
  `get_status`.
- **`WebhookTransactionSnapshot.statusText` removed.** The webhook payload never
  carried it. It remains on the `Transaction` shape, where it is genuinely sent.
- **Signature casing is unchanged but now deliberate.** Signatures have one form
  on the wire: lowercase hex, and any other spelling is rejected. This was
  already the behavior; it is now a stated guarantee shared with the TypeScript
  SDK rather than an accident of string comparison.

### Notes

- The standalone `verify_webhook_signature` takes a single `VerifyWebhookInput`.
  The client method `nylonpay.verify_webhook_signature(...)` is the
  keyword-argument form of the same check. Earlier documentation showed keyword
  arguments on the standalone function, which raises `TypeError`.
