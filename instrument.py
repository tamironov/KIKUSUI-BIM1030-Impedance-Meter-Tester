import pyvisa
import time

class InstrumentHandler:
    def __init__(self, visa_address):
        self.rm = pyvisa.ResourceManager()
        self.instrument = None
        self.visa_address = visa_address

    def connect(self):
        self.instrument = self.rm.open_resource(self.visa_address)
        idn = self.instrument.query("*IDN?").strip()
        return idn

    def fetch_measurement(self):
        """Fetch impedance and voltage reading from the device"""
        self.instrument.write("*CLS")
        self.instrument.write("INIT")
        time.sleep(0.2)
        response = self.instrument.query("FETCH?").strip()
        imp_str, volt_str = response.split(",")
        return float(volt_str), float(imp_str)
