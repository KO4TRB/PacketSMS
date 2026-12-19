# PacketSMS
A lightweight, SMS-style APRS web messenger for Raspberry Pi & Linux that connects simultaneously to **Direwolf (KISS TCP)** for local RF and **APRS-IS (`rotate.aprs2.net`)** for internet routing.

## Features
- **Threaded SMS-style UI** inspired by PinPoint APRS and aprs.fi
- **Dual-mode TX switcher** (`TX: RF` via Direwolf or `TX: APRS-IS`) while listening to both simultaneously
- **Automatic ACKs & smart retries** with live delivery status (`✓ ACK`, `↻ Sending...`, `⚠ No ACK`)
- **Strict 67-character counter** with APRS-illegal character filtering
- **Built-in Web Audio chime** with header mute toggle
- **Quick-reply macros** for `ANSRVR`, `WXBOT`, and `WHO-IS`

## Quick Install

1. Clone the repository and run the interactive installer:
```bash
git clone https://github.com/KO4TRB/PacketSMS.git
cd PacketSMS
./install.sh
```
2. Launch **PacketSMS** from your desktop icon or run `./launch.sh`.
