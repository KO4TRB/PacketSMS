import engine_db
import socket, threading, time, sqlite3, re
from datetime import datetime
from flask import Flask, render_template, request, jsonify

MY_CALL = "N0CALL-7"
PASSCODE = "00000"
DIGI_PATH = "WIDE1-1,WIDE2-1"
KISS_HOST, KISS_PORT = "127.0.0.1", 8001
APRSIS_HOST, APRSIS_PORT = "rotate.aprs2.net", 14580
DB_PATH = "aprs_chat.db"
try:
    from config import *
except ImportError:
    pass


app = Flask(__name__, static_folder="/home/ko4trb/aprs-chat/static")
kiss_sock = aprsis_sock = None
kiss_lock, aprsis_lock = threading.Lock(), threading.Lock()
tx_mode = "APRS-IS"
msg_counter = 1

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, peer TEXT, direction TEXT, body TEXT, msg_id TEXT, status TEXT, via TEXT, timestamp TEXT)")
    try: c.execute("ALTER TABLE messages ADD COLUMN via TEXT DEFAULT 'RF'")
    except Exception: pass
    conn.commit(); conn.close()

def log_message(peer, direction, body, msg_id="", status="sent", via="RF"):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    ts = datetime.now().strftime("%H:%M:%S")
    c.execute("INSERT INTO messages (peer, direction, body, msg_id, status, via, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?)", (peer.upper(), direction, body, msg_id, status, via, ts))
    rid = c.lastrowid; conn.commit(); conn.close()
    return rid

def mark_acked(peer, msg_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE messages SET status='acked' WHERE peer=? AND msg_id=? AND direction='out'", (peer.upper(), msg_id))
    conn.commit(); conn.close()

def encode_ax25_addr(call_ssid, is_last=False):
    parts = call_ssid.upper().split("-")
    call = parts[0].ljust(6)[:6]
    ssid = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    enc = bytearray([ord(c) << 1 for c in call])
    enc.append(0x60 | ((ssid & 0x0F) << 1) | (0x01 if is_last else 0x00))
    return bytes(enc)

def decode_ax25_addr(raw7):
    call = "".join([chr(b >> 1) for b in raw7[:6]]).strip()
    ssid = (raw7[6] >> 1) & 0x0F
    return f"{call}-{ssid}" if ssid > 0 else call

def send_rf_packet(info_text):
    dest = encode_ax25_addr("APZ001", False)
    src = encode_ax25_addr(MY_CALL, False)
    parts = [p.strip() for p in DIGI_PATH.split(",") if p.strip()]
    pbytes = b"".join([encode_ax25_addr(p, i == len(parts)-1) for i, p in enumerate(parts)])
    if not parts: src = encode_ax25_addr(MY_CALL, True)
    ax25 = dest + src + pbytes + b"\x03\xf0" + info_text.encode("ascii", errors="ignore")
    esc = ax25.replace(b"\xdb", b"\xdb\xdd").replace(b"\xc0", b"\xdb\xdc")
    with kiss_lock:
        if kiss_sock:
            try: kiss_sock.sendall(b"\xc0\x00" + esc + b"\xc0"); return True
            except Exception as e: print(f"[RF TX Error] {e}")
    return False

def send_aprsis_packet(info_text):
    pkt = f"{MY_CALL}>APZ001,TCPIP*:{info_text}\r\n".encode("ascii", errors="ignore")
    with aprsis_lock:
        if aprsis_sock:
            try: aprsis_sock.sendall(pkt); return True
            except Exception as e: print(f"[APRS-IS TX Error] {e}")
    return False

def send_via_mode(info_text, mode):
    return send_aprsis_packet(info_text) if mode == "APRS-IS" else send_rf_packet(info_text)

def process_aprs_info(src, info, via):
    if info.startswith(":") and len(info) >= 11 and info[10] == ":":
        target = info[1:10].strip().upper()
        content = info[11:]
        my_base = MY_CALL.split("-")[0].upper()
        if target in (MY_CALL.upper(), my_base):
            if content.startswith("ack"):
                mark_acked(src, content[3:].strip())
            elif not content.startswith("rej"):
                text_part, msg_id = (content.rsplit("{", 1) + [""])[:2]
                msg_id = msg_id.strip()[:5]
                log_message(src, "in", text_part, msg_id, "received", via)
                if msg_id:
                    send_via_mode(f":{src.ljust(9)[:9]}:ack{msg_id}", via)

def retry_worker(row_id, peer, payload, msg_id, mode):
    for delay in [12, 25, 40]:
        time.sleep(delay)
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT status FROM messages WHERE id=?", (row_id,)).fetchone()
        conn.close()
        if not row or row[0] == "acked": return
        send_via_mode(payload, mode)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE messages SET status='unacked' WHERE id=? AND status!='acked'", (row_id,))
    conn.commit(); conn.close()

def handle_kiss_frame(frame):
    if len(frame) < 16: return
    ax25 = frame[1:]
    idx, addrs = 0, []
    while idx + 7 <= len(ax25):
        addrs.append(decode_ax25_addr(ax25[idx:idx+7]))
        last = (ax25[idx+6] & 0x01) == 1
        idx += 7
        if last: break
    if len(addrs) >= 2 and idx + 2 <= len(ax25):
        info = ax25[idx+2:].decode("ascii", errors="ignore").strip(); digis = ",".join(addrs[2:]); engine_db.decode_and_store("RF", f"{addrs[1]}>{addrs[0]}{("," + digis) if digis else ""}:{info}"); process_aprs_info(addrs[1], info, "RF")

def kiss_listener():
    global kiss_sock
    while True:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((KISS_HOST, KISS_PORT))
            with kiss_lock: kiss_sock = s
            print(f"[Connected] Direwolf KISS at {KISS_HOST}:{KISS_PORT}")
            buf = bytearray()
            while True:
                data = s.recv(1024)
                if not data: break
                buf.extend(data)
                while b"\xc0" in buf:
                    st = buf.find(b"\xc0")
                    en = buf.find(b"\xc0", st + 1)
                    if en == -1: break
                    raw = bytes(buf[st+1:en]); del buf[:en+1]
                    if raw: handle_kiss_frame(raw.replace(b"\xdb\xdc", b"\xc0").replace(b"\xdb\xdd", b"\xdb"))
        except Exception:
            with kiss_lock: kiss_sock = None
            time.sleep(5)

def aprsis_listener():
    global aprsis_sock
    my_base = MY_CALL.split("-")[0].upper()
    while True:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((APRSIS_HOST, APRSIS_PORT))
            s.sendall(f"user {MY_CALL} pass {PASSCODE} vers PiAPRSChat 1.0 filter g/{my_base}* r/36.47/-81.13/50\r\n".encode("ascii"))
            with aprsis_lock: aprsis_sock = s
            print(f"[Connected] APRS-IS at {APRSIS_HOST}:{APRSIS_PORT}")
            for line in s.makefile("r", encoding="ascii", errors="ignore"):
                line = line.strip()
                if line and not line.startswith("#") and ">" in line and ":" in line:
                    engine_db.decode_and_store("APRS-IS", line); process_aprs_info(line.split(">", 1)[0].strip().upper(), line.split(":", 1)[1], "APRS-IS")
        except Exception as e:
            print(f"[APRS-IS Reconnecting] {e}")
            with aprsis_lock: aprsis_sock = None
            time.sleep(5)

@app.route("/")
def index(): return render_template("index.html", my_call=MY_CALL)


try:
    from config import LAT, LON, SYMBOL_TABLE, SYMBOL_CODE, BEACON_COMMENT, BEACON_INTERVAL_MIN
except Exception:
    LAT, LON, SYMBOL_TABLE, SYMBOL_CODE, BEACON_COMMENT, BEACON_INTERVAL_MIN = "3628.52N", "08107.70W", "/", "-", "PacketSMS", 30

beacon_enabled = True

def send_position_beacon():
    if not LAT or not LON:
        return False
    pkt = f"!{LAT}{SYMBOL_TABLE}{LON}{SYMBOL_CODE}{BEACON_COMMENT}"
    return send_via_mode(pkt, tx_mode)

def beacon_worker():
    while True:
        interval = BEACON_INTERVAL_MIN if (BEACON_INTERVAL_MIN and BEACON_INTERVAL_MIN > 0) else 30
        time.sleep(interval * 60)
        if beacon_enabled:
            send_position_beacon()

@app.route("/api/beacon/toggle", methods=["POST"])
def toggle_beacon():
    global beacon_enabled
    beacon_enabled = not beacon_enabled
    sent = send_position_beacon() if beacon_enabled else False
    return jsonify({"enabled": beacon_enabled, "sent": sent})

@app.route("/api/mode", methods=["POST"])
def set_mode():
    global tx_mode
    m = request.json.get("mode")
    if m in ("RF", "APRS-IS"): tx_mode = m
    return jsonify({"mode": tx_mode})

@app.route("/api/state")
def get_state():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT id, peer, direction, body, msg_id, status, via, timestamp FROM messages ORDER BY id ASC").fetchall()
    conn.close()
    threads = {}
    for r in rows:
        threads.setdefault(r[1], []).append({"id": r[0], "peer": r[1], "dir": r[2], "body": r[3], "msg_id": r[4], "status": r[5], "via": r[6], "ts": r[7]})
    return jsonify({"rf_connected": kiss_sock is not None, "is_connected": aprsis_sock is not None, "tx_mode": tx_mode, "beacon_enabled": beacon_enabled, "my_call": MY_CALL, "threads": threads})

@app.route("/api/send", methods=["POST"])
def send_msg():
    global msg_counter
    data = request.json
    peer = re.sub(r"[^A-Z0-9\-]", "", data.get("to", "").upper())[:9]
    text = re.sub(r"[|~{]", "", data.get("text", "")).strip()[:67]
    if not peer or not text: return jsonify({"ok": False}), 400
    msg_id = f"{msg_counter:02d}"
    msg_counter = (msg_counter % 99) + 1
    payload = f":{peer.ljust(9)[:9]}:{text}{{{msg_id}"
    sent = send_via_mode(payload, tx_mode)
    rid = log_message(peer, "out", text, msg_id, "retrying" if sent else "tx_error", tx_mode)
    if sent: threading.Thread(target=retry_worker, args=(rid, peer, payload, msg_id, tx_mode), daemon=True).start()
    return jsonify({"ok": sent})

import routes_extra; routes_extra.register_routes(app); routes_extra.register_tile_cache(app); routes_extra.register_tracks(app); routes_extra.register_objects(app); routes_extra.register_delete_chat(app); routes_extra.register_bulletins(app)
if __name__ == "__main__":
    threading.Thread(target=beacon_worker, daemon=True).start()
    init_db()
    engine_db.init_extra_tables()
    threading.Thread(target=kiss_listener, daemon=True).start()
    threading.Thread(target=aprsis_listener, daemon=True).start()
    app.run(host="0.0.0.0", port=5050, debug=False)
