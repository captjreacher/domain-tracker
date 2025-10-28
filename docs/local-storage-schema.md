# Local Storage Schema Inventory

This document describes the data that DotcomSeekr persists locally prior to the Supabase migration. It consolidates the structures declared in `config_utils.py`, `dotcomseekr_gui.py`, and related helpers so the migration tooling can reason about every persisted field.

## Overview

DotcomSeekr stores its durable state in a single JSON file, `config.json`, located in the project root. The helper module `config_utils.py` defines the canonical default structure (`DEFAULT_CONFIG`) and the logic for loading, validating, and saving this file. The GUI and ancillary windows rely on this configuration to populate registrars, presets, FAQs, licensing, and user-specific preferences.

No SQLite databases or auxiliary JSON files are written by default; optional secret overrides can be provided through `secrets.json` or environment variables, but those values are merged into the in-memory configuration at runtime and are not persisted back to disk unless the user explicitly saves the settings UI.

## Entities and Fields

### Registrars

* **Source:** `config.json["registrars"]`; defaults defined in `config_utils.DEFAULT_CONFIG["registrars"]`.
* **Structure:** Array of registrar objects with the following keys:
  * `name` (string, required) – human readable identifier.
  * `search_url_template` (string, required) – format string for search hyperlinks.
  * `purchase_url_template` (string, required) – format string for purchase hyperlinks.
  * Optional API-centric keys depending on registrar:
    * `api_key`, `api_user`, `client_ip`, `use_sandbox`, `affiliate_id` for Namecheap.
    * `api_secret`, `endpoint` for GoDaddy.
* **Usage:** Populates registrar comboboxes and determines which credentials should be surfaced in settings dialogs.

### TLD Presets

* **Source:** `config.json["tlds_presets"]` (list of comma-separated strings).
* **Usage:** Provides quick presets for bulk domain lookups. Parsed into arrays when the GUI renders preset buttons.

### Result Count Presets

* **Source:** `config.json["num_domains_presets"]`.
* **Structure:** Array of objects with `label` (string) and `value` (integer).
* **Usage:** Determines the selectable maximum number of domain suggestions shown per query.

### FAQs

* **Source:** `config.json["faqs"]`.
* **Structure:** Array of objects with `question` and `answer` strings. Loaded by the help window to populate the FAQ list.

### Licensing and Roles

* **Keys:**
  * `license_key` (string) – persisted product license.
  * `user_role` (string) – persisted authorization role for GUI behavior.
* **Usage:** Checked during startup and settings flows to gate premium functionality.

### User Preferences

* **Source:** `config.json["user_preferences"]`.
* **Keys:**
  * `default_tlds_preset` (string) – default preset label.
  * `default_num_domains_limit` (integer) – default result count.
  * `demo_account` (boolean) – toggles demo mode indicators.
  * API credentials mirrored from environment/`secrets.json`:
    * `namecheap_api_key`, `namecheap_api_username`, `namecheap_client_ip`, `namecheap_use_sandbox`, `namecheap_affiliate_id`.
* **Usage:** Seeds UI defaults on launch and supplies registrar credentials when invoking API-based registrars.

### Runtime Collections (Not Persisted)

`dotcomseekr_gui.py` also manages transient globals such as `results_data` and queue-backed worker state; these are not written to disk and therefore fall outside the migration scope.

## Relationships and Constraints

* Registrars may have associated credential sets that conceptually belong to a specific user profile. In the JSON file, credentials are nested either directly inside registrar definitions (Namecheap) or inside `user_preferences`.
* `user_role`, `license_key`, and `user_preferences.demo_account` belong to the single local user profile represented by the configuration file.
* `default_tlds_preset` matches a string entry in `tlds_presets`; likewise `default_num_domains_limit` should correspond to a `num_domains_presets.value` entry.

## Implications for Supabase Migration

* Supabase should introduce normalized tables for registrars, TLD presets, result count presets, FAQs, and user profiles/preferences.
* Credential material ought to be stored in a secure table that can be encrypted or access-controlled separately from public configuration metadata.
* A migration tool must parse comma-separated TLD preset strings into structured arrays to fit Supabase columns.
* Deterministic IDs (e.g., slugified `external_id` values) will help avoid duplicate inserts when running the migration multiple times.
