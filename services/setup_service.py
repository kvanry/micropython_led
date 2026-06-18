import asyncio
from services.wifi_service import WiFiService
from services.server_service import ServerService
from data.wifi_settings import WifiSettings

class SetupService:
    def __init__(self, wifi_service: WiFiService, server_service: ServerService):
        self.wifi_service = wifi_service
        self.server_service = server_service
        self.should_run = True

        # Register routes
        self.server_service.register('/status', self.handle_status, method='GET')
        self.server_service.register('/setup', self.handle_setup, method='POST', request_class=WifiSettings)

    async def run(self):
        if self.wifi_service.is_connected():
            return

        print("Starting Setup Service...")
        self.wifi_service.start_ap()
        
        while self.should_run:
            if self.wifi_service.is_connected():
                print("Setup Service: Connected to WiFi, stopping AP.")
                self.wifi_service.stop_ap()
                break
            await asyncio.sleep(1)
        
        print("Setup Service stopped.")

    async def handle_status(self, request_obj):
        status = {
            "connected": self.wifi_service.is_connected(),
            "ip": self.wifi_service.sta_if.ifconfig()[0] if self.wifi_service.is_connected() else None,
            "ap_active": self.wifi_service.ap_if.active()
        }
        return status, 200

    async def handle_setup(self, request_obj):
        if not request_obj:
            return {"error": "Invalid JSON"}, 400
            
        ssid = request_obj.ssid
        password = request_obj.password if hasattr(request_obj, 'password') else ''
        
        if not ssid:
            return {"error": "SSID is required"}, 400

        print(f"Received credentials for SSID: {ssid}")
        await self.wifi_service.save_settings(ssid, password)
        
        # We start connection in background so we can return response
        asyncio.create_task(self.connect_wifi())
        
        return {"message": "Credentials saved, connecting..."}, 200

    async def connect_wifi(self):
        # Try to connect
        if await self.wifi_service.connect_sta():
            print("Connected successfully via setup!")
            self.wifi_service.stop_ap()
            self.should_run = False
        else:
            print("Failed to connect with provided credentials. AP remains active.")
