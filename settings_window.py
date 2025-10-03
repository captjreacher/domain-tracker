import customtkinter
from config_utils import load_config, save_config
import logging

logger = logging.getLogger(__name__)

class SettingsWindow(customtkinter.CTkToplevel):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        logger.debug("SettingsWindow __init__ started")
        self.title("Settings")
        self.geometry("700x600")

        self.config_data, _ = load_config()
        logger.debug("SettingsWindow __init__ - Loaded config_data: %s", self.config_data)
        self.unsaved_changes = False
        self.settings_saved_successfully = False
        self.initial_user_prefs = self.config_data.get('user_preferences', {}).copy()
        # Ensure no other prints like "DEBUG SettingsWindow: Initial self.config_data['user_preferences']" are present right here.

        # ***** THIS IS THE MODIFIED LINE *****
        main_frame = customtkinter.CTkScrollableFrame(self)
        # ***** END OF MODIFIED LINE *****
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # --- TLD Presets Management ---
        tld_section_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        tld_section_frame.pack(pady=5, padx=0, fill="x", expand=True)
        customtkinter.CTkLabel(tld_section_frame, text="TLD Presets", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)
        self.tld_presets_scrollable_frame = customtkinter.CTkScrollableFrame(tld_section_frame, height=80)
        self.tld_presets_scrollable_frame.pack(pady=5, padx=5, fill="x", expand=True)
        add_tld_frame = customtkinter.CTkFrame(tld_section_frame)
        add_tld_frame.pack(pady=5, padx=5, fill="x")
        self.new_tld_preset_entry = customtkinter.CTkEntry(add_tld_frame, placeholder_text="e.g., com,net,dev")
        self.new_tld_preset_entry.pack(side="left", padx=(0,5), expand=True)
        customtkinter.CTkButton(add_tld_frame, text="Add TLD Preset", width=120, command=self._add_tld_preset).pack(side="left")
        self._display_tld_presets()
        logger.debug("SettingsWindow: TLD section created")

        # --- 'Number of Domains to Return' Presets Management ---
        num_section_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        num_section_frame.pack(pady=10, padx=0, fill="x", expand=True)
        customtkinter.CTkLabel(num_section_frame, text="'Number of Domains to Return' Presets", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)
        self.num_presets_scrollable_frame = customtkinter.CTkScrollableFrame(num_section_frame, height=80)
        self.num_presets_scrollable_frame.pack(pady=5, padx=5, fill="x", expand=True)
        add_num_preset_frame = customtkinter.CTkFrame(num_section_frame)
        add_num_preset_frame.pack(pady=5, padx=5, fill="x")
        self.new_num_label_entry = customtkinter.CTkEntry(add_num_preset_frame, placeholder_text="Label (e.g., Top 5)")
        self.new_num_label_entry.pack(side="left", padx=(0,5), expand=True)
        self.new_num_value_entry = customtkinter.CTkEntry(add_num_preset_frame, placeholder_text="Value (e.g., 5)", width=100)
        self.new_num_value_entry.pack(side="left", padx=(0,5))
        customtkinter.CTkButton(add_num_preset_frame, text="Add Preset", width=100, command=self._add_num_preset).pack(side="left")
        self._display_num_presets()
        logger.debug("SettingsWindow: Number Presets section created")

        # --- Default Preferences & API Settings Section Frame ---
        defaults_and_api_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        defaults_and_api_frame.pack(pady=10, padx=0, fill="x", expand=True)

        # --- Default Preferences (Sub-section of defaults_and_api_frame) ---
        defaults_section_frame = customtkinter.CTkFrame(defaults_and_api_frame, fg_color="transparent")
        defaults_section_frame.pack(pady=0, padx=0, fill="x", expand=True)
        customtkinter.CTkLabel(defaults_section_frame, text="Default Launch Preferences", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)
        self.defaults_inner_frame = customtkinter.CTkFrame(defaults_section_frame, fg_color="transparent")
        self.defaults_inner_frame.pack(pady=5, padx=5, fill="x")

        tld_default_frame = customtkinter.CTkFrame(self.defaults_inner_frame, fg_color="transparent")
        tld_default_frame.pack(fill="x", pady=(0,5))
        customtkinter.CTkLabel(tld_default_frame, text="Default TLD Preset:", width=120).pack(side="left", padx=(0,5))
        self.default_tld_combobox = customtkinter.CTkComboBox(tld_default_frame, values=[], command=self._on_default_tld_selected)
        self.default_tld_combobox.pack(side="left", expand=True, fill="x")

        num_default_frame = customtkinter.CTkFrame(self.defaults_inner_frame, fg_color="transparent")
        num_default_frame.pack(fill="x", pady=(5,0))
        customtkinter.CTkLabel(num_default_frame, text="Default 'Num Domains':", width=120).pack(side="left", padx=(0,5))
        self.default_num_domains_combobox = customtkinter.CTkComboBox(num_default_frame, values=[], command=self._on_default_num_domains_selected)
        self.default_num_domains_combobox.pack(side="left", expand=True, fill="x")
        self._update_default_preference_comboboxes()
        logger.debug("SettingsWindow: Defaults section created")

        # --- Namecheap API Settings (Sub-section of defaults_and_api_frame) ---
        nc_settings_frame = customtkinter.CTkFrame(defaults_and_api_frame, fg_color="transparent")
        nc_settings_frame.pack(pady=10, padx=0, fill="x", expand=True)
        customtkinter.CTkLabel(nc_settings_frame, text="Namecheap API Settings", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)

        nc_api_user_frame = customtkinter.CTkFrame(nc_settings_frame, fg_color="transparent")
        nc_api_user_frame.pack(fill="x", pady=2, padx=5)
        customtkinter.CTkLabel(nc_api_user_frame, text="API Username:", width=120).pack(side="left", padx=(0,5))
        self.nc_api_user_entry = customtkinter.CTkEntry(nc_api_user_frame, placeholder_text="Your Namecheap API Username")
        self.nc_api_user_entry.pack(side="left", expand=True, fill="x")
        self.nc_api_user_entry.insert(0, self.config_data.get('user_preferences', {}).get('namecheap_api_username', ''))

        nc_api_key_frame = customtkinter.CTkFrame(nc_settings_frame, fg_color="transparent")
        nc_api_key_frame.pack(fill="x", pady=2, padx=5)
        customtkinter.CTkLabel(nc_api_key_frame, text="API Key:", width=120).pack(side="left", padx=(0,5))
        self.nc_api_key_entry = customtkinter.CTkEntry(nc_api_key_frame, placeholder_text="Your Namecheap API Key", show="*")
        self.nc_api_key_entry.pack(side="left", expand=True, fill="x")
        self.nc_api_key_entry.insert(0, self.config_data.get('user_preferences', {}).get('namecheap_api_key', ''))

        nc_client_ip_frame = customtkinter.CTkFrame(nc_settings_frame, fg_color="transparent")
        nc_client_ip_frame.pack(fill="x", pady=2, padx=5)
        customtkinter.CTkLabel(nc_client_ip_frame, text="Client IP:", width=120).pack(side="left", padx=(0,5))
        self.nc_client_ip_entry = customtkinter.CTkEntry(nc_client_ip_frame, placeholder_text="Your whitelisted Client IP")
        self.nc_client_ip_entry.pack(side="left", expand=True, fill="x")
        self.nc_client_ip_entry.insert(0, self.config_data.get('user_preferences', {}).get('namecheap_client_ip', ''))

        nc_sandbox_frame = customtkinter.CTkFrame(nc_settings_frame, fg_color="transparent")
        nc_sandbox_frame.pack(fill="x", pady=(2,5), padx=5, anchor="w")
        self.nc_use_sandbox_var = customtkinter.IntVar(master=self, value=1 if self.config_data.get('user_preferences', {}).get('namecheap_use_sandbox', True) else 0)
        self.nc_use_sandbox_checkbox = customtkinter.CTkCheckBox(nc_sandbox_frame, text="Use Namecheap Sandbox API", variable=self.nc_use_sandbox_var)
        self.nc_use_sandbox_checkbox.pack(side="left", padx=0)
        # Per-field diagnostic prints removed as per subtask instruction to omit them for this pass.
        logger.debug("SettingsWindow: Namecheap API section created")

        # --- Demo Account Toggle ---
        demo_account_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        demo_account_frame.pack(pady=10, padx=0, fill="x", expand=True)
        customtkinter.CTkLabel(demo_account_frame, text="Demo Account", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)
        self.demo_account_var = customtkinter.IntVar(master=self, value=1 if self.config_data.get('user_preferences', {}).get('demo_account', False) else 0)
        self.demo_account_checkbox = customtkinter.CTkCheckBox(demo_account_frame, text="Enable Demo Account (uses mock data)", variable=self.demo_account_var)
        self.demo_account_checkbox.pack(side="left", padx=5, pady=5)

        action_buttons_frame = customtkinter.CTkFrame(self)
        action_buttons_frame.pack(side="bottom", fill="x", padx=10, pady=(5,10))
        self.save_button = customtkinter.CTkButton(action_buttons_frame, text="Save Settings", command=self.save_settings)
        self.save_button.pack(side="left", padx=(0,5), expand=True)
        self.close_button = customtkinter.CTkButton(action_buttons_frame, text="Close", command=self.close_window)
        self.close_button.pack(side="right", padx=(5,0), expand=True)
        logger.debug("SettingsWindow: Action Buttons created")

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        logger.debug("SettingsWindow __init__ finished successfully")

    def _check_for_unsaved_changes(self):
        if self.config_data.get('user_preferences', {}).get('default_tlds_preset') != self.initial_user_prefs.get('default_tlds_preset'):
            self.unsaved_changes = True; return
        if self.config_data.get('user_preferences', {}).get('default_num_domains_limit') != self.initial_user_prefs.get('default_num_domains_limit'):
            self.unsaved_changes = True; return
        if self.nc_api_user_entry.get() != self.initial_user_prefs.get('namecheap_api_username', ''):
            self.unsaved_changes = True; return
        if self.nc_api_key_entry.get() != self.initial_user_prefs.get('namecheap_api_key', ''):
            self.unsaved_changes = True; return
        if self.nc_client_ip_entry.get() != self.initial_user_prefs.get('namecheap_client_ip', ''):
            self.unsaved_changes = True; return
        if bool(self.nc_use_sandbox_var.get()) != self.initial_user_prefs.get('namecheap_use_sandbox', True):
            self.unsaved_changes = True; return
        if bool(self.demo_account_var.get()) != self.initial_user_prefs.get('demo_account', False):
            self.unsaved_changes = True; return

    def save_settings(self):
        logger.debug("save_settings called.")
        logger.debug("Initial user_preferences before save: %s", self.config_data.get('user_preferences'))

        # If user provides API credentials, automatically disable demo mode
        api_user = self.nc_api_user_entry.get()
        api_key = self.nc_api_key_entry.get()
        if api_user and api_key:
            self.demo_account_var.set(0) # Uncheck the demo account box

        self.config_data['user_preferences']['namecheap_api_username'] = api_user
        self.config_data['user_preferences']['namecheap_api_key'] = api_key
        self.config_data['user_preferences']['namecheap_client_ip'] = self.nc_client_ip_entry.get()
        self.config_data['user_preferences']['namecheap_use_sandbox'] = bool(self.nc_use_sandbox_var.get())
        self.config_data['user_preferences']['demo_account'] = bool(self.demo_account_var.get())

        logger.debug("Final user_preferences to be saved: %s", self.config_data.get('user_preferences'))

        feedback_label = None
        try:
            save_config(self.config_data)
            self.unsaved_changes = False
            self.settings_saved_successfully = True
            logger.debug("Settings saved successfully flag set to True.")
            self.initial_user_prefs = self.config_data.get('user_preferences', {}).copy()
            feedback_label = customtkinter.CTkLabel(self, text="Settings Saved!", fg_color="green", corner_radius=6)
            feedback_label.place(relx=0.5, rely=0.95, anchor="center")
            feedback_label.after(2000, feedback_label.destroy)
        except Exception as e:
            self.settings_saved_successfully = False
            logger.error("Error saving settings: %s", e)
            error_label = customtkinter.CTkLabel(self, text=f"Error saving: {e}", text_color="white", fg_color="red", corner_radius=6)
            error_label.place(relx=0.5, rely=0.95, anchor="center")
            error_label.after(3000, error_label.destroy)

    def close_window(self):
        self._check_for_unsaved_changes()
        if self.unsaved_changes:
            logger.warning("Unsaved changes in Settings. Closing without prompting to save for now.")
        self.destroy()

    def on_closing(self):
        self.close_window()

    def _display_tld_presets(self):
        for widget in self.tld_presets_scrollable_frame.winfo_children(): widget.destroy()
        if not self.config_data.get('tlds_presets'):
            customtkinter.CTkLabel(self.tld_presets_scrollable_frame, text="No TLD presets defined.").pack(pady=5)
            return
        for preset_string in self.config_data['tlds_presets']:
            preset_frame = customtkinter.CTkFrame(self.tld_presets_scrollable_frame, fg_color="gray20")
            preset_frame.pack(fill="x", pady=2, padx=2)
            customtkinter.CTkLabel(preset_frame, text=preset_string).pack(side="left", padx=5)
            delete_button = customtkinter.CTkButton(preset_frame, text="Delete", command=lambda ps=preset_string: self._delete_tld_preset(ps), width=60, fg_color="red")
            delete_button.pack(side="right", padx=5)
            edit_button = customtkinter.CTkButton(preset_frame, text="Edit", command=lambda ps=preset_string: self._edit_tld_preset(ps), width=60, state="disabled")
            edit_button.pack(side="right", padx=5)

    def _add_tld_preset(self):
        new_preset = self.new_tld_preset_entry.get().strip()
        if new_preset:
            if new_preset not in self.config_data['tlds_presets']:
                self.config_data['tlds_presets'].append(new_preset)
                self.unsaved_changes = True
                self._display_tld_presets()
                self._update_default_preference_comboboxes()
                self.new_tld_preset_entry.delete(0, "end")
            else:
                logger.info("TLD Preset '%s' already exists.", new_preset)
        else:
            logger.info("New TLD Preset cannot be empty.")

    def _delete_tld_preset(self, preset_to_delete):
        if preset_to_delete in self.config_data['tlds_presets']:
            self.config_data['tlds_presets'].remove(preset_to_delete)
            if self.config_data.get('user_preferences', {}).get('default_tlds_preset') == preset_to_delete:
                self.config_data['user_preferences']['default_tlds_preset'] = ""
            self.unsaved_changes = True
            self._display_tld_presets()
            self._update_default_preference_comboboxes()
        else:
            logger.info("TLD Preset '%s' not found for deletion.", preset_to_delete)

    def _edit_tld_preset(self, preset_to_edit):
        logger.debug("TODO: Implement editing for TLD preset: %s", preset_to_edit)

    def _display_num_presets(self):
        for widget in self.num_presets_scrollable_frame.winfo_children(): widget.destroy()
        presets = self.config_data.get('num_domains_presets', [])
        if not presets:
            customtkinter.CTkLabel(self.num_presets_scrollable_frame, text="No 'Number of Domains' presets defined.").pack(pady=5)
            return
        for preset_item in presets:
            preset_frame = customtkinter.CTkFrame(self.num_presets_scrollable_frame, fg_color="gray20")
            preset_frame.pack(fill="x", pady=2, padx=2)
            label_text = f"Label: {preset_item['label']}, Value: {preset_item['value']}"
            customtkinter.CTkLabel(preset_frame, text=label_text).pack(side="left", padx=5)
            delete_button = customtkinter.CTkButton(preset_frame, text="Delete", command=lambda pi=preset_item: self._delete_num_preset(pi), width=60, fg_color="red")
            delete_button.pack(side="right", padx=5)
            edit_button = customtkinter.CTkButton(preset_frame, text="Edit", command=lambda pi=preset_item: self._edit_num_preset(pi), width=60, state="disabled")
            edit_button.pack(side="right", padx=5)

    def _add_num_preset(self):
        label = self.new_num_label_entry.get().strip()
        value_str = self.new_num_value_entry.get().strip()
        if not label or not value_str:
            logger.info("Label and Value for Number Preset cannot be empty.")
            return
        try:
            value = int(value_str)
        except ValueError:
            logger.info("Value for Number Preset must be an integer.")
            return
        if any(p['label'] == label for p in self.config_data['num_domains_presets']):
            logger.info("A preset with label '%s' already exists.", label)
            return
        self.config_data['num_domains_presets'].append({"label": label, "value": value})
        self.unsaved_changes = True
        self._display_num_presets()
        self._update_default_preference_comboboxes()
        self.new_num_label_entry.delete(0, "end")
        self.new_num_value_entry.delete(0, "end")

    def _delete_num_preset(self, preset_to_delete):
        preset_found_in_config = None
        for p_cfg in self.config_data['num_domains_presets']:
            if p_cfg['label'] == preset_to_delete['label'] and p_cfg['value'] == preset_to_delete['value']:
                preset_found_in_config = p_cfg
                break
        if preset_found_in_config:
            self.config_data['num_domains_presets'].remove(preset_found_in_config)
            if self.config_data.get('user_preferences', {}).get('default_num_domains_limit') == preset_found_in_config['value']:
                if self.config_data['num_domains_presets']:
                    self.config_data['user_preferences']['default_num_domains_limit'] = self.config_data['num_domains_presets'][0]['value']
                else:
                    self.config_data['user_preferences']['default_num_domains_limit'] = 0
                self.unsaved_changes = True
                self._display_num_presets()
                self._update_default_preference_comboboxes()
        else:
            logger.info("Number Preset '%s' not found for deletion.", preset_to_delete)

    def _edit_num_preset(self, preset_to_edit):
        logger.debug("TODO: Implement editing for Number preset: %s", preset_to_edit)

    def _update_default_preference_comboboxes(self):
        tld_presets = self.config_data.get('tlds_presets', [])
        current_default_tld = self.initial_user_prefs.get('default_tlds_preset', "")
        self.default_tld_combobox.configure(values=tld_presets if tld_presets else ["None"])
        if current_default_tld in tld_presets: self.default_tld_combobox.set(current_default_tld)
        elif tld_presets: self.default_tld_combobox.set(tld_presets[0])
        else: self.default_tld_combobox.set("None")

        num_presets = self.config_data.get('num_domains_presets', [])
        num_preset_labels = [p['label'] for p in num_presets] if num_presets else ["None"]
        current_default_value = self.initial_user_prefs.get('default_num_domains_limit', 0)
        self.default_num_domains_combobox.configure(values=num_preset_labels)
        current_default_label = "None"; found_current = False
        for preset in num_presets:
            if preset['value'] == current_default_value:
                current_default_label = preset['label']; found_current = True; break
        if found_current: self.default_num_domains_combobox.set(current_default_label)
        elif num_presets: self.default_num_domains_combobox.set(num_presets[0]['label'])
        else: self.default_num_domains_combobox.set("None")

    def _on_default_tld_selected(self, selected_tld_preset):
        new_pref = "" if selected_tld_preset == "None" else selected_tld_preset
        if self.config_data.get('user_preferences', {}).get('default_tlds_preset') != new_pref:
             self.config_data['user_preferences']['default_tlds_preset'] = new_pref
             self.unsaved_changes = True
             logger.debug("Default TLD preset changed to: %s", selected_tld_preset)

    def _on_default_num_domains_selected(self, selected_label):
        new_value = 0
        if selected_label != "None":
            for preset in self.config_data['num_domains_presets']:
                if preset['label'] == selected_label:
                    new_value = preset['value']; break
        if self.config_data.get('user_preferences', {}).get('default_num_domains_limit') != new_value:
            self.config_data['user_preferences']['default_num_domains_limit'] = new_value
            self.unsaved_changes = True
            logger.debug("Default num domains preset changed to: %s (value: %s)", selected_label, new_value)

    # End of class SettingsWindow
