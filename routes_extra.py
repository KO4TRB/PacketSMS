from flask import jsonify
from engine_db import get_db

def register_routes(app):
    @app.route("/api/packets")
    def api_packets():
        conn = get_db()
        rows = conn.execute("SELECT * FROM packets ORDER BY id DESC LIMIT 100").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    @app.route("/api/stations")
    def api_stations():
        conn = get_db()
        rows = conn.execute("SELECT * FROM stations ORDER BY last_heard DESC").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

import os, urllib.request
from flask import send_file, abort

TILE_DIR = "/home/ko4trb/aprs-chat/tiles"

def register_tile_cache(app):
    @app.route("/tiles/<int:z>/<int:x>/<int:y>.png")
    def tile_proxy(z, x, y):
        tile_path = os.path.join(TILE_DIR, str(z), str(x), f"{y}.png")
        if os.path.exists(tile_path):
            return send_file(tile_path, mimetype="image/png")
        os.makedirs(os.path.dirname(tile_path), exist_ok=True)
        url = f"https://tile.openstreetmap." + f"org/{z}/{x}/{y}.png"
        req = urllib.request.Request(url, headers={"User-Agent": "PacketSMS-APRS/2.0 (KO4TRB)"})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp, open(tile_path, "wb") as out:
                out.write(resp.read())
            return send_file(tile_path, mimetype="image/png")
        except Exception:
            abort(404)

import json

def register_tracks(app):
    @app.route("/api/tracks")
    def api_tracks():
        conn = get_db()
        rows = conn.execute("SELECT from_call, via, parsed_json, timestamp FROM packets ORDER BY id ASC LIMIT 1000").fetchall()
        conn.close()
        tracks = {}
        for r in rows:
            try:
                p = json.loads(r["parsed_json"] or "{}")
                if "latitude" in p and "longitude" in p:
                    pts = tracks.setdefault(r["from_call"], {"via": r["via"], "pts": []})
                    coord = [round(p["latitude"], 5), round(p["longitude"], 5)]
                    if not pts["pts"] or pts["pts"][-1] != coord:
                        pts["pts"].append(coord)
            except Exception:
                pass
        return jsonify({k: v for k, v in tracks.items() if len(v["pts"]) > 1})

from datetime import datetime, timezone

def to_aprs_lat(lat):
    hemi = "N" if lat >= 0 else "S"
    lat = abs(lat)
    deg = int(lat)
    mins = (lat - deg) * 60
    return f"{deg:02d}{mins:05.2f}{hemi}"

def to_aprs_lon(lon):
    hemi = "E" if lon >= 0 else "W"
    lon = abs(lon)
    deg = int(lon)
    mins = (lon - deg) * 60
    return f"{deg:03d}{mins:05.2f}{hemi}"

def register_objects(app):
    @app.route("/api/object", methods=["POST"])
    def api_object():
        from flask import request
        import app as main_app
        d = request.json or {}
        name = "".join(c for c in d.get("name", "") if 32 <= ord(c) <= 126)[:9].ljust(9)
        if not name.strip():
            return jsonify({"ok": False, "error": "Name required"}), 400
        lat = float(d.get("lat", 0))
        lon = float(d.get("lon", 0))
        sym_t = (d.get("sym_table") or "/")[0]
        sym_c = (d.get("sym_code") or "r")[0]
        comment = d.get("comment", "")[:43]
        alive = "*" if d.get("alive", True) else "_"
        ts = datetime.now(timezone.utc).strftime("%d%H%Mz")
        pkt = f";{name}{alive}{ts}{to_aprs_lat(lat)}{sym_t}{to_aprs_lon(lon)}{sym_c}{comment}"
        ok = main_app.send_via_mode(pkt, main_app.tx_mode)
        return jsonify({"ok": ok, "packet": pkt})

def register_delete_chat(app):
    @app.route("/api/thread/<peer>", methods=["DELETE"])
    def api_delete_thread(peer):
        conn = get_db()
        conn.execute("DELETE FROM messages WHERE peer=?", (peer.upper(),))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

def register_bulletins(app):
    @app.route("/api/bulletins", methods=["GET", "POST"])
    def api_bulletins():
        from flask import request
        import app as main_app
        conn = get_db()
        if request.method == "POST":
            d = request.json or {}
            bln_id = "".join(c for c in d.get("bln_id", "BLN0").upper() if c.isalnum())[:9]
            body = d.get("body", "").strip()[:67]
            if not bln_id or not body:
                conn.close()
                return jsonify({"ok": False}), 400
            pkt = f":{bln_id.ljust(9)[:9]}:{body}"
            ok = main_app.send_via_mode(pkt, main_app.tx_mode)
            ts = datetime.now().strftime("%H:%M:%S")
            conn.execute("INSERT INTO bulletins (bln_id, from_call, body, via, timestamp) VALUES (?, ?, ?, ?, ?)", (bln_id, main_app.MY_CALL, body, main_app.tx_mode, ts))
            conn.commit()
            conn.close()
            return jsonify({"ok": ok})
        rows = conn.execute("SELECT * FROM bulletins ORDER BY id DESC LIMIT 100").fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])
