# Tanya UU PDP

Asisten yang menjawab pertanyaan tentang UU Nomor 27 Tahun 2022 (Pelindungan Data Pribadi) dengan bahasa sehari-hari. Tiap jawaban menyebut pasalnya,
dan kutipannya dicocokkan dengan teks UU sebelum ditampilkan.
Dibuat untuk staf kantor dan pemilik usaha yang menyimpan data pelanggan tetapi tidak punya tim hukum.

![Jawaban asisten dengan nomor pasal dan kutipan yang sudah dicocokkan](docs/aplikasi.png)

> Ini **contoh hasil jadi** untuk proyek portofolio Bootcamp AI Engineer anakdata. Kerangka untuk dikerjakan sendiri ada di branch [`main`](../../tree/main).

**Ini alat bantu membaca, bukan nasihat hukum.** Aturan turunan UU ini tidak dimuat.

## Hasil uji

30 pertanyaan: 22 ada jawabannya di UU, 4 tidak diatur di UU ini, dan 4 di luar topik ([HASIL-UJI.md](HASIL-UJI.md)).

| | Hasil |
|---|---|
| Pasal yang benar disebut di jawaban | 22 dari 22 (rentang 85-100%) |
| Kutipannya persis ada di teks UU | 21 dari 22 |
| Mengaku tidak ada, saat memang tidak ada | 4 dari 4 |
| Menolak pertanyaan di luar topik | 4 dari 4 |

**Kegagalan yang ditemukan:** di satu soal, jawabannya benar tetapi kutipannya gabungan dua baris yang tidak bersebelahan di UU. Aplikasi menandainya
dengan peringatan dan tidak menampilkan kutipan itu sebagai kutipan asli.

**Yang berubah sesudah uji pertama:** model menulis batas waktu dengan huruf ("tiga kali dua puluh empat jam"), jadi pembaca sulit mencocokkannya dengan
pasal. Sesudah satu kalimat ditambahkan di `ATURAN`, angkanya ditulis sebagai angka.

## Cara kerjanya

```mermaid
flowchart LR
  U[76 pasal dan penjelasannya] --> P[Satu pasal satu potongan]
  P --> V[Vektor disimpan di repo]
  Q[Pertanyaan] --> S[Email dan nomor HP disamarkan]
  S --> C[Cari 6 potongan paling mirip, plus pasal yang disebut]
  V --> C
  C --> G[Gemini: jawaban, nomor pasal, kutipan]
  G --> K{Pasal dan kutipannya ada di potongan?}
  K -->|ya| T[Tampilkan]
  K -->|tidak| W[Tampilkan dengan peringatan]
```

| Keputusan | Alasannya |
|---|---|
| Dipotong per pasal, bukan per jumlah kata | Setiap jawaban harus bisa menunjuk pasalnya |
| Pasal yang disebut di pertanyaan selalu diambil | Embedding mencari kemiripan arti dan lemah soal angka seperti "Pasal 49" |
| Vektor disimpan di repo | Aplikasi yang baru menyala tidak memakai kuota embedding |
| Tanpa database vektor | Potongannya 99. Perkalian matriks biasa sudah cukup |

## Menjalankan

```bash
pip install -r requirements.txt
python tes_asisten.py                # tes kode, tanpa API key
export GEMINI_API_KEY=...            # key gratis dari Google AI Studio
streamlit run app.py
python uji.py                        # ukur ulang 30 pertanyaan
```

## Batasan

- Set ujinya kecil dan dibuat oleh pembuat proyek ini dengan bantuan AI, jadi pertanyaan orang lain bisa lebih sulit.
- Teks bawaan PDF resminya rusak di banyak tempat. `data/uu-pdp.json` disusun ulang dari gambar halamannya, lalu diperiksa. Kalau ada perbedaan, naskah resmi yang berlaku.

## Sumber data

[UU Nomor 27 Tahun 2022](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022) dari JDIH BPK. Peraturan perundang-undangan tidak memiliki hak cipta
(Pasal 42 UU Nomor 28 Tahun 2014).
