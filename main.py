import asyncio
import machine
from services.settings_service import SettingsService
from services.led_service import LEDService
from services.server_service import ServerService
from services.wifi_service import WiFiService
from services.setup_service import SetupService

# QuinLED Dig-Octa ESP32 Pinout
# LED1-4: GPIO 16, 3, 1, 4
# LED5-8: GPIO 2, 12, 5, 13

async def main():
    # Initialize Settings first
    settings_service = SettingsService()
    # Ensure it's fully loaded and ready
    # Although _load is sync, we can use it to store all app settings

    # Initialize WiFi with Settings
    wifi_service = WiFiService(settings_service)
    
    # Initialize Other Services
    server_service = ServerService()
    led_service = LEDService(server_service)
    setup_service = SetupService(wifi_service, server_service)

    # Setup LED Handlers
    # For now, we'll setup the one from the original script
    # Port 8 (GPIO 13), 50 pixels, Red color
    led_service.add_handler(pin_num=13, pixel_count=50, color=(255, 0, 0), delay=0.1)

    # Start services concurrently
    print("Starting services...")

    try:
        tasks = [
            wifi_service.run(),
            setup_service.run(),
            led_service.run(),
            server_service.run(),
        ]
        
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        print("Tasks cancelled")
    except Exception as e:
        print(f"Error running services: {e}")
    finally:
        # Cleanup
        print("Cleaning up LEDs...")
        for handler in led_service.handlers:
            try:
                handler.clear()
            except Exception:
                pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nScript stopped by user")
    finally:
        pass
        # TODO: Implement soft reset if desired, probably best to do this in the future with an async.io backoff.
        # print("Performing soft reset...")
        # machine.reset()
