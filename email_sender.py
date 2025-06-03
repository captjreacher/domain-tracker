import smtplib
from email.mime.text import MIMEText
import sched
import time
import random # For placeholder domain availability

# --- Mocking requests library for this subtask ---
class MockResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text

def mock_get(url):
    """Mocks an HTTP GET request."""
    print(f"Mock HTTP GET: {url}")
    time.sleep(0.05) # Simulate network latency
    if "taken" in url or random.choice([True, False]): # Simulate some domains being taken/erroring
        # Simulate different error codes
        error_code = random.choice([404, 500, 403])
        error_text = f"Simulated error page for status {error_code}"
        return MockResponse(error_code, error_text)
    return MockResponse(200, "Simulated success page")
# --- End Mocking ---

# Global user_email for send_email function
user_email = "sender@example.com"
# Global delay for scheduler
delay = 60 * 60  # Check domains every hour (in seconds)

# Global scheduler instance
scheduler = sched.scheduler(time.time, time.sleep)

def is_domain_available(domain_name):
    """
    Simulates checking domain availability via an HTTP request.
    Returns a tuple (available, status_message).
    This function will now include the specific error message structure to be modified.
    """
    # Simulate an API endpoint check
    # In a real scenario, this would use 'requests.get(f"some_api/{domain_name}")'
    response = mock_get(f"https://api.example.com/check?domain={domain_name}") # Using the mock

    if response.status_code in [200, 201]: # Assuming 201 also means available for some APIs
        return (True, "Available")
    else:
        # This is the line that needs to be changed by the subtask.
        # Current (to be modified): f"Error: {response.status_code} - {response.text}"
        # Target: f"Failed: HTTP {response.status_code}"
        return (False, f"Failed: HTTP {response.status_code}") # Changed as per subtask


def check_domain(name):
    """
    Checks availability of a domain name with common TLDs and suffixes.
    """
    tlds = ["com", "net", "org", "io", "co"]
    base_tld_variations = []
    for tld in tlds:
        full_name = f"{name}.{tld}"
        base_tld_variations.append(full_name)
    
    suffixes = ["-pro", "-io", "-tech"]
    final_variations = list(base_tld_variations)
    for base_variation in base_tld_variations:
        for suffix in suffixes:
            final_variations.append(f"{base_variation}-{suffix}")

    domain_check_results = []
    print(f"\n--- Checking domain: {name} ---")
    for domain_name_to_check in final_variations:
        is_avail, status_msg = is_domain_available(domain_name_to_check) # Returns tuple now
        domain_check_results.append((domain_name_to_check, is_avail, status_msg)) # Store directly
        if is_avail:
            print(f"  [+] Available: {domain_name_to_check} ({status_msg})")
        else:
            print(f"  [-] Not Available/Error: {domain_name_to_check} ({status_msg})")
    
    actually_available_domains = [d for d, avail, s in domain_check_results if avail]

    if actually_available_domains:
        print(f"\nAvailable domains for '{name}': {', '.join(actually_available_domains)}")
        send_email(user_email, f"Domain Check Results for '{name}'", domain_check_results)
    else:
        print(f"\nNo variations of '{name}' found available with current checks.")
        # Optionally send email for no results if desired
        # send_email(user_email, f"Domain Check Results for '{name}' - None Available", domain_check_results)
    
    return domain_check_results

def send_email(receiver_email, subject, results):
    message_body = "\n".join(f"{domain}: {status}" for domain, available, status in results)
    msg = MIMEText(message_body)
    msg['Subject'] = subject
    msg['From'] = user_email
    msg['To'] = receiver_email

    try:
        with smtplib.SMTP_SSL('smtp.example.com', 465) as smtp:
            password = input(f"Enter password for {user_email}: ")
            smtp.login(user_email, password)
            smtp.sendmail(user_email, [receiver_email], msg.as_string())
        print("Email sent successfully!")
    except Exception as e:
        print(f"Error sending email: {e}")

def periodic_task():
    try:
        print(f"\nRunning periodic task at {time.ctime()} (Timestamp: {time.time()})")
        domains_to_check = ["example", "testdomain", "taken-example"] # Added one likely to be "taken"
        all_results_summary = []

        for domain_base_name in domains_to_check:
            results = check_domain(domain_base_name)
            if results:
                available_for_summary = [d for d, avail, s in results if avail]
                if available_for_summary:
                    all_results_summary.append(f"{domain_base_name} (Available: {', '.join(available_for_summary)})")
                else:
                    all_results_summary.append(f"{domain_base_name} (None available or all failed)")
            else:
                all_results_summary.append(f"{domain_base_name} (No results from check_domain)")
        
        if all_results_summary:
            print(f"Periodic task summary: {'; '.join(all_results_summary)}")
        else:
            print("Periodic task completed, no domains processed or no results to summarize.")

        print(f"Scheduling next check in {delay} seconds.")
        scheduler.enter(delay, 1, periodic_task)
    except Exception as e:
        print(f"Error in periodic_task: {str(e)}")

def main():
    print(f"Initial scheduling of periodic_task. Will run in 5 seconds, then every {delay} seconds.")
    scheduler.enter(5, 1, periodic_task)
    try:
        print("Starting scheduler...")
        scheduler.run()
    except KeyboardInterrupt:
        print("Scheduler stopped by user.")
    except Exception as e:
        print(f"Scheduler error: {e}")

if __name__ == "__main__":
    main()
