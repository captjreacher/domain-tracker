import os
import subprocess
import sys

def install_dependencies():
    """Installs the required dependencies using pip."""
    print("Installing required dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("Dependencies installed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        print("Please try installing the dependencies manually by running: pip install -r requirements.txt")
        sys.exit(1)

def main():
    """Main function for the application."""
    install_dependencies()

    print("\nStarting DotcomSeekr...")
    subprocess.call([sys.executable, "dotcomseekr_gui.py"])

if __name__ == "__main__":
    main()
