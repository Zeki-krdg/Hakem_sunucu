import requests
import time
import random

SERVER_URL = "http://127.0.0.1:8000/api/telemetri_gonder"

def generate_fake_telemetry(team_id):
    return {
        "takim_numarasi": team_id,
        "IHA_enlem": 39.9250 + random.uniform(-0.01, 0.01),
        "IHA_boylam": 32.8660 + random.uniform(-0.01, 0.01),
        "IHA_irtifa": random.uniform(30.0, 150.0),
        "IHA_dikilme": random.uniform(-10.0, 10.0),
        "IHA_yonelme": random.uniform(0.0, 360.0),
        "IHA_yatis": random.uniform(-20.0, 20.0),
        "IHA_hiz": random.uniform(10.0, 25.0),
        "IHA_batarya": int(random.uniform(10, 100)),
        "IHA_otonom": 1,
        "IHA_kilitlenme": 1 if random.random() > 0.8 else 0, # %20 ihtimalle kilitlenme
        "Hedef_merkez_X": int(random.uniform(0, 640)),
        "Hedef_merkez_Y": int(random.uniform(0, 480)),
        "Hedef_genislik": int(random.uniform(20, 100)),
        "Hedef_yukseklik": int(random.uniform(20, 100)),
        "Zaman_farki": int(random.uniform(10, 50))
    }

if __name__ == "__main__":
    print("Test verisi gonderici baslatildi...")
    try:
        while True:
            # 2 Farklı takım simüle edelim
            for team_id in [1, 2]:
                data = generate_fake_telemetry(team_id)
                try:
                    response = requests.post(SERVER_URL, json=data)
                    print(f"Takım {team_id} verisi gönderildi. Cevap: {response.status_code}")
                except Exception as e:
                    print(f"Sunucuya bağlanılamadı: {e}")
            time.sleep(1) # Saniyede 1 paket
    except KeyboardInterrupt:
        print("Durduruldu.")
