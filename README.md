# Tanya UU PDP (kerangka)

Proyek portofolio AI Engineer dengan **naskah undang-undang asli**. Kamu membangun asisten yang menjawab pertanyaan tentang UU Pelindungan Data Pribadi,
menyebut pasalnya, dan membuktikan kutipannya. Kasus yang sama ada di banyak kantor: SOP, kontrak, dan kebijakan panjang yang jarang dibaca orang.

## Mulai

1. Klik **Use this template → Create a new repository**.
2. Buka di Codespaces atau laptop (Python 3.12), lalu jalankan:

   ```bash
   pip install -r requirements.txt
   python tes_asisten.py
   ```

3. Isi `GEMINI_API_KEY` di environment variable, lalu `streamlit run app.py`. Pertama kali dibuka, aplikasinya menghitung vektor UU dulu.

Aplikasinya sudah bisa menjawab sejak awal, tapi pasalnya sering salah. `tes_asisten.py` menulis `LULUS` atau `BELUM` untuk delapan syarat, tanpa API key.
Di awal empat yang lulus.

Tab **Actions** menjalankan tes yang sama tiap kali kamu push. Tandanya merah sampai semua tes lulus, dan itu wajar selama tahapnya belum selesai.

## Tahapnya

| Tahap | Yang jadi | Tes yang jadi LULUS |
|---|---|---|
| 1. Kenali datanya | baca 10 pasal di `data/uu-pdp.json`, tulis lima pertanyaan yang mungkin ditanyakan orang kantor | - |
| 2. Satu pasal satu potongan | `potong()` | potongan |
| 3. Cari yang tepat | `ambil()` | pencarian |
| 4. Aturan menjawab | `ATURAN`: kapan menjawab, kapan mengaku tidak ada, kapan menolak | - |
| 5. Periksa kutipannya | `periksa()` | kutipan |
| 6. Ukur | `python uji.py`, tambah soalmu di `set_uji.csv`, `HASIL-UJI.md` | - |
| 7. Tayang dan README | Streamlit Community Cloud, README dengan hasil uji dan satu kegagalan | - |

Panduan tiap tahap ada di LMS, kelas Bootcamp AI Engineer, sesi **Proyek data asli**.

## Yang membuat proyek ini milikmu

Tambahkan minimal satu: peraturan lain yang kamu pakai di pekerjaanmu, perbandingan dua cara memotong dengan angka ujinya, atau 20 pertanyaan dari orang
sungguhan di kantormu.

## Contoh hasil jadi

Branch [`contoh-jadi`](https://github.com/mfauzansn/tanya-uu-pdp/tree/contoh-jadi) berisi satu cara menyelesaikannya. Buka sesudah kamu mencoba tiap tahap sendiri. Kalau dipakai untuk
portofolio, tulis bagian mana yang kamu kerjakan dan apa yang kamu ubah, karena itulah yang ditanyakan saat interview.

## Sumber data

[UU Nomor 27 Tahun 2022](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022) dari JDIH BPK. Peraturan perundang-undangan tidak memiliki hak cipta
(Pasal 42 UU Nomor 28 Tahun 2014). Teks bawaan PDF-nya rusak di banyak tempat, jadi `data/uu-pdp.json` disusun ulang dari gambar halamannya, lalu diperiksa.
Kalau ada perbedaan, naskah resmi yang berlaku.
