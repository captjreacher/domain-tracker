import random
import time


def simple_mock_domain_check(domain_name, expired=False, pending_delete=False):
    """Return a mocked availability result for a domain."""
    time.sleep(0.05)  # Simulate latency
    price = round(random.uniform(5, 100), 2)
    status = "Taken (Mock)"
    if expired:
        status = "Expired (Mock)"
    elif pending_delete:
        status = "Pending Delete (Mock)"
    if "taken" in domain_name or "error" in domain_name or random.choice([False, False, False, True]):
        return False, status, price
    return True, "Available (Mock)", price
