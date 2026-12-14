import hashlib
import os
import sqlite3
import pandas as pd

KLASOR_YOLU = os.path.dirname(os.path.abspath(__file__))
DB_YOLU = os.path.join(KLASOR_YOLU, "meme_kanseri.db")
CSV_YOLU = os.path.join(KLASOR_YOLU, "BCRSD_30K.csv")


def baglanti_al():
    conn = sqlite3.connect(DB_YOLU, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def sifre_hashle(sifre: str) -> str:
    return hashlib.sha256(sifre.encode("utf-8")).hexdigest()


def veritabani_kur():
    with baglanti_al() as conn:
        cur = conn.cursor()

        # 1. Hastalar Tablosu
        cur.execute("""
            CREATE TABLE IF NOT EXISTS hastalar (
                hasta_id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad_soyad TEXT NOT NULL,
                eposta TEXT UNIQUE NOT NULL,
                sifre_hash TEXT NOT NULL,
                olusturma_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Doktorlar Tablosu
        cur.execute("""
            CREATE TABLE IF NOT EXISTS doktorlar (
                doktor_id INTEGER PRIMARY KEY AUTOINCREMENT,
                sicil_no TEXT UNIQUE NOT NULL,
                ad_soyad TEXT NOT NULL,
                kurum_kodu TEXT NOT NULL,
                sifre_hash TEXT NOT NULL,
                olusturma_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. Birleştirilmiş Hasta Başvuruları ve Doktor Sonuçları Tablosu
        cur.execute("""
            CREATE TABLE IF NOT EXISTS vaka_basvurulari (
                vaka_id INTEGER PRIMARY KEY AUTOINCREMENT,
                hasta_id INTEGER NOT NULL,
                hasta_ad TEXT NOT NULL,
                yas INTEGER,
                boy REAL,
                kilo REAL,
                vki REAL,
                menopoz TEXT,
                sigara TEXT,
                alkol TEXT,
                aktivite TEXT,
                aile_oykusu TEXT,
                hormon_tedavisi TEXT,
                hasta_notu TEXT,
                hasta_risk_skoru REAL,
                durum TEXT DEFAULT 'Beklemede',
                doktor_id INTEGER,
                doktor_ad TEXT,
                birads_skoru INTEGER,
                kitle_durumu TEXT,
                brca_durumu TEXT,
                kalsifikasyon TEXT,
                klinik_risk_skoru REAL,
                klinik_risk_seviyesi TEXT,
                hekim_notu TEXT,
                basvuru_tarihi TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                degerlendirme_tarihi TIMESTAMP,
                FOREIGN KEY (hasta_id) REFERENCES hastalar(hasta_id),
                FOREIGN KEY (doktor_id) REFERENCES doktorlar(doktor_id)
            )
        """)

        # Demo Hasta ve Doktor Hesapları
        cur.execute(
            "INSERT OR IGNORE INTO hastalar (ad_soyad, eposta, sifre_hash) VALUES (?, ?, ?)",
            ("Ayşe Yılmaz (Demo)", "hasta@ornek.com", sifre_hashle("123456")),
        )
        cur.execute(
            "INSERT OR IGNORE INTO doktorlar (sicil_no, ad_soyad, kurum_kodu, sifre_hash) VALUES (?, ?, ?, ?)",
            ("DR-1001", "Dr. Ahmet Kaya", "ANK-06", sifre_hashle("doktor123")),
        )
        conn.commit()


def kaggle_verisini_sqle_aktar():
    if os.path.exists(CSV_YOLU):
        df = pd.read_csv(CSV_YOLU)
        with baglanti_al() as conn:
            df.to_sql("referans_klinik_veri", conn, if_exists="replace", index=False)
        print(f"SQLite veritabanı hazır! 'referans_klinik_veri' tablosuna {len(df)} satır kaydedildi.")
    else:
        print("Uyarı: BCRSD_30K.csv bulunamadı.")


if __name__ == "__main__":
    veritabani_kur()
    kaggle_verisini_sqle_aktar()