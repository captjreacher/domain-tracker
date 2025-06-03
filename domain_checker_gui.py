# Domain Checker GUI using CustomTkinter
# To run this, you need to install customtkinter: pip install customtkinter

try:
    from settings_window import SettingsWindow
    from help_window import HelpWindow
except ImportError as e:
    SettingsWindow = None # Placeholder if import fails
    HelpWindow = None
    print(f"Error importing window class: {e}")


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

# Create the main application window
app = customtkinter.CTk()

# --- Custom Font Definition (with fallback) --- MOVED HERE ---
try:
    # Attempt to use Poppins Light
    powered_by_font = customtkinter.CTkFont(family="Poppins Light", size=10, weight="bold")
except Exception as e:
    print(f"Poppins Light font not found or error loading: {e}. Using system sans-serif.")
    # Fallback to a common sans-serif font
    powered_by_font = customtkinter.CTkFont(family="Arial", size=9, weight="bold")

# --- General Widget Font Definition (for frame labels, etc.) ---
widget_font = customtkinter.CTkFont(family="Arial", size=12, weight="bold")

# --- Global Panel State ---
is_left_panel_collapsed = False
# left_panel_original_width = 400 # Not strictly needed for pack/unpack strategy
collapse_expand_button = None # Will be defined later

# Set window title
app.title("Domain Checker")

# Set window initial size - Adjusted for two-column layout
app.geometry("1200x700")

# Configure the main window's foreground color (background for CTk)
app.configure(fg_color="#000000")

# --- Initialize settings_window attribute for the app ---
app.settings_window = None
app.help_window = None # Initialize help_window attribute
app.stop_event = None # For stopping the checking thread

# --- Load Configuration ---
config_data, load_status_message = load_config() # Capture status message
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
# title_label (Removed as per subtask)
# title_label.pack(pady=(10, 20)) (Removed as per subtask)

# --- Functions for GUI Logic (Toggle Panel first as it's used by a button defined soon) ---

def log_message(message, tag=None):
    """Helper function to log messages to the output_textbox."""
    output_textbox.configure(state="normal")
    if tag:
        output_textbox.insert("end", message + "\n", tag)
    else:
        output_textbox.insert("end", message + "\n")
    output_textbox.see("end")
    output_textbox.configure(state="disabled")

def toggle_left_panel_visibility():
    global is_left_panel_collapsed, left_frame, collapse_expand_button, toggle_button_frame

    is_left_panel_collapsed = not is_left_panel_collapsed

    if is_left_panel_collapsed:
        # Collapse action
        left_frame.pack_forget()
        if collapse_expand_button: # Check if button is initialized
            collapse_expand_button.configure(text="►")
        log_message("Left panel collapsed.")
    else:
        # Expand action
        # Re-pack left_frame. It needs to be packed *before* toggle_button_frame.
        left_frame.pack(side="left", fill="y", padx=(10,0), pady=(10,10), before=toggle_button_frame)
        if collapse_expand_button: # Check if button is initialized
            collapse_expand_button.configure(text="◄")
        log_message("Left panel expanded.")

    # Placeholder for dynamic resizing of right panel elements (next step)
    # dynamic_resize_right_panel_elements(is_left_panel_collapsed)

def open_settings_window():
    """Opens the SettingsWindow, waits for it to close, and updates GUI if settings were saved."""
    global app, config_data, registrar_names, num_domains_presets_raw, num_domains_presets_labels, default_num_domains_value

    if not SettingsWindow:
        log_message("Error: SettingsWindow could not be imported. Ensure settings_window.py exists and is correctly defined.", "error_domain")
        return

    current_settings_window = None
    if app.settings_window is None or not app.settings_window.winfo_exists():
        current_settings_window = SettingsWindow(app)
        app.settings_window = current_settings_window # Store reference
        current_settings_window.grab_set() # Make modal
    else:
        app.settings_window.focus()
        return # Already open, just focus

    app.wait_window(current_settings_window) # Wait for settings window to close

    # Check if settings were saved by accessing the flag from the instance
    # (The instance app.settings_window might be None if it was closed by 'X' before current_settings_window was assigned,
    # but wait_window ensures we have the instance that was just closed.)
    if hasattr(current_settings_window, 'settings_saved_successfully') and current_settings_window.settings_saved_successfully:
        log_message("Settings saved. Reloading and applying changes...", "available_domain") # Use a success-like tag

        # 1. Reload configuration
        config_data, reload_status_message = load_config() # Capture status from reload
        if reload_status_message: # Log if there was an issue during reload
            log_message(reload_status_message, "error_domain")

        # 2. Update registrar_names and combobox_registrar
        registrar_names = [r['name'] for r in config_data.get('registrars', []) if r.get('name')]
        if not registrar_names: registrar_names = ["Default Mock"]

        combobox_registrar.configure(values=registrar_names)
        # Set default registrar from reloaded config
        # Assuming 'default_registrar_name' might be a new key in user_preferences or use first as fallback
        pref_def_registrar = config_data.get('user_preferences', {}).get('default_registrar_name', registrar_names[0])
        if pref_def_registrar in registrar_names:
            combobox_registrar.set(pref_def_registrar)
        else:
            combobox_registrar.set(registrar_names[0])

        # 3. Update num_domains_presets and entry_max_results
        num_domains_presets_raw = config_data.get('num_domains_presets', [])
        num_domains_presets_labels = [
            p['label'] for p in num_domains_presets_raw
            if isinstance(p, dict) and 'label' in p and 'value' in p
        ]
        if not num_domains_presets_labels: num_domains_presets_labels = ["10 (Max)"] # Safe default

        # Recalculate default_num_domains_value based on new config
        # User preferences might store label or value. Assuming it stores the value as 'default_num_domains_limit'
        # or a new key 'default_num_domains_preset_label' for the label.
        # The current logic for default_num_domains_value in the main app uses 'default_num_domains_limit' (value)
        # or 'default_num_domains_preset_label' (label). Let's re-use that.

        # Try to get default by label first
        default_label_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_preset_label')
        default_num_limit_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_limit')

        new_default_num_domains_value_str = "10" # Fallback

        if default_label_from_prefs:
            limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == default_label_from_prefs), None)
            if limit_obj:
                new_default_num_domains_value_str = str(limit_obj.get('value', 10))
            elif default_num_limit_from_prefs is not None: # Fallback to limit value if label not found
                 new_default_num_domains_value_str = str(default_num_limit_from_prefs)
        elif default_num_limit_from_prefs is not None:
             new_default_num_domains_value_str = str(default_num_limit_from_prefs)
        elif num_domains_presets_raw: # Fallback to first preset's value if no specific default in prefs
            new_default_num_domains_value_str = str(num_domains_presets_raw[0].get('value',10))

        default_num_domains_value = new_default_num_domains_value_str # Update global for consistency if used elsewhere directly

        entry_max_results.delete(0, "end")
        entry_max_results.insert(0, default_num_domains_value)

        # 4. Update entry_tlds with the default TLD preset
        default_tlds_preset_string = config_data.get('user_preferences', {}).get('default_tlds_preset', "")
        entry_tlds.delete(0, "end")
        entry_tlds.insert(0, default_tlds_preset_string)

        log_message("Configuration updated and applied to the GUI.", "available_domain")
    else:
        log_message("Settings window closed without saving changes.")

    # Ensure app.settings_window is None if the window was destroyed,
    # so a new one can be created next time.
    if app.settings_window and not app.settings_window.winfo_exists():
        app.settings_window = None

def open_help_window():
    """Opens the HelpWindow."""
    global app
    if not HelpWindow:
        log_message("Error: HelpWindow could not be imported. Ensure help_window.py exists and is correctly defined.", "error_domain")
        return

    if app.help_window is None or not app.help_window.winfo_exists():
        app.help_window = HelpWindow(app)  # Create window if None or destroyed
        app.help_window.grab_set()  # Make modal (optional, but good for help)
    else:
        app.help_window.focus()  # If window exists, focus it


# --- Main Layout Frames ---
# Order of packing: left_frame, then toggle_button_frame, then right_frame

left_frame = customtkinter.CTkScrollableFrame(
    master=app,
    width=400, # Explicit width added
    fg_color="transparent",
    label_text="Controls & Inputs",
    label_font=widget_font, # Added label_font
    label_text_color="#ff4f00"
)
# Adjusted padx: right padding is 0 as toggle_button_frame is next to it.
left_frame.pack(side="left", fill="y", padx=(10,0), pady=(10,10))

toggle_button_frame = customtkinter.CTkFrame(
    master=app,
    width=30,
    fg_color="transparent"
)
toggle_button_frame.pack(side="left", fill="y", padx=0, pady=(10,10))

# Define collapse_expand_button globally and then assign
collapse_expand_button = customtkinter.CTkButton(
    master=toggle_button_frame,
    text="◄",
    width=28,
    height=50,
    font=widget_font,
    fg_color="#4A4A4A",
    hover_color="#6A6A6A",
    command=toggle_left_panel_visibility
)
collapse_expand_button.pack(anchor="center", expand=True)


right_frame = customtkinter.CTkFrame(app, fg_color="transparent")
# Adjusted padx: left padding is 0.
right_frame.pack(side="right", fill="both", expand=True, padx=(0, 10), pady=(10,10))

# --- Sub-frames within right_frame ---
top_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
top_right_frame.pack(side="top", fill="both", expand=True, pady=(0, 5))

bottom_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
bottom_right_frame.pack(side="bottom", fill="x", expand=False, pady=(5, 0), height=100)

# --- Sub-frames within bottom_right_frame (for 3 boxes) ---
box1_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box1_frame.pack(side="left", fill="both", expand=True, padx=(0,5), pady=0)

box2_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box2_frame.pack(side="left", fill="both", expand=True, padx=5, pady=0)

# --- Settings Button in Box 1 ---
# Moved settings button definition here to ensure it's created before it's potentially referenced.
# This is a placeholder command, will be updated.
settings_button = customtkinter.CTkButton(
    box1_frame,
    text="Settings",
    command=open_settings_window, # Updated command
    font=widget_font, # Using the global widget_font
    fg_color="#4A4A4A", # Similar to collapse/expand button
    hover_color="#6A6A6A"
)
settings_button.pack(pady=(10,5), padx=5, anchor="center", fill="x") # Adjusted padding

# --- Help/FAQ Button in Box 1 ---
help_faq_button = customtkinter.CTkButton(
    box1_frame,
    text="Help/FAQ",
    command=open_help_window, # Command to open help window
    font=widget_font,
    fg_color="#4A4A4A", # Similar style to Settings button
    hover_color="#6A6A6A"
)
help_faq_button.pack(pady=(5,10), padx=5, anchor="center", fill="x") # Adjusted padding


# --- Logo Placeholder in Box 2 ---
logo_placeholder_frame = customtkinter.CTkFrame(
    master=box2_frame,
    width=150,
    height=40,
    fg_color="gray15",
    border_width=1,
    border_color="#ff4f00"
)
logo_placeholder_frame.pack(pady=(5,5), padx=10, anchor="center")

logo_text = customtkinter.CTkLabel(
    master=logo_placeholder_frame,
    text="DotcomSeekr Logo",
    text_color="gray50",
    font=("Arial", 8)
)
logo_text.pack(expand=True, fill="both", padx=5, pady=5)


box3_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box3_frame.pack(side="left", fill="both", expand=True, padx=(5,0), pady=0) # side="left" is fine for the last one if expand=True for all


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

def domain_check_thread_target(keywords_str, tlds_str, suffixes_str, results_queue, stop_event):
    """
    Target function for the domain checking thread.
    Gets domains from backend_logic and puts them in the queue.
    Includes stop_event to allow early termination.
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
            if stop_event.is_set():
                results_queue.put(("stopped", None, "Domain checking was stopped before processing all keywords."))
                return # Exit early if stopped

            results_queue.put(("info", f"--- Checking keyword: {keyword} (Max available to find: {max_to_find if max_to_find > 0 else 'All'}) ---"))
            # The check_domain from backend_logic is a generator
            # Pass the stop_event to check_domain
            for domain, available, status in check_domain(keyword, tlds_str, suffixes_str, max_to_find, stop_event=stop_event):
                if domain == "stopped": # Check if check_domain yielded a stop signal
                    results_queue.put(("stopped", None, status)) # Propagate stop signal
                    return # Stop processing further
                results_queue.put(("result", (domain, available, status)))
                if stop_event.is_set(): # Check after each result yield
                    results_queue.put(("stopped", None, "Domain checking was stopped by the user."))
                    return
            results_queue.put(("info", f"--- Finished checking for keyword: {keyword} ---"))
        results_queue.put(("info", "--- All checks complete ---")) # Only if not stopped
    except Exception as e:
        results_queue.put(("info", f"Error in checking thread: {str(e)}"))
    finally:
        results_queue.put(None) # Sentinel to indicate completion or error

def process_results_queue(results_queue):
    """Processes items from the results queue to update the GUI."""
    try:
        show_only_available = filter_available_switch_var.get() == 1
        item = results_queue.get_nowait() # Get item from queue

        item_type, data = item if item else (None, None) # Unpack if item is not None

        if item is None or item_type == "stopped": # Thread finished normally, or was stopped
            if item_type == "stopped":
                _, _, message = data if data else (None, None, "Operation stopped.") # data is (None, message_string)
                log_message(message, "error_domain") # Log the stop message

            button_start.configure(state="normal", text="Start Checking")
            button_stop.configure(state="disabled", text="Stop Checking") # Reset stop button
            if app.stop_event: # Clear the event for next run
                app.stop_event.clear() # Should already be clear if thread exited due to it, but good practice
                app.stop_event = None

            # If email notification was requested, it should be handled here
            # For now, we assume if it's stopped, no email or email is handled by its own sentinel
            if item_type == "stopped" and email_notify_checkbox.get() == 1:
                log_message("Checks stopped. Email notification skipped.", "error_domain")

            # If it's just item is None (normal completion) and email was checked,
            # the email sending logic will handle re-enabling button_start via "email_process_complete"
            # If not email_notify, button_start is already re-enabled above.
            if item is None and not email_notify_checkbox.get() == 1:
                pass # Already handled
            elif item_type == "stopped": # If stopped, we always re-enable start and disable stop here.
                pass

            return # Stop processing queue for this cycle if thread ended/stopped.

        # If not None and not "stopped", then it's "info", "result", "system_limit", or "email_process_complete"
        # item_type, data = item # Already unpacked

        if item_type == "info":
            if data.startswith("EMAIL_ERROR:"):
                log_message(data, "error_domain")
            elif data.startswith("EMAIL_SUCCESS:"):
                log_message(data, "available_domain") # Use a success-like tag
            else:
                log_message(data) # Log other informational messages
        elif item_type == "result":
            domain, available, status = data
            if show_only_available and not available:
                # If filter is ON and domain is NOT available, do nothing (skip display)
                pass
            else:
                # Otherwise, display it
                display_formatted_result(domain, available, status)
        elif item_type == "system_limit":
            # Data for system_limit is (base_keyword, message_string)
            # We only need the message string for display here.
            _keyword_limited, limit_message = data
            output_textbox.configure(state="normal")
            output_textbox.insert("end", limit_message + "\n", "error_domain") # Using error_domain tag
            output_textbox.see("end")
            output_textbox.configure(state="disabled")
        elif item_type == "email_process_complete":
            # This new sentinel comes from handle_send_email_thread
            # Now it's safe to re-enable the start button.
            button_start.configure(state="normal", text="Start Checking")
            return # Stop queue processing for this cycle, all fully done.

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

    button_start.configure(state="disabled", text="Checking...")
    button_stop.configure(state="normal", text="Stop Checking") # Enable stop button

    app.stop_event = threading.Event() # Create new event for this run
    results_q = queue.Queue()

    thread = threading.Thread(
        target=domain_check_thread_target,
        args=(keywords_str, tlds_str, suffixes_str, results_q, app.stop_event), # Pass event
        daemon=True
    )
    thread.start()

    app.after(100, process_results_queue, results_q)

def stop_domain_checks_command():
    """Sets the stop_event to signal the domain checking thread to terminate."""
    if app.stop_event:
        app.stop_event.set()
        log_message("--- Stop signal sent. Waiting for current operations to complete... ---", "error_domain")
        button_stop.configure(state="disabled", text="Stopping...")
    else:
        log_message("--- No active checking process to stop. ---")


# --- Email Sending Thread Target ---
def handle_send_email_thread(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port, results_queue):
    """Target function for sending email in a separate thread."""
    try:
        success = send_email(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port)
        if success:
            results_queue.put(("info", "EMAIL_SUCCESS: Email sent successfully!")) # Added prefix for easier identification
        else:
            # backend_logic.send_email now prints its own errors to console.
            results_queue.put(("info", "EMAIL_ERROR: Failed to send email. Please check email settings and console for detailed errors."))
    except Exception as e:
        results_queue.put(("info", f"EMAIL_ERROR: Unexpected error during email sending: {str(e)}. Check console for details."))
    finally:
        # Signal that the email process (attempt or cancellation) is fully complete.
        # This allows process_results_queue to know it can re-enable the start button.
        results_queue.put(("email_process_complete", None))


# --- Input Fields and Labels (now in left_frame) ---

# --- Seek Parameters Group Frame ---
seek_params_group_frame = customtkinter.CTkFrame(
    master=left_frame,
    fg_color="gray17", # Slightly different from main bg to show the group
    border_width=1,
    border_color="#ff4f00" # Orange border for the group
)
seek_params_group_frame.pack(pady=10, padx=0, fill='x', anchor='n') # padx=0 as left_frame handles outer padding

seek_params_title = customtkinter.CTkLabel(
    master=seek_params_group_frame,
    text="Seek Parameters",
    font=widget_font,
    text_color="#ff4f00"
)
seek_params_title.pack(pady=(5,10), padx=10, anchor='w')

# Note: Existing input fields will be moved into seek_params_group_frame in the next step.
# For now, they remain direct children of left_frame and will appear below this new group frame.

# Label and Entry for Base Keyword(s)
label_keywords = customtkinter.CTkLabel(
    master=seek_params_group_frame, # Changed master
    text="Base Keyword(s):",
    text_color="#FFFFFF"
)
label_keywords.pack(pady=(0, 5), padx=10, fill='x', anchor='w') # Adjusted padding

entry_keywords = customtkinter.CTkEntry(
    master=seek_params_group_frame, # Changed master
    placeholder_text="Enter keyword(s) here, e.g., myawesomesite",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=120 # Added width
)
entry_keywords.pack(pady=5, padx=10, fill='x') # Adjusted padding

# Label and Entry for TLDs
label_tlds = customtkinter.CTkLabel(
    master=seek_params_group_frame, # Changed master
    text="TLDs (e.g., com,net,org):",
    text_color="#FFFFFF"
)
label_tlds.pack(pady=(10, 5), padx=10, fill='x', anchor='w') # Adjusted padding

entry_tlds = customtkinter.CTkEntry(
    master=seek_params_group_frame, # Changed master
    placeholder_text="com,net,org,io",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=280 # Added width
)
entry_tlds.pack(pady=5, padx=10, fill='x') # Adjusted padding

# Label and Entry for Suffixes
label_suffixes = customtkinter.CTkLabel(
    master=seek_params_group_frame, # Changed master
    text="Suffixes (e.g., -pro,-tech):",
    text_color="#FFFFFF"
)
label_suffixes.pack(pady=(10, 5), padx=10, fill='x', anchor='w') # Adjusted padding

entry_suffixes = customtkinter.CTkEntry(
    master=seek_params_group_frame, # Changed master
    placeholder_text="-pro,-app,-store (optional)",
    text_color="#FFFFFF",
    border_color="#ff4f00", # Orange
    fg_color="#2B2B2B",    # Dark Gray
    border_width=2,
    width=120 # Added width
)
entry_suffixes.pack(pady=5, padx=10, fill='x') # Adjusted padding

# --- Number of Domains to Return (now in seek_params_group_frame) ---
label_max_results = customtkinter.CTkLabel(
    master=seek_params_group_frame, # Changed master
    text="Max Results (0 for all):",
    text_color="#FFFFFF"
)
label_max_results.pack(pady=(15, 5), padx=10, fill='x', anchor='w') # Adjusted padding

entry_max_results = customtkinter.CTkEntry(
    master=seek_params_group_frame, # Changed master
    placeholder_text="e.g., 10",
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    border_width=2,
    width=120
)
entry_max_results.insert(0, default_num_domains_value)
entry_max_results.pack(pady=5, padx=10, fill='x') # Adjusted padding

# --- Domain Registrar Dropdown (now in seek_params_group_frame) ---
label_registrar = customtkinter.CTkLabel(
    master=seek_params_group_frame, # Changed master
    text="Select Registrar API (Mock):",
    text_color="#FFFFFF"
)
label_registrar.pack(pady=(15, 5), padx=10, fill='x', anchor='w') # Adjusted padding

combobox_registrar = customtkinter.CTkComboBox(
    master=seek_params_group_frame, # Changed master
    values=registrar_names,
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
default_registrar_name = registrar_names[0]
selected_registrar_obj = next((r for r in config_data.get('registrars', []) if r.get('name') == default_registrar_name), None)
if selected_registrar_obj:
    combobox_registrar.set(selected_registrar_obj['name'])
else:
    combobox_registrar.set(registrar_names[0])
combobox_registrar.pack(pady=5, padx=10, fill='x') # Adjusted padding


# --- Email Notification UI Elements (now in left_frame, remain direct children of left_frame) ---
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

# Placeholder for further inputs if any (e.g. TLDs presets dropdown)
# Placeholder for Registrar specific API key input (if needed in future)

# --- Results Filter Switch ---
filter_available_switch_var = customtkinter.IntVar(value=0) # Default OFF
filter_available_switch = customtkinter.CTkSwitch(
    master=left_frame,
    text="Show Only Available Domains",
    font=widget_font,
    variable=filter_available_switch_var,
    onvalue=1,
    offvalue=0,
    fg_color="#ff4f00",       # Color of the switch knob when ON (Orange)
    progress_color="#FFA500"  # Color of the track when ON (Lighter Orange)
)
filter_available_switch.pack(pady=(15, 10), padx=10, anchor='w')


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
button_stop.configure(state="disabled") # Initially disabled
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


# --- Output Area (now in top_right_frame) ---
output_textbox = customtkinter.CTkTextbox(
    master=top_right_frame, # New master: top_right_frame
    text_color="#FFFFFF",
    fg_color="#1c1c1c",
    border_width=2,
    border_color="#333333"
)
# Initial state is disabled, will be enabled by functions when inserting text
output_textbox.configure(state="disabled")
# Configure a default error tag for messages not otherwise tagged
output_textbox.tag_config("error_domain", foreground="#F39C12") # Orange/Yellow for errors
output_textbox.pack(side="top", fill="both", expand=True, padx=0, pady=0) # Adjusted packing

    # Log initial config load status message if any
    if load_status_message:
        log_message(load_status_message, "error_domain")

# Start the CustomTkinter main loop
app.mainloop()
