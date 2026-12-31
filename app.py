import streamlit as st

from asisten import Asisten, baca_uu
from umum import MODEL, baca_kunci, buat_client, catat, dengan_cadangan, kode_galat, pesan_galat

BATAS = 15  # pertanyaan per kunjungan
CONTOH = ["Berapa lama batas waktu perusahaan memberi tahu kalau dataku bocor?", "Data apa saja yang termasuk data spesifik?",
          "Bolehkah aku minta dataku dihapus?"]

st.set_page_config(page_title="Tanya UU PDP")
st.title("Tanya UU PDP")
st.caption("Bertanya tentang UU Nomor 27 Tahun 2022 (Pelindungan Data Pribadi) dengan bahasa sehari-hari. Tiap jawaban menyebut pasalnya.")
st.warning("Ini alat bantu membaca, bukan nasihat hukum. Baca pasal aslinya sebelum mengambil keputusan, dan tanyakan ke ahli hukum "
           "untuk kasus sungguhan. Aturan turunan UU ini tidak dimuat di sini.")
st.caption("Pertanyaanmu dikirim ke Gemini API milik Google. Jangan menulis nama atau data pribadi siapa pun.")

kunci = baca_kunci()
if not kunci:
    st.error("GEMINI_API_KEY belum diisi di Secrets aplikasi.")
    st.stop()


@st.cache_resource
def siapkan(kunci):
    return Asisten(buat_client(kunci), MODEL), {p["pasal"]: p for p in baca_uu()}


st.session_state.setdefault("riwayat", [])
riwayat = st.session_state["riwayat"]


def tampilkan(h, uu):
    st.write(h["jawaban"])
    if h["status"] != "terjawab":
        return
    if h["peringatan"]:
        st.warning("Periksa sendiri: " + " ".join(h["peringatan"]))
    else:
        st.markdown(f"> {h['kutipan']}")
        st.caption("Kutipan ini sudah dicocokkan dengan teks UU.")
    for n in [n for n in h["pasal"] if n in uu]:
        with st.expander(f"Baca Pasal {n} lengkap"):
            st.text(uu[n]["isi"])
            if uu[n]["penjelasan"]:
                st.markdown("**Penjelasan**")
                st.text(uu[n]["penjelasan"])


bot, uu = siapkan(kunci)
for tanya, h in riwayat:
    st.chat_message("user").write(tanya)
    with st.chat_message("assistant"):
        tampilkan(h, uu)

pilihan = None
if not riwayat:
    for kolom, teks in zip(st.columns(len(CONTOH)), CONTOH):
        if kolom.button(teks):
            pilihan = teks
tanya = st.chat_input("Tulis pertanyaanmu", max_chars=400) or pilihan
if tanya:
    if len(riwayat) >= BATAS:
        st.warning(f"Batas {BATAS} pertanyaan per kunjungan sudah tercapai.")
        st.stop()
    st.chat_message("user").write(tanya)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Mencari pasalnya..."):
                h = dengan_cadangan(lambda model: bot.jawab(tanya, model=model))
        except Exception as e:
            catat("galat", kode=kode_galat(e))
            st.error(pesan_galat(e))
            st.stop()
        catat(h["status"], **{k: h[k] for k in ("model", "detik", "token_masuk", "token_keluar", "pasal")}, peringatan=len(h["peringatan"]))
        tampilkan(h, uu)
    riwayat.append((tanya, h))
    st.rerun()
