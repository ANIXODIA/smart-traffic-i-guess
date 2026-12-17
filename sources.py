"""Sumber data: ESP32 fisik (USB Serial / WiFi) dan simulator demo."""
import json, random, threading, time, urllib.request
from collections import deque
from datetime import datetime, timedelta


class Collector:
    """Membaca ESP32 di thread terpisah, lalu langsung menyimpan tiap sampel."""

    def __init__(self, mode, alamat, storage):
        self.mode, self.alamat, self.storage = mode, alamat, storage
        self.data, self.error, self.terakhir = deque(maxlen=600), "", 0
        self.aktif = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _terima(self, teks):
        row = json.loads(teks)
        if "ms" not in row or (self.data and self.data[-1]["ms"] == row["ms"]):
            return  # kosong atau duplikat
        row.update(waktu=datetime.now().isoformat(sep=" ", timespec="milliseconds"), sumber="realtime")
        self.data.append(row)
        self.terakhir = time.time()
        self.storage.save([row])
        self.error = ""

    def _loop(self):
        port = None
        while self.aktif:
            try:
                if self.mode == "WiFi":
                    url = f"http://{self.alamat}/data"
                    self._terima(urllib.request.urlopen(url, timeout=3).read().decode())
                    time.sleep(0.5)
                else:
                    if port is None:
                        import serial  # mendukung COM3, /dev/ttyUSB0, rfc2217://localhost:4000
                        port = serial.serial_for_url(self.alamat, 115200, timeout=2)
                    baris = port.readline().decode(errors="ignore").strip()
                    if baris.startswith("JSON:"):
                        self._terima(baris[5:])
            except Exception as e:
                self.error = str(e)
                if port:
                    port.close()
                    port = None
                time.sleep(2)  # coba sambung ulang
        if port:
            port.close()


def simulate(seed, n=400):
    """Data fiktif (1 sampel = 0,5 detik) yang meniru logika sketch.ino. Seed sama = data sama."""
    rng = random.Random(seed)
    urutan = ["A_HIJAU", "A_KUNING", "MERAH_KE_B", "B_HIJAU", "B_KUNING", "MERAH_KE_A"]
    nyala = {"A_HIJAU": "a_g b_r", "A_KUNING": "a_y b_r", "MERAH_KE_B": "a_r b_r",
             "B_HIJAU": "a_r b_g", "B_KUNING": "a_r b_y", "MERAH_KE_A": "a_r b_r"}
    lampu = "a_r a_y a_g b_r b_y b_g".split()
    dist = dict(car_a=1.5, car_b=1.5, ped_a=2.0, ped_b=2.0)
    cnt = dict(ped_a=0, ped_b=0, car_a=0, car_b=0)
    ada = dict.fromkeys(cnt, False)
    dwell, sw = dict(a=0, b=0), dict(a=0, b=0)
    nyala_sejak = dict.fromkeys(lampu, 0.0)
    dur = dict(red_a_s=0, green_a_s=0, red_b_s=0, green_b_s=0)
    dens, ema, pred = dict(a=25.0, b=25.0), dict(a=25.0, b=25.0), dict(a=25.0, b=25.0)
    fase, mulai, target, minta, crossing, hasil = 0, 0.0, 8.0, False, False, []
    awal = datetime(2026, 1, 1, 7)

    for i in range(n):
        t = i * 0.5
        # 1) Jarak acak: sesekali objek datang/pergi
        for k in dist:
            if rng.random() < 0.08:
                dist[k] = rng.uniform(0.05, 2.5)
        for r in "ab":
            if rng.random() < 0.01:
                sw[r] ^= 1
            lama = dens[r]
            d = min(max(dist[f"car_{r}"], 0.02), 2.0)
            dens[r] = (2.0 - d) / 1.98 * 100
            ema[r] = 0.35 * dens[r] + 0.65 * ema[r]
            pred[r] = min(max(ema[r] + 1.5 * (dens[r] - lama), 0), 100)
        # 2) Penghitung orang dan kendaraan
        occ = {r: int(sw[r] or dist[f"ped_{r}"] < 0.8) for r in "ab"}
        for k in cnt:
            jenis, r = k.split("_")
            batas = 1.2 if ada[k] else 1.0
            kini = bool(occ[r]) if jenis == "ped" else dist[k] < batas
            cnt[k] += kini and not ada[k]
            ada[k] = kini
        for r in "ab":
            dwell[r] = dwell[r] + 0.5 if occ[r] else 0
            minta = minta or dwell[r] >= 1.5
        # 3) Pergantian fase lampu
        if t - mulai >= target:
            sebelum = nyala[urutan[fase]].split()
            fase, mulai = (fase + 1) % 6, t
            nama = urutan[fase]
            for x in lampu:
                if x in sebelum and x not in nyala[nama]:
                    kunci = {"a_r": "red_a_s", "a_g": "green_a_s", "b_r": "red_b_s", "b_g": "green_b_s"}.get(x)
                    if kunci:
                        dur[kunci] = t - nyala_sejak[x]
                elif x not in sebelum and x in nyala[nama]:
                    nyala_sejak[x] = t
            crossing = nama.startswith("MERAH") and minta
            if nama.endswith("HIJAU"):
                r, lain = ("a", "b") if nama[0] == "A" else ("b", "a")
                total = pred[r] + pred[lain]
                target = 4 + 8 * pred[r] / total if total >= 1 else 4
            elif nama.endswith("KUNING"):
                target = 2
            else:
                target = 4 if crossing else 1
                minta = False
        row = dict(waktu=str(awal + timedelta(seconds=t)), sumber="demo", ms=int(t * 1000),
                   phase=urutan[fase], target_s=round(target, 1), sw_a=sw["a"], sw_b=sw["b"],
                   occ_a=occ["a"], occ_b=occ["b"], crossing=int(crossing), **dur)
        row.update({x: int(x in nyala[urutan[fase]]) for x in lampu})
        row.update({f"dist_{k}": round(v, 2) for k, v in dist.items()})
        row.update({f"cnt_{k}": int(v) for k, v in cnt.items()})
        for r in "ab":
            row[f"dens_{r}"], row[f"pred_{r}"] = round(dens[r], 1), round(pred[r], 1)
        hasil.append(row)
    return hasil
