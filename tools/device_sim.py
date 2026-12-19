"""Alarm unit simulator: speaks the firmware's TCP protocol on port 10001.

Mirrors firmware_c8051f320/main.c (zones on P1, sensor wiring on P2,
IP-reset button) so the PC application can be run and tested without hardware.

    python tools/device_sim.py [--port 10001]

Console commands: open <n>, close <n>, cut <n>, fix <n>, iprst, status, quit
"""
import argparse
import socket
import threading

class DeviceSim:
    def __init__(self, host="127.0.0.1", port=10001):
        self.zones = [1] * 8       # 1 = closed loop (normal), 0 = open
        self.connected = [1] * 8   # 1 = sensor wiring OK, 0 = cut
        self.enabled = 0xFF
        self.alarm_active = 0
        self.client = None
        self.lock = threading.Lock()
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((host, port))
        self.server.listen(1)
        self.port = self.server.getsockname()[1]
        self.running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()

    # --- inputs, as the firmware sees them after the 50 ms debounce ---
    def set_zone(self, n, state):
        if self.zones[n] == state:
            return
        self.zones[n] = state
        self._send(f"Z{n}:{state}\r\n")
        if state == 0 and self.enabled & (1 << n):
            self.alarm_active = 1
            self._send(f"!Z{n}\r\n")

    def set_connected(self, n, state):
        if self.connected[n] != state:
            self.connected[n] = state
            self._send(f"C{n}:{state}\r\n")

    def ip_reset(self):
        self._send("IP_RST\r\n")

    # --- firmware Process_Command() ---
    def handle(self, cmd):
        if cmd == "S":
            return (f"S {self._mask(self.zones)} E:{self.enabled} "
                    f"A:{self.alarm_active} K:{self._mask(self.connected)}\r\n")
        if cmd == "R":
            self.alarm_active = 0
            return "R OK\r\n"
        if len(cmd) >= 3 and cmd[0] in "ED" and cmd[1] == " " and "0" <= cmd[2] <= "7":
            n = int(cmd[2])
            if cmd[0] == "E":
                self.enabled |= 1 << n
            else:
                self.enabled &= ~(1 << n) & 0xFF
            return f"{cmd[0]} Z{n}\r\n"
        if cmd == "H":
            return "H S=Status R=Reset E n=Enable D n=Disable\r\n"
        return "?ERR\r\n"

    def close_client(self):
        """Drop the TCP link, as when the XPort loses the network."""
        with self.lock:
            if self.client:
                try:
                    self.client.shutdown(socket.SHUT_RDWR)  # clean FIN, as the XPort sends
                except OSError:
                    pass
                self.client.close()
                self.client = None

    def stop(self):
        self.running = False
        self.close_client()
        self.server.close()

    @staticmethod
    def _mask(bits):
        return sum(b << i for i, b in enumerate(bits))

    def _send(self, text):
        with self.lock:
            if self.client:
                try:
                    self.client.sendall(text.encode())
                except OSError:
                    self.client = None

    def _accept_loop(self):
        while self.running:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            self.close_client()
            with self.lock:
                self.client = conn
            threading.Thread(target=self._client_loop, args=(conn,), daemon=True).start()

    def _client_loop(self, conn):
        buf = ""
        while True:
            try:
                data = conn.recv(256)
            except OSError:
                return
            if not data:
                return
            for ch in data.decode(errors="ignore"):
                # Same framing as main.c: CR/LF or 10 chars end a command
                if ch in "\r\n" or len(buf) >= 10:
                    if buf:
                        self._send(self.handle(buf))
                        buf = ""
                elif " " <= ch <= "~":
                    buf += ch


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=10001)
    args = ap.parse_args()
    sim = DeviceSim(args.host, args.port)
    print(f"Simulator listening on {args.host}:{sim.port}. {__doc__.strip().splitlines()[-1]}")
    actions = {"open": lambda n: sim.set_zone(n, 0), "close": lambda n: sim.set_zone(n, 1),
               "cut": lambda n: sim.set_connected(n, 0), "fix": lambda n: sim.set_connected(n, 1)}
    while True:
        try:
            parts = input("> ").split()
        except (EOFError, KeyboardInterrupt):
            break
        if not parts:
            continue
        if parts[0] == "quit":
            break
        if parts[0] == "iprst":
            sim.ip_reset()
        elif parts[0] == "status":
            print(sim.handle("S").strip())
        elif parts[0] in actions and len(parts) == 2 and parts[1] in "01234567":
            actions[parts[0]](int(parts[1]))
        else:
            print("?")
    sim.stop()


if __name__ == "__main__":
    main()
