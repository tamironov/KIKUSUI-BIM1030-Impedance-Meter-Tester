import json
import os
from tkinter import messagebox
from constants import CONFIG_FILE

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            messagebox.showerror("Config Error", f"Failed to load {CONFIG_FILE}:\n{e}")
    return {}

def save_config(config_data):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config_data, f, indent=4)
        messagebox.showinfo("Config Saved", f"Configuration saved to {CONFIG_FILE}")
    except PermissionError:
        messagebox.showerror("Permission Error",
                             f"Cannot save configuration to:\n{CONFIG_FILE}\nRun as administrator.")
    except Exception as e:
        messagebox.showerror("Save Error", f"Failed to save {CONFIG_FILE}:\n{e}")
