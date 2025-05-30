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
        return (False, f"Failed: HTTP {response.status_code}")

def check_domain(base_keyword, tlds_str, suffixes_str, max_available_to_find=0):
    """
    Generates domain variations and checks their availability.
    Yields tuples: (variation, available, status_msg).
    Stops if max_available_to_find (for available domains) is reached for the keyword.
    A value of 0 or less for max_available_to_find means no limit.
    """
    if not base_keyword:
        return

    available_found_count = 0
    tlds = [tld.strip() for tld in tlds_str.split(',') if tld.strip()]
    if not tlds:
        tlds = ["com", "net", "org"]

    raw_suffixes = [suffix.strip() for suffix in suffixes_str.split(',') if suffix.strip()]
    suffixes = []
    for s in raw_suffixes:
        if s and not s.startswith("-"):
            suffixes.append("-" + s)
        elif s:
            suffixes.append(s)

    base_tld_variations = [] # To store base .tld variations to append suffixes to them

    # First pass: TLDs only
    for tld in tlds:
        current_domain_to_check = f"{base_keyword}.{tld}"
        base_tld_variations.append(current_domain_to_check) # Store for suffix pass

        is_avail, status_msg = is_domain_available(current_domain_to_check)
        if is_avail:
            available_found_count += 1
            yield (current_domain_to_check, True, status_msg)
            if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                # print(f"DEBUG: Reached max available ({max_available_to_find}) for {base_keyword} after TLD check.")
                return # Stop processing for this base_keyword
        else:
            yield (current_domain_to_check, False, status_msg)

    # Second pass: Suffixes (applied to each base_tld_variation)
    for base_tld_name in base_tld_variations:
        for suffix in suffixes:
            if suffix: # Ensure suffix is not empty
                current_domain_to_check = f"{base_tld_name}{suffix}"
                is_avail, status_msg = is_domain_available(current_domain_to_check)
                if is_avail:
                    available_found_count += 1
                    yield (current_domain_to_check, True, status_msg)
                    if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                        # print(f"DEBUG: Reached max available ({max_available_to_find}) for {base_keyword} after suffix check.")
                        return # Stop processing for this base_keyword
                else:
                    yield (current_domain_to_check, False, status_msg)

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
