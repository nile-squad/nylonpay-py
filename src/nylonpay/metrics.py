"""Factory function to create a read-only metrics client.

A metrics key reads balances and totals and does nothing else, so the code that
holds one gets a client with no payment operation to call.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from .check_credentials import check_credentials
from .config import DEFAULT_BASE_URL, DEFAULT_TIMEOUT_MS, SDK_ACTIONS
from .metrics_types import (
    AccountBalance,
    MerchantMetrics,
    MonthlyLimit,
    NylonMetrics,
    NylonMetricsConfig,
    WalletMetrics,
)
from .slang import Err, Ok, Result
from .transport import create_transport
from .wire import from_wire

# The server answers one metrics request every 5 minutes for each business, so a
# repeat is refused and would hide the first error behind a RATE_LIMIT.
_METRICS_RETRIES = 0


def create_nylon_metrics(**kwargs: Any) -> NylonMetrics:
    """Create a metrics client. Returns a new client on every call.

    Accepts keyword arguments matching :class:`NylonMetricsConfig` fields. Make
    the key under API Settings on your dashboard, with the type
    "Metrics (read only)".

    Raises ``ValueError`` if ``api_key`` is missing or doesn't start with
    ``npk_``, or ``api_secret`` is missing or doesn't start with ``nps_``.

    Example::

        metrics = create_nylon_metrics(
            api_key=os.environ["NYLONPAY_METRICS_KEY"],
            api_secret=os.environ["NYLONPAY_METRICS_SECRET"],
        )
        result = metrics.get_metrics()
    """
    config = NylonMetricsConfig(**kwargs)
    check_credentials(api_key=config.api_key, api_secret=config.api_secret)

    transport = create_transport(
        {
            "api_key": config.api_key,
            "api_secret": config.api_secret,
            "base_url": config.base_url or DEFAULT_BASE_URL,
            "timeout_ms": config.timeout_ms or DEFAULT_TIMEOUT_MS,
            "max_retries": _METRICS_RETRIES,
            "http_client": config.http_client,
            "on_error": config.on_error,
        }
    )

    def get_metrics() -> Result[MerchantMetrics, str]:
        result = transport["send"]({"action": SDK_ACTIONS["get_metrics"], "payload": {}})
        if result.is_ok:
            return Ok(_read_metrics(result.value))
        return Err(result.error)

    return cast("NylonMetrics", SimpleNamespace(get_metrics=get_metrics))


def _read_metrics(data: dict[str, Any]) -> MerchantMetrics:
    return from_wire(
        MerchantMetrics,
        {**data, "wallets": [_read_wallet(wallet) for wallet in data["wallets"]]},
    )


def _read_wallet(wallet: dict[str, Any]) -> WalletMetrics:
    limit = wallet["monthlyLimit"]
    return from_wire(
        WalletMetrics,
        {
            **wallet,
            "monthlyLimit": None if limit is None else from_wire(MonthlyLimit, limit),
            "accounts": [from_wire(AccountBalance, account) for account in wallet["accounts"]],
        },
    )
