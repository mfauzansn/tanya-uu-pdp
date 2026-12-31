"""Tes kode tanpa API key dan tanpa internet. Jalankan: python tes_asisten.py

Gemini diganti ClientTiruan, jadi yang diuji hanya kodemu. Mutu jawabannya diukur terpisah dengan uji.py.
"""
import json
import sys
from types import SimpleNamespace

import numpy as np

import asisten

UU = asisten.baca_uu()


class ClientTiruan:
    def __init__(self, jawaban):
        self.jawaban, self.diminta = jawaban, []
        self.interactions = SimpleNamespace(create=self._jawab)
        self.models = SimpleNamespace(embed_content=lambda model, contents, config: SimpleNamespace(
            embeddings=[SimpleNamespace(values=[1.0] + [0.0] * 7) for _ in contents]))

    def _jawab(self, **isi):
        self.diminta.append(isi)
        return SimpleNamespace(output_text=self.jawaban, model=isi["model"],
                               usage=SimpleNamespace(total_input_tokens=10, total_output_tokens=3, total_thought_tokens=0))


def tanya(jawaban, pertanyaan="Berapa lama batas waktunya di pasal 46?"):
    p = asisten.potong(UU)
    c = ClientTiruan(jawaban)
    return asisten.Asisten(c, "model-uji", p, np.ones((len(p), 8)) / 8 ** 0.5).jawab(pertanyaan), c.diminta[0]


def isi(**ubah):
    return json.dumps({"status": "terjawab", "jawaban": "Paling lambat 3 x 24 jam (Pasal 46).", "pasal": [46],
                       "kutipan": "menyampaikan pemberitahuan secara tertulis paling lambat 3 x 24", **ubah})


def data_lengkap():
    assert [p["pasal"] for p in UU] == list(range(1, 77)), "UU PDP punya 76 pasal, dan urutannya harus lengkap."


def potongan_tidak_mencampur_pasal():
    for p in asisten.potong(UU):
        asal = next((u for u in UU if u["pasal"] == p["pasal"]), None)
        assert asal, f"Potongan ini tidak punya nomor pasal: {p['teks'][:60]!r}"
        badan = p["teks"].split("\n", 1)[1]
        assert f"Pasal {p['pasal']} " in p["teks"].split("\n")[0], "Baris pertama potongan harus menyebut nomor pasalnya."
        assert badan in asal["isi"] or badan in asal["penjelasan"], f"Potongan Pasal {p['pasal']} memuat teks dari pasal lain."


def tidak_ada_teks_hilang():
    kata = lambda t: len(t.split())  # noqa: E731
    ada = sum(kata(p["teks"].split("\n", 1)[1]) for p in asisten.potong(UU))
    harus = sum(kata(u["isi"]) + kata(u["penjelasan"]) for u in UU)
    assert ada == harus, f"UU-nya {harus} kata, potongannya {ada} kata."


def pasal_yang_disebut_ikut_terambil():
    p = asisten.potong(UU)
    acak = np.random.default_rng(1).normal(size=(len(p), 8))
    hasil = asisten.ambil(acak[0], acak, p, "Apa isi Pasal 49?", k=5)
    assert len(hasil) == 5 and 49 in [p[i]["pasal"] for i in hasil], "Pertanyaan menyebut Pasal 49, tapi pasalnya tidak ikut diambil."
    tanpa = asisten.ambil(acak[3], acak, p, "Berapa dendanya?", k=5)
    assert tanpa[0] == 3, "Potongan paling mirip harus ada di urutan pertama."


def kutipan_asli_lolos():
    h, _ = tanya(isi())
    assert h["status"] == "terjawab" and h["peringatan"] == [], f"Pasal dan kutipannya benar, tapi ditandai: {h['peringatan']}"


def kutipan_karangan_ditandai():
    for ubah in ({"kutipan": "wajib melapor dalam waktu tujuh hari kerja"}, {"pasal": [99]}, {"pasal": []}, {"kutipan": "3 x 24"}):
        h, _ = tanya(isi(**ubah))
        assert h["peringatan"], f"Jawaban dengan {ubah} seharusnya ditandai."


def jawaban_rusak_tidak_ditampilkan():
    for rusak in ("", "Batasnya 3 hari.", '{"status": "yakin"}', '{"status": "terjawab"}'):
        h, _ = tanya(rusak)
        assert h["status"] == "tidak_ada" and h["jawaban"] == asisten.TIDAK_TAHU, f"Jawaban model {rusak!r} tidak sah, tapi tetap ditampilkan."


def data_pribadi_disamarkan():
    _, d = tanya(isi(), "Nomorku 0812-3456-7890 bocor, aku harus apa?")
    assert "0812" not in d["input"] and d["store"] is False, "Nomor HP ikut terkirim ke model."


TES = [("data", data_lengkap), ("potongan", potongan_tidak_mencampur_pasal), ("potongan", tidak_ada_teks_hilang),
       ("pencarian", pasal_yang_disebut_ikut_terambil), ("kutipan", kutipan_asli_lolos), ("kutipan", kutipan_karangan_ditandai),
       ("jawaban", jawaban_rusak_tidak_ditampilkan), ("guardrail", data_pribadi_disamarkan)]


def main():
    lulus = 0
    for bagian, tes in TES:
        nama = f"{bagian}: {tes.__name__}"
        try:
            tes()
            lulus += 1
            print(f"LULUS  {nama}")
        except AssertionError as e:
            print(f"BELUM  {nama}\n       {e}")
        except Exception as e:
            print(f"GALAT  {nama}\n       {type(e).__name__}: {e}")
    print(f"\n{lulus} dari {len(TES)} tes lulus.")
    return lulus == len(TES)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
