import asyncio
import json

class ServerService:
    def __init__(self, host='0.0.0.0', port=80):
        self.host = host
        self.port = port
        self.routes = {}
        self.running = True

    def register(self, path, handler, method='GET', request_class=None):
        """
        Registers a path with a handler function.
        method: HTTP method (GET, POST, etc.)
        request_class: Class to instantiate with JSON data. If None, passes dict.
        handler should be an async function: async def handler(request_obj) -> (response_dict, status_code)
        """
        if path not in self.routes:
            self.routes[path] = {}
        self.routes[path][method.upper()] = (handler, request_class)

    async def run(self):
        print(f"Server task is starting on {self.host}:{self.port}...")
        server = await asyncio.start_server(self.handle_client, self.host, self.port)
        while self.running:
            await asyncio.sleep(3600)

    async def handle_client(self, reader, writer):
        try:
            request_data = await reader.read(1024)
            if not request_data:
                return
            request_str = request_data.decode('utf-8')
            
            lines = request_str.split('\r\n')
            if not lines:
                return
            
            method_path = lines[0].split(' ')
            if len(method_path) < 2:
                return
            
            method = method_path[0].upper()
            path = method_path[1]

            if path not in self.routes or method not in self.routes[path]:
                self.send_json_response(writer, {"error": "Not Found"}, 404)
                return

            handler, request_class = self.routes[path][method]

            # Parse JSON body for POST/PUT requests
            request_data_obj = None
            if method in ['POST', 'PUT']:
                try:
                    parts = request_str.split('\r\n\r\n')
                    if len(parts) > 1:
                        body = parts[1].strip()
                        if body:
                            request_data_obj = json.loads(body)
                            if request_class:
                                request_data_obj = request_class(**request_data_obj)
                except Exception as e:
                    print(f"Error parsing JSON body: {e}")
                    self.send_json_response(writer, {"error": "Invalid JSON"}, 400)
                    return

            # Call registered handler
            try:
                response_data, status_code = await handler(request_data_obj)
                self.send_json_response(writer, response_data, status_code)
            except Exception as e:
                print(f"Error in handler for {method} {path}: {e}")
                self.send_json_response(writer, {"error": "Internal Server Error"}, 500)

            await writer.drain()
        except Exception as e:
            print(f"Server error: {e}")
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except:
                pass

    def send_json_response(self, writer, data, status_code=200):
        status_map = {
            200: "OK",
            400: "Bad Request",
            404: "Not Found",
            500: "Internal Server Error"
        }
        status_text = status_map.get(status_code, "Error")
        response = json.dumps(data)
        writer.write(f'HTTP/1.1 {status_code} {status_text}\r\n'.encode('utf-8'))
        writer.write(b'Content-Type: application/json\r\n')
        writer.write(f'Content-Length: {len(response)}\r\n'.encode('utf-8'))
        writer.write(b'Connection: close\r\n\r\n')
        writer.write(response.encode('utf-8'))
