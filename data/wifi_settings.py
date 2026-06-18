class WifiAuthType:
    OPEN = 0
    WEP = 1
    WPA_PSK = 2
    WPA2_PSK = 3
    WPA_WPA2_PSK = 4
    WPA2_WPA3_PSK = 6 # MicroPython often uses 6 for WPA2/WPA3 transition or similar

class WifiSettings:
    def __init__(self, ssid="", password="", auth_type=WifiAuthType.WPA2_PSK, 
                 ap_name="ESP32-Setup", ap_password="", ap_open_on_fail=True, **kwargs):
        self.ssid = ssid
        self.password = password
        self.auth_type = auth_type
        self.ap_name = ap_name
        self.ap_password = ap_password
        self.ap_open_on_fail = ap_open_on_fail

    def to_dict(self):
        return self.__dict__
