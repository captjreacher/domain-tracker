# Domain Checker GUI using CustomTkinter
# To run this, you need to install customtkinter: pip install customtkinter

# For creating a standalone executable, you can use PyInstaller:
# pip install pyinstaller
# pyinstaller --name DomainCheckerApp --onefile --windowed --add-data "backend_logic.py:." domain_checker_gui.py
# Note: Packaging CustomTkinter apps can sometimes require specific hooks or adjustments if issues arise.

import customtkinter
from backend_logic import check_domain, send_email # Added send_email
import threading
import queue # For thread-safe communication

# Set appearance mode and default color theme
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue") # Or "blue"

# Create the main application window
app = customtkinter.CTk()

# Set window title
app.title("Domain Checker")

# Set window initial size
app.geometry("800x600")

# Configure the main window's foreground color (background for CTk)
app.configure(fg_color="#000000")

# --- Global variables for GUI elements (already defined later, just for reference) ---
# entry_keywords, entry_tlds, entry_suffixes
# output_textbox
# button_start, button_stop

# --- Functions for GUI Logic ---

def display_formatted_result(domain_name, is_available, status_msg):
    """Displays a single domain check result in the textbox with appropriate color."""
    output_textbox.configure(state="normal")

    tag_name = ""
    if is_available:
        tag_name = "available_domain"
        color = "#2ECC71"  # Green
    else:
        # Distinguish between "taken" and "error" for more nuanced coloring if desired
        if "Failed: HTTP" in status_msg:
            tag_name = "error_domain"
            color = "#F39C12" # Orange/Yellow for errors
        else: # Assuming "Taken" or other non-available states
            tag_name = "unavailable_domain"
            color = "#E74C3C"  # Red

    output_textbox.tag_config(tag_name, foreground=color)
    output_textbox.insert("end", f"{domain_name}: {status_msg}\n", tag_name)
    output_textbox.see("end") # Scroll to the latest result
    output_textbox.configure(state="disabled")

def domain_check_thread_target(keywords_str, tlds_str, suffixes_str, results_queue):
    """
    Target function for the domain checking thread.
    Gets domains from backend_logic and puts them in the queue.
    """
    try:
        keywords = [kw.strip() for kw in keywords_str.split(',') if kw.strip()]
        if not keywords:
            results_queue.put(("info", "Please enter at least one base keyword."))
            results_queue.put(None) # Sentinel
            return

        for keyword in keywords:
            results_queue.put(("info", f"--- Checking keyword: {keyword} ---"))
            # The check_domain from backend_logic is a generator
            for domain, available, status in check_domain(keyword, tlds_str, suffixes_str):
                results_queue.put(("result", (domain, available, status)))
            results_queue.put(("info", f"--- Finished checking for keyword: {keyword} ---"))
        results_queue.put(("info", "--- All checks complete ---"))
    except Exception as e:
        results_queue.put(("info", f"Error in checking thread: {str(e)}"))
    finally:
        results_queue.put(None) # Sentinel to indicate completion or error

def process_results_queue(results_queue):
    """Processes items from the results queue to update the GUI."""
    try:
        item = results_queue.get_nowait()
        if item is None: # Sentinel received
            # Optionally re-enable start button, etc.
            button_start.configure(state="normal", text="Start Checking")
            return

        item_type, data = item

        if item_type == "info":
            output_textbox.configure(state="normal")
            output_textbox.insert("end", data + "\n") # Default color for info
            output_textbox.see("end")
            output_textbox.configure(state="disabled")
        elif item_type == "result":
            domain, available, status = data
            display_formatted_result(domain, available, status)

        # Schedule the next check of the queue
        app.after(100, process_results_queue, results_queue)
    except queue.Empty:
        # If queue is empty, schedule the next check
        app.after(100, process_results_queue, results_queue)
    except Exception as e:
        # Handle any other errors during queue processing
        output_textbox.configure(state="normal")
        output_textbox.insert("end", f"Error processing GUI update: {str(e)}\n", "error_domain")
        output_textbox.see("end")
        output_textbox.configure(state="disabled")
        # Attempt to continue processing the queue
        app.after(100, process_results_queue, results_queue)


def start_domain_checks_command():
    """Command for the 'Start Checking' button."""
    output_textbox.configure(state="normal")
    output_textbox.delete("1.0", "end")
    output_textbox.configure(state="disabled")

    keywords_str = entry_keywords.get()
    tlds_str = entry_tlds.get()
    suffixes_str = entry_suffixes.get()

    # Input validation for keywords
    if not keywords_str.strip(): # Check if empty after stripping whitespace
        output_textbox.configure(state="normal")
        # Clear previous content before showing error
        output_textbox.delete("1.0", "end")
        output_textbox.insert("end", "Error: Base Keyword(s) field cannot be empty.\nPlease enter keywords to search.\n", "error_domain")
        output_textbox.configure(state="disabled")
        return

    button_start.configure(state="disabled", text="Checking...") # Disable button during check

    results_q = queue.Queue()

    thread = threading.Thread(
        target=domain_check_thread_target,
        args=(keywords_str, tlds_str, suffixes_str, results_q),
        daemon=True # Allows main program to exit even if thread is running
    )
    thread.start()

    # Start processing the queue
    app.after(100, process_results_queue, results_q)

def stop_domain_checks_command():
    """Placeholder command for the 'Stop Checking' button."""
    # This is complex to implement correctly as it requires signaling the thread.
    # For now, it's a placeholder. A proper implementation might involve a shared event.
    print("Stop checking placeholder pressed. Thread stopping is not yet implemented.")
    output_textbox.configure(state="normal")
    output_textbox.insert("end", "--- Stop button pressed (actual stop not implemented yet) ---\n", "error_domain")
    output_textbox.configure(state="disabled")
    # Re-enable start button if stop is considered a full stop/reset
    # Also, if a check was running, this should signal the check_domain_thread to stop
    # and clear the queue. For now, just re-enables the button.
    # Proper stop functionality requires more complex thread/queue management.
    button_start.configure(state="normal", text="Start Checking")

# --- Email Sending Thread Target ---
def handle_send_email_thread(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port, results_queue):
    """Target function for sending email in a separate thread."""
    try:
        success = send_email(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port)
        if success:
            results_queue.put(("info", "--- Email sent successfully! ---"))
        else:
            # backend_logic.send_email now prints its own errors to console.
            results_queue.put(("info", "--- Failed to send email. Check console for detailed errors. ---"))
    except Exception as e:
        results_queue.put(("info", f"--- Unexpected error during email sending: {str(e)} ---"))
    finally:
        # Signal that the email process (attempt or cancellation) is fully complete.
        # This allows process_results_queue to know it can re-enable the start button.
        results_queue.put(("email_process_complete", None))


# --- Input Fields and Labels ---

# Label and Entry for Base Keyword(s)
label_keywords = customtkinter.CTkLabel(
    master=app,
    text="Base Keyword(s):",
    text_color="#FFFFFF"
)
label_keywords.pack(pady=(20, 5), padx=20, fill='x', anchor='w') # Added anchor

entry_keywords = customtkinter.CTkEntry(
    master=app,
    placeholder_text="Enter keyword(s) here, e.g., myawesomesite",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2
)
entry_keywords.pack(pady=5, padx=20, fill='x')

# Label and Entry for TLDs
label_tlds = customtkinter.CTkLabel(
    master=app,
    text="TLDs (e.g., com,net,org):",
    text_color="#FFFFFF"
)
label_tlds.pack(pady=(20, 5), padx=20, fill='x', anchor='w') # Added anchor

entry_tlds = customtkinter.CTkEntry(
    master=app,
    placeholder_text="com,net,org,io",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2
)
entry_tlds.pack(pady=5, padx=20, fill='x')

# Label and Entry for Suffixes
label_suffixes = customtkinter.CTkLabel(
    master=app,
    text="Suffixes (e.g., -pro,-tech):",
    text_color="#FFFFFF"
)
label_suffixes.pack(pady=(20, 5), padx=20, fill='x', anchor='w') # Added anchor

entry_suffixes = customtkinter.CTkEntry(
    master=app,
    placeholder_text="-pro,-app,-store (optional)",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2
)
entry_suffixes.pack(pady=5, padx=20, fill='x')

# --- Email Notification UI Elements ---
email_notify_checkbox = customtkinter.CTkCheckBox(
    master=app,
    text="Send Email Notification of Results",
    text_color="#FFFFFF",
    # variable=email_notify_var # If using CTkinter variable
)
email_notify_checkbox.pack(pady=(15, 5), padx=20, anchor='w')

sender_email_label = customtkinter.CTkLabel(
    master=app,
    text="Your Email (for sending notification):",
    text_color="#FFFFFF"
)
sender_email_label.pack(pady=(5,0), padx=20, anchor='w')
sender_email_entry = customtkinter.CTkEntry(
    master=app,
    placeholder_text="your_email@example.com",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2
)
sender_email_entry.pack(pady=5, padx=20, fill='x')

recipient_email_label = customtkinter.CTkLabel(
    master=app,
    text="Recipient Email (who to send results to):",
    text_color="#FFFFFF"
)
recipient_email_label.pack(pady=(5,0), padx=20, anchor='w')
recipient_email_entry = customtkinter.CTkEntry(
    master=app,
    placeholder_text="recipient_email@example.com",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2
)
recipient_email_entry.pack(pady=(5, 20), padx=20, fill='x') # Added more bottom padding

# --- Control Buttons ---
button_start = customtkinter.CTkButton(
    master=app,
    text="Start Checking",
    fg_color="#ff4f00",  # Orange
    text_color="#FFFFFF",
    hover_color="#CC3F00", # Darker Orange
    command=start_domain_checks_command # Command added
)
button_start.pack(pady=10, padx=20, fill='x')

button_stop = customtkinter.CTkButton(
    master=app,
    text="Stop Checking",
    fg_color="#ff0000",  # Red
    text_color="#FFFFFF",
    hover_color="#CC0000", # Darker Red
    command=stop_domain_checks_command # Command added
)
button_stop.pack(pady=10, padx=20, fill='x')

# --- Output Area ---
output_textbox = customtkinter.CTkTextbox(
    master=app,
    text_color="#FFFFFF",
    fg_color="#1c1c1c", # Dark Gray, distinct from window
    border_width=2, # Give it a slight border
    border_color="#333333" # Slightly lighter gray for border
)
# Initial state is disabled, will be enabled by functions when inserting text
output_textbox.configure(state="disabled")
# Configure a default error tag for messages not otherwise tagged
output_textbox.tag_config("error_domain", foreground="#F39C12") # Orange/Yellow for errors
output_textbox.pack(pady=10, padx=20, fill="both", expand=True)

# Start the CustomTkinter main loop
app.mainloop()
