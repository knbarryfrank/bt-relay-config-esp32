import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

BAUD_RATE = 115200
RELAY_COUNT = 4

class RelayControllerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32 Relay Bluetooth Controller")
        self.serial_port = None
        self.connected = False

        self.port_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Disconnected")
        self.log_text = tk.StringVar(value="Ready. Refresh ports and connect.")
        self.relay_states = [False] * RELAY_COUNT

        self.build_ui()
        self.refresh_ports()

    def build_ui(self):
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.grid(row=0, column=0, sticky="nsew")

        port_frame = ttk.LabelFrame(main_frame, text="Bluetooth Serial Port")
        port_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        ttk.Label(port_frame, text="COM Port:").grid(row=0, column=0, sticky="w")
        self.port_combo = ttk.Combobox(port_frame, textvariable=self.port_var, width=20)
        self.port_combo.grid(row=0, column=1, sticky="w", padx=(4, 0))

        refresh_button = ttk.Button(port_frame, text="Refresh", command=self.refresh_ports)
        refresh_button.grid(row=0, column=2, sticky="w", padx=(8, 0))

        self.connect_button = ttk.Button(port_frame, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=0, column=3, sticky="w", padx=(8, 0))

        status_frame = ttk.LabelFrame(main_frame, text="Status")
        status_frame.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(status_frame, textvariable=self.status_var).grid(row=0, column=0, sticky="w")

        relay_frame = ttk.LabelFrame(main_frame, text="Relay Controls")
        relay_frame.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        self.relay_buttons = []
        for i in range(RELAY_COUNT):
            row = i // 2
            col = (i % 2) * 2
            relay_label = ttk.Label(relay_frame, text=f"Relay {i + 1}")
            relay_label.grid(row=row, column=col, sticky="w", pady=4)
            button = ttk.Button(relay_frame, text="OFF", width=10, command=lambda idx=i: self.toggle_relay(idx))
            button.grid(row=row, column=col + 1, sticky="w", padx=(8, 0), pady=4)
            self.relay_buttons.append(button)

        action_frame = ttk.Frame(main_frame)
        action_frame.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        status_button = ttk.Button(action_frame, text="Get Status", command=self.request_status)
        status_button.grid(row=0, column=0, sticky="w")
        clear_button = ttk.Button(action_frame, text="Clear Log", command=lambda: self.log_text.set(""))
        clear_button.grid(row=0, column=1, sticky="w", padx=(8, 0))

        log_frame = ttk.LabelFrame(main_frame, text="Log")
        log_frame.grid(row=4, column=0, sticky="nsew", pady=(10, 0))
        self.root.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_widget = tk.Text(log_frame, height=12, wrap="word", state="disabled")
        self.log_widget.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_widget.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_widget.config(yscrollcommand=scrollbar.set)

        if serial is None:
            self.append_log("ERROR: pyserial is not installed. Install with: pip install pyserial")
            self.connect_button.config(state="disabled")
            refresh_button.config(state="disabled")

    def refresh_ports(self):
        if serial is None:
            return
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo['values'] = ports
        if ports:
            self.port_var.set(ports[0])
            self.append_log(f"Detected ports: {', '.join(ports)}")
        else:
            self.append_log("No serial ports found. Pair ESP32 Bluetooth and note the COM port.")

    def toggle_connection(self):
        if self.connected:
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        if serial is None:
            return
        port_name = self.port_var.get().strip()
        if not port_name:
            messagebox.showwarning("Connect", "Please choose a COM port first.")
            return
        try:
            self.serial_port = serial.Serial(port_name, BAUD_RATE, timeout=0.5)
            self.connected = True
            self.status_var.set(f"Connected to {port_name}")
            self.connect_button.config(text="Disconnect")
            self.append_log(f"Connected to {port_name}")
            threading.Thread(target=self.read_loop, daemon=True).start()
        except Exception as exc:
            messagebox.showerror("Connect", f"Failed to open port: {exc}")
            self.append_log(f"Connect error: {exc}")

    def disconnect(self):
        if self.serial_port is not None:
            try:
                self.serial_port.close()
            except Exception:
                pass
        self.serial_port = None
        self.connected = False
        self.connect_button.config(text="Connect")
        self.status_var.set("Disconnected")
        self.append_log("Disconnected")

    def send_command(self, command: str):
        if not self.connected or self.serial_port is None:
            self.append_log("Not connected. Cannot send command.")
            return
        try:
            self.serial_port.write((command + "\n").encode('utf-8'))
            self.append_log(f"Sent: {command}")
        except Exception as exc:
            self.append_log(f"Send error: {exc}")
            self.disconnect()

    def toggle_relay(self, index: int):
        target_state = not self.relay_states[index]
        command = f"RELAY{index + 1} {'ON' if target_state else 'OFF'}"
        self.send_command(command)
        self.relay_states[index] = target_state
        self.update_relay_buttons()

    def request_status(self):
        self.send_command("STATUS")

    def update_relay_buttons(self):
        for i, button in enumerate(self.relay_buttons):
            button.config(text="ON" if self.relay_states[i] else "OFF")

    def append_log(self, text: str):
        self.log_widget.config(state="normal")
        self.log_widget.insert("end", text + "\n")
        self.log_widget.see("end")
        self.log_widget.config(state="disabled")

    def read_loop(self):
        while self.connected and self.serial_port is not None:
            try:
                line = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    self.append_log(f"Received: {line}")
                    self.parse_status_line(line)
            except Exception as exc:
                self.append_log(f"Read error: {exc}")
                self.disconnect()
                break
            time.sleep(0.05)

    def parse_status_line(self, line: str):
        if line.startswith("RELAY") and " " in line:
            parts = line.split()
            try:
                relay_num = int(parts[0].replace("RELAY", ""))
                state = parts[1].upper() == "ON"
                if 1 <= relay_num <= RELAY_COUNT:
                    self.relay_states[relay_num - 1] = state
                    self.update_relay_buttons()
            except ValueError:
                pass

if __name__ == "__main__":
    root = tk.Tk()
    app = RelayControllerApp(root)
    root.mainloop()
