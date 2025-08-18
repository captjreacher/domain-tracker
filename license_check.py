"""Simple license validation utilities."""
from __future__ import annotations

import hmac
import hashlib

# In a real-world scenario this secret would not be stored in the client but
# retrieved securely from a server. For demonstration purposes we keep it
# static here.
_SECRET = b"dotcomseekr-demo-secret"


def validate_license(key: str) -> bool:
    """Validate a signed license key.

    The expected license key format is ``payload:signature`` where the
    signature is a hexadecimal HMAC-SHA256 of the payload using a private
    secret. The payload can contain arbitrary identifying information (for
    example a username or e-mail).

    Parameters
    ----------
    key:
        The full license key string to validate.

    Returns
    -------
    bool
        ``True`` if the signature matches the payload, ``False`` otherwise.
    """
    if not key or ":" not in key:
        return False
    payload, provided_sig = key.rsplit(":", 1)
    expected_sig = hmac.new(_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    # ``compare_digest`` protects against timing attacks.
    return hmac.compare_digest(provided_sig.lower(), expected_sig.lower())


if __name__ == "__main__":  # pragma: no cover - manual utility
    import sys
    if len(sys.argv) != 2:
        print("Usage: python license_check.py <license-key>")
        raise SystemExit(1)
    if validate_license(sys.argv[1]):
        print("License key is valid")
    else:
        print("License key is INVALID")
        raise SystemExit(1)
