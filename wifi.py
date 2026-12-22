"""
wifi.py - Simple Wi-Fi setup for Pico 2 W (AP mode by default, or single Wi-Fi).

If secrets.py is present with WIFI_SSID and WIFI_PASSWORD, joins that 2.4 GHz
WPA2 network. Otherwise (or if joining fails), starts the Pico's own
'IECE-Monitor' access point (password 'iece1234', dashboard at http://192.168.4.1).
"""
import network
import socket

import clock

# ---- 1. CONSTANTS & STATE -------------------------------------------
AP_SSID = "IECE-Monitor"
AP_PASSWORD = "iece1234"                      # Open AP (no WPA2 handshake failures on phones/Windows)
CONNECT_TIMEOUT_S = 20

dns_socket = None
portal_ip_bytes = b"\xc0\xa8\x04\x01"
is_ap_mode = False


# ---- 2. HELPERS -----------------------------------------------------
def _load_single_secrets():
    try:
        import secrets
        return secrets.WIFI_SSID, secrets.WIFI_PASSWORD
    except (ImportError, AttributeError):
        return None


def _sync_ntp_clock():
    try:
        import ntptime
        ntptime.settime()
        clock.sync_from_rtc()
        print("Clock synchronized via NTP.")
    except Exception:
        print("NTP unavailable; first browser visit will sync clock.")


def _start_access_point():
    station = network.WLAN(network.STA_IF)
    if station.active():
        try:
            station.disconnect()
        except Exception:
            pass
        station.active(False)
        clock.sleep_ms(500)

    ap = network.WLAN(network.AP_IF)
    if AP_PASSWORD:
        ap.config(essid=AP_SSID, password=AP_PASSWORD)
    else:
        ap.config(essid=AP_SSID, security=0)
    ap.active(True)
    while not ap.active():
        clock.sleep_ms(100)

    global is_ap_mode
    is_ap_mode = True
    ap_ip = ap.ifconfig()[0]
    print("Access point '%s' active -> http://%s" % (AP_SSID, ap_ip))
    return ap_ip


# ---- 3. PUBLIC CONNECT & CAPTIVE DNS FUNCTIONS ----------------------
def connect():
    """Join single Wi-Fi from secrets.py, or start standalone AP 'IECE-Monitor'."""
    global is_ap_mode
    is_ap_mode = False
    creds = _load_single_secrets()
    if creds is None:
        print("No secrets.py; starting standalone access point.")
        return _start_access_point()

    ssid, password = creds
    station = network.WLAN(network.STA_IF)
    station.active(True)
    try:
        station.config(pm=0xA11140)
    except Exception:
        pass

    print("Wi-Fi: joining %r..." % ssid)
    station.connect(ssid, password)
    for _ in range(CONNECT_TIMEOUT_S * 2):
        if station.isconnected() or station.status() < 0:
            break
        clock.sleep_ms(500)

    if station.isconnected():
        ip_addr = station.ifconfig()[0]
        print("Connected to %r -> http://%s" % (ssid, ip_addr))
        _sync_ntp_clock()
        return ip_addr

    print("Could not join %r; starting access point instead." % ssid)
    station.disconnect()
    station.active(False)
    return _start_access_point()


def start_captive_dns(portal_ip="192.168.4.1"):
    """Open non-blocking UDP port 53 so phones auto-pop the dashboard in AP mode."""
    global dns_socket, portal_ip_bytes
    if not is_ap_mode:
        return
    portal_ip_bytes = bytes(int(part) for part in portal_ip.split("."))
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    try:
        sock.bind(("0.0.0.0", 53))
        dns_socket = sock
        print("Captive portal DNS active ->", portal_ip)
    except Exception as err:
        print("Captive DNS disabled:", err)
        sock.close()
        dns_socket = None


def step_captive_dns():
    """Answer pending DNS queries with portal_ip without blocking the superloop."""
    if dns_socket is None or not is_ap_mode:
        return
    for _ in range(4):
        try:
            packet, client_addr = dns_socket.recvfrom(512)
        except OSError:
            return
        if len(packet) < 17:
            continue
        cursor = 12
        packet_len = len(packet)
        while cursor < packet_len and packet[cursor] != 0:
            if packet[cursor] & 0xC0 == 0xC0:
                cursor += 1
                break
            cursor += 1 + packet[cursor]
        question_end = cursor + 5
        if question_end > packet_len:
            continue
        query_type = packet[question_end - 4:question_end - 2]
        if query_type in (b"\x00\x01", b"\x00\xff"):
            reply = (
                packet[:2] + b"\x81\x80\x00\x01\x00\x01\x00\x00\x00\x00"
                + packet[12:question_end]
                + b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04" + portal_ip_bytes
            )
        else:
            reply = packet[:2] + b"\x81\x80\x00\x01\x00\x00\x00\x00\x00\x00" + packet[12:question_end]
        try:
            dns_socket.sendto(reply, client_addr)
        except OSError:
            pass
