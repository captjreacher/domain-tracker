import customtkinter as ctk
from tkinter import simpledialog, messagebox
import datetime
import logging

logger = logging.getLogger(__name__)

class PrintWindow(ctk.CTkToplevel):
    def __init__(self, master, data_to_print):
        super().__init__(master)
        self.title("Print Preview")
        self.geometry("600x700")
        self.data = data_to_print
        self.transient(master)
        self.grab_set()

        self.header_frame = ctk.CTkFrame(self)
        self.header_frame.pack(fill="x", padx=10, pady=5)

        self.title_label = ctk.CTkLabel(self.header_frame, text="Print Results", font=ctk.CTkFont(size=16, weight="bold"))
        self.title_label.pack(side="left")

        self.print_button_header = ctk.CTkButton(self.header_frame, text="Download Now", command=self.print_content)
        self.print_button_header.pack(side="right")

        self.text_area = ctk.CTkTextbox(self, wrap="word", font=("Courier", 10))
        self.text_area.pack(expand=True, fill="both", padx=10, pady=10)

        self.format_and_display_data()

    def format_and_display_data(self):
        report_title = "Domain Search Results"
        report_date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Header
        content = f"{report_title}\n"
        content += f"Report generated on: {report_date}\n"
        content += "=" * 60 + "\n\n"

        # Column headers
        content += f"{'Domain':<40}{'Status':<20}\n"
        content += "-" * 60 + "\n"

        # Data
        for item in self.data:
            domain, is_available, status, _, _ = item
            availability = "Available" if is_available else "Taken"
            content += f"{domain:<40}{availability:<20}\n"

        self.text_area.insert("1.0", content)
        self.text_area.configure(state="disabled")

    def print_content(self):
        from tkinter import filedialog
        import os
        import webbrowser

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="domain_report.txt",
            title="Save Report As"
        )

        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(self.text_area.get("1.0", "end-1c"))

                # Ask the user if they want to open the file
                if messagebox.askyesno("Success", f"Report saved to {file_path}\n\nDo you want to open it?", parent=self):
                    # Try to open the file with the default application
                    try:
                        os.startfile(file_path) # For Windows
                    except AttributeError:
                        # For macOS and Linux
                        webbrowser.open(f"file://{os.path.abspath(file_path)}")

            except Exception as e:
                messagebox.showerror("Error", f"Could not save file: {e}", parent=self)

        self.destroy()
