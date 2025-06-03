# DotcomSeekr GUI using CustomTkinter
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
# pyinstaller --name DotcomSeekrApp --onefile --windowed --add-data "backend_logic.py:." dotcomseekr_gui.py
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
app.title("DotcomSeekr")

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
    """Helper function to log messages to the log_textbox."""
    # Ensure log_textbox is defined and part of the app's widgets
    if 'log_textbox' in globals() and log_textbox and hasattr(log_textbox, 'winfo_exists') and log_textbox.winfo_exists():
        log_textbox.configure(state="normal")
        if tag:
            log_textbox.insert("end", message + "\n", tag)
        else:
            log_textbox.insert("end", message + "\n")
        log_textbox.see("end")
        log_textbox.configure(state="disabled")
    else:
        # Fallback if log_textbox isn't ready (e.g., during very early startup or if GUI is not fully formed)
        print(f"Log (log_textbox not ready or available): {message}")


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
    global app, config_data, registrar_names, num_domains_presets_raw, num_domains_presets_labels, default_num_domains_value, entry_tlds, entry_max_results, combobox_registrar
    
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

    if hasattr(current_settings_window, 'settings_saved_successfully') and current_settings_window.settings_saved_successfully:
        log_message("Settings saved. Reloading and applying changes...", "available_domain") 

        config_data, reload_status_message = load_config() 
        if reload_status_message: 
            log_message(reload_status_message, "error_domain")

        registrar_names = [r['name'] for r in config_data.get('registrars', []) if r.get('name')]
        if not registrar_names: registrar_names = ["Default Mock"]
        
        combobox_registrar.configure(values=registrar_names)
        pref_def_registrar = config_data.get('user_preferences', {}).get('default_registrar_name', registrar_names[0])
        if pref_def_registrar in registrar_names:
            combobox_registrar.set(pref_def_registrar)
        else:
            combobox_registrar.set(registrar_names[0])

        num_domains_presets_raw = config_data.get('num_domains_presets', [])
        num_domains_presets_labels = [
            p['label'] for p in num_domains_presets_raw
            if isinstance(p, dict) and 'label' in p and 'value' in p
        ]
        if not num_domains_presets_labels: num_domains_presets_labels = ["10 (Max)"] 

        default_label_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_preset_label')
        default_num_limit_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_limit')
        new_default_num_domains_value_str = "10" 

        if default_label_from_prefs:
            limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == default_label_from_prefs), None)
            if limit_obj:
                new_default_num_domains_value_str = str(limit_obj.get('value', 10))
            elif default_num_limit_from_prefs is not None: 
                 new_default_num_domains_value_str = str(default_num_limit_from_prefs)
        elif default_num_limit_from_prefs is not None:
             new_default_num_domains_value_str = str(default_num_limit_from_prefs)
        elif num_domains_presets_raw: 
            new_default_num_domains_value_str = str(num_domains_presets_raw[0].get('value',10))

        default_num_domains_value = new_default_num_domains_value_str 
        
        entry_max_results.delete(0, "end")
        entry_max_results.insert(0, default_num_domains_value)

        default_tlds_preset_string = config_data.get('user_preferences', {}).get('default_tlds_preset', "")
        entry_tlds.delete(0, "end")
        entry_tlds.insert(0, default_tlds_preset_string)
        
        log_message("Configuration updated and applied to the GUI.", "available_domain")
    else:
        log_message("Settings window closed without saving changes.")
    
    if app.settings_window and not app.settings_window.winfo_exists():
        app.settings_window = None

def open_help_window():
    """Opens the HelpWindow."""
    global app
    if not HelpWindow:
        log_message("Error: HelpWindow could not be imported. Ensure help_window.py exists and is correctly defined.", "error_domain")
        return

    if app.help_window is None or not app.help_window.winfo_exists():
        app.help_window = HelpWindow(app) 
        app.help_window.grab_set() 
    else:
        app.help_window.focus()


# --- Main Layout Frames ---
left_frame = customtkinter.CTkScrollableFrame( master=app, width=400, fg_color="transparent", label_text="Controls & Inputs", label_font=widget_font, label_text_color="#ff4f00")
left_frame.pack(side="left", fill="y", padx=(10,0), pady=(10,10))
toggle_button_frame = customtkinter.CTkFrame( master=app, width=30, fg_color="transparent")
toggle_button_frame.pack(side="left", fill="y", padx=0, pady=(10,10))
collapse_expand_button = customtkinter.CTkButton( master=toggle_button_frame, text="◄", width=28, height=50, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A", command=toggle_left_panel_visibility)
collapse_expand_button.pack(anchor="center", expand=True)
right_frame = customtkinter.CTkFrame(app, fg_color="transparent")
right_frame.pack(side="right", fill="both", expand=True, padx=(0, 10), pady=(10,10))
top_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
top_right_frame.pack(side="top", fill="both", expand=True, pady=(0, 5))
bottom_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent", height=100)
bottom_right_frame.pack(side="bottom", fill="x", expand=False, pady=(5, 0))
box1_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box1_frame.pack(side="left", fill="both", expand=True, padx=(0,5), pady=0)
box2_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box2_frame.pack(side="left", fill="both", expand=True, padx=5, pady=0)
box3_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
box3_frame.pack(side="left", fill="both", expand=True, padx=(5,0), pady=0) 

# --- UI Elements in Box1 (Settings, Help) ---
settings_button = customtkinter.CTkButton(box1_frame, text="Settings", command=open_settings_window, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A")
settings_button.pack(pady=(10,5), padx=5, anchor="center", fill="x") 
help_faq_button = customtkinter.CTkButton(box1_frame, text="Help/FAQ", command=open_help_window, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A")
help_faq_button.pack(pady=(5,10), padx=5, anchor="center", fill="x") 

# --- UI Elements in Box2 (Logo) ---
logo_placeholder_frame = customtkinter.CTkFrame(master=box2_frame, width=150, height=40, fg_color="gray15", border_width=1, border_color="#ff4f00")
logo_placeholder_frame.pack(pady=(5,5), padx=10, anchor="center")
logo_text = customtkinter.CTkLabel(master=logo_placeholder_frame, text="DotcomSeekr Logo", text_color="gray50", font=("Arial", 8))
logo_text.pack(expand=True, fill="both", padx=5, pady=5)

# --- UI Elements for Box3 (Log Textbox) ---
log_textbox = customtkinter.CTkTextbox( master=box3_frame, text_color="#FFFFFF", fg_color="#101010", border_width=1, border_color="#333333", wrap="word")
log_textbox.pack(side="top", fill="both", expand=True, padx=0, pady=0)
log_textbox.configure(state="disabled")


# --- Functions for GUI Logic (Continued) ---
def display_formatted_result(domain_name, is_available, status_msg):
    output_textbox.configure(state="normal")
    tag_name = "available_domain" if is_available else ("error_domain" if "Failed: HTTP" in status_msg else "unavailable_domain")
    color = "#2ECC71" if is_available else ("#F39C12" if "Failed: HTTP" in status_msg else "#E74C3C")
    output_textbox.tag_config(tag_name, foreground=color)
    output_textbox.insert("end", f"{domain_name}: {status_msg}\n", tag_name)
    output_textbox.see("end")
    output_textbox.configure(state="disabled")

def domain_check_thread_target(prefixes_str, keywords_str, tlds_str, suffixes_str, results_queue, stop_event):
    try:
        max_results_str = entry_max_results.get().strip()
        max_to_find = int(max_results_str) if max_results_str.isdigit() and int(max_results_str) >= 0 else 0
        if not max_results_str.isdigit() or int(max_results_str) < 0 :
             results_queue.put(("info", f"Warning: Invalid 'Max Results' value '{max_results_str}'. Finding all available."))


        keywords = [kw.strip() for kw in keywords_str.split(',') if kw.strip()]
        if not keywords: 
            results_queue.put(("info", "Please enter at least one base keyword."))
            results_queue.put(None) 
            return

        for keyword in keywords:
            if stop_event.is_set():
                results_queue.put(("stopped", None, "Domain checking was stopped before processing all keywords."))
                return 

            results_queue.put(("info", f"--- Checking keyword: {keyword} (Max available to find: {max_to_find if max_to_find > 0 else 'All'}) ---"))
            for domain, available, status in check_domain(
                prefixes_str=prefixes_str, 
                base_keyword=keyword,
                suffixes_str=suffixes_str,
                extensions_str=tlds_str, 
                max_available_to_find=max_to_find,
                stop_event=stop_event):
                if domain == "stopped": 
                    results_queue.put(("stopped", None, status)) 
                    return 
                results_queue.put(("result", (domain, available, status)))
                if stop_event.is_set(): 
                    results_queue.put(("stopped", None, "Domain checking was stopped by the user."))
                    return
            results_queue.put(("info", f"--- Finished checking for keyword: {keyword} ---"))
        if not stop_event.is_set(): # Only if not stopped
            results_queue.put(("info", "--- All checks complete ---"))
    except Exception as e:
        results_queue.put(("info", f"Error in checking thread: {str(e)}"))
    finally:
        results_queue.put(None) 

def process_results_queue(results_queue):
    try:
        show_only_available = filter_available_switch_var.get() == 1
        item = results_queue.get_nowait() 
        item_type, data = item if item else (None, None)

        if item is None or item_type == "stopped": 
            if item_type == "stopped":
                _, _, message = data if data and len(data) == 3 else (None, None, "Operation stopped.")
                log_message(message, "error_domain") 
            
            button_start.configure(state="normal", text="Start Checking")
            button_stop.configure(state="disabled", text="Stop Checking") 
            if app.stop_event: 
                app.stop_event.clear() 
                app.stop_event = None
            
            if item_type == "stopped" and email_notify_checkbox.get() == 1:
                log_message("Checks stopped. Email notification skipped.", "error_domain")
            return 

        if item_type == "info":
            if data.startswith("EMAIL_ERROR:"): log_message(data, "error_domain")
            elif data.startswith("EMAIL_SUCCESS:"): log_message(data, "available_domain")
            else: log_message(data) 
        elif item_type == "result":
            domain, available, status = data
            if not (show_only_available and not available):
                display_formatted_result(domain, available, status)
        elif item_type == "system_limit":
            _keyword_limited, limit_message = data
            log_message(limit_message, "error_domain")
        elif item_type == "email_process_complete":
            button_start.configure(state="normal", text="Start Checking")
            return 
        app.after(100, process_results_queue, results_queue)
    except queue.Empty:
        app.after(100, process_results_queue, results_queue)
    except Exception as e:
        log_message(f"Error processing GUI update: {str(e)}", "error_domain")
        app.after(100, process_results_queue, results_queue)

def start_domain_checks_command():
    # Ensure log_textbox is used for initial messages if output_textbox isn't ready
    # For this function, output_textbox should be ready, but log_message handles it.
    log_message("Starting domain checks...") # Changed to log_message
    
    prefixes_str = entry_prefixes.get() 
    keywords_str = entry_keywords.get()
    tlds_str = entry_tlds.get()
    suffixes_str = entry_suffixes.get()

    if not keywords_str.strip():
        log_message("Error: Base Keyword(s) field cannot be empty.\nPlease enter keywords to search.", "error_domain")
        return

    button_start.configure(state="disabled", text="Checking...")
    button_stop.configure(state="normal", text="Stop Checking") 
    app.stop_event = threading.Event() 
    results_q = queue.Queue()
    thread = threading.Thread( target=domain_check_thread_target, args=(prefixes_str, keywords_str, tlds_str, suffixes_str, results_q, app.stop_event), daemon=True )
    thread.start()
    app.after(100, process_results_queue, results_q)

def stop_domain_checks_command():
    if app.stop_event:
        app.stop_event.set()
        log_message("--- Stop signal sent. Waiting for current operations to complete... ---", "error_domain")
        button_stop.configure(state="disabled", text="Stopping...")
    else:
        log_message("--- No active checking process to stop. ---")

def handle_send_email_thread(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port, results_queue):
    try:
        success = send_email(sender_addr, password, recipient_addr, subject, body, smtp_host, smtp_port)
        if success: results_queue.put(("info", "EMAIL_SUCCESS: Email sent successfully!")) 
        else: results_queue.put(("info", "EMAIL_ERROR: Failed to send email. Please check email settings and console for detailed errors."))
    except Exception as e:
        results_queue.put(("info", f"EMAIL_ERROR: Unexpected error during email sending: {str(e)}. Check console for details."))
    finally:
        results_queue.put(("email_process_complete", None))

# --- Input Fields and Labels (now in left_frame) ---
seek_params_group_frame = customtkinter.CTkFrame( master=left_frame, fg_color="gray17", border_width=1, border_color="#ff4f00" )
seek_params_group_frame.pack(pady=10, padx=0, fill='x', anchor='n') 
seek_params_title = customtkinter.CTkLabel( master=seek_params_group_frame, text="Seek Parameters", font=widget_font, text_color="#ff4f00")
seek_params_title.pack(pady=(5,10), padx=10, anchor='w')

# --- Prefixes ---
prefix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
prefix_frame.pack(pady=(5,2), padx=10, fill='x') 
label_prefixes = customtkinter.CTkLabel( master=prefix_frame, text="Prefixes:", text_color="#FFFFFF", width=80 )
label_prefixes.pack(side="left", padx=(0,5))
entry_prefixes = customtkinter.CTkEntry( master=prefix_frame, placeholder_text="e.g., my, the (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_prefixes.pack(side="left", expand=True, fill="x")

# --- Base Keyword(s) ---
keyword_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
keyword_frame.pack(pady=2, padx=10, fill='x') 
label_keywords = customtkinter.CTkLabel( master=keyword_frame, text="Keywords:", text_color="#FFFFFF", width=80 )
label_keywords.pack(side="left", padx=(0,5)) 
entry_keywords = customtkinter.CTkEntry( master=keyword_frame, placeholder_text="e.g., myawesomesite, anothersite (comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_keywords.pack(side="left", expand=True, fill="x") 

# --- TLDs ---
tld_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
tld_frame.pack(pady=2, padx=10, fill='x')
label_tlds = customtkinter.CTkLabel( master=tld_frame, text="TLDs:", text_color="#FFFFFF", width=80)
label_tlds.pack(side="left", padx=(0,5))
entry_tlds = customtkinter.CTkEntry( master=tld_frame, placeholder_text="e.g., com, net, org, io (comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_tlds.pack(side="left", expand=True, fill="x") 

# --- Suffixes ---
suffix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
suffix_frame.pack(pady=2, padx=10, fill='x')
label_suffixes = customtkinter.CTkLabel( master=suffix_frame, text="Suffixes:", text_color="#FFFFFF", width=80)
label_suffixes.pack(side="left", padx=(0,5))
entry_suffixes = customtkinter.CTkEntry( master=suffix_frame, placeholder_text="e.g., -app, -store (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_suffixes.pack(side="left", expand=True, fill="x") 

# --- Max Results ---
max_results_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
max_results_frame.pack(pady=(10,2), padx=10, fill='x') 
label_max_results = customtkinter.CTkLabel( master=max_results_frame, text="Max Results:", text_color="#FFFFFF", width=80)
label_max_results.pack(side="left", padx=(0,5))
entry_max_results = customtkinter.CTkEntry( master=max_results_frame, placeholder_text="0 for all", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_max_results.insert(0, default_num_domains_value)
entry_max_results.pack(side="left", expand=True, fill="x") 

# --- Domain Registrar Dropdown ---
registrar_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
registrar_frame.pack(pady=2, padx=10, fill='x')
label_registrar = customtkinter.CTkLabel( master=registrar_frame, text="Registrar:", text_color="#FFFFFF", width=80)
label_registrar.pack(side="left", padx=(0,5))
combobox_registrar = customtkinter.CTkComboBox( master=registrar_frame, values=registrar_names, text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", dropdown_fg_color="#2B2B2B", dropdown_hover_color="#ff4f00", dropdown_text_color="#FFFFFF", button_color="#ff4f00", button_hover_color="#CC3F00")
default_registrar_name = registrar_names[0] 
selected_registrar_obj = next((r for r in config_data.get('registrars', []) if r.get('name') == default_registrar_name), None)
if selected_registrar_obj: combobox_registrar.set(selected_registrar_obj['name'])
else: combobox_registrar.set(registrar_names[0])
combobox_registrar.pack(side="left", expand=True, fill="x") 

# --- Email Notification UI Elements (remain direct children of left_frame) ---
email_notify_checkbox = customtkinter.CTkCheckBox( master=left_frame, text="Send Email Notification of Results", text_color="#FFFFFF")
email_notify_checkbox.pack(pady=(15, 5), padx=10, anchor='w') 
recipient_email_frame = customtkinter.CTkFrame(left_frame, fg_color="transparent")
recipient_email_frame.pack(pady=2, padx=10, fill='x')
recipient_email_label = customtkinter.CTkLabel( master=recipient_email_frame, text="To Email:", text_color="#FFFFFF", width=80)
recipient_email_label.pack(side="left", padx=(0,5))
recipient_email_entry = customtkinter.CTkEntry( master=recipient_email_frame, placeholder_text="recipient@example.com", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
recipient_email_entry.pack(side="left", expand=True, fill="x") 

# --- Results Filter Switch ---
filter_available_switch_var = customtkinter.IntVar(value=0) 
filter_available_switch = customtkinter.CTkSwitch( master=left_frame, text="Show Only Available Domains", font=widget_font, variable=filter_available_switch_var, onvalue=1, offvalue=0, fg_color="#ff4f00", progress_color="#FFA500" )
filter_available_switch.pack(pady=(15, 10), padx=10, anchor='w')

# --- Control Buttons (now in left_frame) ---
button_start = customtkinter.CTkButton( master=left_frame, text="Start Checking", fg_color="#ff4f00", text_color="#FFFFFF", hover_color="#CC3F00", command=start_domain_checks_command, font=("Arial", 12) )
button_start.pack(pady=6, padx=0, fill='x') 
button_stop = customtkinter.CTkButton( master=left_frame, text="Stop Checking", fg_color="#ff0000", text_color="#FFFFFF", hover_color="#CC0000", command=stop_domain_checks_command, font=("Arial", 12) )
button_stop.configure(state="disabled") 
button_stop.pack(pady=6, padx=0, fill='x') 

# --- Powered By Label (at the bottom of left_frame) ---
powered_by_label = customtkinter.CTkLabel( master=left_frame, text="Powered By MaximiseAI", font=powered_by_font, text_color="#ff4f00" )
powered_by_label.pack(side="bottom", pady=(20, 10), padx=0, anchor="s")

# --- Output Area (now in top_right_frame) ---
# This is the main results textbox
output_textbox = customtkinter.CTkTextbox( master=top_right_frame, text_color="#FFFFFF", fg_color="#1c1c1c", border_width=2, border_color="#333333", wrap="word") # Added wrap="word"
output_textbox.configure(state="disabled")
output_textbox.tag_config("error_domain", foreground="#F39C12") 
output_textbox.pack(side="top", fill="both", expand=True, padx=0, pady=0) 

if load_status_message:
    log_message(load_status_message, "error_domain")

app.mainloop()
