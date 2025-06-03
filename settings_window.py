import customtkinter
from config_utils import load_config, save_config

class SettingsWindow(customtkinter.CTkToplevel):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        print("DEBUG: SettingsWindow __init__ started")
        self.title("Settings")
        self.geometry("700x500") # Increased size for more content

        self.config_data, _ = load_config() # Adjusted to unpack tuple, ignore message here
        self.unsaved_changes = False # Track unsaved changes
        self.settings_saved_successfully = False # Flag for main app to check

        # Main container frame
        main_frame = customtkinter.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # --- Frames for different settings sections ---
        # --- TLD Presets Management ---
        tld_section_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        tld_section_frame.pack(pady=5, padx=0, fill="x", expand=True)

        customtkinter.CTkLabel(tld_section_frame, text="TLD Presets", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)

        self.tld_presets_scrollable_frame = customtkinter.CTkScrollableFrame(tld_section_frame, height=100)
        self.tld_presets_scrollable_frame.pack(pady=5, padx=5, fill="x", expand=True)

        # Input for adding new TLD preset
        add_tld_frame = customtkinter.CTkFrame(tld_section_frame)
        add_tld_frame.pack(pady=5, padx=5, fill="x")
        self.new_tld_preset_entry = customtkinter.CTkEntry(add_tld_frame, placeholder_text="e.g., com,net,dev")
        self.new_tld_preset_entry.pack(side="left", padx=(0,5), expand=True)
        customtkinter.CTkButton(add_tld_frame, text="Add TLD Preset", width=120, command=self._add_tld_preset).pack(side="left")

        self._display_tld_presets()
        print("DEBUG: SettingsWindow: TLD section created")

        # --- 'Number of Domains to Return' Presets Management ---
        num_section_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        num_section_frame.pack(pady=10, padx=0, fill="x", expand=True) # Added expand

        customtkinter.CTkLabel(num_section_frame, text="'Number of Domains to Return' Presets", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)

        self.num_presets_scrollable_frame = customtkinter.CTkScrollableFrame(num_section_frame, height=100)
        self.num_presets_scrollable_frame.pack(pady=5, padx=5, fill="x", expand=True)

        # Inputs for adding new number preset
        add_num_preset_frame = customtkinter.CTkFrame(num_section_frame)
        add_num_preset_frame.pack(pady=5, padx=5, fill="x")
        self.new_num_label_entry = customtkinter.CTkEntry(add_num_preset_frame, placeholder_text="Label (e.g., Top 5)")
        self.new_num_label_entry.pack(side="left", padx=(0,5), expand=True)
        self.new_num_value_entry = customtkinter.CTkEntry(add_num_preset_frame, placeholder_text="Value (e.g., 5)")
        self.new_num_value_entry.pack(side="left", padx=(0,5), width=100)
        customtkinter.CTkButton(add_num_preset_frame, text="Add Preset", width=100, command=self._add_num_preset).pack(side="left")

        self._display_num_presets()
        print("DEBUG: SettingsWindow: Number Presets section created")

        # --- Default Preferences Management ---
        defaults_section_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent")
        defaults_section_frame.pack(pady=10, padx=0, fill="x", expand=True)

        customtkinter.CTkLabel(defaults_section_frame, text="Default Preferences", font=customtkinter.CTkFont(weight="bold")).pack(anchor="w", padx=5)

        self.defaults_inner_frame = customtkinter.CTkFrame(defaults_section_frame) # Frame to hold the two combobox sections
        self.defaults_inner_frame.pack(pady=5, padx=5, fill="x")

        # Default TLD Preset ComboBox
        tld_default_frame = customtkinter.CTkFrame(self.defaults_inner_frame, fg_color="transparent")
        tld_default_frame.pack(fill="x", pady=(0,5))
        customtkinter.CTkLabel(tld_default_frame, text="Default TLD Preset:").pack(side="left", padx=(0,5))
        self.default_tld_combobox = customtkinter.CTkComboBox(
            tld_default_frame,
            values=[], # Will be populated by _update_default_preference_comboboxes
            command=self._on_default_tld_selected
        )
        self.default_tld_combobox.pack(side="left", expand=True, fill="x")

        # Default Number of Domains Preset ComboBox
        num_default_frame = customtkinter.CTkFrame(self.defaults_inner_frame, fg_color="transparent")
        num_default_frame.pack(fill="x", pady=(5,0))
        customtkinter.CTkLabel(num_default_frame, text="Default 'Num Domains' Preset:").pack(side="left", padx=(0,5))
        self.default_num_domains_combobox = customtkinter.CTkComboBox(
            num_default_frame,
            values=[], # Will be populated by _update_default_preference_comboboxes
            command=self._on_default_num_domains_selected
        )
        self.default_num_domains_combobox.pack(side="left", expand=True, fill="x")

        self._update_default_preference_comboboxes()
        print("DEBUG: SettingsWindow: Defaults section created")

        # --- Action Buttons Frame ---
        action_buttons_frame = customtkinter.CTkFrame(self) # Placed in self, not main_frame, to be at bottom
        action_buttons_frame.pack(side="bottom", fill="x", padx=10, pady=(5,10))

        self.save_button = customtkinter.CTkButton(action_buttons_frame, text="Save Settings", command=self.save_settings)
        self.save_button.pack(side="left", padx=(0,5), expand=True)

        self.close_button = customtkinter.CTkButton(action_buttons_frame, text="Close", command=self.close_window)
        self.close_button.pack(side="right", padx=(5,0), expand=True)
        print("DEBUG: SettingsWindow: Action Buttons created")

        # Handle window close event
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        print("DEBUG: SettingsWindow __init__ finished successfully")

    def _display_tld_presets(self):
        # Clear existing widgets
        for widget in self.tld_presets_scrollable_frame.winfo_children():
            widget.destroy()

        if not self.config_data.get('tlds_presets'):
            customtkinter.CTkLabel(self.tld_presets_scrollable_frame, text="No TLD presets defined.").pack(pady=5)
            return

        for preset_string in self.config_data['tlds_presets']:
            preset_frame = customtkinter.CTkFrame(self.tld_presets_scrollable_frame, fg_color="gray20") # Slightly different bg for items
            preset_frame.pack(fill="x", pady=2, padx=2)

            customtkinter.CTkLabel(preset_frame, text=preset_string).pack(side="left", padx=5)

            delete_button = customtkinter.CTkButton(
                preset_frame, text="Delete",
                command=lambda ps=preset_string: self._delete_tld_preset(ps),
                width=60, fg_color="red"
            )
            delete_button.pack(side="right", padx=5)

            edit_button = customtkinter.CTkButton(
                preset_frame, text="Edit",
                command=lambda ps=preset_string: self._edit_tld_preset(ps),
                width=60, state="disabled" # Disabled for now
            )
            edit_button.pack(side="right", padx=5)

    def _add_tld_preset(self):
        new_preset = self.new_tld_preset_entry.get().strip()
        if new_preset:
            # Basic validation: ensure no duplicates and not empty
            if new_preset not in self.config_data['tlds_presets']:
                self.config_data['tlds_presets'].append(new_preset)
                self.unsaved_changes = True
                self._display_tld_presets()
                self.new_tld_preset_entry.delete(0, "end") # Clear entry
            else:
                print(f"TLD Preset '{new_preset}' already exists.") # TODO: Show in GUI
        else:
            print("New TLD Preset cannot be empty.") # TODO: Show in GUI


    def _delete_tld_preset(self, preset_to_delete):
        if preset_to_delete in self.config_data['tlds_presets']:
            self.config_data['tlds_presets'].remove(preset_to_delete)
            if self.config_data['user_preferences'].get('default_tlds_preset') == preset_to_delete:
                self.config_data['user_preferences']['default_tlds_preset'] = ""
            self.unsaved_changes = True
            self._display_tld_presets()
            self._update_default_preference_comboboxes() # Update defaults combobox
        else:
            print(f"TLD Preset '{preset_to_delete}' not found for deletion.")

    def _edit_tld_preset(self, preset_to_edit):
        # Functionality deferred
        print(f"TODO: Implement editing for TLD preset: {preset_to_edit}")

    def _display_num_presets(self):
        for widget in self.num_presets_scrollable_frame.winfo_children():
            widget.destroy()

        presets = self.config_data.get('num_domains_presets', [])
        if not presets:
            customtkinter.CTkLabel(self.num_presets_scrollable_frame, text="No 'Number of Domains' presets defined.").pack(pady=5)
            return

        for preset_item in presets:
            preset_frame = customtkinter.CTkFrame(self.num_presets_scrollable_frame, fg_color="gray20")
            preset_frame.pack(fill="x", pady=2, padx=2)

            label_text = f"Label: {preset_item['label']}, Value: {preset_item['value']}"
            customtkinter.CTkLabel(preset_frame, text=label_text).pack(side="left", padx=5)

            delete_button = customtkinter.CTkButton(
                preset_frame, text="Delete",
                command=lambda pi=preset_item: self._delete_num_preset(pi),
                width=60, fg_color="red"
            )
            delete_button.pack(side="right", padx=5)

            edit_button = customtkinter.CTkButton(
                preset_frame, text="Edit",
                command=lambda pi=preset_item: self._edit_num_preset(pi),
                width=60, state="disabled" # Disabled for now
            )
            edit_button.pack(side="right", padx=5)

    def _add_num_preset(self):
        label = self.new_num_label_entry.get().strip()
        value_str = self.new_num_value_entry.get().strip()

        if not label or not value_str:
            print("Label and Value for Number Preset cannot be empty.") # TODO: Show in GUI
            return

        try:
            value = int(value_str)
        except ValueError:
            print("Value for Number Preset must be an integer.") # TODO: Show in GUI
            return

        # Check for duplicate labels or values (optional, but good practice)
        # For this example, we'll just check for duplicate labels.
        if any(p['label'] == label for p in self.config_data['num_domains_presets']):
            print(f"A preset with label '{label}' already exists.") # TODO: Show in GUI
            return

        self.config_data['num_domains_presets'].append({"label": label, "value": value})
        self.unsaved_changes = True
        self._display_num_presets()
        self.new_num_label_entry.delete(0, "end")
        self.new_num_value_entry.delete(0, "end")

    def _delete_num_preset(self, preset_to_delete):
        # preset_to_delete is a dict e.g. {"label": "10 (Max)", "value": 10}
        if preset_to_delete in self.config_data['num_domains_presets']:
            self.config_data['num_domains_presets'].remove(preset_to_delete)
            if self.config_data['user_preferences'].get('default_num_domains_limit') == preset_to_delete['value']:
                if self.config_data['num_domains_presets']:
                    self.config_data['user_preferences']['default_num_domains_limit'] = self.config_data['num_domains_presets'][0]['value']
                else:
                    self.config_data['user_preferences']['default_num_domains_limit'] = 0
            self.unsaved_changes = True
            self._display_num_presets()
            self._update_default_preference_comboboxes() # Update defaults combobox
        else:
            print(f"Number Preset '{preset_to_delete}' not found for deletion.")

    def _edit_num_preset(self, preset_to_edit):
        # Functionality deferred
        print(f"TODO: Implement editing for Number preset: {preset_to_edit}")

    def _update_default_preference_comboboxes(self):
        # Update TLD Presets ComboBox
        tld_presets = self.config_data.get('tlds_presets', [])
        current_default_tld = self.config_data['user_preferences'].get('default_tlds_preset', "")
        self.default_tld_combobox.configure(values=tld_presets if tld_presets else ["None"])
        if current_default_tld in tld_presets:
            self.default_tld_combobox.set(current_default_tld)
        elif tld_presets:
            self.default_tld_combobox.set(tld_presets[0]) # Default to first if current is invalid
            self.config_data['user_preferences']['default_tlds_preset'] = tld_presets[0] # Update config
            self.unsaved_changes = True
        else:
            self.default_tld_combobox.set("None")
            self.config_data['user_preferences']['default_tlds_preset'] = "" # Update config
            self.unsaved_changes = True


        # Update Number of Domains Presets ComboBox
        num_presets = self.config_data.get('num_domains_presets', [])
        num_preset_labels = [p['label'] for p in num_presets] if num_presets else ["None"]
        current_default_value = self.config_data['user_preferences'].get('default_num_domains_limit', 0)

        self.default_num_domains_combobox.configure(values=num_preset_labels)

        current_default_label = "None"
        found_current = False
        for preset in num_presets:
            if preset['value'] == current_default_value:
                current_default_label = preset['label']
                found_current = True
                break

        if found_current:
            self.default_num_domains_combobox.set(current_default_label)
        elif num_presets: # Current default value not found, set to first preset
            self.default_num_domains_combobox.set(num_presets[0]['label'])
            self.config_data['user_preferences']['default_num_domains_limit'] = num_presets[0]['value']
            self.unsaved_changes = True
        else: # No presets
            self.default_num_domains_combobox.set("None")
            self.config_data['user_preferences']['default_num_domains_limit'] = 0
            self.unsaved_changes = True

    def _on_default_tld_selected(self, selected_tld_preset):
        if selected_tld_preset == "None":
            self.config_data['user_preferences']['default_tlds_preset'] = ""
        else:
            self.config_data['user_preferences']['default_tlds_preset'] = selected_tld_preset
        self.unsaved_changes = True
        print(f"Default TLD preset changed to: {selected_tld_preset}")

    def _on_default_num_domains_selected(self, selected_label):
        if selected_label == "None":
            self.config_data['user_preferences']['default_num_domains_limit'] = 0
        else:
            for preset in self.config_data['num_domains_presets']:
                if preset['label'] == selected_label:
                    self.config_data['user_preferences']['default_num_domains_limit'] = preset['value']
                    break
        self.unsaved_changes = True
        print(f"Default num domains preset changed to: {selected_label}")


    def save_settings(self):
        feedback_label = None # Initialize feedback_label
        try:
            save_config(self.config_data)
            self.unsaved_changes = False
            self.settings_saved_successfully = True # Set flag
            print("Settings saved successfully flag set to True.") # Debug print
            # Add a temporary label for feedback
            feedback_label = customtkinter.CTkLabel(self, text="Settings Saved!", fg_color="green", corner_radius=6)
            feedback_label.place(relx=0.5, rely=0.95, anchor="center")
            feedback_label.after(2000, feedback_label.destroy)
        except Exception as e:
            self.settings_saved_successfully = False # Ensure flag is false on error
            print(f"Error saving settings: {e}")
            # Optionally, show error to user in settings window
            error_label = customtkinter.CTkLabel(self, text=f"Error saving: {e}", text_color="white", fg_color="red", corner_radius=6)
            error_label.place(relx=0.5, rely=0.95, anchor="center")
            error_label.after(3000, error_label.destroy)
            # If feedback_label was created before error (not in this specific try/except structure, but good practice)
            # if feedback_label:
            #     feedback_label.destroy()

    def close_window(self):
        if self.unsaved_changes:
            # Basic prompt, can be improved with a custom dialog later
            # For now, just prints to console and closes.
            # A real messagebox would be:
            # from tkinter import messagebox
            # if messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Save before closing?"):
            #     self.save_settings()
            # else: # User chose not to save, or no changes
            #     self.destroy()
            print("Warning: Unsaved changes. Closing without saving.") # Placeholder
        self.destroy()

    def on_closing(self):
        # Called when 'X' is clicked
        self.close_window()
