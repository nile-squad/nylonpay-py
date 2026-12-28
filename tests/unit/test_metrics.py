"""Unit tests for the metrics client: one signed request, exact numbers."""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Callable

import httpx
import pytest

from nylonpay import (
    AccountBalance,
    AverageProcessingTime,
    MonthlyLimit,
    NylonMetrics,
    create_nylon_metrics,
    create_nylon_pay,
    parse_error,
)
from nylonpay.signature import create_canonical_payload, create_signature

API_KEY = "npk_metrics"
API_SECRET = "nps_metrics"
BASE_URL = "https://unit.test/api/services"

METRICS = {
    "readAt": "2026-12-27T09:30:00.000Z",
    "wallets": [
        {
            "country": "UG",
            "currency": "UGX",
            "balance": "1250000.0001",
            "netCollected": "5400000",
            "netPaidOut": "3100000",
            "netWithdrawn": "1050000",
            "feesPaid": "162000.5",
            "averageProcessingTimeMs": {"all": 14200, "successful": 12100, "failed": 41000},
            "monthlyLimit": {
                "limit": "10000000",
                "used": "4200000",
                "reached": False,
                "resetsAt": "2026-12-31T21:00:00.000Z",
            },
            "accounts": [
                {
                    "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
                    "name": "Main",
                    "status": "active",
                    "currency": "UGX",
                    "balance": "1250000",
                },
                {
                    "id": "16fd2706-8baf-433b-82eb-8c7fada847da",
                    "name": "Shop",
                    "status": "resting",
                    "currency": "UGX",
                    "balance": "0.0001",
                },
            ],
        },
        {
            "country": "UG",
            "currency": "USD",
            "balance": "18.75",
            "netCollected": "18.75",
            "netPaidOut": "0",
            "netWithdrawn": "0",
            "feesPaid": "0.6",
            "averageProcessingTimeMs": {"all": None, "successful": None, "failed": None},
            "monthlyLimit": None,
            "accounts": [],
        },
    ],
}

Handler = Callable[[httpx.Request], httpx.Response]


def _answer_with_metrics(request: httpx.Request) -> httpx.Response:
    """Answer the way the backend does: the nonce inside the data, all of it signed."""
    bound = {**METRICS, "_requestNonce": request.headers["x-nylon-nonce"]}
    signature = hmac.new(
        API_SECRET.encode(), create_canonical_payload(bound).encode(), hashlib.sha256
    ).hexdigest()
    return httpx.Response(
        200,
        json={
            "status": True,
            "message": "OK",
            "data": {**bound, "_responseSignature": signature},
        },
    )


def _create_client(handler: Handler, **options) -> tuple[NylonMetrics, list[httpx.Request]]:
    """A metrics client whose requests are answered here and kept in the list."""
    requests: list[httpx.Request] = []

    def keep_and_answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    client = create_nylon_metrics(
        api_key=API_KEY,
        api_secret=API_SECRET,
        base_url=BASE_URL,
        http_client=httpx.Client(transport=httpx.MockTransport(keep_and_answer)),
        **options,
    )
    return client, requests


@pytest.mark.parametrize(
    ("api_key", "api_secret", "message"),
    [
        ("", API_SECRET, "api_key is required"),
        ("bad", API_SECRET, 'api_key must start with "npk_"'),
        (API_KEY, "", "api_secret is required"),
        (API_KEY, "bad", 'api_secret must start with "nps_"'),
    ],
)
def test_asks_for_the_same_key_pair_as_create_nylon_pay(api_key, api_secret, message):
    with pytest.raises(ValueError, match=message):
        create_nylon_metrics(api_key=api_key, api_secret=api_secret)


def test_returns_a_new_client_on_every_call():
    first = create_nylon_metrics(api_key=API_KEY, api_secret=API_SECRET)
    second = create_nylon_metrics(api_key=API_KEY, api_secret=API_SECRET)
    assert first is not second


def test_carries_get_metrics_alone_and_the_payment_client_does_not_carry_it():
    metrics, _ = _create_client(_answer_with_metrics)
    assert list(vars(metrics)) == ["get_metrics"]

    nylonpay = create_nylon_pay(api_key="npk_payments", api_secret="nps_payments", force=True)
    assert not hasattr(nylonpay, "get_metrics")


def test_sends_a_signed_request_that_names_nothing_but_the_action():
    metrics, requests = _create_client(_answer_with_metrics)
    metrics.get_metrics()

    assert len(requests) == 1
    [request] = requests
    body = json.loads(request.content)
    fingerprint = body["payload"]["_fingerprint"]
    assert str(request.url) == BASE_URL
    assert body == {
        "intent": "execute",
        "service": "sdk",
        "action": "sdk-get-metrics",
        "payload": {"_fingerprint": fingerprint},
    }
    assert request.headers["x-nylon-key"] == API_KEY
    assert request.headers["x-nylon-signature"] == create_signature(
        {
            "fingerprint": fingerprint,
            "nonce": request.headers["x-nylon-nonce"],
            "timestamp": request.headers["x-nylon-timestamp"],
            "payload": body["payload"],
            "secret": API_SECRET,
        }
    )


def test_returns_the_numbers_exactly_as_the_server_sent_them():
    metrics, _ = _create_client(_answer_with_metrics)
    result = metrics.get_metrics()

    assert result.is_ok
    assert result.value.read_at == "2026-12-27T09:30:00.000Z"
    ugx, usd = result.value.wallets

    assert (ugx.country, ugx.currency, ugx.balance) == ("UG", "UGX", "1250000.0001")
    assert ugx.net_collected == "5400000"
    assert ugx.net_paid_out == "3100000"
    assert ugx.net_withdrawn == "1050000"
    assert ugx.fees_paid == "162000.5"
    assert ugx.average_processing_time_ms == AverageProcessingTime(
        all=14200, successful=12100, failed=41000
    )
    assert ugx.monthly_limit == MonthlyLimit(
        limit="10000000", used="4200000", reached=False, resets_at="2026-12-31T21:00:00.000Z"
    )
    assert ugx.accounts == [
        AccountBalance(
            id="7c9e6679-7425-40de-944b-e07fc1f90ae7",
            name="Main",
            status="active",
            currency="UGX",
            balance="1250000",
        ),
        AccountBalance(
            id="16fd2706-8baf-433b-82eb-8c7fada847da",
            name="Shop",
            status="resting",
            currency="UGX",
            balance="0.0001",
        ),
    ]

    assert usd.balance == "18.75"
    assert usd.average_processing_time_ms == AverageProcessingTime(
        all=None, successful=None, failed=None
    )
    assert usd.monthly_limit is None
    assert usd.accounts == []


def _answer_500(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(500, json={"status": False, "message": "Something went wrong"})


def _drop_connection(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection dropped", request=request)


def _time_out(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


@pytest.mark.parametrize(
    ("handler", "reasons"),
    [
        (_answer_500, {"INTERNAL"}),
        (_drop_connection, {"SERVICES_DOWN", "NETWORK"}),
        (_time_out, {"TIMEOUT"}),
    ],
    ids=["after a 5xx", "after a dropped connection", "after a timeout"],
)
def test_sends_one_request_whatever_goes_wrong(handler, reasons):
    metrics, requests = _create_client(handler)
    result = metrics.get_metrics()

    assert result.is_err
    assert parse_error(result.error).reason in reasons
    assert len(requests) == 1


def test_hands_a_rate_limit_answer_to_on_error_once_and_returns_it():
    message = "Metrics can be read once every 5 minutes. Try again in about 3 minutes."
    reported = []

    def refuse(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "status": False,
                "message": f"{message} -- error-type: rate_limit",
                "data": {},
            },
        )

    metrics, requests = _create_client(refuse, on_error=reported.append)
    result = metrics.get_metrics()

    assert result.is_err
    error = parse_error(result.error)
    assert (error.reason, error.message) == ("RATE_LIMIT", message)
    assert [(e.reason, e.message) for e in reported] == [("RATE_LIMIT", message)]
    assert len(requests) == 1
