import json
import os
import platform
import subprocess
import sys

def create_config_file():
    """Creates a default config.json file with demo mode enabled."""
    config_data = {
        "registrars": [
            {"name": "Default Mock", "api_mock_url": "https://api.example.com/check?domain="},
            {"name": "Namecheap API", "api_mock_url": "LIVE"}
        ],
        "tlds_presets": ["com,net,org"],
        "num_domains_presets": [{"label": "10 (Max)", "value": 10}],
        "faqs": [{"question": "Default Q", "answer": "Default A"}],
        "user_preferences": {
            "default_tlds_preset": "com,net,org",
            "default_num_domains_limit": 10,
            "namecheap_api_key": "",
            "namecheap_api_username": "",
            "namecheap_client_ip": "",
            "namecheap_use_sandbox": False,
            "namecheap_affiliate_id": "",
            "demo_account": True
        }
    }
    with open("config.json", "w") as f:
        json.dump(config_data, f, indent=2)

def create_shortcut():
    """Creates a shortcut to run the application."""
    script_path = os.path.abspath("dotcomseekr_gui.py")
    system = platform.system()

    if system == "Windows":
        try:
            import winshell
            from win32com.client import Dispatch
        except ImportError:
            print("The 'winshell' and 'pywin32' packages are required on Windows to create shortcuts.")
            install = input("Would you like to install them now? (y/n): ")
            if install.lower() == 'y':
                subprocess.check_call([sys.executable, "-m", "pip", "install", "winshell", "pywin32"])
                import winshell
                from win32com.client import Dispatch
            else:
                print("Skipping shortcut creation.")
                return

        desktop = winshell.desktop()
        shortcut_path = os.path.join(desktop, "DotcomSeekr.lnk")
        target = sys.executable
        arguments = f'"{script_path}"'

        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = target
        shortcut.Arguments = arguments
        shortcut.WorkingDirectory = os.path.dirname(script_path)
        shortcut.IconLocation = target
        shortcut.save()

    elif system == "Darwin":  # macOS
        desktop = os.path.join(os.path.join(os.path.expanduser('~')), 'Desktop')
        shortcut_path = os.path.join(desktop, "DotcomSeekr.command")
        with open(shortcut_path, "w") as f:
            f.write(f'#!/bin/bash\n')
            f.write(f'cd "{os.path.dirname(script_path)}"\n')
            f.write(f'python3 "{script_path}"\n')
        os.chmod(shortcut_path, 0o755)

    elif system == "Linux":
        desktop = os.path.join(os.path.join(os.path.expanduser('~')), 'Desktop')
        shortcut_path = os.path.join(desktop, "DotcomSeekr.desktop")
        with open(shortcut_path, "w") as f:
            f.write(f'[Desktop Entry]\n')
            f.write(f'Version=1.0\n')
            f.write(f'Type=Application\n')
            f.write(f'Name=DotcomSeekr\n')
            f.write(f'Exec=python3 "{script_path}"\n')
            f.write(f'Path={os.path.dirname(script_path)}\n')
            f.write(f'Terminal=false\n')
        os.chmod(shortcut_path, 0o755)

def main():
    """Main function for the installer."""
    print("Welcome to the DotcomSeekr Installer!")
    print("This will create a default configuration file with demo mode enabled.")

    create_config_file()
    create_shortcut()

    print("\nConfiguration file and shortcut created successfully!")
    print("You can now run the application from the shortcut on your desktop.")

if __name__ == "__main__":
    main()
