"""
config.py - Central hardware pinout, calibration constants, and tariff settings.

All tunable parameters for the IECE Smart Room Monitor live here so hardware
pins, thresholds, and rates are defined in exactly one place. Optional Wi-Fi
station credentials live separately in secrets.py.
"""
from micropython import const

# ---- Doorway IR Sensors & Alert Timing ------------------------------
OUTSIDE_IR_PIN = const(14)            # Outside doorway IR beam (active-low)
INSIDE_IR_PIN = const(15)             # Inside doorway IR beam (active-low)
CROSSING_WINDOW_MS = const(600)       # Max delay between beams for one crossing
BEAM_CLEAR_MS = const(100)            # Continuous clear time before re-arming
DOOR_ACTIVE_POLL_MS = const(10)       # Poll interval only while a crossing is active
EMPTY_ALERT_DELAY_MS = const(30000)   # Alert after 30 s empty with load ON
ALERT_CURRENT_MA = 1.5                # Minimum current treated as an active load

# ---- Low-Side DC Sense Resistor ADC ---------------------------------
ADC_PIN = const(26)                   # GP26 / ADC0 (physical pin 31)
SENSE_RESISTOR_OHMS = 100.0           # Match your actual breadboard shunt (e.g. 100.0, 10.0, or 1.0)
ADC_VOLTS_PER_COUNT = 3.3 / 65535
SAMPLES_PER_BURST = const(32)         # Averaged ADC reads per burst
BURSTS_PER_READING = const(5)         # Median of bursts rejects Wi-Fi TX spikes
CALIBRATION_SAMPLES = const(200)      # Filtered zero-current samples at boot
CALIBRATION_PERIOD_MS = const(15)     # 200 x 15 ms = 3.0 s startup calibration
CALIBRATION_NOISE_MARGIN = const(60)  # Headroom above 98th-percentile idle noise
MIN_ZERO_THRESHOLD = const(100)       # Floor (~5 mV) clamped to 0.00 mA
CURRENT_SAMPLE_PERIOD_MS = const(1000)

# ---- Editable Load Lookup Dictionary: {label: (min_mA, max_mA)} -----
LOAD_RANGES = {
    "All Off":                  (0.0,   1.5),
    "1 Green LED":              (1.5,   4.0),
    "2 Green LEDs":             (4.0,   6.5),
    "3 Green LEDs":             (6.5,  12.0),
    "DC Motor":                 (32.0, 43.5),
    "DC Motor + 1 Green LED":   (43.5, 45.8),
    "DC Motor + 2 Green LEDs":  (45.8, 48.2),
    "DC Motor + 3 Green LEDs":  (48.2, 60.0),
}

# ---- Energy Integration & 7-Day Persistence -------------------------
SUPPLY_VOLTAGE_V = 10.0               # DC supply rail powering the load (V)
TARIFF_PER_KWH = 50.0                 # Electricity rate per kWh
CURRENCY_SYMBOL = "Rs."
WEEKLY_LOG_FILE = "weekly_log.json"
WEEKLY_SAVE_INTERVAL_MS = const(60000)
MAX_WEEKLY_DAYS = const(7)
EFFICIENCY_GRADES = ((95, "A+"), (85, "A"), (70, "B"), (50, "C"), (0, "D"))

# ---- Web Server & Telemetry History ---------------------------------
WEB_ENABLED = True
WEB_PORT = const(80)
HISTORY_CAPACITY = const(300)         # Rolling 5-minute window on Pico (browser keeps full session)
MAX_ALERTS = const(10)