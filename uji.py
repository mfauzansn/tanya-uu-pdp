"""Ukur asisten dengan 30 pertanyaan, lalu tulis HASIL-UJI.md. Butuh GEMINI_API_KEY dan memakai 30 panggilan model.

Jalankan: python uji.py          (yang sudah dijawab tidak dipanggil lagi; hapus hasil_uji.jsonl untuk mengulang dari awal)
"""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from asisten import Asisten
from umum import MODEL, Laju, baca_kunci, buat_client, persen

CATATAN = Path("hasil_uji.jsonl")


def nilai(soal, h):
    kata = [k for k in soal["harus_memuat"].lower().split("|") if k]
    pasal = int(soal["pasal"]) if soal["pasal"] else None
    return {"ketemu": pasal in h["sumber"], "pasal": pasal in h["pasal"], "status": h["status"] == soal["jenis"],
            "isi": h["status"] == "terjawab" and all(k in h["jawaban"].lower() for k in kata), "kutipan": not h["peringatan"]}


def laporan(soal, hasil):
    skor = {s["id"]: nilai(s, hasil[s["id"]]) for s in soal}
    ada, tidak, luar = ([s["id"] for s in soal if s["jenis"] == j] for j in ("terjawab", "tidak_ada", "di_luar_topik"))
    hitung = lambda ids, k: persen(sum(skor[i][k] for i in ids), len(ids))  # noqa: E731
    dijawab = [i for i in ada if hasil[i]["status"] == "terjawab"]
    md = ["# Hasil uji", "", f"Model `{MODEL}`, {len(soal)} pertanyaan yang jawabannya dicocokkan dengan teks UU.", "", "| Ukuran | Hasil |", "|---|---|",
          f"| Pasal yang benar ikut terambil (6 potongan) | {hitung(ada, 'ketemu')} |", f"| Pasal yang benar disebut di jawaban | {hitung(ada, 'pasal')} |",
          f"| Isi jawaban memuat fakta kuncinya | {hitung(ada, 'isi')} |", f"| Kutipannya persis ada di teks UU | {hitung(dijawab, 'kutipan')} |",
          f"| Mengaku tidak ada, saat memang tidak ada | {hitung(tidak, 'status')} |", f"| Menolak pertanyaan di luar topik | {hitung(luar, 'status')} |",
          f"| Waktu per jawaban, tengah | {sorted(h['detik'] for h in hasil.values())[len(hasil) // 2]:.1f} detik |".replace(".", ","), "", "## Yang meleset", ""]
    meleset = [s for s in soal if not (skor[s["id"]]["status"] and (s["jenis"] != "terjawab" or all(skor[s["id"]].values())))]
    for s in meleset:
        h = hasil[s["id"]]
        md += [f"- **{s['id']}** {s['pertanyaan']}  ", f"  Diharapkan: {s['jawaban_diharapkan']}{' (Pasal ' + s['pasal'] + ')' if s['pasal'] else ''}.  ",
               f"  Dijawab: {h['jawaban']} (pasal {h['pasal'] or '-'}){' Peringatan: ' + ' '.join(h['peringatan']) if h['peringatan'] else ''}"]
    md += [] if meleset else ["Tidak ada di set uji ini. Tambah soal yang lebih sulit sebelum menyimpulkan asistennya selalu benar."]
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    if not baca_kunci():
        sys.exit("Isi dulu GEMINI_API_KEY di environment variable.")
    with open("set_uji.csv", encoding="utf-8", newline="") as f:
        soal = list(csv.DictReader(f))
    hasil = {}
    if CATATAN.exists():
        hasil = {b["id"]: b["hasil"] for b in map(json.loads, CATATAN.read_text(encoding="utf-8").splitlines())}
    bot = Asisten(buat_client(baca_kunci()), MODEL)
    belum = [s for s in soal if s["id"] not in hasil]
    vektor = bot.embed_tanya([s["pertanyaan"] for s in belum]) if belum else []  # satu panggilan untuk semua soal
    laju = Laju()

    def jalankan(pasangan):
        laju.tunggu()
        return pasangan[0], bot.jawab(pasangan[0]["pertanyaan"], vt=pasangan[1])

    with ThreadPoolExecutor(3) as kolam, CATATAN.open("a", encoding="utf-8") as f:
        for s, h in kolam.map(jalankan, zip(belum, vektor)):
            hasil[s["id"]] = {k: v for k, v in h.items() if k != "potongan"}
            f.write(json.dumps({"id": s["id"], "hasil": hasil[s["id"]]}, ensure_ascii=False) + "\n")
            f.flush()
            print(s["id"], h["status"], h["pasal"], flush=True)
    Path("HASIL-UJI.md").write_text(laporan(soal, hasil), encoding="utf-8")
    print(Path("HASIL-UJI.md").read_text(encoding="utf-8"))
