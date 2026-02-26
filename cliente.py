import tkinter as tk
from tkinter import ttk, scrolledtext
import socket
import ssl
from urllib.parse import urlparse
import threading

class HTTPClient:
    def __init__(self):
        self.socket = None
        self.DEFAULT_PORT = 80
        self.DEFAULT_SSL_PORT = 443
        self.USER_AGENT = "HTTPClient/1.0 (Grupo 1)"
        self.last_request = ""  # Para almacenar la última solicitud enviada
        
    def parse_url(self, url):
        # Parse una URL y retorna sus componentes
        if not url:
            raise ValueError("URL vacía")
            
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
            
        parsed = urlparse(url)
        host = parsed.hostname
        port = parsed.port or (self.DEFAULT_SSL_PORT if parsed.scheme == 'https' else self.DEFAULT_PORT)
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
            
        return host, port, path, parsed.scheme == 'https'
    
    def create_request(self, method, path, host, headers=None):
        #  Crea un mensaje de solicitud HTTP con las cabeceras obligatorias
        request_lines = [
            f"{method} {path} HTTP/1.1",
            f"Host: {host}", 
            f"User-Agent: {self.USER_AGENT}",  
            "Connection: close"
        ]
        
        if headers:
            for key, value in headers.items():
                request_lines.append(f"{key}: {value}")
                
        request_lines.append("\r\n")
        request = "\r\n".join(request_lines)
        self.last_request = request  # Guardar la solicitud para mostrarla
        return request
    
    def connect(self, host, port, use_ssl=False):
        # Establece conexión TCP con el servidor web
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)
            
            if use_ssl:
                context = ssl.create_default_context()
                self.socket = context.wrap_socket(self.socket, server_hostname=host)
            
            self.socket.connect((host, port))
            return True
        except socket.gaierror:
            raise Exception(f"No se pudo resolver el host: {host}")
        except socket.timeout:
            raise Exception(f"Timeout al conectar con {host}:{port}")
        except ConnectionRefusedError:
            raise Exception(f"Conexión rechazada por {host}:{port}")
        except Exception as e:
            raise Exception(f"Error de conexión: {str(e)}")
    
    def send_request(self, request):
        # Envía la solicitud HTTP al servidor
        try:
            self.socket.sendall(request.encode('utf-8'))
        except Exception as e:
            raise Exception(f"Error al enviar solicitud: {str(e)}")
    
    def receive_response(self):
        # Recibe y procesa la respuesta HTTP
        try:
            response = b""
            while True:
                chunk = self.socket.recv(4096)
                if not chunk:
                    break
                response += chunk
            
            return response
        except socket.timeout:
            raise Exception("Timeout al recibir respuesta")
        except Exception as e:
            raise Exception(f"Error al recibir respuesta: {str(e)}")
    
    def parse_response(self, response_bytes):
        # Parsea la respuesta HTTP separando headers y body
        try:
            response_str = response_bytes.decode('utf-8', errors='ignore')
            header_end = response_str.find('\r\n\r\n')
            
            if header_end == -1:
                raise Exception("Respuesta HTTP mal formada")
            
            headers_part = response_str[:header_end]
            body = response_str[header_end + 4:]
            
            # Parsear línea de estado
            headers_lines = headers_part.split('\r\n')
            status_line = headers_lines[0]
            status_parts = status_line.split(' ', 2)
            
            if len(status_parts) < 3:
                raise Exception("Línea de estado mal formada")
            
            http_version = status_parts[0]
            status_code = int(status_parts[1])
            status_message = status_parts[2]
            
            # Parsear headers
            headers_dict = {}
            for line in headers_lines[1:]:
                if ': ' in line:
                    key, value = line.split(': ', 1)
                    headers_dict[key.strip()] = value.strip()
            
            return {
                'version': http_version,
                'status_code': status_code,
                'status_message': status_message,
                'headers': headers_dict,
                'body': body,
                'raw_headers': headers_part
            }
        except Exception as e:
            raise Exception(f"Error al parsear respuesta: {str(e)}")
    
    def close(self):
        #  Cierra la conexión
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            finally:
                self.socket = None
    
    def get_last_request(self):
        # Retorna la última solicitud enviada
        return self.last_request
    
    def make_request(self, url, method="GET", max_redirects=5):
        # Realiza una solicitud HTTP con soporte para redirecciones automáticas
        redirect_count = 0
        original_url = url
        all_requests = []  # Para almacenar todas las solicitudes (incluyendo redirecciones)
        
        while redirect_count <= max_redirects:
            try:
                # Parsear URL
                host, port, path, use_ssl = self.parse_url(url)
                
                # Establecer conexión TCP
                self.connect(host, port, use_ssl)
                
                # Construir y enviar solicitud HTTP (con headers obligatorios)
                request = self.create_request(method, path, host)
                all_requests.append(request)  # Guardar esta solicitud
                self.send_request(request)
                
                # Recibir y parsear respuesta
                response_bytes = self.receive_response()
                response = self.parse_response(response_bytes)
                response['all_requests'] = all_requests  # Incluir todas las solicitudes
                
                # Verificar si es redirección
                if response['status_code'] in [301, 302, 303, 307, 308]:
                    redirect_count += 1
                    location = response['headers'].get('Location')
                    
                    if location:
                        # Manejar URL relativa/absoluta
                        if not location.startswith(('http://', 'https://')):
                            base_url = 'https://' if use_ssl else 'http://'
                            base_url += host
                            if port not in [80, 443]:
                                base_url += f':{port}'
                            location = base_url + (location if location.startswith('/') else f'/{location}')
                        
                        # Actualizar URL para la redirección
                        url = location
                        self.close()
                        continue
                    else:
                        raise Exception("Redirección sin cabecera Location")
                
                return response
                
            except Exception as e:
                self.close()
                raise Exception(f"Error en la solicitud: {str(e)}")
        
        raise Exception(f"Demasiadas redirecciones desde {original_url}")

class HTTPClientGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Cliente HTTP/1.1 - Grupo 1")
        self.root.geometry("900x700")
        
        self.client = HTTPClient()
        self.current_response = None
        self.current_method = "GET"
        
        self.setup_ui()
    
    def setup_ui(self):

        # GUI Principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        ttk.Label(main_frame, text="URL:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.url_var = tk.StringVar(value="https://www.ucab.edu.ve")
        url_entry = ttk.Entry(main_frame, textvariable=self.url_var, width=70)
        url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5), padx=(5, 0))
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=(0, 10), sticky=tk.W)
        
        ttk.Button(button_frame, text="GET", command=lambda: self.send_request("GET")).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="HEAD", command=lambda: self.send_request("HEAD")).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Limpiar", command=self.clear_all).pack(side=tk.LEFT, padx=5)
        
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        main_frame.rowconfigure(2, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        request_frame = ttk.Frame(notebook)
        notebook.add(request_frame, text="Solicitud Enviada")
        
        self.request_text = scrolledtext.ScrolledText(request_frame, wrap=tk.WORD, height=8)
        self.request_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        

        headers_frame = ttk.Frame(notebook)
        notebook.add(headers_frame, text="Header de Respuesta")
        
        self.headers_text = scrolledtext.ScrolledText(headers_frame, wrap=tk.WORD, height=8)
        self.headers_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        body_frame = ttk.Frame(notebook)
        notebook.add(body_frame, text="Contenido")
        
        self.body_text = scrolledtext.ScrolledText(body_frame, wrap=tk.WORD, height=8)
        self.body_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.status_var = tk.StringVar(value="Ingrese una URL y haga clic en GET o HEAD")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        url_entry.bind('<Return>', lambda e: self.send_request("GET"))
    
    def send_request(self, method):
        # Envía la solicitud HTTP en un hilo separado
        self.current_method = method
        url = self.url_var.get().strip()
        
        if not url:
            self.update_status("Error: URL vacía", "red")
            return
        
        # Limpiar resultados anteriores
        self.clear_results()
        self.update_status(f"Enviando solicitud {method} a {url}...", "blue")
        self.root.config(cursor="watch")
        
        thread = threading.Thread(target=self._send_request_thread, args=(url, method))
        thread.daemon = True
        thread.start()
    
    def _send_request_thread(self, url, method):
        # Hilo para enviar la solicitud HTTP
        try:
            response = self.client.make_request(url, method)
            self.current_response = response
            
            # Actualizar GUI en el hilo principal
            self.root.after(0, self.update_gui, response, None)
            
        except Exception as e:
            self.root.after(0, self.update_gui, None, str(e))
        finally:
            self.root.after(0, lambda: self.root.config(cursor=""))
    
    def update_gui(self, response, error_message):
        # Actualiza la interfaz con la respuesta recibida o error
        if error_message:
            # Mostrar error en la interfaz
            self.update_status(f"Error: {error_message}", "red")
            
            # Mostrar error en los campos de texto
            self.request_text.delete(1.0, tk.END)
            self.request_text.insert(1.0, f"No se pudo enviar la solicitud.\nError: {error_message}")
            
            self.headers_text.delete(1.0, tk.END)
            self.headers_text.insert(1.0, f"Error de conexión: {error_message}")
            
            self.body_text.delete(1.0, tk.END)
            self.body_text.insert(1.0, f"No se pudo obtener respuesta del servidor.\n\nError: {error_message}")
            return
        
        self.request_text.delete(1.0, tk.END)
        if 'all_requests' in response and response['all_requests']:
            for i, request in enumerate(response['all_requests']):
                if i > 0:
                    self.request_text.insert(tk.END, "\n" + "="*60 + "\n")
                    self.request_text.insert(tk.END, f"Redirección #{i}:\n")
                self.request_text.insert(tk.END, request)
        else:
            # Mostrar la solicitud actual
            request = self.client.get_last_request()
            self.request_text.insert(1.0, request)
        
        status_line = f"{response['version']} {response['status_code']} {response['status_message']}"
        headers_text = f"{status_line}\n"
        headers_text += "-" * 60 + "\n"
        
        for key, value in response['headers'].items():
            headers_text += f"{key}: {value}\n"
        
        self.headers_text.delete(1.0, tk.END)
        self.headers_text.insert(1.0, headers_text)
        
        self.body_text.delete(1.0, tk.END)
        if self.current_method != 'HEAD' and response['body']:
            self.body_text.insert(1.0, response['body'])
        
        status_code = response['status_code']
        status_msg = response['status_message']
        
        if status_code == 200:
            self.update_status(f"{status_code} {status_msg} - Respuesta exitosa", "green")
        elif status_code == 404:
            self.update_status(f"{status_code} {status_msg} - Recurso no encontrado", "orange")
            if self.current_method != 'HEAD':
                self.body_text.delete(1.0, tk.END)
                self.body_text.insert(1.0, f"Error 404: El recurso solicitado no fue encontrado en el servidor.\n\n")
                if response['body']:
                    self.body_text.insert(tk.END, f"Respuesta del servidor:\n{response['body']}")
        elif status_code in [301, 302, 303, 307, 308]:
            location = response['headers'].get('Location', 'Desconocida')
            self.update_status(f"↪ {status_code} {status_msg} - Redireccionado automáticamente a: {location}", "blue")
        else:
            self.update_status(f"{status_code} {status_msg}", "black")
    
    def update_status(self, message, color="black"):
        self.status_var.set(message)
        # Buscar y actualizar el color de la barra de estado
        for widget in self.root.winfo_children():
            if isinstance(widget, ttk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, ttk.Label) and child.cget("relief") == "sunken":
                        child.configure(foreground=color)
    
    def clear_all(self):
        # Limpia todos los campos
        self.url_var.set("")
        self.clear_results()
        self.update_status("Campos limpiados. Ingrese una nueva URL.", "blue")
    
    def clear_results(self):
        self.request_text.delete(1.0, tk.END)
        self.headers_text.delete(1.0, tk.END)
        self.body_text.delete(1.0, tk.END)
        self.current_response = None

def main():
    root = tk.Tk()
    app = HTTPClientGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()