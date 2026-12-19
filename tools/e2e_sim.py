"""End to end without hardware: the SDCC firmware runs in the uCsim 8051
simulator (s51), its UART is exposed on TCP 10001, and the PC application's
own protocol layer (AlarmDevice) talks to it. Port inputs are changed from
the simulator console, as if a zone loop opened or a sensor wire was cut.

    make -C firmware_c8051f320 && python tools/e2e_sim.py

Needs s51 (Debian/Ubuntu package sdcc-ucsim) and the cryptography package.
"""
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IHX = ROOT / "firmware_c8051f320" / "build" / "main.ihx"
PORT = 10001
S51 = shutil.which("s51") or shutil.which("ucsim_51") or "s51"  # Debian names it ucsim_51
P0, P1, P2 = 0x80, 0x90, 0xA0   # SFR addresses, same on any 8051

sys.path.insert(0, str(ROOT / "SistemaAlarma8Zonas_PC"))
os.chdir(tempfile.mkdtemp())   # the app writes config/ and logs/ in the working directory
import alarm_system as app      # noqa: E402


class Simulator:
    def __init__(self):
        # generic 8051 at the firmware's 12 MHz, UART on a TCP port, running at once
        self.proc = subprocess.Popen(
            [S51, "-t", "51", "-X", "12M", "-S", f"port={PORT},raw", "-g", str(IHX)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.log = []
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self):
        for line in self.proc.stdout:
            self.log.append(line.rstrip())

    def set_port(self, sfr, value):
        # The firmware never writes P0..P2, so the latch value is what its reads see
        if self.proc.poll() is not None:
            raise RuntimeError(f"s51 exited with code {self.proc.returncode}")
        self.proc.stdin.write(f"set memory sfr 0x{sfr:02x} 0x{value:02x}\n")
        self.proc.stdin.flush()

    def stop(self):
        self.proc.kill()


def main():
    sim = Simulator()
    results = []
    lines = []

    def expect(name, wanted, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            try:
                lines.append(dev.receive_queue.get(timeout=0.2))
            except queue.Empty:
                pass
            if wanted in lines:
                results.append((name, wanted, "PASS"))
                return True
        results.append((name, wanted, "FAIL"))
        return False

    try:
        sec = app.SecurityManager()
        st = app.AlarmStateManager(sec)
        dev = app.AlarmDevice("127.0.0.1", PORT, sec, st)
        for _ in range(50):   # s51 needs a moment to open the port
            ok, msg = dev.connect()   # also sends E 0..E 7, as the app does on connect
            if ok:
                break
            time.sleep(0.2)
        else:
            print("connect failed:", msg, *sim.log[-20:], sep="\n")
            return 1

        expect("sync on connect", "E Z7")
        dev.command_queue.put("S")
        expect("status", "S 255 E:255 A:0 K:255")

        sim.set_port(P1, 0xF7)    # zone 3 loop opens
        expect("zone open", "Z3:0")
        expect("intrusion", "!Z3")
        sim.set_port(P2, 0xDF)    # zone 5 sensor wire cut
        expect("wire cut", "C5:0")
        dev.command_queue.put("D 6")
        expect("disable zone", "D Z6")
        dev.command_queue.put("R")
        expect("alarm reset", "R OK")
        dev.command_queue.put("S")
        expect("status after events", "S 247 E:191 A:0 K:223")
        sim.set_port(P0, 0xFE)    # IP-reset button held
        expect("IP reset (3 s hold)", "IP_RST", timeout=60)

        app_view = dev.get_zone_status(3)["in_alarm"] and dev.get_zone_status(5)["connected"] == 0
        results.append(("app state: zone 3 in alarm, zone 5 wire cut", "AlarmDevice.status",
                        "PASS" if app_view else "FAIL"))
        dev.disconnect()
    finally:
        sim.stop()
        print("--- s51 console (last lines) ---", *sim.log[-25:], sep="\n")

    print("Received from the firmware:", " | ".join(lines))
    print(f"\n{'Check':45} {'Expected':28} Result")
    for name, wanted, res in results:
        print(f"{name:45} {wanted:28} {res}")
    return 0 if all(r == "PASS" for _, _, r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
