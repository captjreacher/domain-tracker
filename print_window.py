import customtkinter
import datetime

class PrintWindow(customtkinter.CTkToplevel):
    def __init__(self, master, results_data):
        super().__init__(master)
        self.title("Print Report")
        self.geometry("400x300")
        self.transient(master)
        self.grab_set()

        self.results_data = results_data

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.title_label = customtkinter.CTkLabel(self, text="Print Report Options", font=customtkinter.CTkFont(size=16, weight="bold"))
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.checkbox_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.checkbox_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        self.print_unavailable_var = customtkinter.IntVar(value=0)
        self.print_unavailable_checkbox = customtkinter.CTkCheckBox(self.checkbox_frame, text="Include unavailable domains", variable=self.print_unavailable_var)
        self.print_unavailable_checkbox.pack(pady=5)

        self.print_button = customtkinter.CTkButton(self, text="Generate and Print", command=self.generate_and_print_report)
        self.print_button.grid(row=2, column=0, padx=20, pady=(10, 20))

    def generate_and_print_report(self):
        include_unavailable = self.print_unavailable_var.get() == 1
        report_content = self.generate_report_content(include_unavailable)

        # In a real application, you would send this to a printer.
        # For this example, we'll print to the console and save to a file.
        print(report_content)

        try:
            with open("domain_report.txt", "w") as f:
                f.write(report_content)
            print("\nReport saved to domain_report.txt")
        except Exception as e:
            print(f"Error saving report: {e}")

        self.destroy()

    def generate_report_content(self, include_unavailable):
        # Header
        title = "Domain Availability Report"
        date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report_header = f"{title}\nGenerated on: {date}\n\n"

        # Body
        report_body = ""
        for result in self.results_data:
            domain, available, status, search_url, buy_url = result
            if available:
                report_body += f"Domain: {domain}\n"
                report_body += f"  Status: {status}\n"
                report_body += f"  Search Link: {search_url}\n"
                report_body += f"  Buy Now Link: {buy_url}\n\n"
            elif include_unavailable:
                report_body += f"Domain: {domain}\n"
                report_body += f"  Status: {status}\n\n"

        return report_header + report_body
