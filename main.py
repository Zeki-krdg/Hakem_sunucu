from importlib import metadata
from importlib import metadata
from importlib import metadata
from importlib import metadata
from importlib import metadata
from datetime import datetime, UTC
from asyncio import taskgroups
from flask import Flask, request, jsonify, render_template, redirect
from datetime import datetime
import time
import random
import json
import os
from flask_cors import CORS
import webbrowser
from functools import wraps
import queue
from flask import Response

update_listeners = []

app = Flask(__name__)
CORS(app)  # CORS support for local tests

# Flask'ın JSON yanıtlarında anahtar sırasını alfabetik olarak sıralamasını engelliyoruz
app.json.sort_keys = False
app.config['JSON_SORT_KEYS'] = False

# Dosya Yolları
TEAMS_FILE = os.path.join(os.path.dirname(__file__), 'teams_config.json')
EVENTS_FILE = os.path.join(os.path.dirname(__file__), 'events.json')
CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'server_config.json')

# Takımları Yükle
def load_teams():
    try:
        if os.path.exists(TEAMS_FILE):
            with open(TEAMS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading teams config: {e}")
    return []

# Sunucu Konfigürasyonunu Yükle
def load_server_config():
    default_config = {
        "hss_aktif": False,
        "qr_verisi": {
            "qrEnlem": 38.326601,
            "qrBoylam": 38.432232,
            "qrMetni": "teknofest2026"
        },
        "hss_verisi": [
            {"id": 0, "hssEnlem": 38.338302, "hssBoylam": 38.442473, "hssYaricap": 200},
            {"id": 1, "hssEnlem": 38.334993, "hssBoylam": 38.452730, "hssYaricap": 550},
            {"id": 2, "hssEnlem": 38.339376, "hssBoylam": 38.426248, "hssYaricap": 200},
            {"id": 3, "hssEnlem": 38.324199, "hssBoylam": 38.440997, "hssYaricap": 80}
        ]
    }
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                # Merge default config keys if missing
                data = json.load(f)
                for k, v in default_config.items():
                    if k not in data:
                        data[k] = v
                return data
    except Exception as e:
        print(f"Error loading server config: {e}")
    return default_config

def save_server_config():
    try:
        config = {
            "hss_aktif": server_state["hss_aktif"],
            "qr_verisi": server_state["qr_verisi"],
            "hss_verisi": server_state["hss_verisi"]
        }
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving server config: {e}")

# Olayları (Kilitlenme/Kamikaze) Yükle ve Kaydet
def load_events():
    try:
        if os.path.exists(EVENTS_FILE):
            with open(EVENTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading events: {e}")
    return []

def save_event_to_file(event):
    try:
        events = load_events()
        events.append(event)
        with open(EVENTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(events, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving event: {e}")

# Sunucu Hafızası İlk Kurulum
initial_config = load_server_config()
server_state = {
    "takimlar": {"2": {}, "3": {}, "4": {}},
    "loglar": [],
    "olaylar": load_events(),
    "hss_verisi": initial_config["hss_verisi"],
    "hss_aktif": initial_config["hss_aktif"],
    "qr_verisi": initial_config["qr_verisi"],
    "gelen_telemetri": {"durum": "Veri Bekleniyor..."},
    "son_telemetri_zamanlari": {},
    "son_kilitlenme": {},
    "son_video_frame": None
}

# Oturum Kayıtları (IP -> takim_numarasi)
authenticated_ips = {}
def get_sunucu_saati():
    now = datetime.now(UTC)

    return {
        "gun": now.day,
        "saat": now.hour,
        "dakika": now.minute,
        "saniye": now.second,
        "milisaniye": int(now.microsecond / 1000)
    }

def add_log(status_code, message):
    zaman = get_sunucu_saati()
    color = "text-success" if status_code == 200 else "text-danger" if status_code >= 400 else "text-warning"
    log_line = f"[{zaman['saat']:02d}:{zaman['dakika']:02d}:{zaman['saniye']:02d}] <span class='{color}'>[{status_code}]</span> {message}"
    server_state["loglar"].insert(0, log_line)
    if len(server_state["loglar"]) > 50:
        server_state["loglar"].pop()
from collections import OrderedDict

def validate_strict_keys(data):
    # JSON'u OrderedDict ile yükle, sırayı koru
    if not isinstance(data, OrderedDict):
        data = OrderedDict(data)

    gelen_anahtarlar = list(data.keys())

    BEKLENEN_ANAHTARLAR = [
        "takim_numarasi",
        "iha_enlem",
        "iha_boylam",
        "iha_irtifa",
        "iha_dikilme",
        "iha_yonelme",
        "iha_yatis",
        "iha_hiz",
        "iha_batarya",
        "iha_otonom",
        "iha_kilitlenme",
        "hedef_merkez_X",
        "hedef_merkez_Y",
        "hedef_genislik",
        "hedef_yukseklik",
        "gps_saati"
    ]

    BEKLENEN_GPS_ANAHTARLARI = ["saat", "dakika", "saniye", "milisaniye"]

    BEKLENEN_TIPLER = {
        "takim_numarasi": (int,),
        "iha_enlem":      (int, float),
        "iha_boylam":     (int, float),
        "iha_irtifa":     (int, float),
        "iha_dikilme":    (int, float),
        "iha_yonelme":    (int, float),
        "iha_yatis":      (int, float),
        "iha_hiz":        (int, float),
        "iha_batarya":    (int,),
        "iha_otonom":     (int,),
        "iha_kilitlenme": (int,),
        "hedef_merkez_X": (int,),
        "hedef_merkez_Y": (int,),
        "hedef_genislik": (int,),
        "hedef_yukseklik":(int,),
    }

    # 1. Anahtar listesi ve sırası tam eşleşmeli
    if gelen_anahtarlar != BEKLENEN_ANAHTARLAR:
        eksik = [k for k in BEKLENEN_ANAHTARLAR if k not in data]
        fazla = [k for k in gelen_anahtarlar if k not in BEKLENEN_ANAHTARLAR]
        if eksik:
            return False, f"Eksik alan(lar): {eksik}"
        if fazla:
            return False, f"Fazla/bilinmeyen alan(lar): {fazla}"
        return False, f"Anahtar sırası yanlış. Beklenen: {BEKLENEN_ANAHTARLAR}, Gelen: {gelen_anahtarlar}"

    # 2. Her alanın veri tipi kontrolü
    for alan, tipler in BEKLENEN_TIPLER.items():
        if not isinstance(data[alan], tipler):
            return False, f"{alan} veri tipi hatalı (gelen: {type(data[alan]).__name__})"

    # 3. gps_saati: obje olmalı
    gps = data.get("gps_saati", {})
    if not isinstance(gps, dict):
        return False, "gps_saati bir JSON objesi olmalıdır"

    # 4. gps_saati anahtar sırası tam eşleşmeli
    gelen_gps_anahtarlar = list(gps.keys())
    if gelen_gps_anahtarlar != BEKLENEN_GPS_ANAHTARLARI:
        eksik_gps = [k for k in BEKLENEN_GPS_ANAHTARLARI if k not in gps]
        fazla_gps = [k for k in gelen_gps_anahtarlar if k not in BEKLENEN_GPS_ANAHTARLARI]
        if eksik_gps:
            return False, f"gps_saati eksik alan(lar): {eksik_gps}"
        if fazla_gps:
            return False, f"gps_saati fazla alan(lar): {fazla_gps}"
        return False, f"gps_saati anahtar sırası yanlış. Beklenen: {BEKLENEN_GPS_ANAHTARLARI}, Gelen: {gelen_gps_anahtarlar}"

    # 5. gps_saati değerlerinin tipi int olmalı
    for alan in BEKLENEN_GPS_ANAHTARLARI:
        if not isinstance(gps[alan], int):
            return False, f"gps_saati.{alan} tam sayı (int) olmalıdır (gelen: {type(gps[alan]).__name__})"

    return True, "OK"


def validate_telemetry(data):

    zorunlu_alanlar = [
        "takim_numarasi",
        "iha_enlem",
        "iha_boylam",
        "iha_irtifa",
        "iha_dikilme",
        "iha_yonelme",
        "iha_yatis",
        "iha_hiz",
        "iha_batarya",
        "iha_otonom",
        "iha_kilitlenme",
        "hedef_merkez_X",
        "hedef_merkez_Y",
        "hedef_genislik",
        "hedef_yukseklik",
        "gps_saati"
    ]

    for alan in zorunlu_alanlar:
        if alan not in data:
            return False, f"Eksik Alan: {alan}"

    try:
        if not (-90 <= float(data["iha_dikilme"]) <= 90):
            return False, "iha_dikilme aralık dışı"

        if not (0 <= float(data["iha_yonelme"]) <= 360):
            return False, "iha_yonelme aralık dışı"

        if not (-90 <= float(data["iha_yatis"]) <= 90):
            return False, "iha_yatis aralık dışı"

        if not (0 <= float(data["iha_batarya"]) <= 100):
            return False, "iha_batarya aralık dışı"

    except:
        return False, "Geçersiz Veri Tipi"

    return True, "OK"

# Oturum Kontrolü Dekoratörü (IP Tabanlı)
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.remote_addr
        if client_ip not in authenticated_ips:
            add_log(401, f"Kimliksiz Erişim Denemesi (IP: {client_ip})")
            return "401", 401
        return f(*args, **kwargs)
    return decorated_function

# --- Rastgele HSS Üretici (Sadece HSS statik listesi yoksa veya ekleme için yedek) ---
def generate_random_hss_data():
    hss_list = []
    for i in range(1, 5):
        hss_list.append({
            "id": i - 1,
            "hssEnlem": round(41.49 + random.uniform(-0.02, 0.02), 8),
            "hssBoylam": round(36.10 + random.uniform(-0.02, 0.02), 8),
            "hssYaricap": random.choice([200, 550, 250, 80])
        })
    return hss_list
# server_state["hss_verisi"] = generate_random_hss_data()

# --- Rastgele Telemetri Üretici (ALPHA, BRAVO, CHARLIE Takımları İçin) ---
import threading
import math

alpha_sim_state = {
    "start_lat": 38.325323,
    "start_lon": 38.436572,
    "current_lat": 38.325323,
    "current_lon": 38.436572,
    "target_lat": 38.325323 + (200 / 111139.0),
    "target_lon": 38.436572,
    "direction": 1, 
    "tours": 0,
    "max_tours": random.randint(3, 5),
    "step_lat": (200 / 111139.0) / 10.0 # 20m per sec (10 sec forward, 10 sec backward)
}

charlie_sim_state = {
    "center_lat": 38.325134,
    "center_lon": 38.431966,
    "radius_deg": 200 / 111139.0,
    "phase": "moving_out",
    "current_radius": 0.0,
    "angle": 0.0,
    "tours": 0,
    "max_tours": random.randint(3, 5),
    "out_step": (200 / 111139.0) / 10.0,
    "angle_step": 20.0 / 200.0 # v = r * w => w = v / r. 20m/s / 200m = 0.1 rad/s
}

bravo_sim_state = {
    "start_lat": 38.323776,
    "start_lon": 38.435427,
    "target_lat": 38.326391,
    "target_lon": 38.434454,
    "current_lat": 38.323776,
    "current_lon": 38.435427,
    "direction": 1,
    "tours": 0,
    "max_tours": random.randint(3, 5),
    "step_lat": (38.326391 - 38.323776) / 20.0,
    "step_lon": (38.434454 - 38.435427) / 20.0,
    "steps": 0,
    "max_steps": 20
}

def generate_random_telemetry_for_team(team_no):
    now = datetime.now(UTC)

    gps_time = {
        "saat": now.hour,
        "dakika": now.minute,
        "saniye": now.second,
        "milisaniye": int(now.microsecond / 1000)
    }
    
    if team_no == 2: # ALPHA
        if alpha_sim_state["tours"] < alpha_sim_state["max_tours"]:
            alpha_sim_state["current_lat"] += alpha_sim_state["direction"] * alpha_sim_state["step_lat"]
            
            if alpha_sim_state["direction"] == 1 and alpha_sim_state["current_lat"] >= alpha_sim_state["target_lat"]:
                alpha_sim_state["current_lat"] = alpha_sim_state["target_lat"]
                alpha_sim_state["direction"] = -1
            elif alpha_sim_state["direction"] == -1 and alpha_sim_state["current_lat"] <= alpha_sim_state["start_lat"]:
                alpha_sim_state["current_lat"] = alpha_sim_state["start_lat"]
                alpha_sim_state["direction"] = 1
                alpha_sim_state["tours"] += 1

        enlem = alpha_sim_state["current_lat"]
        boylam = alpha_sim_state["current_lon"]
    elif team_no == 3: # BRAVO
        if bravo_sim_state["tours"] < bravo_sim_state["max_tours"]:
            bravo_sim_state["steps"] += bravo_sim_state["direction"]
            bravo_sim_state["current_lat"] += bravo_sim_state["direction"] * bravo_sim_state["step_lat"]
            bravo_sim_state["current_lon"] += bravo_sim_state["direction"] * bravo_sim_state["step_lon"]
            
            if bravo_sim_state["direction"] == 1 and bravo_sim_state["steps"] >= bravo_sim_state["max_steps"]:
                bravo_sim_state["current_lat"] = bravo_sim_state["target_lat"]
                bravo_sim_state["current_lon"] = bravo_sim_state["target_lon"]
                bravo_sim_state["direction"] = -1
            elif bravo_sim_state["direction"] == -1 and bravo_sim_state["steps"] <= 0:
                bravo_sim_state["current_lat"] = bravo_sim_state["start_lat"]
                bravo_sim_state["current_lon"] = bravo_sim_state["start_lon"]
                bravo_sim_state["direction"] = 1
                bravo_sim_state["tours"] += 1

        enlem = bravo_sim_state["current_lat"]
        boylam = bravo_sim_state["current_lon"]
    elif team_no == 4: # CHARLIE
        if charlie_sim_state["phase"] == "moving_out":
            charlie_sim_state["current_radius"] += charlie_sim_state["out_step"]
            if charlie_sim_state["current_radius"] >= charlie_sim_state["radius_deg"]:
                charlie_sim_state["current_radius"] = charlie_sim_state["radius_deg"]
                charlie_sim_state["phase"] = "circling"
        elif charlie_sim_state["phase"] == "circling":
            charlie_sim_state["angle"] += charlie_sim_state["angle_step"]
            if charlie_sim_state["angle"] >= 2 * math.pi:
                charlie_sim_state["angle"] -= 2 * math.pi
                charlie_sim_state["tours"] += 1
                if charlie_sim_state["tours"] >= charlie_sim_state["max_tours"]:
                    charlie_sim_state["phase"] = "done"

        enlem = charlie_sim_state["center_lat"] + charlie_sim_state["current_radius"] * math.cos(charlie_sim_state["angle"])
        lon_scale = math.cos(math.radians(charlie_sim_state["center_lat"]))
        boylam = charlie_sim_state["center_lon"] + (charlie_sim_state["current_radius"] / lon_scale) * math.sin(charlie_sim_state["angle"])
    else:
        enlem = round(41.50 + random.uniform(-0.02, 0.02), 8)
        boylam = round(36.12 + random.uniform(-0.02, 0.02), 8)

    # simdi = time.time()
    return {
        "takim_numarasi": team_no,
        "iha_enlem": enlem,
        "iha_boylam": boylam,
        "iha_irtifa": round(random.uniform(30.0, 100.0), 2),
        "iha_dikilme": round(random.uniform(-10.0, 10.0), 2),
        "iha_yonelme": round(random.uniform(0.0, 360.0), 2),
        "iha_yatis": round(random.uniform(-15.0, 15.0), 2),
        "iha_hiz": round(random.uniform(10.0, 30.0), 2),
        "iha_batarya": random.randint(20, 100),
        "iha_otonom": 1,
        "iha_kilitlenme": 0,
        "hedef_merkez_X": 0,
        "hedef_merkez_Y": 0,
        "hedef_genislik": 0,
        "hedef_yukseklik": 0,
        "gps_saati": gps_time,
        "zaman_farki": 0
    }

def start_telemetry_simulation():
    def run():
        while True:
            for team_no in [2, 3, 4]:
                server_state["takimlar"][str(team_no)] = generate_random_telemetry_for_team(team_no)
            time.sleep(1.0)
            
    thread = threading.Thread(target=run, daemon=True)
    thread.start()

start_telemetry_simulation()

def calculate_zaman_farki(gps_saati):
    if not gps_saati or not all(k in gps_saati for k in ["saat", "dakika", "saniye", "milisaniye"]):
        return 0
    now_utc = datetime.now(UTC)
    server_ms = ((now_utc.hour * 60 + now_utc.minute) * 60 + now_utc.second) * 1000 + int(now_utc.microsecond / 1000)
    gps_ms = ((gps_saati["saat"] * 60 + gps_saati["dakika"]) * 60 + gps_saati["saniye"]) * 1000 + gps_saati["milisaniye"]
    diff = server_ms - gps_ms
    if diff < -12 * 60 * 60 * 1000:
        diff += 24 * 60 * 60 * 1000
    elif diff > 12 * 60 * 60 * 1000:
        diff -= 24 * 60 * 60 * 1000
    return max(0, int(diff))


@app.route('/api/giris', methods=['POST'])
def api_giris():
    data = request.json or {}
    kadi = data.get("kadi")
    sifre = data.get("sifre")
    
    teams = load_teams()
    matched_team = None
    for t in teams:
        if t["kadi"] == kadi and t["sifre"] == sifre:
            matched_team = t
            break
            
    if matched_team:
        client_ip = request.remote_addr
        authenticated_ips[client_ip] = matched_team["takim_numarasi"]
        add_log(200, f"Giriş Başarılı: {kadi} (Takım {matched_team['takim_numarasi']}) - IP: {client_ip}")
        return jsonify({"status": "success", "takim_numarasi": matched_team["takim_numarasi"]}), 200
    else:
        add_log(400, f"Yetkisiz Giriş Denemesi (Kullanıcı: {kadi})")
        return "400", 400

@app.route('/api/telemetri_gonder', methods=['POST'])
@require_auth
def api_telemetri_gonder():
    try:
        # JSON'u kendin yükle, sırayı koru
        data = json.loads(request.get_data(as_text=True), object_pairs_hook=OrderedDict)
    except Exception:
        add_log(204, "Format Yanlış")
        return "204", 204

    if not data:
        add_log(204, "Format Yanlış")
        return "204", 204

    # Katı format kontrolü (anahtar sırası ve içerik)
    format_gecerli, format_mesaj = validate_strict_keys(data)
    if not format_gecerli:
        add_log(204, "Format Yanlış")
        return "204", 204
    
    client_ip = request.remote_addr
    takim_no = authenticated_ips.get(client_ip)
    
    payload_takim_no = data.get("takim_numarasi")
    if payload_takim_no is not None:
        try:
            payload_takim_no = int(payload_takim_no)
        except (ValueError, TypeError):
            payload_takim_no = None

    client_ip = request.remote_addr
    takim_no = authenticated_ips[client_ip]

    # if takim_no is not None:
    #     if payload_takim_no is None or payload_takim_no != takim_no:
    #         add_log(204, "Format Yanlış")
    #         return "204", 204
    # else:
    #     if payload_takim_no is None:
    #         add_log(204, "Format Yanlış")
    #         return "204", 204
    #     takim_no = payload_takim_no

    # Zorunlu alan kontrolü
    required_fields = [
        "iha_enlem", "iha_boylam", "iha_irtifa", "iha_dikilme", 
        "iha_yonelme", "iha_yatis", "iha_hiz", "iha_batarya", 
        "iha_otonom", "iha_kilitlenme", "hedef_merkez_X", 
        "hedef_merkez_Y", "hedef_genislik", "hedef_yukseklik", "gps_saati"
    ]
    for field in required_fields:
        if field not in data:
            add_log(204, "Format Yanlış")
            return "204", 204

    # Sınırlar ve tip kontrolü
    try:
        dikilme = float(data["iha_dikilme"])
        yatis = float(data["iha_yatis"])
        yonelme = float(data["iha_yonelme"])
        
        if not (-90 <= dikilme <= 90):
            add_log(204, "Format Yanlış")
            return "204", 204
        if not (-90 <= yatis <= 90):
            add_log(204, "Format Yanlış")
            return "204", 204
        if not (0 <= yonelme <= 360):
            add_log(204, "Format Yanlış")
            return "204", 204
            
        gps_saati = data["gps_saati"]
        if not isinstance(gps_saati, dict) or not all(k in gps_saati for k in ["saat", "dakika", "saniye", "milisaniye"]):
            add_log(204, "Format Yanlış")
            return "204", 204
    except (ValueError, TypeError) as e:
        add_log(204, "Format Yanlış")
        return "204", 204

    gecerli, mesaj = validate_telemetry(data)

    if not gecerli:
        add_log(400, "Hatalı Veri")
        return jsonify({"hata": mesaj}), 400
    
    
    simdi = time.time()
    
    # Frekans Kontrolü (2 Hz -> 0.5 sn limit)
    son_zaman = server_state["son_telemetri_zamanlari"].get(str(takim_no), 0)
    gecen_sure = simdi - son_zaman
    if gecen_sure < 0.5:
        add_log(400, f"Hata: Takım {takim_no} 2 Hz Sınırını Aştı (Süre: {gecen_sure:.3f} sn)")
        return "3", 400
    
    server_state["son_telemetri_zamanlari"][str(takim_no)] = simdi
    server_state["gelen_telemetri"] = data
    zaman_farki = calculate_zaman_farki(data["gps_saati"])
    # Takımın telemetrisini güncelle
    server_state["takimlar"][str(takim_no)] = {
        "takim_numarasi": takim_no,
        "iha_enlem": data["iha_enlem"],
        "iha_boylam": data["iha_boylam"],
        "iha_irtifa": data["iha_irtifa"],
        "iha_dikilme": data["iha_dikilme"],
        "iha_yonelme": data["iha_yonelme"],
        "iha_yatis": data["iha_yatis"],
        "iha_hiz": data["iha_hiz"],
        "iha_batarya": data["iha_batarya"],
        "iha_otonom": data["iha_otonom"],
        "iha_kilitlenme": data["iha_kilitlenme"],
        "hedef_merkez_X": data["hedef_merkez_X"],
        "hedef_merkez_Y": data["hedef_merkez_Y"],
        "hedef_genislik": data["hedef_genislik"],
        "hedef_yukseklik": data["hedef_yukseklik"],
        "gps_saati": data["gps_saati"],
        "local_update_time": simdi
    }
    
    add_log(200,f"Telemetri Alındı (Takım {takim_no}) - Zaman Farkı: {zaman_farki} ms")
    
    # Diğer takımların telemetri verilerini zaman farkı hesaplayarak hazırla
    konum_bilgileri = []
    
    for t_no in ["2", "3", "4"]:
        t_data = server_state["takimlar"].get(t_no)
        if not t_data:
            continue
            
        zaman_farki = calculate_zaman_farki(t_data.get("gps_saati"))
            
        konum_bilgileri.append({
            "takim_numarasi": int(t_no),
            "iha_enlem": t_data["iha_enlem"],
            "iha_boylam": t_data["iha_boylam"],
            "iha_irtifa": t_data["iha_irtifa"],
            "iha_dikilme": t_data["iha_dikilme"],
            "iha_yonelme": t_data["iha_yonelme"],
            "iha_yatis": t_data["iha_yatis"],
            "iha_hizi": t_data.get("iha_hiz", 0),
            "zaman_farki": zaman_farki
        })
    
    # Telemetri geldiğinde bağlı olan tüm istemcilere SSE ile anında bildir
    for q in update_listeners:
        q.put("update")
    
    return jsonify({
        "sunucusaati": get_sunucu_saati(),
        "konumBilgileri": konum_bilgileri
    }), 200

@app.route('/api/stream')
def api_stream():
    def event_stream():
        q = queue.Queue()
        update_listeners.append(q)
        try:
            while True:
                msg = q.get()
                yield f"data: {msg}\n\n"
        except GeneratorExit:
            if q in update_listeners:
                update_listeners.remove(q)
    return Response(event_stream(), mimetype="text/event-stream")

@app.route('/api/sunucusaati', methods=['GET'])
@require_auth
def api_sunucu_saati():

    client_ip = request.remote_addr

    add_log(
        200,
        f"Sunucu Saati İsteği (IP: {client_ip})"
    )

    return jsonify(get_sunucu_saati()), 200
@app.route('/api/qr_koordinati', methods=['GET'])
@require_auth
def api_qr_koordinati():

    qr = server_state["qr_verisi"]

    add_log(200, "QR Koordinatı Gönderildi")

    return jsonify({
        "qrEnlem": qr["qrEnlem"],
        "qrBoylam": qr["qrBoylam"]
    }), 200

@app.route('/api/hss_koordinatlari', methods=['GET'])
@require_auth
def api_hss_koordinatlari():

    client_ip = request.remote_addr
    takim_no = authenticated_ips[client_ip]

    hss_list = server_state["hss_verisi"] 

    add_log(200,f"HSS Koordinatları Gönderildi (Takım {takim_no}, IP: {client_ip})")

    return jsonify({
        "sunucusaati": get_sunucu_saati(),
        "hss_koordinat_bilgileri": hss_list
    }), 200

def validate_kilitlenme_format(data):

    BEKLENEN_ANAHTARLAR = [
        "kilitlenmeBitisZamani",
        "otonom_kilitlenme"
    ]

    # Anahtarlar ve sıraları birebir aynı mı?
    if list(data.keys()) != BEKLENEN_ANAHTARLAR:
        return False, "Format Yanlış"

    bitis = data.get("kilitlenmeBitisZamani")

    # kilitlenmeBitisZamani bir obje olmalı
    if not isinstance(bitis, dict):
        return False, "Format Yanlış"

    BEKLENEN_ZAMAN = [
        "saat",
        "dakika",
        "saniye",
        "milisaniye"
    ]

    # Saat objesinin anahtar sırası kontrolü
    if list(bitis.keys()) != BEKLENEN_ZAMAN:
        return False, "Format Yanlış"

    # Saat değerleri int olmalı
    for alan in BEKLENEN_ZAMAN:
        if not isinstance(bitis[alan], int):
            return False, "Format Yanlış"

    # otonom_kilitlenme int olmalı
    if not isinstance(data["otonom_kilitlenme"], int):
        return False, "Format Yanlış"

    # Sadece 0 veya 1 kabul edilir
    if data["otonom_kilitlenme"] not in [0, 1]:
        return False, "Format Yanlış"

    return True, "OK"
@app.route('/api/kilitlenme_bilgisi', methods=['POST'])
@require_auth
def api_kilitlenme_bilgisi():

    try:
        data = json.loads(
            request.get_data(as_text=True),
            object_pairs_hook=OrderedDict
        )
    except Exception:
        add_log(204, "Format Yanlış")
        return "204", 204

    format_gecerli, mesaj = validate_kilitlenme_format(data)

    if not format_gecerli:
        add_log(204, "Format Yanlış")
        return "204", 204

    client_ip = request.remote_addr
    takim_no = authenticated_ips[client_ip]

    event = {
        "tip": "Kilitlenme",
        "takim_numarasi": takim_no,
        "zaman": get_sunucu_saati(),
        "veri": data
    }
    server_state["son_kilitlenme"] = {
        "takim_numarasi": takim_no,
        "kilitlenmeBitisZamani": data["kilitlenmeBitisZamani"],
    "otonom_kilitlenme": data["otonom_kilitlenme"]
}

    server_state["olaylar"].insert(0, event)
    save_event_to_file(event)

    durum = "Otonom" if data["otonom_kilitlenme"] == 1 else "Manuel"

    add_log(
        200,
        f"Kilitlenme Kaydedildi (Takım {takim_no}) - {durum}"
    )

    return jsonify({"status": "success"}), 200
# @app.route('/api/kilitlenme_bilgisi', methods=['POST'])
# @require_auth
# def api_kilitlenme_bilgisi():
#     try:
#         data = json.loads(
#             request.get_data(as_text=True),
#             object_pairs_hook=OrderedDict
#         )
#     except Exception:
#         add_log(204, "Format Yanlış")
#         return "204", 204

#     format_gecerli, mesaj = validate_kilitlenme_format(data)

#     if not format_gecerli:
#         add_log(204, "Format Yanlış")
#         return "204", 204
        
#     client_ip = request.remote_addr
#     takim_no = authenticated_ips.get(client_ip)
#     if takim_no is None:
#         takim_no = int(data.get("takim_numarasi", 0))
    
#     event = {
#         "tip": "Kilitlenme",
#         "takim_numarasi": takim_no,
#         "zaman": get_sunucu_saati(),
#         "veri": data
#     }
#     server_state["olaylar"].insert(0, event)
#     save_event_to_file(event)
    
#     durum = "Otonom" if data["otonom_kilitlenme"] == 1 else "Manuel"

#     add_log(200, f"Kilitlenme Kaydedildi (Takım {takim_no}) - {durum}")
#     return jsonify({"status": "success"}), 200
def validate_kamikaze_format(data):

    BEKLENEN_ANAHTARLAR = [
        "kamikazeBaslangicZamani",
        "kamikazeBitisZamani",
        "qrMetni"
    ]

    BEKLENEN_ZAMAN_ANAHTARLARI = [
        "saat",
        "dakika",
        "saniye",
        "milisaniye"
    ]

    # Anahtar sırası kontrolü
    if list(data.keys()) != BEKLENEN_ANAHTARLAR:
        return False, "Anahtar sırası veya alanlar hatalı"

    # Başlangıç zamanı kontrolü
    baslangic = data["kamikazeBaslangicZamani"]

    if not isinstance(baslangic, dict):
        return False, "kamikazeBaslangicZamani hatalı"

    if list(baslangic.keys()) != BEKLENEN_ZAMAN_ANAHTARLARI:
        return False, "kamikazeBaslangicZamani formatı hatalı"

    # Bitiş zamanı kontrolü
    bitis = data["kamikazeBitisZamani"]

    if not isinstance(bitis, dict):
        return False, "kamikazeBitisZamani hatalı"

    if list(bitis.keys()) != BEKLENEN_ZAMAN_ANAHTARLARI:
        return False, "kamikazeBitisZamani formatı hatalı"

    # Saat alanları int olmalı
    for alan in BEKLENEN_ZAMAN_ANAHTARLARI:

        if not isinstance(baslangic[alan], int):
            return False, f"Baslangic {alan} hatalı"

        if not isinstance(bitis[alan], int):
            return False, f"Bitis {alan} hatalı"

    # qrMetni string olmalı
    if not isinstance(data["qrMetni"], str):
        return False, "qrMetni string olmalı"

    return True, "OK"
@app.route('/api/kamikaze_bilgisi', methods=['POST'])
@require_auth
def api_kamikaze_bilgisi():

    try:
        data = json.loads(
            request.get_data(as_text=True),
            object_pairs_hook=OrderedDict
        )
    except Exception:
        add_log(204, "Format Yanlış")
        return "204", 204

    format_gecerli, mesaj = validate_kamikaze_format(data)

    if not format_gecerli:
        add_log(204, f"Format Yanlış: {mesaj}")
        return "204", 204

    gelen_qr = data["qrMetni"].strip()
    beklenen_qr = server_state["qr_verisi"]["qrMetni"].strip()

    if gelen_qr != beklenen_qr:
        add_log(400, "QR Metni Hatalı")
        return jsonify({"hata": "QR Metni Hatalı"}), 400

    client_ip = request.remote_addr
    takim_no = authenticated_ips[client_ip]

    event = {
        "tip": "Kamikaze",
        "takim_numarasi": takim_no,
        "zaman": get_sunucu_saati(),
        "veri": data
    }

    server_state["olaylar"].insert(0, event)
    save_event_to_file(event)

    add_log(200, f"Kamikaze Kaydedildi (Takım {takim_no}, Metin: {data['qrMetni']})")

    return jsonify({"status": "success"}), 200

# --- Hakem/Admin Kontrol API Uç Noktaları ---
@app.route('/api/admin/hss_toggle', methods=['POST'])
def admin_hss_toggle():
    server_state["hss_aktif"] = True
    save_server_config()
    add_log(200, f"Hakem Ayarı: HSS Aktifliği = {server_state['hss_aktif']}")
    return jsonify({"status": "success", "hss_aktif": server_state["hss_aktif"]}), 200

@app.route('/api/admin/hss_update', methods=['POST'])
def admin_hss_update():
    data = request.json or {}
    if "hss_verisi" in data:
        server_state["hss_verisi"] = data["hss_verisi"]
        save_server_config()
        add_log(200, "Hakem Ayarı: HSS Koordinatları Güncellendi")
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error", "message": "Missing hss_verisi"}), 400

@app.route('/api/admin/qr_update', methods=['POST'])
def admin_qr_update():
    data = request.json or {}
    if all(k in data for k in ["qrEnlem", "qrBoylam", "qrMetni"]):
        server_state["qr_verisi"] = {
            "qrEnlem": float(data["qrEnlem"]),
            "qrBoylam": float(data["qrBoylam"]),
            "qrMetni": str(data["qrMetni"])
        }
        save_server_config()
        add_log(200, f"Hakem Ayarı: QR Koordinatı Güncellendi (Metin: {data['qrMetni']})")
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error", "message": "Missing fields"}), 400

@app.route('/api/admin/reset', methods=['POST'])
def admin_reset():
    server_state["loglar"] = []
    server_state["olaylar"] = []
    server_state["son_telemetri_zamanlari"] = {}
    server_state["takimlar"] = {"2": {}, "3": {}, "4": {}}
    server_state["gelen_telemetri"] = {"durum": "Veri Bekleniyor..."}
    authenticated_ips.clear()
    
    if os.path.exists(EVENTS_FILE):
        try:
            os.remove(EVENTS_FILE)
        except:
            pass
            
    add_log(200, "Hakem Ayarı: Sunucu Durumu Sıfırlandı")
    return jsonify({"status": "success"}), 200

@app.route('/hakem_veri', methods=['GET'])
def hakem_veri():
    server_state["sunucusaati"] = get_sunucu_saati()
    return jsonify(server_state)

@app.route('/')
def hakem_paneli():
    return render_template('index.html')

@app.route('/istemci')
@app.route('/istemci_test')
def istemci_paneli():
    return render_template('istemci_test.html')

@app.route('/api')
@app.route('/api/')
def api_redirect_to_panel():
    return redirect('/')

# --- UDP Video Stream Receiver & Endpoints ---
import socket
import threading
from flask import Response

son_kare = None
kare_kilidi = threading.Lock()

def udp_video_dinleyici():
    global son_kare
    udp_ip = "0.0.0.0"
    udp_port = 6000
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind((udp_ip, udp_port))
        print(f"[*] UDP Video Listener running on port {udp_port}")
    except Exception as e:
        print(f"[-] UDP Socket Bind Error on port {udp_port}: {e}")
        return

    buffer_size = 65535 # Max UDP packet size

    while True:
        try:
            data, addr = sock.recvfrom(buffer_size)
            if len(data) > 10 and data.startswith(b'\xff\xd8'):
                with kare_kilidi:
                    son_kare = data
        except Exception:
            time.sleep(0.1)

# Start the UDP video receiver thread
threading.Thread(target=udp_video_dinleyici, daemon=True).start()

def generate_video_frames():
    global son_kare
    while True:
        frame_data = server_state.get("son_video_frame") or son_kare
        
        if frame_data is not None:
            yield (b'--gstream\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_data + b'\r\n')
        
        time.sleep(0.033)

@app.route('/gstream')
def gstream():
    client_ip = request.remote_addr
    frame_data = server_state.get("son_video_frame") or son_kare
    if frame_data is not None:
        add_log(200, f"Canlı Görüntü Akışı Başlatıldı (IP: {client_ip})")
    else:
        add_log(400, f"Canlı Görüntü Akış Hatası: Sinyal Yok / Bağlantı Hatası (IP: {client_ip})")
    return Response(generate_video_frames(), mimetype='multipart/x-mixed-replace; boundary=gstream')

@app.route('/kamera_akisi')
def kamera_akisi_paneli():
    return render_template('kamera_akisi.html')

@app.route('/api/video_frame', methods=['POST'])
@require_auth
def api_video_frame():
    frame = request.data
    server_state["son_video_frame"] = frame
    return "OK", 200

@app.route('/api/stream_log', methods=['POST'])
def api_stream_log():
    data = request.json or {}
    status = data.get("status")
    message = data.get("message", "")
    try:
        status_code = int(status)
    except (ValueError, TypeError):
        status_code = 400
    add_log(status_code, message)
    return jsonify({"status": "success"}), 200

@app.route('/api/web_stream', methods=['POST'])
def api_web_stream():
    """Tarayıcı arayüzünden gelen canlı video akışını alır."""
    global son_kare
    frame = request.data
    if frame and len(frame) > 100:
        with kare_kilidi:
            son_kare = frame
        return "OK", 200
    return "EMPTY", 400


if __name__ == '__main__':
    # F5 ile basıldığında tarayıcıyı otomatik açar
    webbrowser.open("http://127.0.0.1:5000")
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)