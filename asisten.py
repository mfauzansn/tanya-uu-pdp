"""Inti asisten UU PDP: potong per pasal, cari, jawab dengan menyebut pasal, lalu periksa kutipannya. Dipakai app.py dan uji.py."""
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np

from umum import samarkan, token, ulang

DATA = Path(__file__).with_name("data")
MODEL_EMBEDDING = "gemini-embedding-2"
TIDAK_TAHU = "Aku tidak menemukan jawabannya di UU PDP. Bisa jadi diatur di peraturan lain."
TOLAK = "Aku hanya menjawab pertanyaan tentang UU Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi."
SKEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["terjawab", "tidak_ada", "di_luar_topik"]},
        "jawaban": {"type": "string", "description": "Maksimal tiga kalimat, bahasa sehari-hari."},
        "pasal": {"type": "array", "items": {"type": "integer"}, "description": "Nomor pasal yang dipakai."},
        "kutipan": {"type": "string", "description": "Satu potongan kalimat dari pasal itu, disalin persis, 6 sampai 30 kata."},
    },
    "required": ["status", "jawaban", "pasal", "kutipan"],
}
# Tahap 4: tulis aturanmu. Kapan "tidak_ada", kapan "di_luar_topik"? Boleh memakai pengetahuan lain? Boleh menyimpulkan siapa yang bersalah?
ATURAN = """Kamu menjawab pertanyaan tentang UU Pelindungan Data Pribadi dari potongan yang diberikan."""


def baca_uu():
    return json.loads((DATA / "uu-pdp.json").read_text(encoding="utf-8"))


def potong(uu, maks_kata=220):
    """Pecah UU jadi potongan untuk dicari. Hasil: list berisi {"pasal": nomor, "jenis": "pasal" atau "penjelasan", "teks": ...}.

    Tahap 2. VERSI AWAL: teksnya dipotong rata tiap 220 kata, jadi satu potongan bisa berisi ujung satu pasal dan awal pasal lain,
    dan penjelasannya tidak ikut. Buat potongan per pasal. Baris pertamanya menyebut pasal dan babnya, misalnya
    "Pasal 46 UU PDP, BAB VI ...", lalu isinya mulai di baris kedua. Penjelasan yang tidak kosong jadi potongan sendiri. Pasal yang
    lebih panjang dari maks_kata dipecah di batas baris.
    """
    kata = " ".join(p["isi"] for p in uu).split()
    return [{"pasal": 0, "jenis": "pasal", "teks": f"Potongan {i // maks_kata + 1}\n" + " ".join(kata[i:i + maks_kata])}
            for i in range(0, len(kata), maks_kata)]


def sidik(potongan):
    return hashlib.sha256("\n".join(p["teks"] for p in potongan).encode()).hexdigest()[:16]


def ambil(vektor_tanya, vektor, potongan, tanya, k=6):
    """Nomor k potongan yang paling mirip dengan pertanyaan.

    Tahap 3. VERSI AWAL: hanya memakai kemiripan arti. Pertanyaan "Apa isi pasal 49?" gagal, karena embedding lemah soal angka.
    Kalau pertanyaannya menyebut nomor pasal, pasal itu harus selalu ikut terambil.
    """
    return [int(i) for i in np.argsort(-(vektor @ vektor_tanya))][:k]


def polos(teks):
    return " ".join(re.findall(r"\w+", teks.lower()))


def periksa(jawab, potongan):
    """Periksa jawaban model terhadap sumbernya. Hasilnya daftar peringatan; kosong berarti pasal dan kutipannya benar-benar ada.

    Tahap 5. VERSI AWAL: semua jawaban dianggap benar. Yang perlu ditandai: jawaban tanpa pasal, pasal yang tidak ada di potongan yang
    diberikan, dan kutipan yang tidak ditemukan di potongan mana pun. Pakai polos() supaya beda tanda baca tidak dianggap salah.
    """
    return []


def baca_jawaban(teks_json):
    """JSON dari model jadi dictionary. Jawaban yang tidak sah diperlakukan sebagai "tidak_ada", bukan ditampilkan mentah."""
    try:
        isi = json.loads(teks_json or "")
        assert isi["status"] in SKEMA["properties"]["status"]["enum"]
        return {"status": isi["status"], "jawaban": str(isi["jawaban"]).strip(), "pasal": sorted({int(n) for n in isi["pasal"]}), "kutipan": str(isi["kutipan"])}
    except (ValueError, KeyError, TypeError, AssertionError):
        return {"status": "tidak_ada", "jawaban": "", "pasal": [], "kutipan": ""}


class Asisten:
    def __init__(self, client, model, potongan=None, vektor=None):
        self.client, self.model = client, model
        self.potongan = potongan or potong(baca_uu())
        self.vektor = vektor if vektor is not None else self._muat_vektor()

    def embed(self, daftar_teks):
        from google.genai import types
        hasil = []
        for i in range(0, len(daftar_teks), 50):
            hasil += ulang(lambda: self.client.models.embed_content(
                model=MODEL_EMBEDDING, contents=[types.Content(parts=[types.Part.from_text(text=t)]) for t in daftar_teks[i:i + 50]],
                config=types.EmbedContentConfig(output_dimensionality=768))).embeddings
        v = np.array([e.values for e in hasil], dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    def _muat_vektor(self):
        """Vektor UU disimpan di repo, jadi aplikasi yang menyala tidak memakai kuota. Dihitung ulang kalau potongannya berubah."""
        berkas = DATA / "vektor.npz"
        if berkas.exists():
            isi = np.load(berkas)
            if str(isi["sidik"]) == sidik(self.potongan):
                return isi["vektor"]
        vektor = self.embed([f"title: {p['teks'].splitlines()[0]} | text: {p['teks']}" for p in self.potongan])
        np.savez_compressed(berkas, vektor=vektor.astype(np.float16), sidik=sidik(self.potongan))
        return vektor

    def embed_tanya(self, daftar):
        return self.embed([f"task: question answering | query: {samarkan(t)}" for t in daftar])

    def jawab(self, pertanyaan, model=None, k=6, vt=None):
        dikirim, mulai = samarkan(pertanyaan), time.time()
        vt = self.embed_tanya([pertanyaan])[0] if vt is None else vt
        dipakai = [self.potongan[i] for i in ambil(vt, self.vektor, self.potongan, dikirim, k)]
        prompt = "Potongan UU:\n\n" + "\n\n".join(p["teks"] for p in dipakai) + f"\n\nPertanyaan: {dikirim}"
        it = ulang(lambda: self.client.interactions.create(
            model=model or self.model, input=prompt, system_instruction=ATURAN, store=False,
            response_format={"type": "text", "mime_type": "application/json", "schema": SKEMA}))
        isi = baca_jawaban(it.output_text)
        if isi["status"] != "terjawab":
            isi = {**isi, "jawaban": TOLAK if isi["status"] == "di_luar_topik" else TIDAK_TAHU, "pasal": [], "kutipan": ""}
        return {**isi, "peringatan": periksa(isi, dipakai), "sumber": list(dict.fromkeys(p["pasal"] for p in dipakai)), "potongan": dipakai,
                "dikirim": dikirim, "detik": round(time.time() - mulai, 2), "model": it.model, **token(it)}
