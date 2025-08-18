import customtkinter
from config_utils import load_config
import logging

logger = logging.getLogger(__name__)

class HelpWindow(customtkinter.CTkToplevel):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        logger.debug("HelpWindow __init__ started")
        self.title("Help/FAQ")
        self.geometry("700x500")

        self.config_data, _ = load_config() # Adjusted to unpack tuple

        # Main container frame for content and close button
        main_frame = customtkinter.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Scrollable frame for FAQs
        scrollable_frame = customtkinter.CTkScrollableFrame(main_frame)
        scrollable_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # --- Basic Instructions Placeholder ---
        # You can add a CTkLabel or CTkTextbox here for basic instructions
        # For now, focusing on FAQs as per priority.
        instructions_label = customtkinter.CTkLabel(scrollable_frame, text="Basic Instructions: (To be added)",
                                                 font=customtkinter.CTkFont(weight="bold"))
        instructions_label.pack(pady=(5, 10), padx=10, anchor="w")


        # --- FAQs ---
        faqs = self.config_data.get("faqs", [])
        if not faqs:
            customtkinter.CTkLabel(scrollable_frame, text="No FAQs found in configuration.").pack(padx=10, pady=10)
        else:
            for faq_item in faqs:
                question = faq_item.get("question", "N/A")
                answer = faq_item.get("answer", "N/A")

                question_label = customtkinter.CTkLabel(scrollable_frame, text=f"Q: {question}",
                                                        font=customtkinter.CTkFont(weight="bold"),
                                                        wraplength=650, justify="left")
                question_label.pack(pady=(10, 2), padx=10, anchor="w")

                answer_label = customtkinter.CTkLabel(scrollable_frame, text=f"A: {answer}",
                                                      wraplength=650, justify="left")
                answer_label.pack(pady=(0, 10), padx=10, anchor="w")

                # Separator (optional)
                # customtkinter.CTkFrame(scrollable_frame, height=1, fg_color="gray50").pack(fill="x", padx=10, pady=5)
        logger.debug("HelpWindow: FAQs displayed (if any)")


        # --- Close Button ---
        close_button_frame = customtkinter.CTkFrame(main_frame, fg_color="transparent") # Part of main_frame to be below scrollable
        close_button_frame.pack(side="bottom", fill="x", pady=(5,0), padx=5)

        close_button = customtkinter.CTkButton(close_button_frame, text="Close", command=self.destroy)
        close_button.pack(pady=5, padx=10, anchor="e") # Anchor to the right (east)
        logger.debug("HelpWindow: Close button created")
        logger.debug("HelpWindow __init__ finished successfully")


if __name__ == '__main__':
    # This is for testing the HelpWindow independently
    # It requires a config.json file with "faqs" in the same directory or proper path handling

    # Create a dummy config.json for testing if it doesn't exist
    import os
    import json
    if not os.path.exists("config.json"):
        logger.debug("Creating dummy config.json for HelpWindow test...")
        dummy_config = {
            "faqs": [
                {"question": "What is this application for?", "answer": "This application helps you check the availability of domain names based on keywords, TLDs, and suffixes."},
                {"question": "How do I start a domain check?", "answer": "Enter your keywords, select TLDs, optionally add suffixes, and click 'Start Checking'."},
                {"question": "Can I save my settings?", "answer": "Yes, click the 'Settings' button to configure presets and default preferences. Then click 'Save Settings'."}
            ]
        }
        with open("config.json", "w") as f:
            json.dump(dummy_config, f, indent=2)

    app_test = customtkinter.CTk()
    app_test.title("Help Window Test Parent")
    app_test.geometry("300x200")

    def open_help():
        help_win = HelpWindow(app_test)
        help_win.grab_set()

    btn = customtkinter.CTkButton(app_test, text="Open Help", command=open_help)
    btn.pack(pady=20)

    app_test.mainloop()

    # Clean up dummy config if created
    # if os.path.exists("config.json") and "dummy_config" in locals():
    #     os.remove("config.json")
    #     print("Dummy config.json removed.")
