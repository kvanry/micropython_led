import network
import asyncio
import time
from services.settings_service import SettingsService
from data.wifi_settings import WifiSettings, WifiAuthType

class WiFiService:
    def __init__(self, settings_service: SettingsService):
        self.settings_service = settings_service
        self.sta_if = network.WLAN(network.STA_IF)
        self.ap_if = network.WLAN(network.AP_IF)
        self.settings = self.load_settings()

    def load_settings(self):
        return self.settings_service.get('wifi', default=WifiSettings(), cls=WifiSettings)

    async def save_settings(self, ssid, password, auth_type=None):
        if auth_type is None:
            auth_type = self.settings.auth_type
        
        self.settings.ssid = ssid
        self.settings.password = password
        self.settings.auth_type = auth_type
        self.settings_service.set('wifi', self.settings)
        await self.settings_service.save()

    async def run(self):
        if self.settings.ssid:
            await self.connect_sta()

    async def connect_sta(self, timeout=20):
        if not self.settings.ssid:
            return False

        print(f"Connecting to WiFi {self.settings.ssid}...")
        self.sta_if.active(True)
        self.sta_if.connect(self.settings.ssid, self.settings.password)

        start_time = time.time()
        while not self.sta_if.isconnected():
            if time.time() - start_time > timeout:
                print("WiFi connection timeout")
                self.sta_if.active(False)
                return False
            await asyncio.sleep(0.5)

        print(f"Connected to WiFi! IP: {self.sta_if.ifconfig()[0]}")
        return True

    def start_ap(self):
        ssid = self.settings.ap_name
        password = self.settings.ap_password
        print(f"Starting Access Point {ssid}...")
        self.ap_if.active(True)
        print(f"Starting Access Point 2 {ssid}...")

        # authmode: 0 = open, 1 = WEP, 2 = WPA-PSK, 3 = WPA2-PSK, 4 = WPA/WPA2-PSK
        authmode = 0 if password is None or password == "" else 3
        print(f"Starting Access Point 3 {ssid}, {password}, {authmode}...")
        self.ap_if.config(essid=ssid, key=password, authmode=authmode)
        print(f"AP Started. IP: {self.ap_if.ifconfig()[0]}")

    def stop_ap(self):
        print("Stopping Access Point...")
        self.ap_if.active(False)

    def is_connected(self):
        return self.sta_if.isconnected()
