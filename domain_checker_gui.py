# Domain Checker GUI using CustomTkinter
# To run this, you need to install customtkinter: pip install customtkinter

# For creating a standalone executable, you can use PyInstaller:
# pip install pyinstaller
# pyinstaller --name DomainCheckerApp --onefile --windowed --add-data "backend_logic.py:." domain_checker_gui.py
# Note: Packaging CustomTkinter apps can sometimes require specific hooks or adjustments if issues arise.

import customtkinter
from backend_logic import check_domain, send_email
from config_utils import load_config, save_config # Added config utils import
import threading
import queue # For thread-safe communication

# Set appearance mode and default color theme
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue") # Or "blue"

feat/domain-checker-gui
# Create the main application window
app = customtkinter.CTk()

# --- Custom Font Definition (with fallback) --- MOVED HERE ---
=======
# --- Custom Font Definition (with fallback) ---
main
try:
    # Attempt to use Poppins Light
    powered_by_font = customtkinter.CTkFont(family="Poppins Light", size=10, weight="bold")
except Exception as e:
    print(f"Poppins Light font not found or error loading: {e}. Using system sans-serif.")
    # Fallback to a common sans-serif font
    powered_by_font = customtkinter.CTkFont(family="Arial", size=9, weight="bold")

feat/domain-checker-gui
=======
# Create the main application window
app = customtkinter.CTk()

main
# Set window title
app.title("Domain Checker")

# Set window initial size - Adjusted for two-column layout
app.geometry("1200x700")

# Configure the main window's foreground color (background for CTk)
app.configure(fg_color="#000000")

# --- Load Configuration ---
config_data = load_config()
registrar_names = [r['name'] for r in config_data.get('registrars', []) if r.get('name')] # Added check for name key
if not registrar_names: registrar_names = ["Default Mock"] # Ensure not empty
# Ensure num_domains_presets has 'label' and 'value' and provide a safe default
num_domains_presets_raw = config_data.get('num_domains_presets', [])
num_domains_presets_labels = [
    p['label'] for p in num_domains_presets_raw
    if isinstance(p, dict) and 'label' in p and 'value' in p
]
if not num_domains_presets_labels: num_domains_presets_labels = ["10 (Max)"] # Safe default

default_num_domains_limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == config_data.get('user_preferences', {}).get('default_num_domains_preset_label')), None)
if default_num_domains_limit_obj:
    default_num_domains_value = str(default_num_domains_limit_obj.get('value', 10))
else: # Fallback if preset label not found or structure is wrong
    default_num_domains_value = str(config_data.get('user_preferences', {}).get('default_num_domains_limit', 10))


# --- Main Title ---
title_label = customtkinter.CTkLabel(
    master=app,
    text="DotcomTrace",
    font=("Arial", 28, "bold"), # Increased size
    text_color="#ff4f00" # Orange
)
title_label.pack(pady=(10, 20))

# --- Main Layout Frames ---
left_frame = customtkinter.CTkFrame(app, fg_color="transparent")
left_frame.pack(side="left", fill="y", padx=(20,10), pady=20) # Adjusted padx for left

right_frame = customtkinter.CTkFrame(app, fg_color="transparent")
right_frame.pack(side="right", fill="both", expand=True, padx=(10, 20), pady=20) # Adjusted padx for right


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
        # Get and validate max_results from the entry field
        max_results_str = entry_max_results.get().strip()
        try:
            max_to_find = int(max_results_str)
            if max_to_find < 0: # Treat negative as no limit
                max_to_find = 0
        except ValueError:
            max_to_find = 0 # Default to no limit if input is not a valid integer
            results_queue.put(("info", f"Warning: Invalid 'Max Results' value '{max_results_str}'. Finding all available."))

        keywords = [kw.strip() for kw in keywords_str.split(',') if kw.strip()]
        if not keywords: # This check is also in start_domain_checks_command, but good for robustness
            results_queue.put(("info", "Please enter at least one base keyword."))
            results_queue.put(None) # Sentinel
            return

        for keyword in keywords:
            results_queue.put(("info", f"--- Checking keyword: {keyword} (Max available to find: {max_to_find if max_to_find > 0 else 'All'}) ---"))
            # The check_domain from backend_logic is a generator
            for domain, available, status in check_domain(keyword, tlds_str, suffixes_str, max_to_find):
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


# --- Input Fields and Labels (now in left_frame) ---

# Label and Entry for Base Keyword(s)
label_keywords = customtkinter.CTkLabel(
    master=left_frame, # Changed master
    text="Base Keyword(s):",
    text_color="#FFFFFF"
)
label_keywords.pack(pady=(0, 5), padx=0, fill='x', anchor='w') # Adjusted padding

entry_keywords = customtkinter.CTkEntry(
    master=left_frame, # Changed master
    placeholder_text="Enter keyword(s) here, e.g., myawesomesite",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=120 # Added width
)
entry_keywords.pack(pady=5, padx=0, fill='x') # Adjusted padding

# Label and Entry for TLDs
label_tlds = customtkinter.CTkLabel(
    master=left_frame, # Changed master
    text="TLDs (e.g., com,net,org):",
    text_color="#FFFFFF"
)
label_tlds.pack(pady=(10, 5), padx=0, fill='x', anchor='w') # Adjusted padding

entry_tlds = customtkinter.CTkEntry(
    master=left_frame, # Changed master
    placeholder_text="com,net,org,io",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=280 # Added width
)
entry_tlds.pack(pady=5, padx=0, fill='x') # Adjusted padding

# Label and Entry for Suffixes
label_suffixes = customtkinter.CTkLabel(
    master=left_frame, # Changed master
    text="Suffixes (e.g., -pro,-tech):",
    text_color="#FFFFFF"
)
label_suffixes.pack(pady=(10, 5), padx=0, fill='x', anchor='w') # Adjusted padding

entry_suffixes = customtkinter.CTkEntry(
    master=left_frame, # Changed master
    placeholder_text="-pro,-app,-store (optional)",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=120 # Added width
)
entry_suffixes.pack(pady=5, padx=0, fill='x') # Adjusted padding

# --- Email Notification UI Elements (now in left_frame) ---
email_notify_checkbox = customtkinter.CTkCheckBox(
    master=left_frame, # Changed master
    text="Send Email Notification of Results",
    text_color="#FFFFFF",
)
email_notify_checkbox.pack(pady=(15, 5), padx=0, anchor='w') # Adjusted padding

sender_email_label = customtkinter.CTkLabel(
    master=left_frame, # Changed master
    text="Your Email (for sending notification):",
    text_color="#FFFFFF"
)
sender_email_label.pack(pady=(5,0), padx=0, anchor='w') # Adjusted padding
sender_email_entry = customtkinter.CTkEntry(
    master=left_frame, # Changed master
    placeholder_text="your_email@example.com",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2,
    width=320 # Added width
)
sender_email_entry.pack(pady=5, padx=0, fill='x') # Adjusted padding

recipient_email_label = customtkinter.CTkLabel(
    master=left_frame, # Changed master
    text="Recipient Email (who to send results to):",
    text_color="#FFFFFF"
)
recipient_email_label.pack(pady=(5,0), padx=0, anchor='w') # Adjusted padding
recipient_email_entry = customtkinter.CTkEntry(
    master=left_frame, # Changed master
    placeholder_text="recipient_email@example.com",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2,
    width=320 # Added width
)
recipient_email_entry.pack(pady=(5, 10), padx=0, fill='x') # Adjusted padding

# --- Number of Domains to Return ---
label_max_results = customtkinter.CTkLabel(
    master=left_frame,
    text="Max Results (0 for all):",
    text_color="#FFFFFF"
)
label_max_results.pack(pady=(15, 5), padx=0, fill='x', anchor='w')

entry_max_results = customtkinter.CTkEntry(
    master=left_frame,
    placeholder_text="e.g., 10",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2,
    width=120
)
entry_max_results.insert(0, default_num_domains_value)
entry_max_results.pack(pady=5, padx=0, fill='x')

# --- Domain Registrar Dropdown ---
label_registrar = customtkinter.CTkLabel(
    master=left_frame,
    text="Select Registrar API (Mock):", # Clarified it's mock
    text_color="#FFFFFF"
)
label_registrar.pack(pady=(15, 5), padx=0, fill='x', anchor='w')

combobox_registrar = customtkinter.CTkComboBox(
    master=left_frame,
    values=registrar_names, # Already has a fallback if empty
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    dropdown_fg_color="#2B2B2B",
    dropdown_hover_color="#ff4f00",
    dropdown_text_color="#FFFFFF",
    button_color="#ff4f00",
    button_hover_color="#CC3F00",
    width=280
)
# Set default value for combobox
default_registrar_name = registrar_names[0] # Uses the first from list or "Default Mock"
selected_registrar_obj = next((r for r in config_data.get('registrars', []) if r.get('name') == default_registrar_name), None)
if selected_registrar_obj:
    combobox_registrar.set(selected_registrar_obj['name'])
else: # Should not happen if registrar_names is populated correctly
    combobox_registrar.set(registrar_names[0])
combobox_registrar.pack(pady=5, padx=0, fill='x')


# Placeholder for further inputs if any (e.g. TLDs presets dropdown)
# Placeholder for Registrar specific API key input (if needed in future)


# --- Control Buttons (now in left_frame) ---
button_start = customtkinter.CTkButton(
    master=left_frame, # Changed master
    text="Start Checking",
    fg_color="#ff4f00",  # Orange
    text_color="#FFFFFF",
    hover_color="#CC3F00", # Darker Orange
    command=start_domain_checks_command,
    font=("Arial", 12) # Added font
)
button_start.pack(pady=6, padx=0, fill='x') # Adjusted padding

button_stop = customtkinter.CTkButton(
    master=left_frame, # Changed master
    text="Stop Checking",
    fg_color="#ff0000",  # Red
    text_color="#FFFFFF",
    hover_color="#CC0000", # Darker Red
    command=stop_domain_checks_command,
    font=("Arial", 12) # Added font
)
button_stop.pack(pady=6, padx=0, fill='x') # Adjusted padding

# Placeholder for Settings and Help buttons (in left_frame)

# --- Powered By Label (at the bottom of left_frame) ---
powered_by_label = customtkinter.CTkLabel(
    master=left_frame,
    text="Powered By MaximiseAI",
    font=powered_by_font,
    text_color="#ff4f00"  # Orange
)
# Pack to the bottom, after a flexible space if other elements are packed with expand=True above it.
# For now, direct pack to bottom. If left_frame grows, it stays at bottom.
powered_by_label.pack(side="bottom", pady=(20, 10), padx=0, anchor="s")


# --- Output Area (now in right_frame) ---
output_textbox = customtkinter.CTkTextbox(
    master=right_frame, # Changed master
    text_color="#FFFFFF",
    fg_color="#1c1c1c",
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
