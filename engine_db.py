import sqlite3, json
from datetime import datetime
import aprslib

DB_PATH = "aprs_chat.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_extra_tables():
    conn = get_db()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS packets (id INTEGER PRIMARY KEY AUTOINCREMENT, via TEXT, from_call TEXT, to_call TEXT, path TEXT, pkt_type TEXT, raw_tnc2 TEXT, parsed_json TEXT, timestamp TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS stations (callsign TEXT PRIMARY KEY, lat REAL, lon REAL, symbol_table TEXT, symbol_code TEXT, comment TEXT, speed REAL, course REAL, altitude REAL, weather_json TEXT, telemetry_json TEXT, via TEXT, last_heard TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS bulletins (id INTEGER PRIMARY KEY AUTOINCREMENT, bln_id TEXT, from_call TEXT, body TEXT, via TEXT, timestamp TEXT)")
    conn.commit()
    conn.close()

def decode_and_store(via, raw_tnc2):
    try:
        parsed = aprslib.parse(raw_tnc2)
    except Exception as e:
        parsed = {"from": raw_tnc2.split(">")[0], "format": "raw", "raw": raw_tnc2, "error": str(e)}
    conn = get_db()
    c = conn.cursor()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    fc = parsed.get("from", "").upper()
    tc = parsed.get("to", "").upper()
    path = ",".join(parsed.get("path", []))
    ptype = parsed.get("format", "raw")
    c.execute("INSERT INTO packets (via, from_call, to_call, path, pkt_type, raw_tnc2, parsed_json, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (via, fc, tc, path, ptype, raw_tnc2, json.dumps(parsed, default=str), ts))
    c.execute("DELETE FROM packets WHERE id NOT IN (SELECT id FROM packets ORDER BY id DESC LIMIT 1000)")
    if fc and "latitude" in parsed:
        c.execute("INSERT OR REPLACE INTO stations (callsign, lat, lon, symbol_table, symbol_code, comment, speed, course, altitude, weather_json, telemetry_json, via, last_heard) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (fc, parsed.get("latitude"), parsed.get("longitude"), parsed.get("symbol_table"), parsed.get("symbol"), parsed.get("comment", ""), parsed.get("speed"), parsed.get("course"), parsed.get("altitude"), json.dumps(parsed.get("weather")) if "weather" in parsed else None, json.dumps(parsed.get("telemetry")) if "telemetry" in parsed else None, via, ts))
    conn.commit()
    conn.close()
    return parsed
