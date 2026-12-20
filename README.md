# XPort Alarm System

[![Firmware](https://img.shields.io/badge/firmware-C8051F320-blue?logo=c)](firmware_c8051f320)
[![PC app](https://img.shields.io/badge/PC_app-Python_3.8+-yellow?logo=python)](SistemaAlarma8Zonas_PC)
[![Protocol](https://img.shields.io/badge/protocol-TCP%2FIP_over_XPort-green)](#uart--tcp-protocol)
[![License](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![Tests](https://github.com/techmiguel/xport-alarm-system/actions/workflows/tests.yml/badge.svg)](https://github.com/techmiguel/xport-alarm-system/actions/workflows/tests.yml)

Embedded security system with **8 alarm zones** on a Silicon Labs **C8051F320** microcontroller, Ethernet
connectivity through a **Lantronix XPort** module, and a **Python** desktop application for remote administration.

## Context

Commissioned by **CETA S.A.** in May 2025: an 8-zone alarm panel with wiring supervision, reachable over Ethernet, and a desktop application for the operators who monitor it. Miguel Angel González Muñoz ([@techmiguel](https://github.com/techmiguel)) was the lead developer. This repository holds the firmware (v3.0) and the PC application as delivered; the open-source build, the device simulator and the tests were added afterwards so the code can be built and checked without the original tools or hardware.

**Status: complete.** The panel was delivered in 2025 and the project is closed; no new hardware revision is planned.

## Features

| Feature | Detail |
|---|---|
| Alarm zones | 8 independent zones on **P1** |
| Sensor fault detection | 8 supervision lines on **P2** (cut or disconnected wire) |
| Connectivity | Ethernet TCP/IP through a **Lantronix XPort** (UART to Ethernet) |
| Hardware IP reset | Button on **P0.0**; hold for 3 s to restore the default IP |
| PC app | Python 3.8+, Tkinter GUI, cross-platform (user interface in Spanish) |
| Multiple devices | Each device identified by a name bound to its IP |
| History | Event log with filters, exportable to CSV |
| Access control | User authentication with roles (admin / operator) |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    EMBEDDED HARDWARE                        │
│                                                             │
│  P1[0..7]  ──► alarm sensors (normally closed loop)         │
│  P2[0..7]  ──► sensor disconnection detectors               │
│                (1 = connected, 0 = fault / cut wire)        │
│  P0.0      ──► IP reset button (active low, hold 3 s)       │
│  P0.4/P0.5 ──► UART0 ──► XPort ──► Ethernet TCP/IP          │
│                                                             │
│                 [C8051F320 @ 12 MHz]                        │
└─────────────────────┬───────────────────────────────────────┘
                      │ TCP/IP, port 10001
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                PC APPLICATION (Python + Tkinter)            │
│                                                             │
│  • Real-time monitoring of the 8 zones                      │
│  • State: normal / alarm / sensor disconnected              │
│  • Enable or disable each zone                              │
│  • Device names per IP                                      │
│  • Event history with filters and CSV export                │
│  • Multi-user authentication (admin / operator)             │
│  • Automatic reconnection                                   │
└─────────────────────────────────────────────────────────────┘
```

## UART / TCP protocol

The firmware sends plain-text messages terminated by `\r\n`; the PC application parses them in real time.

### Unsolicited messages (firmware → PC)

| Message | Meaning |
|---|---|
| `Z<n>:<s>` | Zone `n` (0–7) changed state: `s=1` normal, `s=0` open |
| `!Z<n>` | Alarm triggered in zone `n` |
| `C<n>:<s>` | Zone `n` sensor connectivity: `s=1` connected, `s=0` disconnected |
| `IP_RST` | IP reset button held for 3 seconds |

### Commands (PC → firmware)

| Command | Response | Description |
|---|---|---|
| `S` | `S <zones> E:<enabled> A:<alarm> K:<connected>` | Full system status |
| `R` | `R OK` | Reset the active alarm |
| `E <n>` | `E Z<n>` | Enable zone `n` |
| `D <n>` | `D Z<n>` | Disable zone `n` |
| `H` | `H S=Status R=Reset...` | Help |

> All values in the `S` response are decimal. `K` is the connectivity mask: bit `i` = 1 → zone `i` sensor connected.

## Repository layout

```
xport-alarm-system/
├── firmware_c8051f320/
│   ├── main.c                      # firmware (C, Keil C51 or SDCC)
│   ├── c8051f320_sdcc.h            # register definitions for SDCC
│   ├── Makefile                    # SDCC build
│   ├── Alarma_XPort_8051F320.wsp   # Keil uVision workspace
│   └── Alarma_XPort_8051F320.hex   # compiled image, ready to flash
├── SistemaAlarma8Zonas_PC/
│   ├── alarm_system.py             # PC application
│   ├── requirements.txt            # Python dependencies
│   ├── build_exe.bat               # builds a Windows .exe with PyInstaller
│   └── alarm_icon.ico              # application icon
├── tools/device_sim.py              # alarm unit simulator (TCP 10001)
├── tests/                          # pytest suite for the PC application
└── README.md
```

## Hardware requirements

- Silicon Labs **C8051F320** microcontroller
- **Lantronix XPort** Ethernet module (TCP server on port 10001)
- 8 alarm sensors (normally closed loop) on **P1.0 – P1.7**
- 8 disconnection detector circuits on **P2.0 – P2.7**: logic `1` = sensor connected, logic `0` = sensor
  disconnected or wire cut
- IP reset push button on **P0.0** (to GND, internal pull-up)

## PC application

Requires Python 3.8+ and a network route to the XPort.

```bash
git clone https://github.com/techmiguel/xport-alarm-system.git
cd xport-alarm-system/SistemaAlarma8Zonas_PC
pip install -r requirements.txt
python alarm_system.py
```

Windows executable: run `build_exe.bat`; the output is `dist/SistemaAlarma.exe`.

On first run the application creates the administrator account `admin` / `admin123`.
The first login with that password opens a mandatory change (8 characters minimum) before anything else is shown; the change is recorded in the event history.
Accounts created from the login screen are operators; only a signed-in administrator can create another administrator.

### Running without hardware

`tools/device_sim.py` speaks the same protocol as the firmware on TCP port 10001, so the application can be tried on one PC:

```bash
python tools/device_sim.py          # then connect the app to 127.0.0.1
> open 3                            # zone 3 loop opens: Z3:0 and !Z3
> cut 5                             # zone 5 wiring cut: C5:0
> iprst                             # IP-reset button held for 3 s
```

![PC application connected to the simulator: zones 3 and 6 open, zone 5 sensor wiring cut](docs/img/app-simulator.jpg)

### Tests

```bash
pip install cryptography pytest
pytest tests
```

The suite covers protocol parsing, users and roles, the event history and CSV file, and the TCP link to the simulator (including automatic reconnection). CI runs it on Linux and Windows.

## Firmware

1. Open `firmware_c8051f320/Alarma_XPort_8051F320.wsp` in **Keil uVision** (C8051F320 support).
2. Build the project.
3. Flash `Alarma_XPort_8051F320.hex` with the Silicon Labs programmer.

### Open-source build (SDCC)

```
cd firmware_c8051f320
make            # writes build/main.hex
```

CI builds it on every push and fails on compiler warnings. Code size: 1638 bytes with SDCC 4.5.0, against 1433 bytes in the Keil `.hex`.

The SDCC image has not been run on hardware yet. `Delay_1ms()` is a busy loop, so its timing depends on the compiler: the 50 ms debounce and the 3 s IP-reset hold are not yet measured for the SDCC build. Flash the Keil `.hex` for real installations.

### End-to-end test without hardware

```bash
sudo apt install sdcc sdcc-ucsim
make -C firmware_c8051f320
python tools/e2e_sim.py
```

`tools/e2e_sim.py` runs the SDCC image in the uCsim 8051 simulator with its UART on TCP 10001, connects the PC application's protocol layer (`AlarmDevice`) to it, and drives P0/P1/P2 from the simulator console. It checks the zone sync on connect, `S`, `Z3:0` and `!Z3` on an open loop, `C5:0` on a cut wire, `D`, `R`, the status after those events and `IP_RST` after the 3 s button hold. CI runs it after every build.

What the simulator does not reproduce (it models a generic 8051, not the C8051F320):

- oscillator, crossbar, watchdog and `CKCON`: Timer 1 runs at SYSCLK/12, so the simulated baud rate differs (irrelevant over TCP);
- the inputs are set through the port latches, not real pins, and debounce times are simulator time;
- the boot banner is sent before the application connects, so it is not checked;
- the XPort itself (TCP stands in for it) and the electrical side of the loops.
- uCsim sends one line of its own terminal text when the link opens; the application ignores it.

## XPort configuration

- **Mode:** TCP server
- **Local port:** `10001`
- **Serial:** `9600` baud, `8N1`
- **IP:** static address on the local network

The hardware reset (button on P0.0) sends `IP_RST` to the PC application; reconnect manually using the device's
default IP.

## License

[MIT](LICENSE).
