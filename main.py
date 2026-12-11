
# =====================================================
# SUNPULSE - SOLAR PV MONITORING SYSTEM
# Raspberry Pi Pico W | MicroPython
# =====================================================

from machine import Pin, SoftI2C
import time
import network
import ssd1306
import onewire
import ds18x20
import json

try:
    import urequests
except ImportError:
    urequests = None


# =====================================================
# 1. WIFI AND TELEGRAM CONFIGURATION
# =====================================================

WIFI_SSID = "YOUR_HOTSPOT_NAME"
WIFI_PASSWORD = "YOUR_HOTSPOT_PASSWORD"

# Leave blank to disable Telegram notifications
BOT_TOKEN = "PASTE_NEW_BOT_TOKEN_HERE"
CHAT_ID = "YOUR_CHAT_ID"

TELEGRAM_ENABLED = (
    BOT_TOKEN != "PASTE_NEW_BOT_TOKEN_HERE"
    and CHAT_ID != "YOUR_CHAT_ID"
    and urequests is not None
)

TELEGRAM_URL = (
    "https://api.telegram.org/bot"
    + BOT_TOKEN
    + "/sendMessage"
)


# =====================================================
# 2. SENSOR CONFIGURATION
# =====================================================

INA_ADDR = 0x40
BH1750_ADDR = 0x23
OLED_ADDR = 0x3C

LOAD_RESISTANCE = 220.0  # External load resistor in ohms

# Calibration offset: initially zero
VOLTAGE_OFFSET = 0.0

# Shared I2C bus
i2c = SoftI2C(
    scl=Pin(5),
    sda=Pin(4),
    freq=10000
)

# OLED
oled = None

# LEDs and buzzer
green_led = Pin(14, Pin.OUT)
red_led = Pin(15, Pin.OUT)
buzzer = Pin(17, Pin.OUT)

green_led.off()
red_led.off()
buzzer.off()

# DS18B20
ds_sensor = ds18x20.DS18X20(
    onewire.OneWire(Pin(16))
)

roms = []


# =====================================================
# 3. THRESHOLD CONFIGURATION
# =====================================================

NIGHT_LUX = 10
LOW_LIGHT_LUX = 100

DISCONNECT_VOLTAGE = 0.90  # Panel voltage below 0.90 V means disconnected
LOW_PERFORMANCE_VOLTAGE = 1.50  # Panel voltage below 1.50 V means low performance

HIGH_TEMP = 50
CRITICAL_TEMP = 60

# Telegram intervals
TELEGRAM_RETRY_INTERVAL = 30
TELEGRAM_UPDATE_INTERVAL = 60
WIFI_RETRY_INTERVAL = 10  # Retry hotspot connection every 10 seconds

last_wifi_attempt = None
wifi_was_connected = False
startup_notification_sent = False
previous_status = None
last_telegram_attempt = None
last_periodic_notification = time.ticks_ms()


# =====================================================
# 4. WIFI CONNECTION
# =====================================================

wlan = network.WLAN(network.STA_IF)


def connect_wifi():
    """
    Start a Wi-Fi connection attempt without waiting.
    The monitoring loop continues even if the hotspot is unavailable.
    """
    global last_wifi_attempt

    wlan.active(True)

    if wlan.isconnected():
        return True

    if (not WIFI_SSID or
            WIFI_SSID == "YOUR_HOTSPOT_NAME" or
            WIFI_PASSWORD == "YOUR_HOTSPOT_PASSWORD"):
        return False

    now = time.ticks_ms()

    if last_wifi_attempt is not None:
        elapsed = time.ticks_diff(now, last_wifi_attempt)
        if elapsed < WIFI_RETRY_INTERVAL * 1000:
            return False

    last_wifi_attempt = now

    try:
        print("WiFi: hotspot unavailable/not connected; trying in background...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
    except Exception as e:
        print("WiFi start error:", e)

    return wlan.isconnected()


# =====================================================
# 5. TELEGRAM NOTIFICATION
# =====================================================

def send_telegram(message):

    if not TELEGRAM_ENABLED:
        return False

    # Never wait for Wi-Fi here. Monitoring runs offline.
    if not wlan.isconnected():
        return False

    response = None

    try:

        payload = {
            "chat_id": CHAT_ID,
            "text": message
        }

        response = urequests.post(
            TELEGRAM_URL,
            data=json.dumps(payload),
            headers={
                "Content-Type": "application/json"
            }
        )

        result = response.json()

        if response.status_code == 200 and result.get("ok"):
            print("Telegram message sent")
            return True

        print("Telegram sending failed")
        return False

    except Exception as e:

        print("Telegram error:", e)
        return False

    finally:

        if response is not None:
            response.close()


# =====================================================
# 6. INA219 REGISTER FUNCTIONS
# =====================================================

def write_ina(register, value):

    data = bytes([
        (value >> 8) & 0xFF,
        value & 0xFF
    ])

    i2c.writeto_mem(
        INA_ADDR,
        register,
        data
    )


def read_ina(register):

    data = i2c.readfrom_mem(
        INA_ADDR,
        register,
        2
    )

    return (data[0] << 8) | data[1]


# =====================================================
# 7. INA219 VOLTAGE, CURRENT AND POWER
# =====================================================

def read_ina219():
    """
    Read INA219 bus voltage and calculate current from the known
    external 220-ohm load. This assumes the load is connected from
    VIN- to panel negative/common GND, with panel positive at VIN+.
    """
    bus_raw = read_ina(0x02)

    # INA219 bus voltage in volts (VIN- relative to GND)
    bus_voltage = ((bus_raw >> 3) & 0x1FFF) * 0.004

    # Read shunt voltage only to estimate total panel-terminal voltage.
    shunt_raw = read_ina(0x01)
    if shunt_raw & 0x8000:
        shunt_raw -= 65536

    shunt_voltage_v = shunt_raw * 0.00001

    # Total panel voltage = VIN- bus voltage + shunt drop.
    solar_voltage = bus_voltage + shunt_voltage_v - VOLTAGE_OFFSET

    # Current is calculated using the external known load resistor.
    # (Not an independent current measurement.)
    current_mA = (bus_voltage / LOAD_RESISTANCE) * 1000.0

    # Panel electrical power in milliwatts.
    power_mW = solar_voltage * current_mA

    return (
        bus_voltage,
        shunt_voltage_v,
        solar_voltage,
        current_mA,
        power_mW
    )


# =====================================================
# 8. BH1750 LIGHT SENSOR
# =====================================================

def initialize_bh1750():

    i2c.writeto(BH1750_ADDR, b'\x01')
    i2c.writeto(BH1750_ADDR, b'\x10')

    time.sleep_ms(180)


def read_light():

    data = i2c.readfrom(
        BH1750_ADDR,
        2
    )

    raw = (data[0] << 8) | data[1]

    return raw / 1.2


# =====================================================
# 9. DS18B20 TEMPERATURE SENSOR
# =====================================================

def read_temperature():

    if not roms:
        return None

    try:

        ds_sensor.convert_temp()
        time.sleep_ms(750)

        temperature = ds_sensor.read_temp(
            roms[0]
        )

        if temperature == -127:
            return None

        return temperature

    except Exception as e:

        print("Temperature error:", e)
        return None


# =====================================================
# 10. SENSOR FILTER
# =====================================================

def median(values):

    values = sorted(values)

    middle = len(values) // 2

    if len(values) % 2 == 0:

        return (
            values[middle - 1] + values[middle]
        ) / 2

    return values[middle]


def read_filtered_ina219():
    voltage_samples = []
    current_samples = []
    power_samples = []

    for _ in range(5):
        readings = read_ina219()
        voltage_samples.append(readings[2])
        current_samples.append(readings[3])
        power_samples.append(readings[4])
        time.sleep_ms(30)

    voltage = median(voltage_samples)
    current = median(current_samples)
    power = median(power_samples)

    return voltage, current, power


# =====================================================
# 11. PANEL STATUS DETECTION
# =====================================================

def get_status(voltage, current, lux, temp):

    if temp is None:
        return "TEMP SENSOR ERROR"

    if temp >= CRITICAL_TEMP:
        return "OVERHEAT"

    if temp >= HIGH_TEMP:
        return "HIGH TEMP"

    if lux is None:
        return "LIGHT SENSOR ERROR"

    if voltage is None or current is None:
        return "INA219 ERROR"

    # Panel status is determined by voltage only; current and power are ignored.
    if voltage < DISCONNECT_VOLTAGE:
        return "PANEL DISCONNECT"

    if voltage < LOW_PERFORMANCE_VOLTAGE:
        return "LOW PERFORMANCE"

    # Light-level statuses apply only when panel voltage is healthy.
    if lux <= NIGHT_LUX:
        return "NIGHT"

    if lux <= LOW_LIGHT_LUX:
        return "LOW LIGHT"

    return "NORMAL"


# =====================================================
# 12. LED AND BUZZER CONTROL
# =====================================================

def set_alert(status):

    buzzer.off()

    if status in [
        "PANEL DISCONNECT",
        "HIGH TEMP",
        "OVERHEAT"
    ]:

        red_led.on()
        green_led.off()
        buzzer.on()

    elif status in [
        "LOW PERFORMANCE",
        "TEMP SENSOR ERROR",
        "LIGHT SENSOR ERROR",
        "INA219 ERROR"
    ]:

        red_led.on()
        green_led.off()

    else:

        green_led.on()
        red_led.off()


# =====================================================
# 13. OLED DISPLAY
# =====================================================

def display_data(
    voltage,
    current,
    power,
    lux,
    temp,
    status
):

    if oled is None:
        return

    oled.fill(0)

    # One heading
    oled.text("SUNPULSE MONITOR", 0, 0)

    oled.text(
        "V: {:.2f} V".format(voltage),
        0, 9
    )

    oled.text(
        "I: {:.1f} mA".format(current),
        0, 18
    )

    oled.text(
        "P: {:.1f} mW".format(power),
        0, 27
    )

    oled.text(
        "L: {:.0f} Lux".format(lux),
        0, 36
    )

    if temp is not None:

        oled.text(
            "T: {:.1f} C".format(temp),
            0, 45
        )

    else:

        oled.text(
            "T: SENSOR ERROR",
            0, 45
        )

    oled.text(
        "Status: " + status,
        0, 55
    )

    oled.show()


# =====================================================
# 14. TELEGRAM STATUS MANAGEMENT
# =====================================================

def notify_telegram(
    status,
    voltage,
    current,
    power,
    lux,
    temp
):

    global previous_status
    global last_telegram_attempt
    global last_periodic_notification

    if not TELEGRAM_ENABLED:
        return

    now = time.ticks_ms()

    changed = status != previous_status

    periodic_due = (
        time.ticks_diff(
            now,
            last_periodic_notification
        ) >= TELEGRAM_UPDATE_INTERVAL * 1000
    )

    if not changed and not periodic_due:
        return

    if last_telegram_attempt is not None:

        elapsed = time.ticks_diff(
            now,
            last_telegram_attempt
        )

        if elapsed < TELEGRAM_RETRY_INTERVAL * 1000:
            return

    if changed:

        if status == "NORMAL":
            heading = "SUNPULSE RECOVERY"

        else:
            heading = "SUNPULSE FAULT ALERT"

    else:

        heading = "SUNPULSE PERIODIC UPDATE"

    temp_text = (
        "{:.2f} C".format(temp)
        if temp is not None
        else "Sensor error"
    )

    message = (
        heading + "\n"
        "----------------------\n"
        "Panel Status: " + status + "\n"
        "Voltage: {:.3f} V\n".format(voltage)
        + "Current: {:.2f} mA\n".format(current)
        + "Power: {:.3f} mW\n".format(power)
        + "Light: {:.2f} Lux\n".format(lux)
        + "Temperature: " + temp_text
    )

    last_telegram_attempt = now

    if send_telegram(message):

        if changed:
            previous_status = status

        last_periodic_notification = time.ticks_ms()


# =====================================================
# 15. INITIALIZE ALL SENSORS
# =====================================================

def initialize_sensors():

    global oled
    global roms

    devices = i2c.scan()

    print("I2C devices:", [
        hex(device) for device in devices
    ])

    # OLED
    if OLED_ADDR in devices:

        oled = ssd1306.SSD1306_I2C(
            128, 64, i2c, addr=OLED_ADDR
        )

        oled.fill(0)
        oled.text("SUNPULSE MONITOR", 0, 10)
        oled.text("Starting...", 0, 30)
        oled.show()

        print("OLED: OK")

    else:
        print("OLED not detected")

    # INA219
    if INA_ADDR in devices:

        write_ina(0x00, 0x399F)

        print("INA219: OK")

    else:
        print("INA219 not detected")

    # BH1750
    if BH1750_ADDR in devices:

        initialize_bh1750()

        print("BH1750: OK")

    else:
        print("BH1750 not detected")

    # DS18B20
    roms = ds_sensor.scan()

    print("DS18B20 sensors:", len(roms))


# =====================================================
# 16. MAIN PROGRAM
# =====================================================

print("================================")
print("       SUNPULSE SYSTEM")
print("================================")

initialize_sensors()

# Start Wi-Fi in the background; do not wait for the hotspot.
connect_wifi()

last_telegram_attempt = None
last_periodic_notification = time.ticks_ms()


while True:

    try:

        # Wi-Fi retry is non-blocking. Sensor monitoring continues offline.
        if not wlan.isconnected():
            connect_wifi()

        # Send the startup message once the hotspot becomes available.
        if (TELEGRAM_ENABLED and wlan.isconnected()
                and not startup_notification_sent):
            if send_telegram(
                "SUNPULSE SYSTEM STARTED\\n"
                "Raspberry Pi Pico W is online."
            ):
                startup_notification_sent = True

        # Read INA219
        voltage, current, power = read_filtered_ina219()

        # Read BH1750
        lux = read_light()

        # Read DS18B20
        temperature = read_temperature()

        # Panel status
        status = get_status(
            voltage,
            current,
            lux,
            temperature
        )

        # LED and buzzer
        set_alert(status)

        # OLED display
        display_data(
            voltage,
            current,
            power,
            lux,
            temperature,
            status
        )

        # Serial Monitor
        print("--------------------------------")
        print("Solar Voltage :", round(voltage, 3), "V")
        print("Current       :", round(current, 2), "mA")
        print("Power         :", round(power, 2), "mW")
        print("Light         :", round(lux, 2), "Lux")
        print("Temperature   :", temperature, "C")
        print("Panel Status  :", status)
        print("--------------------------------")

        # Telegram
        notify_telegram(
            status,
            voltage,
            current,
            power,
            lux,
            temperature
        )

        time.sleep(1)

    except Exception as e:

        print("MAIN LOOP ERROR:", e)
        time.sleep(2)

