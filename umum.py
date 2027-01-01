"""Bagian yang sama di semua aplikasi: key, client Gemini, pengulangan, penyamaran data pribadi, dan pesan galat."""
import json
import os
import re
import threading
import time
import traceback

MODEL = "gemini-3.5-flash-lite"
MODEL_CADANGAN = "gemini-3.1-flash-lite"
DITOLAK = (400, 401, 403)  # key salah, belum aktif, atau tidak diizinkan. Mengulang dan ganti model tidak menolong

POLA_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
# Nomor HP Indonesia: 0812..., 62812..., +62 812..., (0812) 3456 7890, 0812.3456.7890. Kode pesanan, harga, tanggal, dan jam tidak
# ikut. NIK, telepon rumah, nama, dan alamat juga TIDAK tersamarkan: tambahkan polanya sendiri kalau dokumenmu memuatnya.
POLA_HP = re.compile(
    r"(?<![A-Za-z0-9])(?<![A-Za-z0-9]-)(?<!\d[.,])(?<!Rp )(?<!IDR )"  # bukan lanjutan kode, angka lain, atau harga
    r"\(?(?:\+62\)?[\s.–-]{0,3}|62\)?[\s-]{0,3}|0\s?)\(?8[1-9]\d\)?"  # awalan, misalnya 0812 atau +62 812
    r"(?:[\s.–-]{0,3}\d){5,9}(?!\d)")  # sisa angkanya, boleh dipisah spasi, titik, atau tanda hubung


def baca_kunci():
    """Di Streamlit Cloud key-nya ada di Secrets, di laptop ada di environment variable."""
    try:
        import streamlit as st
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.environ.get("GEMINI_API_KEY")


def buat_client(kunci):
    from google import genai
    from google.genai import types
    return genai.Client(api_key=kunci, http_options=types.HttpOptions(
        timeout=60_000, retry_options=types.HttpRetryOptions(attempts=1)))


def samarkan(teks):
    """Guardrail data pribadi: email dan nomor HP diganti penanda sebelum dikirim ke model."""
    return POLA_HP.sub("[NOMOR]", POLA_EMAIL.sub("[EMAIL]", teks))


def kode_galat(e):
    return getattr(e, "status_code", None) or getattr(e, "code", None)


def ulang(fungsi, coba=3, jeda=10):
    """Server sibuk (503) atau batas per menit (429): tunggu, lalu coba lagi."""
    for k in range(1, coba + 1):
        try:
            return fungsi()
        except Exception as e:
            if kode_galat(e) not in (429, 500, 503, 504) or k == coba:
                raise
            time.sleep(jeda * k)


class Laju:
    """Batasi panggilan per menit. Tier gratis Gemini membatasi permintaan per menit, jadi skrip uji perlu menahan diri."""

    def __init__(self, per_menit=12):
        self.selang, self.berikut, self.kunci = 60 / per_menit, 0.0, threading.Lock()

    def tunggu(self):
        with self.kunci:
            kini = time.monotonic()
            giliran = max(kini, self.berikut)
            self.berikut = giliran + self.selang
        time.sleep(giliran - kini)


def dengan_cadangan(fungsi):
    """Panggil fungsi(model) dengan model utama. Kalau gagal dan bukan karena key, coba sekali lagi dengan model cadangan."""
    try:
        return fungsi(MODEL)
    except Exception as e:
        if kode_galat(e) in DITOLAK:
            raise
        return fungsi(MODEL_CADANGAN)


def token(it):
    u = it.usage
    return {"token_masuk": u.total_input_tokens or 0, "token_keluar": (u.total_output_tokens or 0) + (u.total_thought_tokens or 0)}


def catat(jenis, **isi):
    """Satu baris log per permintaan. Isi pertanyaan, foto, dan jawaban sengaja tidak dicatat."""
    print("LOG", json.dumps({"jenis": jenis, **isi}), flush=True)


def pesan_galat(e):
    """Kalimat di layar menurut kode galatnya, supaya key yang salah tidak terbaca sebagai server sibuk."""
    kode = kode_galat(e)
    if kode in DITOLAK:
        return f"Gemini menolak permintaan (kode {kode}). Pemilik aplikasi: periksa GEMINI_API_KEY di Secrets."
    if kode == 404:
        return "Nama model tidak ditemukan (kode 404). Pemilik aplikasi: cocokkan nama model di umum.py."
    if kode in (429, 500, 503, 504):
        return f"Model sedang sibuk atau batas pemakaian tersentuh (kode {kode}). Coba lagi beberapa menit lagi."
    traceback.print_exc()
    return f"Aplikasi berhenti karena {type(e).__name__}. Pemilik aplikasi: baca log lewat Manage app."


def rentang(benar, n, z=1.96):
    """Rentang kepercayaan 95% (Wilson) untuk proporsi. Dengan contoh sedikit, rentangnya lebar, dan itu perlu terlihat."""
    if not n:
        return 0.0, 0.0
    p, d = benar / n, 1 + z * z / n
    tengah, sebar = p + z * z / (2 * n), z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return max(0.0, (tengah - sebar) / d), min(1.0, (tengah + sebar) / d)


def persen(benar, n):
    a, b = rentang(benar, n)
    return f"{benar} dari {n} ({100 * benar / n:.0f}%, rentang {100 * a:.0f}-{100 * b:.0f}%)" if n else "belum ada"
