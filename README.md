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

## Viewing on Your Phone (iPhone & Android)

**PacketSMS** runs a web server on port `5050` across your local network (`0.0.0.0:5050`), so you can use it from any phone or tablet on the same Wi-Fi network or Raspberry Pi field hotspot:

1. **Start PacketSMS** on your Pi via the desktop icon, `./launch.sh`, or in the background:
   ```bash
   nohup ./venv/bin/python app.py > server.log 2>&1 &
   ```
2. **Connect to the Same Network:** Ensure your phone and Raspberry Pi are connected to the same home Wi-Fi or portable hotspot.
3. **Open in Mobile Browser:** Open Safari (iPhone) or Chrome (Android) and enter:
   - `http://<PI-IP-ADDRESS>:5050` *(find your Pi's IP by running `hostname -I` on the Pi)*
   - Or `http://<PI-HOSTNAME>.local:5050` *(e.g., `http://raspberrypi.local:5050`)*
4. **Add to Home Screen (Recommended):**
   - **iPhone (Safari):** Tap the **Share** icon (`↑`) -> **Add to Home Screen**.
   - **Android (Chrome):** Tap the **Menu** icon (`⋮`) -> **Add to Home screen**.

## What's New in v1.2
- **Full APRS Packet Engine (`aprslib`):** Decodes positions, Mic-E, weather (`WX`), telemetry, objects, and bulletins.
- **Live & Offline Map (Leaflet):** Auto-caches viewed OpenStreetMap tiles locally (`tiles/`) for off-grid POTA & emergency ops.
- **Tactical APRS Objects & Range Rings:** Click anywhere on the map to drop/kill APRS Objects (`;`), view 5/15/30 mi RF rings, and track station breadcrumb trails.
- **Stations, Weather & Bulletins:** Live distance/bearing sorting, °F/mph weather readouts, `BLN0`–`BLN9` / `NWS` bulletins, and raw TNC2 packet monitor.
