import tkinter as tk
from tkinter import ttk
import sys
import os

# Add parent directory to path to import config
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

def style_treeview():
    """
    Apply modern dark mode styling to ttk.Treeview to match CustomTkinter.
    """
    style = ttk.Style()
    
    # Use a modern theme as a base
    style.theme_use("default")
    
    # Configure colors
    bg_color = config.COLOR_SURFACE
    fg_color = config.COLOR_TEXT
    selected_bg = config.COLOR_PRIMARY
    selected_fg = config.COLOR_TEXT
    heading_bg = "#333333"
    
    # Configure Treeview
    style.configure("Treeview",
                    background=bg_color,
                    foreground=fg_color,
                    fieldbackground=bg_color,
                    borderwidth=0,
                    rowheight=35,
                    font=config.FONT_BODY)
    
    # Remove borders
    style.layout("Treeview", [('Treeview.treearea', {'sticky': 'nswe'})])
    
    # Configure Selected Row
    style.map("Treeview",
              background=[('selected', selected_bg)],
              foreground=[('selected', selected_fg)])
    
    # Configure Treeview Heading
    style.configure("Treeview.Heading",
                    background=heading_bg,
                    foreground=fg_color,
                    relief="flat",
                    font=config.FONT_BODY_BOLD,
                    borderwidth=0,
                    padding=(10, 10))
                    
    style.map("Treeview.Heading",
              background=[('active', "#444444")]) # slightly lighter on hover
              
    return style

def apply_striped_rows(tree):
    """
    Apply striped row tags to a Treeview widget.
    Needs to be called after data insertion.
    """
    tree.tag_configure('evenrow', background=config.COLOR_SURFACE)
    tree.tag_configure('oddrow', background="#232323") # Slightly darker
