import customtkinter as ctk

class CustomButton(ctk.CTkButton):
    def __init__(self, master, text, command=None, width=120, height=40, fg_color="#3A7EBF", **kwargs):
        super().__init__(
            master=master,
            text=text,
            command=command,
            width=width,
            height=height,
            fg_color=fg_color,
            font=("Arial", 14, "bold"),
            **kwargs
        )
