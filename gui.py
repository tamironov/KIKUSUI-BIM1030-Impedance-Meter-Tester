import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, simpledialog
from tkcalendar import Calendar
import time
import datetime
import os
import json

from constants import *
from config_manager import load_config, save_config
from instrument import InstrumentHandler


class BIM1030GUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("KIKUSUI BIM1030 Tester - Capacitor")
        self.geometry("800x650")
        self.minsize(700, 550)

        # --- Appearance ---
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # --- Instrument / State ---
        self.instrument_handler = InstrumentHandler(VISA_ADDRESS)
        self.instrument = None
        self.continuous_measure = False
        self.measure_in_progress = False
        self.last_voltage = None
        self.last_impedance = None
        self.device_connected_threshold = 0.01

        # --- Config Data ---
        self.test_limits = load_config()
        self.current_test = list(self.test_limits.keys())[0] if self.test_limits else None

        self.current_vmin = 0.0
        self.current_vmax = 0.0
        self.current_impmin = 0.0
        self.current_impmax = 0.0

        # --- GUI Setup ---
        self.create_menu()
        self.create_widgets()
        self.update_test_dropdown()

    # ==========================================================
    #                      MENU / HELP
    # ==========================================================
    def create_menu(self):
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        config_menu = tk.Menu(menubar, tearoff=0)
        config_menu.add_command(label="Add New Test", command=self.add_new_test)
        config_menu.add_command(label="View All Tests", command=self.view_configurations)
        menubar.add_cascade(label="Config", menu=config_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Instructions", command=self.show_help)
        menubar.add_cascade(label="Help", menu=help_menu)

    def show_help(self):
        help_text = (
            "KIKUSUI BIM1030 Tester Help\n\n"
            "1. Connect the instrument.\n"
            "2. Select the 'Test Type'.\n"
            "3. Scan or enter the 'Barcode'.\n"
            "4. Select the 'Fabrication Date'.\n"
            "5. Click 'Start Test'.\n"
            "6. Results (PASS/FAIL) are displayed and logged."
        )
        messagebox.showinfo("Help", help_text)

    def view_configurations(self):
        try:
            with open(CONFIG_FILE, "r") as f:
                config_data = json.load(f)
            config_text = json.dumps(config_data, indent=4)
        except Exception as e:
            config_text = f"Could not load config file:\n{e}"

        view_window = ctk.CTkToplevel(self)
        view_window.title("All Test Configurations")
        view_window.geometry("500x400")

        textbox = ctk.CTkTextbox(view_window, wrap="word", text_color=TEXT_COLOR)
        textbox.pack(fill="both", expand=True, padx=10, pady=10)
        textbox.insert("1.0", config_text)
        textbox.configure(state="disabled")

    # ==========================================================
    #                      WIDGETS
    # ==========================================================
    def create_widgets(self):
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.title_label = ctk.CTkLabel(
            self,
            text="KIKUSUI BIM1030 Measurement",
            font=("Arial", 24, "bold"),
            text_color=PRIMARY_BLUE,
        )
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10))

        # --- LEFT PANEL ---
        self.left_frame = ctk.CTkFrame(self)
        self.left_frame.grid(row=1, column=0, padx=(20, 10), pady=10, sticky="nsew")
        self.left_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.left_frame,
            text="Controls",
            font=("Arial", 16, "bold"),
            text_color=TEXT_COLOR,
        ).grid(row=0, column=0, padx=15, pady=(15, 10))

        self.connect_btn = ctk.CTkButton(
            self.left_frame, text="Connect", command=self.connect_instrument, height=40
        )
        self.connect_btn.grid(row=1, column=0, sticky="ew", padx=15, pady=10)

        self.test_select_label = ctk.CTkLabel(
            self.left_frame, text="Select Test Type:", anchor="w", text_color=TEXT_COLOR
        )
        self.test_select_label.grid(row=2, column=0, sticky="ew", padx=15, pady=(10, 5))

        self.test_dropdown = ctk.CTkOptionMenu(
            self.left_frame, values=["-"], command=self.change_test, height=40
        )
        self.test_dropdown.grid(row=3, column=0, sticky="ew", padx=15, pady=5)

        self.barcode_label = ctk.CTkLabel(
            self.left_frame, text="Barcode:", anchor="w", text_color=TEXT_COLOR
        )
        self.barcode_label.grid(row=4, column=0, sticky="ew", padx=15, pady=(10, 5))

        self.barcode_entry = ctk.CTkEntry(
            self.left_frame, placeholder_text="Scan or type barcode...", height=40
        )
        self.barcode_entry.grid(row=5, column=0, sticky="ew", padx=15, pady=5)
        self.barcode_entry.bind("<Return>", self.on_barcode_enter)

        self.fab_date_label = ctk.CTkLabel(
            self.left_frame, text="Fabrication Date:", anchor="w", text_color=TEXT_COLOR
        )
        self.fab_date_label.grid(row=6, column=0, sticky="ew", padx=15, pady=(10, 5))

        self.fab_date_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        self.fab_date_frame.grid(row=7, column=0, sticky="ew", padx=15, pady=5)
        self.fab_date_frame.grid_columnconfigure(0, weight=1)

        self.fabrication_date_entry = ctk.CTkEntry(
            self.fab_date_frame, placeholder_text="YYYY-MM-DD", height=40
        )
        self.fabrication_date_entry.grid(row=0, column=0, sticky="ew")

        self.calendar_button = ctk.CTkButton(
            self.fab_date_frame,
            text="🗓️",
            command=self.open_calendar,
            width=40,
            height=40,
            fg_color=PRIMARY_BLUE,
        )
        self.calendar_button.grid(row=0, column=1, padx=(5, 0))

        self.test_btn = ctk.CTkButton(
            self.left_frame,
            text="Start Test",
            command=self.toggle_continuous_measure,
            state="disabled",
            height=40,
            fg_color=PRIMARY_BLUE,
        )
        self.test_btn.grid(row=8, column=0, sticky="ew", padx=15, pady=20)

        # --- RIGHT PANEL ---
        self.right_frame = ctk.CTkFrame(self, fg_color="#F0F0F0")
        self.right_frame.grid(row=1, column=1, padx=(10, 20), pady=10, sticky="nsew")
        self.right_frame.grid_columnconfigure(0, weight=1)
        self.right_frame.grid_rowconfigure((1, 3), weight=1)

        self.volt_title_label = ctk.CTkLabel(
            self.right_frame, text="Voltage (V)", font=("Arial", 16, "bold"), text_color=TEXT_COLOR
        )
        self.volt_title_label.grid(row=0, column=0, padx=10, pady=(15, 0))

        self.voltage_label = ctk.CTkLabel(
            self.right_frame, text="---", font=("Arial", 48, "bold"), text_color=TEXT_COLOR
        )
        self.voltage_label.grid(row=1, column=0, padx=10, pady=0, sticky="nsew")

        self.imp_title_label = ctk.CTkLabel(
            self.right_frame, text="Impedance (Ω)", font=("Arial", 16, "bold"), text_color=TEXT_COLOR
        )
        self.imp_title_label.grid(row=2, column=0, padx=10, pady=(10, 0))

        self.impedance_label = ctk.CTkLabel(
            self.right_frame, text="---", font=("Arial", 48, "bold"), text_color=TEXT_COLOR
        )
        self.impedance_label.grid(row=3, column=0, padx=10, pady=0, sticky="nsew")

        self.separator = ctk.CTkFrame(self.right_frame, height=2, fg_color=NEUTRAL_GRAY)
        self.separator.grid(row=4, column=0, sticky="ew", padx=10, pady=15)

        ctk.CTkLabel(self.right_frame, text="Voltage Limits", font=("Arial", 16, "bold"), text_color=TEXT_COLOR).grid(row=5, column=0)
        self.volt_range_label = ctk.CTkLabel(self.right_frame, text="---", font=("Arial", 22), text_color=PRIMARY_BLUE)
        self.volt_range_label.grid(row=6, column=0, pady=(0, 10))

        ctk.CTkLabel(self.right_frame, text="Impedance Limits", font=("Arial", 16, "bold"), text_color=TEXT_COLOR).grid(row=7, column=0)
        self.imp_range_label = ctk.CTkLabel(self.right_frame, text="---", font=("Arial", 22), text_color=PRIMARY_BLUE)
        self.imp_range_label.grid(row=8, column=0, pady=(0, 15))

        # --- Bottom Status ---
        self.progress_bar = ctk.CTkProgressBar(self, height=10)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="ew")

        self.status_label = ctk.CTkLabel(
            self,
            text="Status: Waiting for measurement",
            font=("Arial", 32, "bold"),
            text_color="gray",
        )
        self.status_label.grid(row=3, column=0, columnspan=2, padx=20, pady=(10, 20), sticky="ew")

        if self.current_test:
            self.load_test_limits(self.current_test)

    # ==========================================================
    #                  BARCODE / CALENDAR
    # ==========================================================
    def on_barcode_enter(self, event=None):
        self.fabrication_date_entry.focus_set()
        return "break"

    def open_calendar(self):
        self.cal_window = ctk.CTkToplevel(self)
        self.cal_window.title("Select Date")
        self.cal_window.transient(self)
        self.cal_window.grab_set()

        try:
            current_date = datetime.datetime.strptime(self.fabrication_date_entry.get(), "%Y-%m-%d")
        except ValueError:
            current_date = datetime.datetime.now()

        self.cal = Calendar(
            self.cal_window,
            selectmode="day",
            year=current_date.year,
            month=current_date.month,
            day=current_date.day,
            date_pattern="yyyy-mm-dd",
        )
        self.cal.pack(pady=10, padx=10)

        ok_button = ctk.CTkButton(self.cal_window, text="OK", command=self.set_date)
        ok_button.pack(pady=5)

    def set_date(self):
        selected_date = self.cal.get_date()
        self.fabrication_date_entry.delete(0, "end")
        self.fabrication_date_entry.insert(0, selected_date)
        self.cal_window.destroy()

    # ==========================================================
    #                   CONFIG MANAGEMENT
    # ==========================================================
    def add_new_test(self):
        name = simpledialog.askstring("New Test", "Enter a name for the new test:", parent=self)
        if not name:
            return
        if name in self.test_limits:
            messagebox.showerror("Error", "A test with this name already exists.")
            return

        def get_float(title, prompt):
            while True:
                val_str = simpledialog.askstring(title, prompt, parent=self)
                if val_str is None:
                    return None
                try:
                    return float(val_str)
                except ValueError:
                    messagebox.showerror("Input Error", "Please enter a valid number.", parent=self)

        v_min = get_float("New Test", f"Enter Voltage Min (V) for {name}:")
        if v_min is None: return
        v_max = get_float("New Test", f"Enter Voltage Max (V) for {name}:")
        if v_max is None: return
        imp_min = get_float("New Test", f"Enter Impedance Min (Ω) for {name}:")
        if imp_min is None: return
        imp_max = get_float("New Test", f"Enter Impedance Max (Ω) for {name}:")
        if imp_max is None: return

        if v_min >= v_max or imp_min >= imp_max:
            messagebox.showerror("Input Error", "Min value must be less than Max value.")
            return

        self.test_limits[name] = {
            "volt_min": v_min, "volt_max": v_max,
            "imp_min": imp_min, "imp_max": imp_max
        }

        save_config(self.test_limits)
        self.update_test_dropdown()
        self.test_dropdown.set(name)
        self.change_test(name)

    def update_test_dropdown(self):
        test_names = list(self.test_limits.keys())
        if test_names:
            self.test_dropdown.configure(values=test_names, state="normal")
            self.current_test = self.current_test or test_names[0]
            self.test_dropdown.set(self.current_test)
            self.change_test(self.current_test)
        else:
            self.test_dropdown.configure(values=["No tests found"], state="disabled")
            self.test_dropdown.set("No tests found")
            self.current_test = None
            self.load_test_limits(None)

    def change_test(self, value):
        self.current_test = value
        self.load_test_limits(value)

    def load_test_limits(self, test_name):
        if not test_name:
            self.volt_range_label.configure(text="---")
            self.imp_range_label.configure(text="---")
            return

        limits = self.test_limits.get(test_name, {})
        self.current_vmin = limits.get("volt_min", 0.0)
        self.current_vmax = limits.get("volt_max", 0.0)
        self.current_impmin = limits.get("imp_min", 0.0)
        self.current_impmax = limits.get("imp_max", 0.0)

        self.volt_range_label.configure(text=f"{self.current_vmin} - {self.current_vmax} V")
        self.imp_range_label.configure(text=f"{self.current_impmin} - {self.current_impmax} Ω")

    # ==========================================================
    #                   INSTRUMENT LOGIC
    # ==========================================================
    def connect_instrument(self):
        try:
            idn = self.instrument_handler.connect()
            messagebox.showinfo("Connection", f"Connected to: {idn}")
            self.instrument = self.instrument_handler.instrument
            self.test_btn.configure(state="normal")
            self.connect_btn.configure(text="Connected", state="disabled", fg_color=ACCENT_GREEN)
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect:\n{e}")

    def toggle_continuous_measure(self):
        if not self.current_test:
            messagebox.showwarning("No Test", "Please select a test type before starting.")
            return
        if not self.fabrication_date_entry.get():
            messagebox.showwarning("Missing Data", "Please enter a Fabrication Date before starting.")
            return

        self.continuous_measure = not self.continuous_measure
        if self.continuous_measure:
            self.test_btn.configure(text="Stop Test", fg_color=BUTTONC)
            self.test_dropdown.configure(state="disabled")
            self.barcode_entry.configure(state="disabled")
            self.fabrication_date_entry.configure(state="disabled")
            self.calendar_button.configure(state="disabled")
            self.after(100, self.continuous_test_loop)
        else:
            self.test_btn.configure(text="Start Test", fg_color=PRIMARY_BLUE)
            self.test_dropdown.configure(state="normal")
            self.barcode_entry.configure(state="normal")
            self.fabrication_date_entry.configure(state="normal")
            self.calendar_button.configure(state="normal")

    def continuous_test_loop(self):
        if not self.continuous_measure:
            return
        try:
            voltage, impedance = self.instrument_handler.fetch_measurement()

            if voltage > MAX_VOLTAGE or impedance > MAX_IMPEDANCE:
                raise ValueError("Measurement not detected")

            new_device = (
                self.last_voltage is None
                or abs(voltage - self.last_voltage) > self.device_connected_threshold
                or abs(impedance - self.last_impedance) > self.device_connected_threshold
            )

            if new_device and not self.measure_in_progress:
                self.measure_in_progress = True
                self.progress_bar.set(0)
                self.status_label.configure(text="Status: Testing...", text_color=WARNING_ORANGE)
                step_delay = TEST_DURATION / PROGRESS_STEPS

                def update_progress(i=0):
                    if not self.continuous_measure:
                        self.measure_in_progress = False
                        return
                    if i > PROGRESS_STEPS:
                        self.voltage_label.configure(text=f"{voltage:.4f}")
                        self.impedance_label.configure(text=f"{impedance:.4f}")

                        if (self.current_vmin <= voltage <= self.current_vmax and
                                self.current_impmin <= impedance <= self.current_impmax):
                            status_text = "PASS"
                            self.status_label.configure(text="Status: PASS", text_color=ACCENT_GREEN)
                        else:
                            status_text = "FAIL"
                            self.status_label.configure(text="Status: FAIL", text_color=DANGER_RED)

                        self.log_result(voltage, impedance, status_text)
                        self.last_voltage, self.last_impedance = voltage, impedance
                        self.measure_in_progress = False
                        self.barcode_entry.delete(0, "end")
                        return

                    self.progress_bar.set(i / PROGRESS_STEPS)
                    self.after(int(step_delay * 1000), update_progress, i + 1)

                update_progress()
            else:
                self.status_label.configure(
                    text="Status: Waiting for measurement",
                    text_color="gray"
                )

        except Exception:
            self.voltage_label.configure(text="---")
            self.impedance_label.configure(text="---")
            self.status_label.configure(
                text="Status: Waiting for measurement", text_color="gray"
            )

        self.after(MEASURE_INTERVAL, self.continuous_test_loop)

    # ==========================================================
    #                     LOGGING
    # ==========================================================
    def log_result(self, voltage, impedance, status):
        log_file = os.path.join(os.getcwd(), "measurement_log.csv")
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        barcode = self.barcode_entry.get()
        test_type = self.current_test or "-"
        fabrication_date = self.fabrication_date_entry.get()

        header = "Timestamp,Test Type,Barcode,Fabrication Date,Voltage (V),Impedance (Ω),Status\n"
        log_line = f"{timestamp},{test_type},{barcode},{fabrication_date},{voltage:.4f},{impedance:.4f},{status}\n"

        new_file = not os.path.exists(log_file)
        with open(log_file, "a") as f:
            if new_file:
                f.write(header)
            f.write(log_line)


if __name__ == "__main__":
    app = BIM1030GUI()
    app.mainloop()
