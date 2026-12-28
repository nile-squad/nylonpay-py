"""Constants and defaults for the Nylon Pay SDK.

These values define the SDK's operational envelope, timeouts, retry limits,
polling cadence, and validation thresholds. They're derived from the SDK
spec (v1.3.0) which sets these as cross-language invariants: every SDK
implementation (TypeScript, Python, future languages) must enforce the same
minimums and defaults so backend behavior is predictable regardless of
which language the merchant integrates with.

Defaults are overridable via ``NylonPayConfig``, merchants with slow
networks or long-running payment flows can widen timeouts and poll limits
without touching the spec-mandated validation thresholds (min amounts,
reference length).
"""

from __future__ import annotations

# --- Defaults (overridable via NylonPayConfig) ---

DEFAULT_BASE_URL = "https://api.nylonpay.com/api/services"
# The original production URL. Still served, so existing integrations keep
# working; pass it as ``base_url`` to stay on it.
LEGACY_BASE_URL = "https://api.nylonpay.nilesquad.com/api/services"
DEFAULT_TIMEOUT_MS = 90_000
DEFAULT_MAX_RETRIES = 3
DEFAULT_MAX_POLL_INTERVAL_MS = 2_000
DEFAULT_MAX_POLL_DURATION_MS = None
DEFAULT_MAX_POLL_ATTEMPTS = None

POLL_JITTER_MS = 250

# --- Reachability ---

REACHABILITY_SUCCESS_FRESH_MS = 5 * 60 * 1000
REACHABILITY_DOWN_RECHECK_MS = 15_000
REACHABILITY_PROBE_TIMEOUT_MS = 3_000
UNREACHABLE_CODE = "unreachable"
UNREACHABLE_HOST_OFFLINE = "host has no internet connection"
UNREACHABLE_NYLON_DOWN = "Nylon Pay services seem to be down"

# --- Internal constants ---

SDK_SERVICE = "sdk"

SDK_ACTIONS = {
    "collect_payment": "sdk-collect-payment",
    "collect_payment_and_resolve": "sdk-collect-payment-and-resolve",
    "make_payout": "sdk-make-payout",
    "make_payout_and_resolve": "sdk-make-payout-and-resolve",
    "pay_bill": "sdk-pay-bill",
    "buy_airtime": "sdk-buy-airtime",
    "get_status": "sdk-get-status",
    "get_transaction": "sdk-get-transaction",
    "list_transactions": "sdk-list-transactions",
    "verify_phone": "sdk-verify-phone",
    "create_invoice": "sdk-create-invoice",
    "get_metrics": "sdk-get-metrics",
}

RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})

# --- Validation constants ---

MIN_COLLECTION_AMOUNT = 500
MIN_DISBURSEMENT_AMOUNT = 5000
NO_NYLON_FLOOR_CURRENCIES = frozenset({"CDF", "KES", "RWF", "TZS", "XAF"})


def has_no_nylon_floor(currency: str) -> bool:
    return currency.upper() in NO_NYLON_FLOOR_CURRENCIES
