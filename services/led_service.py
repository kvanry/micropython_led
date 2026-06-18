import machine
import neopixel
import asyncio

from services.server_service import ServerService


class LEDHandler:
    def __init__(self, pin_num, pixel_count, color=(255, 0, 0), delay=0.1):
        self.pin_num = pin_num
        self.pixel_count = pixel_count
        self.color = color
        self.delay = delay
        self.pin = machine.Pin(pin_num, machine.Pin.OUT)
        self.np = neopixel.NeoPixel(self.pin, pixel_count)

    def clear(self):
        """Turn off all pixels."""
        for i in range(self.pixel_count):
            self.np[i] = (0, 0, 0)
        self.np.write()

    async def run_animation(self):
        """Asynchronous task for the fill effect."""
        print(f"Starting async fill effect on GPIO {self.pin_num}...")
        try:
            while True:
                self.clear()
                for i in range(self.pixel_count):
                    self.np[i] = self.color
                    self.np.write()
                    await asyncio.sleep(self.delay)
                
                await asyncio.sleep(2)  # Wait at the end of fill
                self.clear()
                await asyncio.sleep(1)  # Wait while cleared
        except asyncio.CancelledError:
            self.clear()
            raise

class LEDService:
    def __init__(self, server_service: ServerService):
        self.handlers = []
        self.server_service = server_service

        server_service.register('/leds', self.handle_led_control, method='POST')
        server_service.register('/leds', self.handle_get_leds, method='GET')

    async def handle_led_control(self, request_obj):
        if not request_obj:
            return {"error": "Invalid JSON"}, 400

        index = request_obj.get('index', 0)
        color = request_obj.get('color')  # Expect [R, G, B]
        delay = request_obj.get('delay')

        if color:
            color = tuple(color)

        if self.update_handler(index, color, delay):
            return {"status": "success", "index": index}, 200
        else:
            return {"error": "Handler not found"}, 404

    async def handle_get_leds(self, request_obj):
        leds = []
        for i, h in enumerate(self.handlers):
            leds.append({
                "index": i,
                "pin": h.pin_num,
                "pixels": h.pixel_count,
                "color": h.color,
                "delay": h.delay
            })
        return {"leds": leds}, 200

    def add_handler(self, pin_num, pixel_count, color=(255, 0, 0), delay=0.1):
        handler = LEDHandler(pin_num, pixel_count, color, delay)
        self.handlers.append(handler)
        return handler

    def update_handler(self, index, color=None, delay=None):
        if 0 <= index < len(self.handlers):
            handler = self.handlers[index]
            if color is not None:
                handler.color = color
            if delay is not None:
                handler.delay = delay
            return True
        return False

    async def run(self):
        if not self.handlers:
            print("No LED handlers configured.")
            return

        await asyncio.gather(*(handler.run_animation() for handler in self.handlers))
