# utils.py (new file, or put in backend_logic.py)

def can_use_live_check(config: dict) -> bool:
    """
    Returns True if live domain checks (e.g., Namecheap API) can be used,
    based on the config dictionary. Returns False otherwise.
    """
    if not config:
        return False
    creds = config.get("user_preferences", {})
    return bool(
        creds.get("namecheap_api_key")
        and creds.get("namecheap_api_username")
        and creds.get("namecheap_client_ip")
    )
