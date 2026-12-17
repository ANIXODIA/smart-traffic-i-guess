"""Penyimpanan data. Dua kelas dengan antarmuka sama: save(row) dan load(limit)."""
import csv, os, threading
import pandas as pd

# Daftar kolom, sama dengan kunci JSON dari ESP32
INT = "ms sw_a sw_b occ_a occ_b crossing cnt_ped_a cnt_ped_b cnt_car_a cnt_car_b a_r a_y a_g b_r b_y b_g".split()
FLT = "target_s dist_car_a dist_car_b dist_ped_a dist_ped_b dens_a dens_b pred_a pred_b red_a_s green_a_s red_b_s green_b_s".split()
COLS = ["waktu", "sumber", "phase"] + INT + FLT


class CsvStorage:
    """Versi lokal: simpan ke file CSV."""
    nama = "CSV lokal"

    def __init__(self, path="data_traffic.csv"):
        self.path, self.lock = path, threading.Lock()

    def save(self, rows):
        with self.lock:
            baru = not os.path.exists(self.path)
            with open(self.path, "a", newline="") as f:
                w = csv.DictWriter(f, COLS, extrasaction="ignore")
                if baru:
                    w.writeheader()
                w.writerows(rows)

    def load(self, limit=1000):
        if not os.path.exists(self.path):
            return pd.DataFrame(columns=COLS)
        return pd.read_csv(self.path).tail(limit)


class MySQLStorage:
    """Versi database: tabel dibuat otomatis. Database-nya harus sudah ada."""
    nama = "MySQL"

    def __init__(self, cfg):
        self.cfg = cfg
        kolom = ["id BIGINT AUTO_INCREMENT PRIMARY KEY", "waktu DATETIME(3)",
                 "sumber VARCHAR(10)", "phase VARCHAR(12)"]
        kolom += [f"{c} BIGINT" for c in INT] + [f"{c} FLOAT" for c in FLT]
        self._run(f"CREATE TABLE IF NOT EXISTS traffic_log ({', '.join(kolom)})")

    def _run(self, sql, data=None, ambil=False):
        import mysql.connector
        con = mysql.connector.connect(**self.cfg, connection_timeout=5)
        try:
            cur = con.cursor(dictionary=True)
            if data:
                cur.executemany(sql, data)
            else:
                cur.execute(sql)
            hasil = cur.fetchall() if ambil else None
            con.commit()
            return hasil
        finally:
            con.close()

    def save(self, rows):
        sql = f"INSERT INTO traffic_log ({','.join(COLS)}) VALUES ({','.join(['%s'] * len(COLS))})"
        self._run(sql, [tuple(r.get(c) for c in COLS) for r in rows])

    def load(self, limit=1000):
        hasil = self._run(f"SELECT * FROM traffic_log ORDER BY id DESC LIMIT {int(limit)}", ambil=True)
        return pd.DataFrame(hasil[::-1], columns=["id"] + COLS)
