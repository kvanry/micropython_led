import asyncio
import httpx
from nicegui import ui, app
from typing import List, Dict, Optional

class LEDGUI:
    def __init__(self):
        self.esp_ip = app.storage.user.get('esp_ip', '')
        self.connected = False
        self.leds: List[Dict] = []
        self.status: Dict = {}
        self.client = httpx.AsyncClient(timeout=2.0)
        
        # UI Elements that need updating
        self.led_container = None
        self.status_label = None
        self.connect_btn = None
        
    async def fetch_data(self) -> bool:
        if not self.esp_ip:
            return False
        try:
            status_resp = await self.client.get(f"http://{self.esp_ip}/status")
            led_resp = await self.client.get(f"http://{self.esp_ip}/leds")
            
            if status_resp.status_code == 200 and led_resp.status_code == 200:
                self.status = status_resp.json()
                self.leds = led_resp.json().get('leds', [])
                self.connected = True
                return True
        except Exception as e:
            print(f"Fetch error: {e}")
        
        self.connected = False
        return False

    async def update_led(self, index: int, color: List[int]):
        try:
            resp = await self.client.post(
                f"http://{self.esp_ip}/leds",
                json={"index": index, "color": color}
            )
            if resp.status_code == 200:
                ui.notify(f"Updated LED {index}", type='positive')
                await self.refresh_data()
            else:
                ui.notify(f"Failed to update LED {index}", type='negative')
        except Exception as e:
            ui.notify(f"Error: {e}", type='negative')

    async def connect(self):
        if not self.esp_ip:
            ui.notify("Please enter an IP address", type='warning')
            return
        
        app.storage.user['esp_ip'] = self.esp_ip
        with ui.spinner(size='lg'):
            success = await self.fetch_data()
            
        if success:
            ui.notify("Connected to ESP32", type='positive')
            self.build_led_controls()
        else:
            ui.notify("Failed to connect. Check IP and network.", type='negative')
            self.connected = False
            self.build_led_controls()

    async def refresh_data(self):
        if await self.fetch_data():
            self.update_ui_elements()

    def update_ui_elements(self):
        if self.status_label:
            status_text = "Connected" if self.connected else "Disconnected"
            color = "green" if self.connected else "red"
            self.status_label.set_text(f"Status: {status_text}")
            self.status_label.style(f"color: {color}")
        
        if self.connected:
            self.build_led_controls()

    def build_led_controls(self):
        if not self.led_container:
            return
            
        self.led_container.clear()
        if not self.connected:
            with self.led_container:
                ui.label("No device connected").classes('text-grey text-h6 q-pa-md')
            return

        with self.led_container:
            for led in self.leds:
                with ui.card().classes('w-80 q-ma-md'):
                    with ui.column().classes('w-full'):
                        ui.label(f"LED Strip {led['index']}").classes('text-bold text-lg')
                        ui.label(f"GPIO: {led['pin']} | Pixels: {led['pixels']}")
                        
                        # Color picker
                        current_color = '#%02x%02x%02x' % tuple(led['color'])
                        picker = ui.color_picker(on_pick=lambda e, idx=led['index']: self.on_color_pick(idx, e.color))
                        with ui.button(icon='colorize', on_click=picker.open).props('flat'):
                            ui.label('Pick Color')
                        
                        # Manual RGB Inputs
                        with ui.row().classes('items-center'):
                            r = ui.number(label='R', value=led['color'][0], min=0, max=255, precision=0).classes('w-16')
                            g = ui.number(label='G', value=led['color'][1], min=0, max=255, precision=0).classes('w-16')
                            b = ui.number(label='B', value=led['color'][2], min=0, max=255, precision=0).classes('w-16')
                        
                        ui.button('Update', on_click=lambda e, idx=led['index'], r_v=r, g_v=g, b_v=b: 
                                  self.update_led(idx, [int(r_v.value), int(g_v.value), int(b_v.value)])
                                 ).classes('w-full').props('color=primary')

    async def on_color_pick(self, index: int, hex_color: str):
        # Convert hex to RGB
        hex_color = hex_color.lstrip('#')
        rgb = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
        await self.update_led(index, rgb)

    def draw(self):
        ui.query('body').style('background-color: #f0f2f5')
        
        with ui.header().classes('items-center justify-between'):
            ui.label('MicroPython LED Controller').classes('text-h5')
            with ui.row().classes('items-center'):
                self.status_label = ui.label('Status: Disconnected').classes('mr-4')
                ui.button(icon='refresh', on_click=self.refresh_data).props('flat white')

        with ui.column().classes('w-full items-center q-pa-md'):
            # Connection Box
            with ui.card().classes('w-full max-w-md q-pa-md'):
                ui.label('Device Connection').classes('text-h6 mb-2')
                with ui.row().classes('w-full items-center'):
                    ip_input = ui.input('ESP32 IP Address', value=self.esp_ip).classes('flex-grow')
                    ip_input.bind_value(self, 'esp_ip')
                    ui.button('Connect', on_click=self.connect).props('color=primary')

            # LED Container
            self.led_container = ui.column().classes('w-full items-center')
            
        # Initial draw
        self.update_ui_elements()
        
        # Background refresh
        ui.timer(10.0, self.refresh_data)

@ui.page('/')
async def index():
    gui = LEDGUI()
    gui.draw()

# We call ui.run() at the end to start the server.
# When running via entry point 'led-gui = led_gui:run', this function is called.
def run():
    ui.run(title='LED Controller', port=8080, storage_secret='super-secret-key', reload=False)

if __name__ in {"__main__", "__mp_main__"}:
    run()
