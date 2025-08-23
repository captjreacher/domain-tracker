# DotcomSeekr GUI using CustomTkinter
# To run this, you need to install customtkinter: pip install customtkinter

import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

try:
    from settings_window import SettingsWindow
    from help_window import HelpWindow
    from print_window import PrintWindow
except ImportError as e:
    SettingsWindow = None
    HelpWindow = None
    PrintWindow = None
    logger.error("Error importing window class: %s", e)

import customtkinter
from backend_logic import check_domain
from config_utils import load_config, CONFIG_FILE_PATH as C_CONFIG_FILE_PATH
from role_utils import determine_registrar_combobox, get_user_role
import threading
import queue
from PIL import Image
import os
import webbrowser
from version import __version__


# --- Tooltip Helper Class ---
class Tooltip:
    def __init__(self, widget, text, master_for_tip_label):
        self.widget = widget
        self.text = text
        self.master_for_tip_label = master_for_tip_label
        self.tooltip_label = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)

    def show_tooltip(self, event=None):
        if self.tooltip_label is not None and self.tooltip_label.winfo_exists():
            return
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 2
        self.tooltip_label = customtkinter.CTkLabel(
            master=self.master_for_tip_label, text=self.text, fg_color=("#DCE4EE", "#2B2B2B"),
            text_color=("#1E1E1E", "#DCE4EE"), corner_radius=3, padx=5, pady=3,
            font=("Arial", 10), wraplength=200 )
        self.tooltip_label.place(x=x, y=y)
        self.tooltip_label.lift()

    def hide_tooltip(self, event=None):
        if self.tooltip_label is not None and self.tooltip_label.winfo_exists():
            self.tooltip_label.destroy()
            self.tooltip_label = None

# Set appearance mode and default color theme
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue")

# Create the main application window
app = customtkinter.CTk()

# --- Custom Font Definition (with fallback) ---
try:
    powered_by_font = customtkinter.CTkFont(family="Poppins Light", size=20, slant="italic")
except Exception as e:
    print(f"Poppins Light font not found or error loading: {e}. Using system sans-serif.")
    powered_by_font = customtkinter.CTkFont(family="Arial", size=18, slant="italic")
widget_font = customtkinter.CTkFont(family="Arial", size=12, weight="bold")

# --- Global Panel State ---
is_left_panel_collapsed = False
collapse_expand_button = None
demo_label = None

# Set window title
app.title("DotcomSeekr")
app.geometry("800x750")
app.configure(fg_color="#000000")

# --- Initialize window attributes ---
app.settings_window = None
app.help_window = None
app.stop_event = None
app.joiner_var = customtkinter.StringVar(master=app, value="n/a")
app.joiner_before_var = customtkinter.IntVar(master=app, value=0)
app.joiner_after_var = customtkinter.IntVar(master=app, value=0)
app.joiner_both_var = customtkinter.IntVar(master=app, value=0)

# --- Load Configuration ---
config_data, load_status_message = load_config(path=C_CONFIG_FILE_PATH)
user_role = get_user_role(config_data)
registrar_names, registrar_state, default_registrar = determine_registrar_combobox(config_data)


num_domains_presets_raw = config_data.get('num_domains_presets', [])
num_domains_presets_labels = [ p['label'] for p in num_domains_presets_raw if isinstance(p, dict) and 'label' in p and 'value' in p ]
if not num_domains_presets_labels: num_domains_presets_labels = ["10 (Max)"] # Fallback if empty or malformed

# Determine default_num_domains_value based on config, ensuring it's a string for the Entry widget
default_num_domains_value_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_limit')
default_num_domains_label_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_preset_label')

if default_num_domains_label_from_prefs: # Label has priority
    limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == default_num_domains_label_from_prefs), None)
    if limit_obj:
        default_num_domains_value = str(limit_obj.get('value', 10))
    elif default_num_domains_value_from_prefs is not None: # Fallback to direct value if label is invalid
        default_num_domains_value = str(default_num_domains_value_from_prefs)
    else: # Ultimate fallback
        default_num_domains_value = "10"
elif default_num_domains_value_from_prefs is not None: # No label, but direct value exists
    default_num_domains_value = str(default_num_domains_value_from_prefs)
elif num_domains_presets_raw and isinstance(num_domains_presets_raw[0], dict) and 'value' in num_domains_presets_raw[0]: # Fallback to first preset's value
    default_num_domains_value = str(num_domains_presets_raw[0].get('value', 10))
else: # Ultimate fallback if presets are empty or malformed
    default_num_domains_value = "10"


TARGET_PANEL_WIDTH = 250

# --- Functions for GUI Logic ---

def create_clickable_label(parent, text, url):
    """Creates a clickable label that opens a URL."""
    label = customtkinter.CTkLabel(parent, text=text, text_color="#6495ED", cursor="hand2")
    label.pack(side="left", padx=(5, 10))
    label.bind("<Button-1>", lambda e: webbrowser.open_new_tab(url))
    return label
def log_message(message, tag=None):
    if 'output_scrollable_frame' in globals() and output_scrollable_frame and hasattr(output_scrollable_frame, 'winfo_exists') and output_scrollable_frame.winfo_exists():
        log_entry_frame = customtkinter.CTkFrame(output_scrollable_frame, fg_color="transparent")
        log_entry_frame.pack(fill="x", pady=1, padx=5)

        log_color = "#FFFFFF" # Default color
        if tag == "error_domain": log_color = "#E74C3C"
        elif tag == "available_domain": log_color = "#2ECC71"
        elif tag == "warning_message": log_color = "#FFA500"

        log_label = customtkinter.CTkLabel(log_entry_frame, text=f"LOG: {message}", text_color=log_color, wraplength=output_scrollable_frame.winfo_width() - 20)
        log_label.pack(side="left", anchor="w")
    else:
        print(f"Log (output frame not ready): {message}")
def toggle_left_panel_visibility():
    global is_left_panel_collapsed, left_frame, collapse_expand_button
    is_left_panel_collapsed = not is_left_panel_collapsed
    if is_left_panel_collapsed:
        left_frame.pack_forget()
        if collapse_expand_button:
            collapse_expand_button.configure(text="►")
        log_message("Left panel collapsed.")
    else:
        left_frame.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(10, 0),
            pady=(10, 10),
            before=toggle_button_frame,
        )
        if collapse_expand_button:
            collapse_expand_button.configure(text="◄")
        log_message("Left panel expanded.")
def open_settings_window():
    global app, config_data, registrar_names, registrar_state, default_registrar, num_domains_presets_raw, default_num_domains_value, entry_tlds, entry_max_results, combobox_registrar, user_role
    if not SettingsWindow:
        log_message("Error: SettingsWindow class not available. Import might have failed.", "error_domain")
        return
    if app.settings_window is not None and app.settings_window.winfo_exists():
        app.settings_window.focus()
        app.settings_window.grab_set()
    else:
        try:
            current_settings_window = SettingsWindow(app)
            app.settings_window = current_settings_window
            current_settings_window.grab_set()
            app.wait_window(current_settings_window)
            if hasattr(current_settings_window, 'settings_saved_successfully') and current_settings_window.settings_saved_successfully:
                log_message("Settings saved. Reloading and applying changes from main GUI...", "log_default")

                config_data, reload_status_message = load_config(path=C_CONFIG_FILE_PATH)  # This reassigns the global config_data
                if reload_status_message: log_message(reload_status_message, "error_domain")

                # Update role and registrar combobox values, selection and state
                user_role = get_user_role(config_data)
                registrar_names, registrar_state, default_registrar = determine_registrar_combobox(config_data)
                if combobox_registrar:
                    current_selection = combobox_registrar.get()
                    combobox_registrar.configure(values=registrar_names, state=registrar_state)
                    if current_selection in registrar_names:
                        combobox_registrar.set(current_selection)
                    elif registrar_names:
                        combobox_registrar.set(default_registrar)

                # Update default values displayed in the main GUI from reloaded config_data
                user_prefs = config_data.get('user_preferences', {})
                new_default_num_domains_value_from_prefs = user_prefs.get('default_num_domains_limit')
                new_default_num_domains_label_from_prefs = user_prefs.get('default_num_domains_preset_label')
                temp_default_num_value = "10"
                if new_default_num_domains_label_from_prefs:
                    limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == new_default_num_domains_label_from_prefs), None)
                    if limit_obj: temp_default_num_value = str(limit_obj.get('value', 10))
                    elif new_default_num_domains_value_from_prefs is not None: temp_default_num_value = str(new_default_num_domains_value_from_prefs)
                elif new_default_num_domains_value_from_prefs is not None: temp_default_num_value = str(new_default_num_domains_value_from_prefs)
                elif num_domains_presets_raw and isinstance(num_domains_presets_raw[0], dict) and 'value' in num_domains_presets_raw[0]:
                    temp_default_num_value = str(num_domains_presets_raw[0].get('value', 10))
                default_num_domains_value = temp_default_num_value
                if entry_max_results:
                    entry_max_results.delete(0, "end")
                    entry_max_results.insert(0, default_num_domains_value)
                default_tlds_preset_string = user_prefs.get('default_tlds_preset', "")
                if entry_tlds:
                    entry_tlds.delete(0, "end")
                    entry_tlds.insert(0, default_tlds_preset_string)

                global demo_label
                is_demo_mode = user_prefs.get('demo_account', False)

                if is_demo_mode and demo_label is None:
                    # Create and pack the demo label if it should exist but doesn't
                    demo_label = customtkinter.CTkLabel(
                        master=left_frame,
                        text="DEMO MODE",
                        font=customtkinter.CTkFont(size=14, weight="bold"),
                        text_color="#FFA500",
                        fg_color="#333333",
                        corner_radius=5
                    )
                    demo_label.pack(pady=(10, 0), padx=10, fill='x')
                    Tooltip(demo_label, "The application is in demo mode. Domain checks are simulated.", app)
                    if "Default Mock" in registrar_names:
                        combobox_registrar.set("Default Mock")
                    else:
                        combobox_registrar.set(default_registrar)
                elif not is_demo_mode and demo_label is not None:
                    # Destroy the demo label if it exists but shouldn't
                    demo_label.destroy()
                    demo_label = None
                    if "Namecheap API" in registrar_names:
                        combobox_registrar.set("Namecheap API")
                    else:
                        combobox_registrar.set(default_registrar)


                log_message("Configuration updated and applied to the GUI.", "log_default")
            else:
                log_message("Settings window closed. No settings saved event detected.", "log_default")
            if app.settings_window and not app.settings_window.winfo_exists(): app.settings_window = None
        except Exception as e:
            log_message(f"Error opening SettingsWindow: {e}", "error_domain")
            if app.settings_window:
                app.settings_window.destroy()
                app.settings_window = None
def open_help_window():
    global app
    if not HelpWindow: log_message("Error: HelpWindow could not be imported.", "error_domain"); return
    if app.help_window is None or not app.help_window.winfo_exists():
        app.help_window = HelpWindow(app); app.help_window.grab_set()
    else: app.help_window.focus()

# --- Main Layout Frames ---
left_frame = customtkinter.CTkScrollableFrame(
    master=app,
    width=500,
    fg_color="transparent",
    label_text="Controls & Inputs",
    label_font=widget_font,
    label_text_color="#ff4f00",
)
left_frame.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(10, 10))
toggle_button_frame = customtkinter.CTkFrame( master=app, width=30, fg_color="transparent")
toggle_button_frame.pack(side="left", fill="y", padx=0, pady=(10,10))
collapse_expand_button = customtkinter.CTkButton( master=toggle_button_frame, text="◄", width=28, height=50, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A", command=toggle_left_panel_visibility)
collapse_expand_button.pack(anchor="n", pady=10, expand=False)
right_frame = customtkinter.CTkFrame(app, width=250, fg_color="transparent")
right_frame.pack(side="left", fill="both", padx=(5, 10), pady=(10, 10))
right_frame.grid_rowconfigure(0, weight=1)
right_frame.grid_rowconfigure(1, weight=0)
right_frame.grid_rowconfigure(2, weight=0)
right_frame.grid_columnconfigure(0, weight=1)
bottom_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent", height=100)
bottom_right_frame.grid(row=2, column=0, sticky="ew", pady=(5,0))
buttons_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
buttons_frame.grid(row=1, column=0, sticky="ew", pady=(5,0))
logo_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
logo_frame.grid(row=2, column=0, sticky="s", pady=(5,0))
logo_label = customtkinter.CTkLabel(master=logo_frame, text="")
# Construct path to logo relative to the script's location for robustness
script_dir = os.path.dirname(os.path.abspath(__file__))
LOGO_FILE_PATH = os.path.abspath(os.path.join(script_dir, "Picture1.ico"))
try:
    print(f"DEBUG_GUI: Attempting to load logo from: {LOGO_FILE_PATH}") # Debug print for path
    logo_image_pil = Image.open(LOGO_FILE_PATH)

    # Resize the logo to 150px width, maintaining aspect ratio
    original_width, original_height = logo_image_pil.size
    aspect_ratio = original_height / original_width
    new_width = 150
    new_height = int(new_width * aspect_ratio)

    resampling_filter = Image.LANCZOS if hasattr(Image, 'LANCZOS') else Image.Resampling.LANCZOS
    resized_logo_pil = logo_image_pil.resize((new_width, new_height), resampling_filter)
    logo_ctk_image = customtkinter.CTkImage(light_image=resized_logo_pil, dark_image=resized_logo_pil, size=(new_width, new_height))
    logo_label.configure(image=logo_ctk_image)
except FileNotFoundError:
    logo_label.configure(text=f"[Logo: {os.path.basename(LOGO_FILE_PATH)} not found at {LOGO_FILE_PATH}]", text_color="gray50", font=("Arial", 8), wraplength=TARGET_PANEL_WIDTH - 10)
except Exception as e:
    logo_label.configure(text=f"[Error loading logo: {os.path.basename(LOGO_FILE_PATH)} - {e}]", text_color="red", font=("Arial", 8), wraplength=TARGET_PANEL_WIDTH - 10); print(f"Logo loading error: {e}")
logo_label.pack(pady=5, padx=10)
top_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
top_right_frame.grid(row=0, column=0, sticky="nsew", pady=(0,5))

bottom_right_frame.grid_columnconfigure(0, weight=1)
bottom_right_frame.grid_columnconfigure(1, weight=1)

# --- Bottom Left Buttons ---
settings_button = customtkinter.CTkButton(buttons_frame, text="Settings", command=open_settings_window, fg_color="#ff4f00", text_color="#FFFFFF", font=customtkinter.CTkFont(size=12, weight="bold"), hover_color="#CC3F00", border_width=1, border_color="gray70")
settings_button.pack(side="left", pady=(10,5), padx=5)
help_faq_button = customtkinter.CTkButton(buttons_frame, text="Help/FAQ", command=open_help_window, fg_color="#ff4f00", text_color="#FFFFFF", font=customtkinter.CTkFont(size=12, weight="bold"), hover_color="#CC3F00", border_width=1, border_color="gray70")
help_faq_button.pack(side="left", pady=(10,5), padx=5)
print_button_bottom = customtkinter.CTkButton(buttons_frame, text="Download", fg_color="#ff0000", text_color="#FFFFFF", hover_color="#CC0000", font=("Arial", 12, "bold"), command=lambda: open_print_window())
print_button_bottom.pack(side="left", pady=(10,5), padx=5)

# --- Bottom Right Logo ---
logo_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
logo_frame.grid(row=0, column=1, sticky="e")

results_data = []

def open_print_window():
    if not PrintWindow:
        log_message("Error: PrintWindow class not available. Import might have failed.", "error_domain")
        return
    print_window = PrintWindow(app, data_to_print=results_data)
    print_window.grab_set()
def display_formatted_result(domain_name, is_available, status_msg, search_url=None, buy_url=None):
    # This function will now create a frame for each result line
    result_frame = customtkinter.CTkFrame(output_scrollable_frame, fg_color="transparent")
    result_frame.pack(fill="x", pady=0, padx=5, ipady=0)
    output_scrollable_frame._parent_canvas.yview_moveto(1.0)

    domain_label = customtkinter.CTkLabel(result_frame, text=domain_name, text_color="#3498DB", cursor="hand2", font=customtkinter.CTkFont(underline=True), wraplength=0)
    domain_label.pack(side="left", padx=(0, 10))
    if is_available and search_url:
        domain_label.bind("<Button-1>", lambda e, url=search_url: webbrowser.open_new_tab(url))
        Tooltip(domain_label, f"Click to view '{domain_name}' on {registrar_name}", app)

    status_color = "#2ECC71" if is_available else "#E74C3C"
    status_label = customtkinter.CTkLabel(result_frame, text=status_msg, text_color=status_color, wraplength=0)
    status_label.pack(side="left", padx=(0, 10))

    if is_available and buy_url:
        buy_button = customtkinter.CTkButton(result_frame, text="Buy Now", width=80, height=24,
                                             command=lambda url=buy_url: webbrowser.open_new_tab(url),
                                             fg_color="#2ECC71", hover_color="#27AE60")
        buy_button.pack(side="right", padx=(10, 0))

    spacer = customtkinter.CTkFrame(result_frame, fg_color="transparent")
    spacer.pack(side="left", expand=True, fill="x")
def domain_check_thread_target(prefixes_str, keywords_str, tlds_str, suffixes_str,
                               joiner_char, joiner_before_state, joiner_after_state, joiner_both_state,
                               registrar_choice, results_queue, stop_event, exclude_numbers, max_chars,
                               min_price, max_price, expired, pending_delete):
    print(f"DEBUG domain_check_thread_target: registrar_choice = '{registrar_choice}'")
    aggregated_total_checked = 0
    aggregated_total_available = 0
    max_to_find_overall = 0
    try:
        max_results_str = entry_max_results.get().strip()
        max_to_find_overall = int(max_results_str) if max_results_str.isdigit() and int(max_results_str) >= 0 else 0
        if not max_results_str.isdigit() or int(max_results_str) < 0:
             results_queue.put(("info", f"LOG: Warning: Invalid 'Max Results' value '{max_results_str}'. Finding all available per keyword."))
        individual_keywords = [kw.strip() for kw in keywords_str.split(',') if kw.strip()]
        if not individual_keywords:
            results_queue.put(("info", "LOG: Please enter at least one base keyword."))
            results_queue.put(None); return
        for keyword_from_gui in individual_keywords:
            if "*" in keyword_from_gui:
                results_queue.put(("info", f"LOG: Skipping keyword with literal '*': {keyword_from_gui}"))
                continue
            if stop_event.is_set(): results_queue.put(("stopped", None, "Domain checking was stopped by the user.")); return
            results_queue.put(("info", f"LOG: --- Processing keyword: {keyword_from_gui} (Max available for this group: {max_to_find_overall if max_to_find_overall > 0 else 'All'}) ---"))
            for item_from_backend in check_domain(
                prefixes_str=prefixes_str, base_keyword=keyword_from_gui, suffixes_str=suffixes_str, extensions_str=tlds_str,
                max_available_to_find=max_to_find_overall, registrar_choice=registrar_choice, config=config_data,
                stop_event=stop_event, joiner_char=joiner_char, joiner_before_kw=joiner_before_state,
                joiner_after_kw=joiner_after_state, joiner_both_kw=joiner_both_state,
                exclude_numbers=exclude_numbers, max_chars=max_chars,
                min_price=min_price, max_price=max_price, expired=expired, pending_delete=pending_delete):
                item_type = item_from_backend[0]
                if item_type == "keyword_group_summary":
                    _, _, stats_dict = item_from_backend
                    aggregated_total_checked += stats_dict["total_checked"]
                    aggregated_total_available += stats_dict["available_found"]
                elif item_type == "system_limit": results_queue.put(item_from_backend)
                elif item_type == "stopped": results_queue.put(item_from_backend); return
                else: results_queue.put(("result", item_from_backend))
                if stop_event.is_set(): results_queue.put(("stopped", None, "Domain checking was stopped by the user.")); return
        if not stop_event.is_set():
            results_queue.put(("final_summary", {"max_records_setting": max_to_find_overall,
                                                 "total_checked_overall": aggregated_total_checked,
                                                 "total_available_overall": aggregated_total_available}))
            results_queue.put(("info", "LOG: --- All checks complete ---"))
    except Exception as e: results_queue.put(("info", f"LOG: Error in checking thread: {str(e)}"))
    finally: results_queue.put(None)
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
            if app.stop_event: app.stop_event.clear(); app.stop_event = None
            # Removed email notification part as feature was removed
            return
        if item_type == "info":
            log_message(data.replace("LOG: ", ""), "log_default")
        elif item_type == "result":
            domain, available, status, registrar_name = data
            registrar_config = next((r for r in config_data.get('registrars', []) if r.get('name') == registrar_name), {})
            registrar_module = get_registrar(registrar_name)
            search_url = registrar_module.search_url(domain, registrar_config) if available else None
            buy_url = registrar_module.purchase_url(domain, registrar_config) if available else None
            results_data.append((domain, available, status, search_url, buy_url))
            if not (show_only_available and not available):
                display_formatted_result(domain, available, status, registrar_name)
        elif item_type == "system_limit":
            original_keyword, limit_message = data[1], data[2]
            log_message(f"For '{original_keyword}': {limit_message}", "error_domain")
        elif item_type == "final_summary":
            stats = data
            not_available_count = stats["total_checked_overall"] - stats["total_available_overall"]
            summary_message = (f"RECONCILIATION (End of Run):\n"
                f"- Max Records Setting (per keyword group): {stats['max_records_setting'] if stats['max_records_setting'] > 0 else 'All'}\n"
                f"- Total Domains Processed (all keywords & variations): {stats['total_checked_overall']}\n"
                f"- Total Available Found (all keywords & variations): {stats['total_available_overall']}\n"
                f"- Total Not Available/Error: {not_available_count}")
            log_message(summary_message.replace("LOG: ",""), tag="available_domain")
        app.after(100, process_results_queue, results_queue)
    except queue.Empty: app.after(100, process_results_queue, results_queue)
    except Exception as e:
        log_message(f"Error processing GUI update: {str(e)}", "error_domain")
        app.after(100, process_results_queue, results_queue)
def start_domain_checks_command():
    log_message("Starting domain checks...")
    results_data.clear()
    prefixes_str = entry_prefixes.get()
    keywords_str = entry_keywords.get()
    tlds_str = entry_tlds.get()
    suffixes_str = entry_suffixes.get()
    joiner_char = app.joiner_var.get()
    joiner_before_kw_state = app.joiner_before_var.get()
    joiner_after_kw_state = app.joiner_after_var.get()
    joiner_both_kw_state = app.joiner_both_var.get()
    registrar_choice = combobox_registrar.get()

    exclude_numbers = app.exclude_numbers_var.get() == 1
    max_chars_str = entry_max_chars.get().strip()
    max_chars = int(max_chars_str) if max_chars_str.isdigit() else 0
    min_price = app.min_price_var.get()
    max_price = app.max_price_var.get()
    expired = app.expired_var.get() == 1
    pending_delete = app.pending_delete_var.get() == 1


    if not keywords_str.strip():
        log_message("Error: Base Keyword(s) field cannot be empty.\nPlease enter keywords to search.", "error_domain"); return
    button_start.configure(state="disabled", text="Checking...")
    button_stop.configure(state="normal", text="Stop Checking")
    app.stop_event = threading.Event()
    results_q = queue.Queue()
    thread = threading.Thread(
        target=domain_check_thread_target,
        args=(prefixes_str, keywords_str, tlds_str, suffixes_str,
              joiner_char, joiner_before_kw_state, joiner_after_kw_state, joiner_both_kw_state,
              registrar_choice, results_q, app.stop_event, exclude_numbers, max_chars,
              min_price, max_price, expired, pending_delete),
        daemon=True )
    thread.start()
    app.after(100, process_results_queue, results_q)
def stop_domain_checks_command():
    if app.stop_event:
        app.stop_event.set()
        log_message("--- Stop signal sent. Waiting for current operations to complete... ---", "error_domain")
        button_stop.configure(state="disabled", text="Stopping...")
    else: log_message("--- No active checking process to stop. ---")

# Removed handle_send_email_thread as email sending directly from GUI is removed

# --- Input Fields and Labels (now in left_frame) ---
seek_params_group_frame = customtkinter.CTkFrame( master=left_frame, fg_color="gray17", border_width=1, border_color="#ff4f00" )
# Adjusted padding: top 20, bottom 15 (5mm approx)
seek_params_group_frame.pack(pady=(20, 15), padx=0, fill='both', expand=True, anchor='n')
seek_params_title = customtkinter.CTkLabel( master=seek_params_group_frame, text="Enter Your Domain Variables below", font=widget_font, text_color="#ff4f00")
seek_params_title.pack(pady=(5,10), padx=10, anchor='w')
prefix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
prefix_frame.pack(pady=(5,2), padx=10, fill='x')
label_prefixes = customtkinter.CTkLabel( master=prefix_frame, text="Prefixes:", text_color="#FFFFFF", width=80 )
label_prefixes.pack(side="left", padx=(0,5))
entry_prefixes = customtkinter.CTkEntry( master=prefix_frame, placeholder_text="e.g., my, the (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_prefixes.pack(side="left", expand=True, fill="x")
Tooltip(entry_prefixes, "Enter comma-separated prefixes, e.g., 'my,the'. Applied before the keyword. Use '*' for wildcard.", app) # Tooltip updated
keyword_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
keyword_frame.pack(pady=2, padx=10, fill='x')
label_keywords = customtkinter.CTkLabel( master=keyword_frame, text="Keywords:", text_color="#FFFFFF", width=80 )
label_keywords.pack(side="left", padx=(0,5))
entry_keywords = customtkinter.CTkEntry( master=keyword_frame, placeholder_text="e.g., myawesomesite (one per line or comma-sep)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_keywords.pack(side="left", expand=True, fill="x")
Tooltip(entry_keywords, "Enter one or more base keywords, comma-separated or one per line. '*' not allowed here.", app) # Tooltip updated
suffix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
suffix_frame.pack(pady=2, padx=10, fill='x')
label_suffixes = customtkinter.CTkLabel( master=suffix_frame, text="Suffixes:", text_color="#FFFFFF", width=80)
label_suffixes.pack(side="left", padx=(0,5))
entry_suffixes = customtkinter.CTkEntry( master=suffix_frame, placeholder_text="e.g., -app, -store (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_suffixes.pack(side="left", expand=True, fill="x")
Tooltip(entry_suffixes, "Enter comma-separated suffixes, e.g., 'pro,app'. Applied after the keyword. Use '*' for wildcard.", app) # Tooltip updated
tld_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
tld_frame.pack(pady=2, padx=10, fill='x')
label_tlds = customtkinter.CTkLabel( master=tld_frame, text="TLDs:", text_color="#FFFFFF", width=80)
label_tlds.pack(side="left", padx=(0,5))
entry_tlds = customtkinter.CTkEntry( master=tld_frame, placeholder_text="e.g., com, net, org, io (comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_tlds.pack(side="left", expand=True, fill="x")
Tooltip(entry_tlds, "Comma-separated domain extensions, e.g., 'com,net,org'. '*' not allowed here.", app) # Tooltip updated

joiner_main_frame = customtkinter.CTkFrame(master=seek_params_group_frame, fg_color="transparent")
joiner_main_frame.pack(pady=5, padx=10, fill='x', anchor='w')
joiner_selection_frame = customtkinter.CTkFrame(master=joiner_main_frame, fg_color="transparent")
joiner_selection_frame.pack(fill='x', pady=(0, 5))
label_joiner = customtkinter.CTkLabel(master=joiner_selection_frame, text="Joiner:", width=80, text_color="#FFFFFF")
label_joiner.pack(side="left", padx=(0,5))
joiner_values = ["n/a", "-", "_"]
combobox_joiner = customtkinter.CTkComboBox(master=joiner_selection_frame, values=joiner_values, variable=app.joiner_var)
combobox_joiner.pack(side="left", expand=True, fill="x")
Tooltip(combobox_joiner, "Select a character to join parts of the domain name.", app)
joiner_position_frame = customtkinter.CTkFrame(master=joiner_main_frame, fg_color="transparent")
joiner_position_frame.pack(fill='x', pady=(5,2))

joiner_checkbox_font = customtkinter.CTkFont(size=11, weight="bold")
joiner_checkbox_size = 20

checkbox_joiner_before = customtkinter.CTkCheckBox(master=joiner_position_frame, text="Before Keyword",
                                                 variable=app.joiner_before_var, text_color="#FFFFFF",
                                                 font=joiner_checkbox_font,
                                                 checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size)
checkbox_joiner_before.pack(side="left", padx=5, expand=True)
Tooltip(checkbox_joiner_before, "Apply selected joiner between Prefix and Keyword.", app) # Tooltip updated

checkbox_joiner_after = customtkinter.CTkCheckBox(master=joiner_position_frame, text="After Keyword",
                                                variable=app.joiner_after_var, text_color="#FFFFFF",
                                                font=joiner_checkbox_font,
                                                checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size)
checkbox_joiner_after.pack(side="left", padx=5, expand=True)
Tooltip(checkbox_joiner_after, "Apply selected joiner between Keyword and Suffix.", app) # Tooltip updated

checkbox_joiner_both = customtkinter.CTkCheckBox(master=joiner_position_frame, text="Both Positions",
                                               variable=app.joiner_both_var, text_color="#FFFFFF",
                                               font=joiner_checkbox_font,
                                               checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size) # Text updated
checkbox_joiner_both.pack(side="left", padx=5, expand=True)
Tooltip(checkbox_joiner_both, "Apply selected joiner at both Prefix-Keyword and Keyword-Suffix junctions.", app) # Tooltip updated

max_results_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
max_results_frame.pack(pady=(10,2), padx=10, fill='x')
label_max_results = customtkinter.CTkLabel( master=max_results_frame, text="Max Results:", text_color="#FFFFFF", width=80)
label_max_results.pack(side="left", padx=(0,5))
entry_max_results = customtkinter.CTkEntry( master=max_results_frame, placeholder_text="0 for all", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_max_results.insert(0, default_num_domains_value) # Use the determined default
entry_max_results.pack(side="left", expand=True, fill="x")
Tooltip(entry_max_results, "Max available domains to find per keyword group. Use 0 for no limit.", app) # Tooltip updated
registrar_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
registrar_frame.pack(pady=(2, 20), padx=10, fill='x')
label_registrar = customtkinter.CTkLabel( master=registrar_frame, text="Registrar:", text_color="#FFFFFF", width=80)
label_registrar.pack(side="left", padx=(0,5))
combobox_registrar = customtkinter.CTkComboBox(
    master=registrar_frame,
    values=registrar_names,
    text_color="#FFFFFF",
    border_color="#ff4f00",
    fg_color="#2B2B2B",
    dropdown_fg_color="#2B2B2B",
    dropdown_hover_color="#ff4f00",
    dropdown_text_color="#FFFFFF",
    button_color="#ff4f00",
    button_hover_color="#CC3F00",
)
combobox_registrar.set(default_registrar)
combobox_registrar.configure(state=registrar_state)
combobox_registrar.pack(side="left", expand=True, fill="x")

max_chars_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
max_chars_frame.pack(pady=(2, 20), padx=10, fill='x')
label_max_chars = customtkinter.CTkLabel( master=max_chars_frame, text="Max Chars:", text_color="#FFFFFF", width=80)
label_max_chars.pack(side="left", padx=(0,5))
entry_max_chars = customtkinter.CTkEntry( master=max_chars_frame, placeholder_text="e.g., 10 (optional)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
entry_max_chars.pack(side="left", expand=True, fill="x")
Tooltip(entry_max_chars, "Set a maximum character limit for the domain name (excluding the TLD).", app)

# --- Price Slider ---
price_slider_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
price_slider_frame.pack(pady=(2, 20), padx=10, fill='x')
label_price_slider = customtkinter.CTkLabel( master=price_slider_frame, text="Price Range:", text_color="#FFFFFF", width=80)
label_price_slider.pack(side="left", padx=(0,5))

app.min_price_var = customtkinter.IntVar(value=0)
app.max_price_var = customtkinter.IntVar(value=100)

def update_price_label(value):
    label_price_value.configure(text=f"${app.min_price_var.get()} - ${app.max_price_var.get()}")
def on_filter_toggle():
    if filter_available_switch_var.get() == 1: # Switch is ON
        filter_available_switch.configure(fg_color="#2ECC71") # Green knob
    else: # Switch is OFF
        filter_available_switch.configure(fg_color="#E74C3C") # Red knob

def main():
    global app
    # Set appearance mode and default color theme
    customtkinter.set_appearance_mode("dark")
    customtkinter.set_default_color_theme("dark-blue")
    
    # Create the main application window
    app = customtkinter.CTk()
    
    # --- Custom Font Definition (with fallback) ---
    try:
        powered_by_font = customtkinter.CTkFont(family="Poppins Light", size=20, slant="italic")
    except Exception as e:
        print(f"Poppins Light font not found or error loading: {e}. Using system sans-serif.")
        powered_by_font = customtkinter.CTkFont(family="Arial", size=18, slant="italic")
    widget_font = customtkinter.CTkFont(family="Arial", size=12, weight="bold")
    
    # --- Global Panel State ---
    is_left_panel_collapsed = False
    collapse_expand_button = None
    demo_label = None
    
    # Set window title
    app.title("DotcomSeekr")
    app.geometry("700x750")
    app.configure(fg_color="#000000")
    
    # --- Initialize window attributes ---
    app.settings_window = None
    app.help_window = None
    app.stop_event = None
    app.joiner_var = customtkinter.StringVar(master=app, value="n/a")
    app.joiner_before_var = customtkinter.IntVar(master=app, value=0)
    app.joiner_after_var = customtkinter.IntVar(master=app, value=0)
    app.joiner_both_var = customtkinter.IntVar(master=app, value=0)
    
    # --- Load Configuration ---
    config_data, load_status_message = load_config()
    # Ensure registrar_names is populated before creating combobox_registrar
    registrar_names = [r['name'] for r in config_data.get('registrars', []) if r.get('name')]
    if not registrar_names: registrar_names = ["Default Mock", "Namecheap API"]
    elif "Namecheap API" not in registrar_names: registrar_names.append("Namecheap API")
    
    
    num_domains_presets_raw = config_data.get('num_domains_presets', [])
    num_domains_presets_labels = [ p['label'] for p in num_domains_presets_raw if isinstance(p, dict) and 'label' in p and 'value' in p ]
    if not num_domains_presets_labels: num_domains_presets_labels = ["10 (Max)"] # Fallback if empty or malformed
    
    # Determine default_num_domains_value based on config, ensuring it's a string for the Entry widget
    default_num_domains_value_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_limit')
    default_num_domains_label_from_prefs = config_data.get('user_preferences', {}).get('default_num_domains_preset_label')
    
    if default_num_domains_label_from_prefs: # Label has priority
        limit_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == default_num_domains_label_from_prefs), None)
        if limit_obj:
            default_num_domains_value = str(limit_obj.get('value', 10))
        elif default_num_domains_value_from_prefs is not None: # Fallback to direct value if label is invalid
            default_num_domains_value = str(default_num_domains_value_from_prefs)
        else: # Ultimate fallback
            default_num_domains_value = "10"
    elif default_num_domains_value_from_prefs is not None: # No label, but direct value exists
        default_num_domains_value = str(default_num_domains_value_from_prefs)
    elif num_domains_presets_raw and isinstance(num_domains_presets_raw[0], dict) and 'value' in num_domains_presets_raw[0]: # Fallback to first preset's value
        default_num_domains_value = str(num_domains_presets_raw[0].get('value', 10))
    else: # Ultimate fallback if presets are empty or malformed
        default_num_domains_value = "10"
    
    
    TARGET_PANEL_WIDTH = 432
    
    # --- Functions for GUI Logic ---
    import webbrowser
    
    
    
    
    
    
    # --- Main Layout Frames ---
    left_frame = customtkinter.CTkScrollableFrame( master=app, width=400, fg_color="transparent", label_text="Controls & Inputs", label_font=widget_font, label_text_color="#ff4f00")
    left_frame.pack(side="left", fill="y", padx=(10,0), pady=(10,10))
    toggle_button_frame = customtkinter.CTkFrame( master=app, width=30, fg_color="transparent")
    toggle_button_frame.pack(side="left", fill="y", padx=0, pady=(10,10))
    collapse_expand_button = customtkinter.CTkButton( master=toggle_button_frame, text="◄", width=28, height=50, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A", command=toggle_left_panel_visibility)
    collapse_expand_button.pack(anchor="n", pady=10, expand=False)
    right_frame = customtkinter.CTkFrame(app, fg_color="transparent")
    right_frame.pack(side="left", fill="both", expand=True, padx=(5, 10), pady=(10,10))
    right_frame.grid_rowconfigure(0, weight=1)
    right_frame.grid_rowconfigure(1, weight=0)
    right_frame.grid_rowconfigure(2, weight=0)
    right_frame.grid_columnconfigure(0, weight=1)
    bottom_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent", height=100)
    bottom_right_frame.grid(row=2, column=0, sticky="ew", pady=(5,0))
    buttons_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
    buttons_frame.grid(row=1, column=0, sticky="ew", pady=(5,0))
    logo_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
    logo_frame.grid(row=2, column=0, sticky="s", pady=(5,0))
    logo_label = customtkinter.CTkLabel(master=logo_frame, text="")
    # Construct path to logo relative to the script's location for robustness
    script_dir = os.path.dirname(os.path.abspath(__file__))
    LOGO_FILE_PATH = os.path.abspath(os.path.join(script_dir, "Picture1.ico"))
    try:
        print(f"DEBUG_GUI: Attempting to load logo from: {LOGO_FILE_PATH}") # Debug print for path
        logo_image_pil = Image.open(LOGO_FILE_PATH)
    
        # Resize the logo to 150px width, maintaining aspect ratio
        original_width, original_height = logo_image_pil.size
        aspect_ratio = original_height / original_width
        new_width = 150
        new_height = int(new_width * aspect_ratio)
    
        resampling_filter = Image.LANCZOS if hasattr(Image, 'LANCZOS') else Image.Resampling.LANCZOS
        resized_logo_pil = logo_image_pil.resize((new_width, new_height), resampling_filter)
        logo_ctk_image = customtkinter.CTkImage(light_image=resized_logo_pil, dark_image=resized_logo_pil, size=(new_width, new_height))
        logo_label.configure(image=logo_ctk_image)
    except FileNotFoundError:
        logo_label.configure(text=f"[Logo: {os.path.basename(LOGO_FILE_PATH)} not found at {LOGO_FILE_PATH}]", text_color="gray50", font=("Arial", 8), wraplength=TARGET_PANEL_WIDTH - 10)
    except Exception as e:
        logo_label.configure(text=f"[Error loading logo: {os.path.basename(LOGO_FILE_PATH)} - {e}]", text_color="red", font=("Arial", 8), wraplength=TARGET_PANEL_WIDTH - 10); print(f"Logo loading error: {e}")
    logo_label.pack(pady=5, padx=10)
    top_right_frame = customtkinter.CTkFrame(right_frame, fg_color="transparent")
    top_right_frame.grid(row=0, column=0, sticky="nsew", pady=(0,5))
    
    bottom_right_frame.grid_columnconfigure(0, weight=1)
    bottom_right_frame.grid_columnconfigure(1, weight=1)
    
    # --- Bottom Left Buttons ---
    settings_button = customtkinter.CTkButton(buttons_frame, text="Settings", command=open_settings_window, fg_color="#ff4f00", text_color="#FFFFFF", font=customtkinter.CTkFont(size=12, weight="bold"), hover_color="#CC3F00", border_width=1, border_color="gray70")
    settings_button.pack(side="left", pady=(10,5), padx=5)
    help_faq_button = customtkinter.CTkButton(buttons_frame, text="Help/FAQ", command=open_help_window, fg_color="#ff4f00", text_color="#FFFFFF", font=customtkinter.CTkFont(size=12, weight="bold"), hover_color="#CC3F00", border_width=1, border_color="gray70")
    help_faq_button.pack(side="left", pady=(10,5), padx=5)
    print_button_bottom = customtkinter.CTkButton(buttons_frame, text="Download", fg_color="#ff0000", text_color="#FFFFFF", hover_color="#CC0000", font=("Arial", 12, "bold"), command=lambda: open_print_window())
    print_button_bottom.pack(side="left", pady=(10,5), padx=5)
    
    # --- Bottom Right Logo ---
    logo_frame = customtkinter.CTkFrame(bottom_right_frame, fg_color="transparent")
    logo_frame.grid(row=0, column=1, sticky="e")
    
    results_data = []
    
    
    
    
    
    
    
    
    # Removed handle_send_email_thread as email sending directly from GUI is removed
    
    # --- Input Fields and Labels (now in left_frame) ---
    seek_params_group_frame = customtkinter.CTkFrame( master=left_frame, fg_color="gray17", border_width=1, border_color="#ff4f00" )
    # Adjusted padding: top 20, bottom 15 (5mm approx)
    seek_params_group_frame.pack(pady=(20, 15), padx=0, fill='x', anchor='n')
    seek_params_title = customtkinter.CTkLabel( master=seek_params_group_frame, text="Enter Your Domain Variables below", font=widget_font, text_color="#ff4f00")
    seek_params_title.pack(pady=(5,10), padx=10, anchor='w')
    prefix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    prefix_frame.pack(pady=(5,2), padx=10, fill='x')
    label_prefixes = customtkinter.CTkLabel( master=prefix_frame, text="Prefixes:", text_color="#FFFFFF", width=80 )
    label_prefixes.pack(side="left", padx=(0,5))
    entry_prefixes = customtkinter.CTkEntry( master=prefix_frame, placeholder_text="e.g., my, the (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_prefixes.pack(side="left", expand=True, fill="x")
    Tooltip(entry_prefixes, "Enter comma-separated prefixes, e.g., 'my,the'. Applied before the keyword. Use '*' for wildcard.", app) # Tooltip updated
    keyword_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    keyword_frame.pack(pady=2, padx=10, fill='x')
    label_keywords = customtkinter.CTkLabel( master=keyword_frame, text="Keywords:", text_color="#FFFFFF", width=80 )
    label_keywords.pack(side="left", padx=(0,5))
    entry_keywords = customtkinter.CTkEntry( master=keyword_frame, placeholder_text="e.g., myawesomesite (one per line or comma-sep)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_keywords.pack(side="left", expand=True, fill="x")
    Tooltip(entry_keywords, "Enter one or more base keywords, comma-separated or one per line. '*' not allowed here.", app) # Tooltip updated
    suffix_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    suffix_frame.pack(pady=2, padx=10, fill='x')
    label_suffixes = customtkinter.CTkLabel( master=suffix_frame, text="Suffixes:", text_color="#FFFFFF", width=80)
    label_suffixes.pack(side="left", padx=(0,5))
    entry_suffixes = customtkinter.CTkEntry( master=suffix_frame, placeholder_text="e.g., -app, -store (optional, comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_suffixes.pack(side="left", expand=True, fill="x")
    Tooltip(entry_suffixes, "Enter comma-separated suffixes, e.g., 'pro,app'. Applied after the keyword. Use '*' for wildcard.", app) # Tooltip updated
    tld_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    tld_frame.pack(pady=2, padx=10, fill='x')
    label_tlds = customtkinter.CTkLabel( master=tld_frame, text="TLDs:", text_color="#FFFFFF", width=80)
    label_tlds.pack(side="left", padx=(0,5))
    entry_tlds = customtkinter.CTkEntry( master=tld_frame, placeholder_text="e.g., com, net, org, io (comma-separated)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_tlds.pack(side="left", expand=True, fill="x")
    Tooltip(entry_tlds, "Comma-separated domain extensions, e.g., 'com,net,org'. '*' not allowed here.", app) # Tooltip updated
    
    joiner_main_frame = customtkinter.CTkFrame(master=seek_params_group_frame, fg_color="transparent")
    joiner_main_frame.pack(pady=5, padx=10, fill='x', anchor='w')
    joiner_selection_frame = customtkinter.CTkFrame(master=joiner_main_frame, fg_color="transparent")
    joiner_selection_frame.pack(fill='x', pady=(0, 5))
    label_joiner = customtkinter.CTkLabel(master=joiner_selection_frame, text="Joiner:", width=80, text_color="#FFFFFF")
    label_joiner.pack(side="left", padx=(0,5))
    joiner_values = ["n/a", "-", "_"]
    combobox_joiner = customtkinter.CTkComboBox(master=joiner_selection_frame, values=joiner_values, variable=app.joiner_var)
    combobox_joiner.pack(side="left", expand=True, fill="x")
    Tooltip(combobox_joiner, "Select a character to join parts of the domain name.", app)
    joiner_position_frame = customtkinter.CTkFrame(master=joiner_main_frame, fg_color="transparent")
    joiner_position_frame.pack(fill='x', pady=(5,2))
    
    joiner_checkbox_font = customtkinter.CTkFont(size=11, weight="bold")
    joiner_checkbox_size = 20
    
    checkbox_joiner_before = customtkinter.CTkCheckBox(master=joiner_position_frame, text="Before Keyword",
                                                     variable=app.joiner_before_var, text_color="#FFFFFF",
                                                     font=joiner_checkbox_font,
                                                     checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size)
    checkbox_joiner_before.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_joiner_before, "Apply selected joiner between Prefix and Keyword.", app) # Tooltip updated
    
    checkbox_joiner_after = customtkinter.CTkCheckBox(master=joiner_position_frame, text="After Keyword",
                                                    variable=app.joiner_after_var, text_color="#FFFFFF",
                                                    font=joiner_checkbox_font,
                                                    checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size)
    checkbox_joiner_after.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_joiner_after, "Apply selected joiner between Keyword and Suffix.", app) # Tooltip updated
    
    checkbox_joiner_both = customtkinter.CTkCheckBox(master=joiner_position_frame, text="Both Positions",
                                                   variable=app.joiner_both_var, text_color="#FFFFFF",
                                                   font=joiner_checkbox_font,
                                                   checkbox_width=joiner_checkbox_size, checkbox_height=joiner_checkbox_size) # Text updated
    checkbox_joiner_both.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_joiner_both, "Apply selected joiner at both Prefix-Keyword and Keyword-Suffix junctions.", app) # Tooltip updated
    
    max_results_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    max_results_frame.pack(pady=(10,2), padx=10, fill='x')
    label_max_results = customtkinter.CTkLabel( master=max_results_frame, text="Max Results:", text_color="#FFFFFF", width=80)
    label_max_results.pack(side="left", padx=(0,5))
    entry_max_results = customtkinter.CTkEntry( master=max_results_frame, placeholder_text="0 for all", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_max_results.insert(0, default_num_domains_value) # Use the determined default
    entry_max_results.pack(side="left", expand=True, fill="x")
    Tooltip(entry_max_results, "Max available domains to find per keyword group. Use 0 for no limit.", app) # Tooltip updated
    registrar_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    registrar_frame.pack(pady=(2, 20), padx=10, fill='x')
    label_registrar = customtkinter.CTkLabel( master=registrar_frame, text="Registrar:", text_color="#FFFFFF", width=80)
    label_registrar.pack(side="left", padx=(0,5))
    combobox_registrar = customtkinter.CTkComboBox(
        master=registrar_frame,
        values=registrar_names,
        text_color="#FFFFFF",
        border_color="#ff4f00",
        fg_color="#2B2B2B",
        dropdown_fg_color="#2B2B2B",
        dropdown_hover_color="#ff4f00",
        dropdown_text_color="#FFFFFF",
        button_color="#ff4f00",
        button_hover_color="#CC3F00",
    )
    combobox_registrar.set(default_registrar)
    combobox_registrar.configure(state=registrar_state)
    combobox_registrar.pack(side="left", expand=True, fill="x")
    
    max_chars_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    max_chars_frame.pack(pady=(2, 20), padx=10, fill='x')
    label_max_chars = customtkinter.CTkLabel( master=max_chars_frame, text="Max Chars:", text_color="#FFFFFF", width=80)
    label_max_chars.pack(side="left", padx=(0,5))
    entry_max_chars = customtkinter.CTkEntry( master=max_chars_frame, placeholder_text="e.g., 10 (optional)", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2)
    entry_max_chars.pack(side="left", expand=True, fill="x")
    Tooltip(entry_max_chars, "Set a maximum character limit for the domain name (excluding the TLD).", app)
    
    # --- Price Slider ---
    price_slider_frame = customtkinter.CTkFrame(seek_params_group_frame, fg_color="transparent")
    price_slider_frame.pack(pady=(2, 20), padx=10, fill='x')
    label_price_slider = customtkinter.CTkLabel( master=price_slider_frame, text="Price Range:", text_color="#FFFFFF", width=80)
    label_price_slider.pack(side="left", padx=(0,5))
    
    app.min_price_var = customtkinter.IntVar(value=0)
    app.max_price_var = customtkinter.IntVar(value=100)
    
    
    slider_min_price = customtkinter.CTkSlider(master=price_slider_frame, from_=0, to=100, variable=app.min_price_var, command=update_price_label)
    slider_min_price.pack(side="left", expand=True, fill="x", padx=5)
    slider_max_price = customtkinter.CTkSlider(master=price_slider_frame, from_=0, to=100, variable=app.max_price_var, command=update_price_label)
    slider_max_price.pack(side="left", expand=True, fill="x", padx=5)
    
    label_price_value = customtkinter.CTkLabel(master=price_slider_frame, text="$0 - $100", text_color="#FFFFFF", width=80)
    label_price_value.pack(side="left", padx=(5,0))
    
    
    # --- Demo Mode Notice ---
    if config_data.get('user_preferences', {}).get('demo_account', False):
        demo_label = customtkinter.CTkLabel(
            master=left_frame,
            text="DEMO MODE",
            font=customtkinter.CTkFont(size=14, weight="bold"),
            text_color="#FFA500",
            fg_color="#333333",
            corner_radius=5
        )
        demo_label.pack(pady=(10, 0), padx=10, fill='x')
        Tooltip(demo_label, "The application is in demo mode. Domain checks are simulated.", app)
        if "Default Mock" in registrar_names:
            combobox_registrar.set("Default Mock")
        else:
            combobox_registrar.set(default_registrar)
    
    # Email notification section removed as per previous instructions (if it was, ensure it's gone)
    # If email_notify_checkbox, recipient_email_frame etc. were here, they should be removed.
    
    filter_available_switch_var = customtkinter.IntVar(value=0) # Default to OFF
    
    # Callback function to change knob color based on state
    
    filter_available_switch = customtkinter.CTkSwitch( master=left_frame, text="Show Only Available Domains",
                                                     font=customtkinter.CTkFont(weight="bold"),
                                                     text_color="#FFFFFF",
                                                     variable=filter_available_switch_var,
                                                     onvalue=1, offvalue=0,
                                                     progress_color="#2ECC71", # Green track when ON
                                                     command=on_filter_toggle)
    # Set initial knob color based on default state (OFF = Red)
    filter_available_switch.configure(fg_color="#E74C3C")
    filter_available_switch.pack(pady=(15, 10), padx=10, anchor='w')
    Tooltip(filter_available_switch, "Toggle to show only available domains in the results list.", app)
    
    # --- Domain Status Checkboxes ---
    domain_status_frame = customtkinter.CTkFrame(master=left_frame, fg_color="transparent")
    domain_status_frame.pack(pady=0, padx=10, fill='x', anchor='w')
    
    app.expired_var = customtkinter.IntVar(value=0)
    app.pending_delete_var = customtkinter.IntVar(value=0)
    
    checkbox_expired = customtkinter.CTkCheckBox(master=domain_status_frame, text="Expired",
                                                 variable=app.expired_var, text_color="#FFFFFF")
    checkbox_expired.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_expired, "Include expired domains in the search.", app)
    
    checkbox_pending_delete = customtkinter.CTkCheckBox(master=domain_status_frame, text="Pending Delete",
                                                        variable=app.pending_delete_var, text_color="#FFFFFF")
    checkbox_pending_delete.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_pending_delete, "Include domains pending deletion in the search.", app)
    
    app.exclude_numbers_var = customtkinter.IntVar(value=0)
    checkbox_exclude_numbers = customtkinter.CTkCheckBox(master=domain_status_frame, text="Exclude Numbers",
                                                           variable=app.exclude_numbers_var, text_color="#FFFFFF")
    checkbox_exclude_numbers.pack(side="left", padx=5, expand=True)
    Tooltip(checkbox_exclude_numbers, "Exclude numbers from the search string.", app)
    
    
    button_container_frame = customtkinter.CTkFrame(master=left_frame, fg_color="transparent")
    button_container_frame.pack(pady=10, padx=10, fill='x')
    button_start = customtkinter.CTkButton( master=button_container_frame, text="Start Checking",
                                              fg_color="#ff4f00", text_color="#FFFFFF", hover_color="#CC3F00",
                                              command=start_domain_checks_command, font=("Arial", 12, "bold"),
                                              border_width=1, border_color="gray70")
    button_start.pack(side="left", padx=(0, 5), pady=0, expand=True, fill='x')
    button_stop = customtkinter.CTkButton( master=button_container_frame, text="Stop Checking",
                                             fg_color="#ff0000", text_color="#FFFFFF", hover_color="#CC0000",
                                             command=stop_domain_checks_command, font=("Arial", 12, "bold"),
                                             border_width=1, border_color="gray70")
    button_stop.configure(state="disabled")
    button_stop.pack(side="left", padx=(5, 0), pady=0, expand=True, fill='x')
    
    powered_by_label = customtkinter.CTkLabel( master=left_frame, text="Powered By MaximiseAI", font=powered_by_font, text_color="#ff4f00" )
    powered_by_label.pack(side="bottom", pady=(20, 10), padx=0, anchor="s")
    
    # --- Output Area (now in top_right_frame) ---
    output_scrollable_frame = customtkinter.CTkScrollableFrame(
        master=top_right_frame,
        fg_color="#2B2B2B",
        border_width=2,
        border_color="#333333"
    )
    output_scrollable_frame.pack(side="top", fill="both", expand=True, padx=0, pady=0)

    # Make created variables accessible globally before logging
    globals().update(locals())

    # The "Print" button is now in the bottom panel

    if load_status_message:
        log_message(load_status_message, "error_domain")

    log_message("Welcome to DotcomSeekr! Please configure your Namecheap API credentials in the Settings menu for live domain checks.", "warning_message")

    app.mainloop()

if __name__ == "__main__":
    main()
