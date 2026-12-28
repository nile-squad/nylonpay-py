"""The checks every client runs on its key pair before it sends anything.

The payment client and the metrics client take keys that look alike, so one set
of checks keeps them from disagreeing about what a well-formed key is. The
server decides what a key may do.
"""

from __future__ import annotations


def check_credentials(*, api_key: str, api_secret: str) -> None:
    """Raise ``ValueError`` when a key or its secret is missing or malformed."""
    if not api_key:
        raise ValueError("api_key is required")
    if not api_key.startswith("npk_"):
        raise ValueError('api_key must start with "npk_"')
    if not api_secret:
        raise ValueError("api_secret is required")
    if not api_secret.startswith("nps_"):
        raise ValueError('api_secret must start with "nps_"')
