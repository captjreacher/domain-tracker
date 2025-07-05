# DotcomSeekr

A desktop application to check domain name availability with various TLDs and suffixes. Features include customizable searches, settings management, and optional email notifications.

## Features

*   Domain variation checks (TLDs and suffixes)
*   Customizable TLDs and suffixes input
*   Limit on the maximum number of available domains to find per keyword
*   Domain registrar API selection, with support for live checks via Namecheap API (requires user configuration) or mock checks.
*   Optional email notifications for search results (requires user's email password)
*   Configuration persistence via `config.json` for settings like TLD presets, registrar list, and user preferences.
*   Help/FAQ window.
*   Settings panel for TLD presets, result limit presets, default preferences, and Namecheap API credentials.
*   "Smart" keyword variations (vowel swaps, common appends, basic wildcard '*' support).
*   Joiner character option for domain name parts.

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
    The primary external dependency is CustomTkinter. Install it using pip:
    ```bash
    pip install customtkinter
    pip install requests
    ```
    (Other libraries used like `xml.etree.ElementTree`, `smtplib`, `json`, `threading`, `queue`, `time`, `random`, `os` are part of the Python standard library. `requests` and `Pillow` (a dependency of CustomTkinter for images) are external dependencies.)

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

### Live Domain Checks (Namecheap API)

DotcomSeekr can perform live domain availability checks using the Namecheap API. To enable this feature:

1.  **Obtain Namecheap API Credentials:**
    *   You need a Namecheap account.
    *   Enable API access for your account and retrieve your API Key and API Username.
    *   Whitelist the public IP address of the computer where you'll be running DotcomSeekr in your Namecheap account settings. This is your "Client IP".
2.  **Configure in DotcomSeekr:**
    *   Open the DotcomSeekr application and go to the "Settings" panel.
    *   Under "Namecheap API Settings", enter your:
        *   API Username
        *   API Key (it will be masked)
        *   Client IP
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

## Deployment (Creating a Standalone Executable)

To package DotcomSeekr as a standalone executable that can be run on Windows, macOS, or Linux without requiring users to install Python or dependencies, you can use PyInstaller.

### Prerequisites for Building

1.  **Python and pip**: Ensure you have Python installed, and pip available.
2.  **Install Dependencies**: Install all application dependencies as listed in `requirements.txt`:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Install PyInstaller**:
    ```bash
    pip install pyinstaller
    ```
4.  **Application Icon (Optional)**:
    If you want to use a custom application icon, make sure you have an icon file (e.g., `app_icon.png` or `app_icon.ico`). Place this file in the root directory of the project before running the build command. If PyInstaller cannot find the specified icon file, it will use a default one.

### Building the Executable

1.  Navigate to the project's root directory in your terminal.
2.  Run the following PyInstaller command:

    ```bash
    pyinstaller --name DotcomSeekr \
                --onefile \
                --windowed \
                --icon="app_icon.png" \
                --add-data "config.json:." \
                --add-data "dotcomseekr-logo.png:." \
                dotcomseekr_gui.py
    ```

    *   `--name DotcomSeekr`: Sets the name of the executable and the build folders.
    *   `--onefile`: Packages everything into a single executable file.
    *   `--windowed`: Prevents a console window from appearing when the GUI application runs.
    *   `--icon="app_icon.png"`: Sets the application icon. Replace `app_icon.png` with your icon's filename if different (e.g., `app_icon.ico` for Windows). Ensure this file is in the root directory.
    *   `--add-data "config.json:."`: Includes the `config.json` file in the executable. The `:.` part means it will be available in the root of the bundled application.
    *   `--add-data "dotcomseekr-logo.png:."`: Includes the logo image.
    *   `dotcomseekr_gui.py`: The main script of your application.

    **Note for CustomTkinter users**: CustomTkinter applications can sometimes require additional PyInstaller flags if some UI elements don't appear correctly. If you encounter issues, you might need to explore options like `--collect-submodules customtkinter` or check the CustomTkinter documentation for specific PyInstaller guidance.

### Locating the Output

After PyInstaller finishes, you will find:
*   A `build` folder: Contains working files for PyInstaller.
*   A `dist` folder: Contains the distributable application. If you used `--onefile`, `DotcomSeekr.exe` (on Windows) or `DotcomSeekr` (on macOS/Linux) will be inside this folder.
*   A `.spec` file (`DotcomSeekr.spec`): This is a build script generated by PyInstaller. You can modify it for more complex build configurations.

The file to distribute to users is the executable found within the `dist` folder.

### Distributing the Application

1.  Take the executable file (e.g., `DotcomSeekr.exe` or `DotcomSeekr`) from the `dist` directory.
2.  You can distribute this file directly, or you can zip it up for easier download. For example, create a ZIP file named `DotcomSeekr_vX.Y.Z.zip` containing the executable.
3.  Users can then download and run this executable on their systems (provided their OS matches the one you built on, or you cross-compile).

It's highly recommended to test the generated executable on a clean system (e.g., a virtual machine) that does not have Python or your project's dependencies installed to ensure it works as expected.
