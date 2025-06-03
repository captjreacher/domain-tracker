import time
import random
import smtplib # For sending emails
from email.mime.text import MIMEText # For constructing email messages

# --- Mocking requests library ---
class MockResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text

def mock_get(url):
    """Mocks an HTTP GET request."""
    # print(f"Mock HTTP GET: {url}") # Optional: for debugging backend
    time.sleep(0.05) # Simulate network latency
    # Simulate some domains being taken/erroring based on URL or randomly
    if "taken" in url or "error" in url or random.choice([True, False, False]): # Increased chance of success
        error_code = random.choice([404, 500, 403, 400]) # Added 400
        error_text = f"Simulated error page for status {error_code}"
        return MockResponse(error_code, error_text)
    return MockResponse(200, "Simulated success page")
# --- End Mocking ---

def is_domain_available(domain_name):
    """
    Simulates checking domain availability via an HTTP request.
    Returns a tuple (available, status_message).
    """
    response = mock_get(f"https://api.example.com/check?domain={domain_name}")

    if response.status_code in [200, 201]:
        return (True, "Available")
    else:
        # The is_domain_available function might be called with additional args in future:
        # is_domain_available(domain_name, registrar_choice, config)
        return (False, f"Failed: HTTP {response.status_code}")

SYSTEM_MAX_VARIATIONS_PER_KEYWORD = 500 # System-level limit

def check_domain(prefixes_str, base_keyword, suffixes_str, extensions_str,
                 max_available_to_find=0, registrar_choice=None, config=None, stop_event=None):
    """
    Generates domain variations based on prefixes, a base keyword, multiple suffixes, and extensions.
    Checks their availability and yields tuples: (variation, available, status_msg).
    Stops if max_available_to_find (for available domains) is reached for the keyword.
    Also stops if SYSTEM_MAX_VARIATIONS_PER_KEYWORD is reached for the keyword.
    A value of 0 or less for max_available_to_find means no limit for user.
    registrar_choice and config are for future use with live APIs.
    """
    if not base_keyword.strip():
        return

    parsed_prefixes = [p.strip() for p in prefixes_str.split(',') if p.strip()]
    if not parsed_prefixes:
        parsed_prefixes = [""] # Ensure at least one iteration for no prefix case

    parsed_suffixes = [s.strip() for s in suffixes_str.split(',') if s.strip()]
    if not parsed_suffixes:
        parsed_suffixes = [""] # Ensure at least one iteration for no suffix case

    parsed_extensions = [ext.strip() for ext in extensions_str.split(',') if ext.strip()]
    if not parsed_extensions:
        parsed_extensions = ["com", "net", "org"] # Default extensions

    available_found_count = 0
    variations_checked_count = 0

    for prefix_part in parsed_prefixes:
        if stop_event and stop_event.is_set():
            yield ("stopped", None, "Domain checking was stopped by the user.")
            return
        for suffix_part in parsed_suffixes:
            if stop_event and stop_event.is_set():
                yield ("stopped", None, "Domain checking was stopped by the user.")
                return
            current_name_parts = []
            if prefix_part:
                current_name_parts.append(prefix_part)
            current_name_parts.append(base_keyword)
            if suffix_part:
                current_name_parts.append(suffix_part)

            name_core = "".join(current_name_parts) # Assumes hyphens are part of input

            for ext_part in parsed_extensions:
                if stop_event and stop_event.is_set():
                    yield ("stopped", None, "Domain checking was stopped by the user.")
                    return

                if variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD:
                    # print(f"DEBUG: System max variations ({SYSTEM_MAX_VARIATIONS_PER_KEYWORD}) reached for {base_keyword}")
                    # Yield a more distinct tuple for system limit: ("system_limit", base_keyword, message_string)
                    yield ("system_limit", base_keyword, f"Checked {variations_checked_count} variations for '{base_keyword}'. System limit reached.")
                    return

                domain_to_check = f"{name_core}.{ext_part}"
                # Handle cases like user typing ".com" instead of "com"
                if ext_part.startswith(".") and name_core.endswith(ext_part.lstrip(".")): # Avoids "name..com"
                    pass # This case is tricky; f-string already handles it.
                elif ext_part.startswith("."):
                     domain_to_check = f"{name_core}{ext_part}"


                variations_checked_count += 1

                # Call is_domain_available, potentially passing registrar_choice and config in future
                is_avail, status_msg = is_domain_available(domain_to_check)
                                                           # registrar_choice, config)

                if is_avail:
                    available_found_count += 1
                    yield (domain_to_check, True, status_msg)
                    if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                        # print(f"DEBUG: User max available ({max_available_to_find}) reached for {base_keyword}")
                        return
                else:
                    yield (domain_to_check, False, status_msg)

def send_email(sender_email_addr, sender_password, recipient_email_addr,
               subject, body, smtp_server_host, smtp_server_port=465):
    """
    Sends an email using SMTP_SSL.
    Returns True on success, False on failure.
    """
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender_email_addr
    msg['To'] = recipient_email_addr

    try:
        print(f"Attempting to send email via {smtp_server_host}:{smtp_server_port} from {sender_email_addr} to {recipient_email_addr}") # Debug print
        with smtplib.SMTP_SSL(smtp_server_host, smtp_server_port) as smtp:
            smtp.login(sender_email_addr, sender_password)
            smtp.sendmail(sender_email_addr, [recipient_email_addr], msg.as_string())
        print("Email sent successfully through backend_logic!") # Debug print
        return True
    except Exception as e:
        # In a real app, log this exception properly.
        print(f"Error sending email through backend_logic: {e}")
        # Potentially print traceback:
        # import traceback
        # traceback.print_exc()
        return False
