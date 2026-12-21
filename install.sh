#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=========================================="
echo "       PacketSMS Interactive Setup        "
echo "=========================================="

read -p "Enter your Callsign-SSID (e.g. N0CALL-7): " CALLSIGN
CALLSIGN=$(echo "$CALLSIGN" | tr '[:lower:]' '[:upper:]')
BASE_CALL=$(echo "$CALLSIGN" | cut -d'-' -f1)

CALC_PASS=$(python3 -c "c='$BASE_CALL'; h=0x73e2; [h:=h^(ord(c[i])<<8 if i%2==0 else ord(c[i])) for i in range(len(c))]; print(h&0x7fff)")
read -p "APRS-IS Passcode [Press Enter for $CALC_PASS]: " PASSCODE
PASSCODE=${PASSCODE:-$CALC_PASS}

read -p "Latitude (DDMM.MMN, e.g. 3628.52N, or blank to skip beacon): " LAT
LAT=$(echo "$LAT" | tr '[:lower:]' '[:upper:]')
if [ -n "$LAT" ]; then
    read -p "Longitude (DDDMM.MMW, e.g. 08107.70W): " LON
    LON=$(echo "$LON" | tr '[:lower:]' '[:upper:]')
    read -p "Beacon interval in minutes (0 = manual only): " BEACON_INT
fi
BEACON_INT=${BEACON_INT:-30}

echo "--> Writing config.py..."
cat << EOF_CFG > "$DIR/config.py"
MY_CALL="$CALLSIGN"
PASSCODE="$PASSCODE"
DIGI_PATH="WIDE1-1,WIDE2-1"
KISS_HOST="127.0.0.1"
KISS_PORT=8001
APRSIS_HOST="rotate.aprs2.net"
APRSIS_PORT=14580
LAT="$LAT"
LON="$LON"
SYMBOL_TABLE="/"
SYMBOL_CODE="-"
BEACON_COMMENT="PacketSMS APRS Messenger"
BEACON_INTERVAL_MIN=$BEACON_INT
EOF_CFG

echo "--> Setting up Python virtual environment & dependencies..."
python3 -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --upgrade pip
"$DIR/venv/bin/pip" install -q flask aprslib
chmod +x "$DIR/launch.sh"

echo "--> Creating Desktop & Application Menu shortcuts..."
mkdir -p ~/.local/share/applications
cat << EOF_DESK > ~/.local/share/applications/PacketSMS.desktop
[Desktop Entry]
Name=PacketSMS
Comment=SMS-Style APRS RF & APRS-IS Messenger
Exec=$DIR/launch.sh
Icon=$DIR/packetsms.svg
Terminal=false
Type=Application
Categories=Network;HamRadio;
EOF_DESK
chmod +x ~/.local/share/applications/PacketSMS.desktop
if [ -d ~/Desktop ]; then
    cp ~/.local/share/applications/PacketSMS.desktop ~/Desktop/PacketSMS.desktop
    chmod +x ~/Desktop/PacketSMS.desktop
fi

echo ""
echo "=========================================="
echo "PacketSMS setup complete!"
echo "Launch from your Desktop icon or run: $DIR/launch.sh"
echo "=========================================="
