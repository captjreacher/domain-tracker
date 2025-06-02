# START OF FULL SCRIPT
# Domain Checker GUI using CustomTkinter
# To run this, you need to install customtkinter: pip install customtkinter

# For creating a standalone executable, you can use PyInstaller:
# pip install pyinstaller
# pyinstaller --name DotcomTrace --onefile --windowed --add-data "backend_logic.py:." --add-data "config.json:." --add-data "config_utils.py:." domain_checker_gui.py
# Note: Packaging CustomTkinter apps can sometimes require specific hooks or adjustments if issues arise.

import customtkinter
from backend_logic import check_domain, send_email # send_email might be removed if not used by Share
from config_utils import load_config, save_config
import threading
import queue # For thread-safe communication
import webbrowser # For opening web links

# Set appearance mode and default color theme
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue") # Or "blue"

# Create the main application window
app = customtkinter.CTk()

# --- Custom Font Definition (with fallback) ---
try:
    powered_by_font = customtkinter.CTkFont(family="Poppins Light", size=10, weight="bold")
    widget_font = customtkinter.CTkFont(family="Arial", size=12) # General widget font
    title_font = customtkinter.CTkFont(family="Arial", size=28, weight="bold") # For DotcomSeekr title
    link_font = customtkinter.CTkFont(family="Arial", size=12, underline=True) # Increased size for links
except Exception as e:
    print(f"Font loading error (Poppins Light or Arial): {e}. Using system sans-serif for all.")
    powered_by_font = customtkinter.CTkFont(family="sans-serif", size=9, weight="bold")
    widget_font = customtkinter.CTkFont(family="sans-serif", size=12)
    title_font = customtkinter.CTkFont(family="sans-serif", size=28, weight="bold")
    link_font = customtkinter.CTkFont(family="sans-serif", size=12, underline=True)

# Set window title (for OS window bar)
app.title("DotcomSeekr Domain Tool")

app.geometry("1200x700")
app.configure(fg_color="#000000")

config_data = load_config()
try:
    registrar_names = [r['name'] for r in config_data.get('registrars', []) if isinstance(r, dict) and r.get('name')]
except TypeError:
    registrar_names = []
if not registrar_names: registrar_names = ["Default Mock"]

num_domains_presets_raw = config_data.get('num_domains_presets', [])
if not isinstance(num_domains_presets_raw, list): num_domains_presets_raw = []
default_preset_label = config_data.get('user_preferences', {}).get('default_num_domains_preset_label', "10 (Max)")
default_num_domains_obj = next((p for p in num_domains_presets_raw if isinstance(p, dict) and p.get('label') == default_preset_label), None)
if default_num_domains_obj and 'value' in default_num_domains_obj:
    default_num_domains_value = str(default_num_domains_obj['value'])
else:
    default_num_domains_value = str(config_data.get('user_preferences', {}).get('default_num_domains_limit', 10))

# --- Main Layout Frames ---
left_frame = customtkinter.CTkScrollableFrame(
    master=app,
    width=450, # Widened left panel
    fg_color="transparent",
    label_text="", # Remove label from scrollable frame itself
)
left_frame.pack(side="left", fill="y", padx=(10,5), pady=(10,10))

right_frame = customtkinter.CTkFrame(app, fg_color="transparent")
right_frame.pack(side="right", fill="both", expand=True, padx=(5, 10), pady=(10,10))

top_right_frame = customtkinter.CTkFrame(master=right_frame, fg_color="transparent")
top_right_frame.pack(side="top", fill="both", expand=True, padx=0, pady=0)

bottom_right_frame = customtkinter.CTkFrame(master=right_frame, fg_color="#0A0A0A", height=110) # Slightly different bg, increased height
bottom_right_frame.pack(side="bottom", fill="x", expand=False, padx=0, pady=(5,0))
bottom_right_frame.grid_columnconfigure((0, 1, 2), weight=1) # Make columns share space

box1_frame = customtkinter.CTkFrame(master=bottom_right_frame, fg_color="transparent")
box1_frame.grid(row=0, column=0, sticky="nsew", padx=(0,2), pady=0)

box2_frame = customtkinter.CTkFrame(master=bottom_right_frame, fg_color="transparent") # For Logo & Links
box2_frame.grid(row=0, column=1, sticky="nsew", padx=2, pady=0)

box3_frame = customtkinter.CTkFrame(master=bottom_right_frame, fg_color="transparent") # For Logs
box3_frame.grid(row=0, column=2, sticky="nsew", padx=(2,0), pady=0)

# --- Global UI Variable Placeholders ---
entry_prefix = None
entry_keywords = None
entry_suffix = None
entry_extensions = None
entry_max_records = None
combobox_registrar = None
output_textbox = None
log_textbox = None
button_start = None

# --- Functions ---
def display_formatted_result(domain_name, is_available, status_msg):
    if not output_textbox: return
    output_textbox.configure(state="normal")
    tag_name = "available_domain" if is_available else ("error_domain" if "Failed: HTTP" in status_msg else "unavailable_domain")
    output_textbox.tag_config("available_domain", foreground="#2ECC71")
    output_textbox.tag_config("error_domain", foreground="#F39C12")
    output_textbox.tag_config("unavailable_domain", foreground="#E74C3C")
    output_textbox.insert("end", f"{domain_name}: {status_msg}\n", tag_name)
    output_textbox.see("end")
    output_textbox.configure(state="disabled")

def log_message(message, tag=None):
    if not log_textbox: return
    log_textbox.configure(state="normal")
    log_textbox.insert("end", message + "\n", tag if tag else None)
    log_textbox.see("end")
    log_textbox.configure(state="disabled")

def domain_check_thread_target(prefixes_str, keywords_str, single_suffix_str, extensions_str, max_records_str, registrar_choice, results_queue):
    try:
        max_to_find = 0
        if max_records_str: # Check if not empty
            try: max_to_find = int(max_records_str)
            except ValueError: results_queue.put(("log", f"Warning: Invalid 'Max Records' value. Finding all.", "error_domain"))
        if max_to_find < 0: max_to_find = 0
        
        keywords = [kw.strip() for kw in keywords_str.split(',') if kw.strip()]
        if not keywords: results_queue.put(("log", "Error: Base Word(s) is empty.", "error_domain")); results_queue.put(("sentinel", None)); return

        for keyword in keywords:
            results_queue.put(("log", f"--- Checking: {keyword} (Max: {max_to_find if max_to_find > 0 else 'All'}, API: {registrar_choice}) ---"))
            for domain, available, status in check_domain(prefixes_str, keyword, single_suffix_str, extensions_str, max_to_find, registrar_choice, config_data):
                results_queue.put(("result", (domain, available, status)))
            results_queue.put(("log", f"--- Done: {keyword} ---"))
        results_queue.put(("log", "--- All checks complete ---"))
    except Exception as e: results_queue.put(("log", f"Thread Error: {str(e)}", "error_domain"))
    finally: results_queue.put(("sentinel", None))

def process_results_queue(results_queue):
    global button_start
    try:
        item = results_queue.get_nowait()
        item_type, data, tag_for_log = item[0], item[1] if len(item) > 1 else None, item[2] if len(item) > 2 else None

        if item_type == "sentinel":
            if button_start: button_start.configure(state="normal", text="Start Checking")
            return
        elif item_type == "log": log_message(data, tag_for_log)
        elif item_type == "result": display_formatted_result(*data)
        app.after(100, process_results_queue, results_queue)
    except queue.Empty: app.after(100, process_results_queue, results_queue)
    except Exception as e: 
        log_message(f"GUI Update Error: {str(e)}", "error_domain")
        if button_start: button_start.configure(state="normal", text="Start Checking")

def copy_results_to_clipboard():
    if not output_textbox: return
    try: app.clipboard_clear(); app.clipboard_append(output_textbox.get("1.0", "end-1c")); log_message("Results copied to clipboard.", "available_domain")
    except Exception as e: log_message(f"Clipboard Error: {e}", "error_domain")

def download_results():
    if not output_textbox: return
    try:
        results_text = output_textbox.get("1.0", "end-1c")
        if not results_text.strip(): log_message("No results to download.", "error_domain"); return
        file_path = customtkinter.filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt"), ("All files", "*.*")], title="Save Results As")
        if file_path:
            with open(file_path, "w", encoding="utf-8") as f: f.write(results_text)
            log_message(f"Results saved to {file_path}", "available_domain")
    except Exception as e: log_message(f"Download Error: {e}", "error_domain")

def share_results_action(): # Placeholder for more advanced share
    copy_results_to_clipboard()
    log_message("Results copied. For now, please paste into your email/document to share.","error_domain")

def start_domain_checks_command():
    global output_textbox, log_textbox, button_start, entry_prefix, entry_keywords, entry_suffix, entry_extensions, entry_max_records, combobox_registrar
    if output_textbox: output_textbox.configure(state="normal"); output_textbox.delete("1.0", "end"); output_textbox.configure(state="disabled")
    if log_textbox: log_textbox.configure(state="normal"); log_textbox.delete("1.0", "end"); log_textbox.configure(state="disabled")
    
    keywords_str = entry_keywords.get().strip()
    if not keywords_str: log_message("Error: Base Word(s) is empty.", "error_domain"); return
    
    prefixes_str = entry_prefix.get().strip()
    single_suffix_str = entry_suffix.get().strip()
    extensions_str = entry_extensions.get().strip()
    if not extensions_str: log_message("Error: Extension(s) field is empty.", "error_domain"); return
    max_records_val_str = entry_max_records.get().strip()
    registrar_val = combobox_registrar.get()

    if button_start: button_start.configure(state="disabled", text="Checking...")
    results_q = queue.Queue()
    thread = threading.Thread(target=domain_check_thread_target, args=(prefixes_str, keywords_str, single_suffix_str, extensions_str, max_records_val_str, registrar_val, results_q), daemon=True)
    thread.start()
    app.after(100, process_results_queue, results_q)

def stop_domain_checks_command():
    global button_start
    log_message("--- Stop pressed (not fully implemented) ---", "error_domain")
    if button_start: button_start.configure(state="normal", text="Start Checking")

def open_website(url): 
    try: webbrowser.open_new_tab(url); log_message(f"Opening {url}...")
    except Exception as e: log_message(f"URL Error: {e}", "error_domain")

def open_settings_window(): log_message("Settings: To be implemented.", "error_domain")
def open_help_window(): log_message("Help/FAQ: To be implemented. View/Edit FAQs in config.json for now.", "error_domain")

# --- UI Elements Definitions ---

# Top Right - Results Area
globals()['output_textbox'] = customtkinter.CTkTextbox(master=top_right_frame, text_color="#FFFFFF", fg_color="#1A1A1A", border_width=1, border_color="#333333", font=widget_font, wrap="word")
output_textbox.configure(state="disabled")
output_textbox.pack(side="top", fill="both", expand=True, padx=0, pady=(0,5))

results_actions_frame = customtkinter.CTkFrame(master=top_right_frame, fg_color="transparent")
results_actions_frame.pack(side="bottom", fill="x", pady=(5,0))
button_copy_results = customtkinter.CTkButton(master=results_actions_frame, text="Copy", width=80, font=widget_font, command=copy_results_to_clipboard)
button_copy_results.pack(side="left", padx=5)
button_download_results = customtkinter.CTkButton(master=results_actions_frame, text="Download", width=100, font=widget_font, command=download_results)
button_download_results.pack(side="left", padx=5)
# Placeholder for Email Results button if re-added later

# Bottom Right - Box 3 (Logs)
globals()['log_textbox'] = customtkinter.CTkTextbox(master=box3_frame, text_color="#B0B0B0", fg_color="#101010", border_width=1, border_color="#333333", font=("Arial", 9), wrap="word")
log_textbox.configure(state="disabled")
log_textbox.tag_config("error_domain", foreground="#F39C12")
log_textbox.tag_config("available_domain", foreground="#2ECC71")
log_textbox.pack(side="top", fill="both", expand=True, padx=0, pady=0)

# Bottom Right - Box 1 (Settings/Help)
button_settings = customtkinter.CTkButton(master=box1_frame, text="Settings", command=open_settings_window, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A", width=100)
button_settings.pack(pady=10, padx=10, anchor="center")
button_help = customtkinter.CTkButton(master=box1_frame, text="Help/FAQ", command=open_help_window, font=widget_font, fg_color="#4A4A4A", hover_color="#6A6A6A", width=100)
button_help.pack(pady=10, padx=10, anchor="center")

# Bottom Right - Box 2 (Logo & Links)
logo_placeholder_frame = customtkinter.CTkFrame(master=box2_frame, height=50, fg_color="transparent") # Adjusted fg_color
logo_placeholder_frame.pack(pady=(5,2), padx=10, anchor="center", fill="x")
logo_text = customtkinter.CTkLabel(master=logo_placeholder_frame, text="DotcomSeekr", text_color="#ff4f00", font=("Poppins Light", 16, "bold")) # Using Poppins here
logo_text.pack(expand=True, fill="both")

link_visit_maximiseai = customtkinter.CTkButton(master=box2_frame, text="Visit MaximiseAI", command=lambda: open_website("https://maximisedai.com"), font=link_font, fg_color="transparent", text_color="#ff4f00", hover_color="#2A2A2A")
link_visit_maximiseai.pack(pady=2, padx=10, anchor="center")
# Placeholder for About Us, Contact Us (can be CTkLabels too)
label_about_us = customtkinter.CTkButton(master=box2_frame, text="About Us", command=lambda: log_message("About Us: To be implemented.", "error_domain"), font=link_font, fg_color="transparent", text_color="#FFFFFF", hover_color="#2A2A2A")
label_about_us.pack(pady=2, padx=10, anchor="center")
label_contact_us = customtkinter.CTkButton(master=box2_frame, text="Contact Us", command=lambda: log_message("Contact Us: To be implemented.", "error_domain"), font=link_font, fg_color="transparent", text_color="#FFFFFF", hover_color="#2A2A2A")
label_contact_us.pack(pady=2, padx=10, anchor="center")

# Left Panel - Seek Parameters Group
seek_params_group_frame = customtkinter.CTkFrame(master=left_frame, fg_color="#1E1E1E", border_width=1, border_color="#ff4f00")
seek_params_group_frame.pack(pady=10, padx=5, fill='x', anchor='n')
seek_params_title = customtkinter.CTkLabel(master=seek_params_group_frame, text="Seek Parameters", font=customtkinter.CTkFont(family="Arial", size=14, weight="bold"), text_color="#ff4f00")
seek_params_title.pack(pady=(5,10), padx=10, anchor='w')

# Input Fields inside Seek Group
label_prefix = customtkinter.CTkLabel(master=seek_params_group_frame, text="Prefix(es) (comma-separated, optional):", text_color="#FFFFFF", font=widget_font)
label_prefix.pack(pady=(0, 2), padx=10, fill='x', anchor='w')
globals()['entry_prefix'] = customtkinter.CTkEntry(master=seek_params_group_frame, placeholder_text="e.g., my, the", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2, font=widget_font)
entry_prefix.pack(pady=(0, 5), padx=10, fill='x')

label_keywords = customtkinter.CTkLabel(master=seek_params_group_frame, text="Base Word(s) (comma-separated):", text_color="#FFFFFF", font=widget_font)
label_keywords.pack(pady=(5, 2), padx=10, fill='x', anchor='w')
globals()['entry_keywords'] = customtkinter.CTkEntry(master=seek_params_group_frame, placeholder_text="e.g., example, site", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2, font=widget_font)
entry_keywords.pack(pady=(0, 5), padx=10, fill='x')

label_suffix = customtkinter.CTkLabel(master=seek_params_group_frame, text="Suffix (optional, after base word):", text_color="#FFFFFF", font=widget_font)
label_suffix.pack(pady=(5, 2), padx=10, fill='x', anchor='w')
globals()['entry_suffix'] = customtkinter.CTkEntry(master=seek_params_group_frame, placeholder_text="e.g., group, online", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2, font=widget_font)
entry_suffix.pack(pady=(0, 5), padx=10, fill='x')

label_extensions = customtkinter.CTkLabel(master=seek_params_group_frame, text="Extension(s) (comma-separated):", text_color="#FFFFFF", font=widget_font)
label_extensions.pack(pady=(5, 2), padx=10, fill='x', anchor='w')
globals()['entry_extensions'] = customtkinter.CTkEntry(master=seek_params_group_frame, placeholder_text="com, net, org", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2, font=widget_font)
entry_extensions.insert(0, config_data.get('user_preferences',{}).get('default_tlds_preset', "com,net,org"))
entry_extensions.pack(pady=(0, 5), padx=10, fill='x')

label_max_records = customtkinter.CTkLabel(master=seek_params_group_frame, text="Max Records per Keyword (0 for all):", text_color="#FFFFFF", font=widget_font)
label_max_records.pack(pady=(5, 2), padx=10, fill='x', anchor='w')
globals()['entry_max_records'] = customtkinter.CTkEntry(master=seek_params_group_frame, placeholder_text="e.g., 10", text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", border_width=2, font=widget_font)
entry_max_records.insert(0, default_num_domains_value)
entry_max_records.pack(pady=(0, 5), padx=10, fill='x')

label_registrar = customtkinter.CTkLabel(master=seek_params_group_frame, text="Select Registrar API (Mock):", text_color="#FFFFFF", font=widget_font)
label_registrar.pack(pady=(5, 2), padx=10, fill='x', anchor='w')
globals()['combobox_registrar'] = customtkinter.CTkComboBox(master=seek_params_group_frame, values=registrar_names, text_color="#FFFFFF", border_color="#ff4f00", fg_color="#2B2B2B", dropdown_fg_color="#2B2B2B", dropdown_hover_color="#ff4f00", dropdown_text_color="#FFFFFF", button_color="#ff4f00", button_hover_color="#CC3F00", font=widget_font, state="readonly")
if registrar_names: combobox_registrar.set(registrar_names[0])
combobox_registrar.pack(pady=(0, 10), padx=10, fill='x')

# Control Buttons below Seek Parameters group, still in left_frame
globals()['button_start'] = customtkinter.CTkButton(master=left_frame, text="Start Checking", fg_color="#ff4f00", text_color="#FFFFFF", hover_color="#CC3F00", command=start_domain_checks_command, font=("Arial", 12, "bold"))
button_start.pack(pady=6, padx=5, fill='x')

button_stop = customtkinter.CTkButton(master=left_frame, text="Stop Checking", fg_color="#ff0000", text_color="#FFFFFF", hover_color="#CC0000", command=stop_domain_checks_command, font=("Arial", 12, "bold"))
button_stop.pack(pady=6, padx=5, fill='x')

button_share_results = customtkinter.CTkButton(master=left_frame, text="Share Results (Copy)", command=share_results_action, font=("Arial", 12, "bold"), fg_color="#4A4A4A", hover_color="#6A6A6A")
button_share_results.pack(pady=(6,10), padx=5, fill='x')

# Powered By Label at the bottom of left_frame
powered_by_label = customtkinter.CTkLabel(master=left_frame, text="Powered By MaximiseAI", font=powered_by_font, text_color="#ff4f00")
powered_by_label.pack(side="bottom", pady=(10, 5), padx=5, anchor="s")

# Start the CustomTkinter main loop
if __name__ == "__main__":
    app.mainloop()

# END OF FULL SCRIPT