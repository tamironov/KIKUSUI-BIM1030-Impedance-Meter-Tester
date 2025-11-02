import os
from tkinter import messagebox

# -------------------- VISA --------------------
VISA_ADDRESS = "USB0::0x0B3E::0x1056::DZ001803::INSTR"
MAX_VOLTAGE = 100.0
MAX_IMPEDANCE = 1000.0
MEASURE_INTERVAL = 1000  # ms
TEST_DURATION = 2000     # ms per measurement
PROGRESS_STEPS = 40      # Progress bar steps

# -------------------- Configuration Paths --------------------
CONFIG_PATH_BASE = r"C:\Program Files (x86)\KIKUSUI BIM1030"
CONFIG_FOLDER = os.path.join(CONFIG_PATH_BASE, "Configuration")
RESULTS_FOLDER = os.path.join(CONFIG_PATH_BASE, "Results")
CONFIG_FILE = os.path.join(CONFIG_FOLDER, "limits_config.json")

# Ensure folders exist
for folder in [CONFIG_FOLDER, RESULTS_FOLDER]:
    if not os.path.exists(folder):
        try:
            os.makedirs(folder)
        except PermissionError:
            messagebox.showerror("Permission Error",
                                 f"Cannot create folder:\n{folder}\nRun as administrator.")

# -------------------- Colors --------------------
PRIMARY_BLUE = "#007ACC"
ACCENT_GREEN = "#28A745"
WARNING_ORANGE = "#FFA600"
BUTTONC = "#5A5A5A"
DANGER_RED = "#DC3545"
NEUTRAL_GRAY = "#D9D9D9"
TEXT_COLOR = "#333333"
