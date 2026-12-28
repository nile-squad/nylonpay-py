"""Public types of the read-only metrics client.

Amounts are decimal strings in the wallet's own currency, because a balance can
carry decimals that a ``float`` would lose. ``decimal.Decimal(wallet.balance)``
reads one exactly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import httpx

from .slang import Result
from .types import Currency, SdkErrorHandler


@dataclass(frozen=True)
class NylonMetricsConfig:
    """Settings for :func:`create_nylon_metrics`.

    ``api_key`` is a metrics key. Every other kind of key is refused by the
    server.
    """

    api_key: str
    api_secret: str
    base_url: str | None = None
    timeout_ms: int | None = None
    http_client: httpx.Client | None = None
    on_error: SdkErrorHandler | None = None


@dataclass(frozen=True)
class AccountBalance:
    """One account under a wallet, with its balance."""

    id: str
    name: str
    #: "active" or "suspended" today. Treat any other value as not active.
    status: str
    currency: Currency
    balance: str


@dataclass(frozen=True)
class MonthlyLimit:
    """How much of a wallet's monthly limit is used."""

    limit: str
    #: Counted toward the limit so far this month.
    used: str
    reached: bool
    #: When the count starts again. ISO 8601.
    resets_at: str


@dataclass(frozen=True)
class AverageProcessingTime:
    """How long payments took to finish, in whole milliseconds.

    A part is ``None`` while no payment has finished that way.
    """

    all: int | None
    successful: int | None
    failed: int | None


@dataclass(frozen=True)
class WalletMetrics:
    """One wallet: its balance, its totals and the accounts under it."""

    #: ISO 3166 two-letter code of the wallet's country.
    country: str
    currency: Currency
    #: The wallet's balance as the dashboard shows it.
    balance: str
    #: What came in, less the fees the merchant paid on it.
    net_collected: str
    #: What went out in payouts, with their fees.
    net_paid_out: str
    #: What was withdrawn, with its fees.
    net_withdrawn: str
    #: Every Nylon Pay fee on the wallet.
    fees_paid: str
    average_processing_time_ms: AverageProcessingTime
    #: ``None`` on a wallet that carries no monthly limit.
    monthly_limit: MonthlyLimit | None
    accounts: list[AccountBalance]


@dataclass(frozen=True)
class MerchantMetrics:
    """Every wallet in the business the metrics key belongs to."""

    #: When Nylon Pay read these numbers. ISO 8601.
    read_at: str
    wallets: list[WalletMetrics]


@runtime_checkable
class NylonMetrics(Protocol):
    """The read-only client returned by :func:`create_nylon_metrics`."""

    def get_metrics(self) -> Result[MerchantMetrics, str]:
        """Read every wallet in the business: balances, totals and accounts.

        Nylon Pay answers once every 5 minutes for each business. A call inside
        that time fails with the reason ``RATE_LIMIT``, and the message says how
        long to wait. Each call sends one request.
        """
        ...
