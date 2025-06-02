# DotcomTrace

A desktop application to check domain name availability with various TLDs and suffixes. Features include customizable searches, settings management, and optional email notifications.

## Features

*   Domain variation checks (TLDs and suffixes)
*   Customizable TLDs and suffixes input
*   Limit on the maximum number of available domains to find per keyword
*   Domain registrar API selection (currently mock implementations)
*   Optional email notifications for search results (requires user's email password)
*   Configuration persistence via `config.json` for settings like TLD presets, registrar list, and user preferences.
*   (Planned: FAQ section, in-app settings panel)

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
    ```
    (Other libraries used like `smtplib`, `json`, `threading`, `queue`, `time`, `random`, `os` are part of the Python standard library.)

## Running the Application

1.  Navigate to the project directory in your terminal:
    ```bash
    cd path/to/dotcomtrace_project_directory
    ```
2.  Run the application using:
    ```bash
    python domain_checker_gui.py
    ```

## Configuration

The application uses a `config.json` file located in the root project directory to store various settings, including:
*   Mock registrar API endpoints
*   Presets for TLD lists
*   Presets for "Number of Domains to Return"
*   (Planned) FAQ content
*   User preferences (e.g., default TLDs, default result limits)

You can modify this file directly (with caution) or use the in-app settings panel (when implemented) to manage configurations. If `config.json` is not found or is corrupted, the application will attempt to create a new one with default values.

## Main Files

*   `domain_checker_gui.py`: The main graphical user interface (GUI) application script, built with CustomTkinter.
*   `backend_logic.py`: Contains the core logic for generating domain variations, checking their availability (currently via mock APIs), and sending email notifications.
*   `config.json`: Stores application settings, presets, and user preferences.
*   `config_utils.py`: Provides helper functions for loading and saving the `config.json` file.
*   `.gitignore`: Specifies intentionally untracked files that Git should ignore.

(Note: `email_sender.py` was an earlier script whose relevant functions have been integrated into `backend_logic.py` or are no longer primary to the application's direct execution.)
