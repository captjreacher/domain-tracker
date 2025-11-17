# DotcomSeekr

A desktop application to check domain name availability with various TLDs and suffixes. Features include customizable searches, settings management, and optional email notifications.

## Features

*   Domain variation checks (TLDs and suffixes)
*   Customizable TLDs and suffixes input
*   Limit on the maximum number of available domains to find per keyword
*   Domain registrar API selection, with support for live checks via Namecheap API (requires user configuration) or mock checks.
*   Configuration persistence via `config.json` for settings like TLD presets, registrar list, and user preferences.
*   Help/FAQ window.
*   Downloadable reports of search results.
*   Settings panel for TLD presets, result limit presets, default preferences, and Namecheap API credentials.
*   "Smart" keyword variations (vowel swaps, common appends, basic wildcard '*' support).
*   Joiner character option for domain name parts.
*   Affiliate links for Namecheap to support the developer.
*   Optional AI‑generated prefixes and suffixes for creative domain suggestions.

## Versioning

DotcomSeekr follows Semantic Versioning. The current release number is stored in the `VERSION` file and should be referenced when building executables or distributing the app.

## Prerequisites

*   Python 3 (e.g., Python 3.8 or newer recommended)
*   pip (Python package installer, usually comes with Python)

## Setup

1.  **Clone the Repository / Download Files**:
    Obtain the project files by cloning the repository or downloading them to your local machine.
    ```bash
    # Example if using git:
    # git clone <repository_url>
    # cd <repository_directory>
    ```

2.  **Install Dependencies**:
    Install the pinned dependencies using the provided requirements file:
    ```bash
    pip install -r requirements.txt
    ```
    Currently this installs `customtkinter==5.2.2`, `requests==2.31.0`, `Pillow==10.3.0`, and `setuptools==68.2.2`.
    If you already have a virtual environment, recreate it or reinstall dependencies after pulling changes so these versions are used.
    (Other libraries used like `xml.etree.ElementTree`, `smtplib`, `json`, `threading`, `queue`, `time`, `random`, `os` are part of the Python standard library. `requests` and `Pillow` (a dependency of CustomTkinter for images) are external dependencies.)

## Developer Quick Start

To quickly launch the app for development, use the provided scripts which optionally install dependencies before running.

- **Unix/macOS**:
  ```bash
  ./start_dev.sh
  ```
- **Windows**:
  ```
  start_dev.bat
  ```

## Continuous Integration

Automated checks run through the `CI` GitHub Actions workflow located in
`.github/workflows/ci.yml`. The workflow is triggered on pushes and pull
requests targeting the `main` branch, and it can also be invoked manually via
the **Run workflow** button in the Actions tab.

The pipeline defines two independent jobs:

- **Backend** – operates in `services/node-backend/`, installs Node.js LTS,
  restores cached dependencies keyed on `package-lock.json` or
  `pnpm-lock.yaml`, and executes any available linting (`npm run lint` or
  `pnpm run lint`) and test (`npm test` or `pnpm test`) scripts.
- **Frontend** – mirrors the setup for the `web/` directory, running linting,
  tests, and build commands (`npm run build` / `pnpm run build`) when the
  corresponding scripts are defined.

Jobs are automatically skipped if the target directory lacks an npm or pnpm
lockfile, allowing the workflow to adapt to repositories without Node-based
services yet.

## Running the Application

1.  Navigate to the project directory in your terminal:
    ```bash
    cd path/to/dotcomseekr_project_directory
    ```
2.  Run the application using:
    ```bash
    python dotcomseekr_gui.py
    ```

## Configuration

The application uses a `config.json` file located in the root project directory to store various settings, including:
*   Mock registrar API endpoints
*   Presets for TLD lists
*   Presets for "Number of Domains to Return"
*   (Planned) FAQ content
*   User preferences (e.g., default TLDs, default result limits)

You can modify this file directly (with caution) or use the in-app settings panel (when implemented) to manage configurations. If `config.json` is not found or is corrupted, the application will attempt to create a new one with default values.

### Supplying Namecheap API Credentials

`config.json` ships with empty placeholders for Namecheap credentials. Supply the
real values at runtime using **environment variables** or an untracked
`secrets.json` file. Environment variables take precedence when both are set.

#### Environment variables

Before launching the app, set the following variables in your shell:

```bash
export NAMECHEAP_API_KEY="your_api_key"
export NAMECHEAP_API_USERNAME="your_username"
export NAMECHEAP_CLIENT_IP="your_client_ip"
# Optional
export NAMECHEAP_USE_SANDBOX=true
export NAMECHEAP_AFFILIATE_ID="affid"
```

> **Windows PowerShell:** Use `$env:NAMECHEAP_API_KEY = "your_api_key"` (and similar assignments for the other variables) instead of `export`.

#### `secrets.json`

Alternatively, create a `secrets.json` file in the project root (ignored by git):

```json
{
  "namecheap_api_key": "your_api_key",
  "namecheap_api_username": "your_username",
  "namecheap_client_ip": "your_client_ip",
  "namecheap_use_sandbox": true,
  "namecheap_affiliate_id": "affid"
}
```

During startup, `config_utils.apply_external_credentials` merges these values
into both the "Namecheap API" registrar configuration and the corresponding
fields in `user_preferences`.

### Live Domain Checks (Namecheap API)

DotcomSeekr can perform live domain availability checks using the Namecheap API. To enable this feature:

1.  **Obtain Namecheap API Credentials:**
    *   You need a Namecheap account.
    *   Enable API access for your account and retrieve your API Key and API Username.
    *   Whitelist the public IP address of the computer where you'll be running DotcomSeekr in your Namecheap account settings. This is your "Client IP".
2.  **Configure in DotcomSeekr:**
    *   Open the DotcomSeekr application and go to the "Settings" panel.
    *   Under "Namecheap API Settings", ensure the fields are populated via environment variables or `secrets.json`.
    *   Choose whether to use the "Namecheap Sandbox API" for testing (recommended initially) or uncheck it for live production checks.
    *   Click "Save Settings".
3.  **Select Registrar:**
    *   In the main input panel, select "Namecheap API" from the "Registrar" dropdown.
4.  **Run Checks:**
    *   Perform your domain searches as usual. The app will now use the Namecheap API.

**Important:**
*   Using the live Namecheap API is subject to their terms of service and API usage limits.
*   Ensure your Client IP is correctly whitelisted with Namecheap.
*   It's recommended to start with the Sandbox API to ensure your configuration is correct.

## Main Files

*   `dotcomseekr_gui.py`: The main graphical user interface (GUI) application script, built with CustomTkinter.
*   `backend_logic.py`: Contains the core logic for generating domain variations, checking their availability (currently via mock APIs), and sending email notifications.
*   `config.json`: Stores application settings, presets, and user preferences.
*   `config_utils.py`: Provides helper functions for loading and saving the `config.json` file.
*   `.gitignore`: Specifies intentionally untracked files that Git should ignore.

(Note: `email_sender.py` was an earlier script whose relevant functions have been integrated into `backend_logic.py` or are no longer primary to the application's direct execution.)

## Database Setup

Before running the application for the first time, you need to set up the database schema and seed it with an initial user. A script is provided to automate this process.

**Prerequisites:**

*   Ensure you have `psql` (the PostgreSQL command-line client) installed and in your system's PATH.
*   Set the following environment variables. You can create a `.env` file in the root of the project to store these values:
    *   `DATABASE_URL`: The connection string for your PostgreSQL database.
    *   `SUPABASE_URL`: The URL for your Supabase project.
    *   `SUPABASE_ANON_KEY`: The anonymous key for your Supabase project.

**Running the setup script:**

From the root of the project, run the following command:

```bash
bash scripts/setup_database.sh
```

This script will:

1.  Apply the database schema from `infra/schema.sql`.
2.  Seed the database with an initial user by running `scripts/seed.py`.

**Note:** The seeded user (`mike@mikerobinson.co.nz`) will have a password reset triggered immediately after creation. An email will be sent to this address, and the user must set a new password before they can log in.

## User Management (Supabase)

The project includes an optional Supabase-backed user-management helper in
`supabase_user_management.py`.  Configure your Supabase project URL and anon
key in `config.json` under `user_preferences` to enable role-based sign-up,
profile storage, and user preference handling with up to five permission
levels.

## Operations Guide

### Environment variables

The application and helper scripts use the following environment variables:

| Variable | Purpose |
| --- | --- |
| `NAMECHEAP_API_KEY`, `NAMECHEAP_API_USERNAME`, `NAMECHEAP_CLIENT_IP`, `NAMECHEAP_USE_SANDBOX`, `NAMECHEAP_AFFILIATE_ID` | Overrides Namecheap credentials when loading `config.json`. |
| `OPENAI_API_KEY` | Enables AI powered keyword suggestions in `ai_suggestions.py`. |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Provide credentials for the remote configuration store and migration script. |

If you use a process manager (systemd, PM2, etc.), export the variables inside the
service definition so the desktop app or automation scripts pick up the values on
restart.

> **Windows PowerShell tip:** Use `$env:VARIABLE_NAME = "value"` to set environment variables for the current session. The `export` syntax shown above is for macOS/Linux shells.

### Remote store setup (Supabase)

The `scripts/remote_store_migration.py` helper treats Supabase as the remote
configuration store. Set up the following tables using the SQL editor or Table
Editor in Supabase (adjust column types if you prefer stricter constraints):

```sql
create table if not exists public.registrar_configs (
  name text primary key,
  config jsonb not null
);

create table if not exists public.tld_presets (
  preset text primary key
);

create table if not exists public.app_settings (
  id int primary key,
  num_domains_presets jsonb not null,
  faqs jsonb not null,
  license_key text,
  user_role text,
  user_preferences jsonb not null
);
```

Grant the service role access to `insert`, `update`, and `select` operations on
these tables and expose them through the REST API. The desktop application itself
only requires the anon key stored under `user_preferences`; keep the service role
key restricted to operational tooling and CI jobs.

### Migration procedure

The migration utility copies the local `config.json` contents into the remote
tables. Run it whenever you add new registrar entries, presets, or defaults that
should also live in Supabase.

#### Running the migration script

Install dependencies (`requests` is already included in `requirements.txt`) and
execute:

```bash
python scripts/remote_store_migration.py \
  --remote-url "https://<project-ref>.supabase.co" \
  --service-role-key "$SUPABASE_SERVICE_ROLE_KEY"
```

You can omit the command line flags when `SUPABASE_URL` and
`SUPABASE_SERVICE_ROLE_KEY` are exported in your environment. Custom table names
are supported via `--registrar-table`, `--tld-table`, and `--settings-table`.

#### Verifying remote entries

After a migration, verify that Supabase contains the expected values by running:

```bash
python scripts/remote_store_migration.py --verify-only
```

The command prints a summary that flags unexpected rows so you can catch
configuration drift.

### Secret rotation and hot updates

Secrets can be rotated without redeploying the desktop application:

1. Update the value in your secrets manager or process manager environment. For
   local development, edit `secrets.json`; in production, update the environment
   variables exposed to the running process.
2. Restart the long-running process (if any) so it picks up the new environment
   values. No code changes or rebuilds are required because
   `config_utils.apply_external_credentials` reads from the environment on load.
3. If the secret also lives in Supabase (for example, you store API credentials in
   `registrar_configs` for automation), rerun
   `scripts/remote_store_migration.py` so the remote store reflects the rotated
   value.

For rotation scenarios that require a preview, run the migration script with
`--verify-only` first to confirm the current state before applying updates.

## Administration

For information on becoming an ICANN-accredited registrar, see the [Registrar Accreditation Guide](docs/registrar_accreditation.md).
