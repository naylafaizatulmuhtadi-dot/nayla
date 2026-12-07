import streamlit as st
from google import genai
from google.genai import types
import json
import time
import os
import csv
from datetime import datetime

# 1. Konfigurasi Halaman Web Profesional
st.set_page_config(
    page_title="ChemArgue: Intelligent Feedback System (Asam-Basa)",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Nama file penyimpanan database lokal (Khusus Materi Asam-Basa)
FILE_LOG_LOGIN = "log_kehadiran_asambasa.csv"
FILE_DATA_ARGUMEN = "data_argumen_asambasa.csv"
FILE_BANK_KASUS = "bank_kasus_asambasa.json"

# Bank kasus bawaan (Default) materi Asam-Basa
DEFAULT_KASUS = {
    "Kasus 1: Kekuatan Asam vs Konsentrasi (pH & Daya Hantar Listrik)": (
        "Terdapat dua gelas kimia di laboratorium. Gelas A berisi larutan asam asetat <b>CH₃COOH 0,1 M</b> (Ka = 1,8 × 10⁻⁵) "
        "dan Gelas B berisi larutan asam klorida <b>HCl 0,001 M</b>. Seorang mahasiswa mengklaim bahwa larutan CH₃COOH pada Gelas A "
        "memiliki sifat asam yang lebih kuat, nilai pH yang lebih rendah, dan nyala lampu uji elektrolit yang lebih terang dibandingkan "
        "Gelas B karena konsentrasi molaritas CH₃COOH (0,1 M) seratus kali lebih besar daripada HCl (0,001 M). "
        "Setujukah Anda dengan klaim mahasiswa tersebut? Susunlah argumen ilmiah Anda!"
    ),
    "Kasus 2: Teori Asam-Basa Brønsted-Lowry pada Amonia (NH₃)": (
        "Gas amonia ketika dilarutkan dalam air mengalami reaksi kesetimbangan ionisasi: "
        "<b>NH₃(aq) + H₂O(l) ⇌ NH₄⁺(aq) + OH⁻(aq)</b> dengan nilai Kb = 1,8 × 10⁻⁵. "
        "Seorang siswa berpendapat bahwa karena rumus kimia NH₃ memiliki tiga atom hidrogen (H) dan tidak memiliki gugus OH, "
        "maka NH₃ seharusnya bertindak sebagai asam yang mendonorkan proton (H⁺) kepada molekul air. "
        "Evaluasilah pendapat siswa tersebut berdasarkan teori asam-basa Brønsted-Lowry dan struktur pasangan elektron bebas (Lewis)!"
    ),
    "Kasus 3: Sistem Larutan Penyangga (Buffer) pada pH Darah Manusia": (
        "Darah manusia memiliki pH normal yang relatif konstan di kisaran <b>7,35 – 7,45</b> karena adanya sistem penyangga karbonat: "
        "<b>H₂CO₃(aq) ⇌ H⁺(aq) + HCO₃⁻(aq)</b>. Ketika seseorang melakukan olahraga berat secara ekstrem, metabolisme otot menghasilkan "
        "banyak asam laktat yang melepaskan ion H⁺ ke dalam aliran darah. Seorang praktikan mengklaim bahwa pH darah orang tersebut "
        "akan langsung anjlok drastis menjadi di bawah 4,0 karena ion H⁺ dari asam laktat tidak dapat dinetralkan oleh darah. "
        "Buatlah argumen ilmiah untuk menanggapi klaim praktikan tersebut!"
    ),
    "Kasus 4: Titrasi Asam Lemah oleh Basa Kuat & Pemilihan Indikator": (
        "Pada praktikum titrasi 25 mL larutan asam asetat (<b>CH₃COOH 0,1 M</b>) dengan larutan natrium hidroksida (<b>NaOH 0,1 M</b>), "
        "seorang mahasiswa mengusulkan penggunaan indikator <b>Metil Merah</b> (trayek pH 4,2 – 6,3) dengan alasan bahwa saat jumlah mol "
        "asam dan basa tepat habis bereaksi (titik ekuivalen), larutan pasti bersifat netral pada pH = 7,0. "
        "Evaluasilah ketepatan klaim mahasiswa tersebut ditinjau dari konsep hidrolisis garam pada titik ekuivalen dan pemilihan indikator!"
    )
}

# Fungsi mengelola Bank Kasus agar web bisa dipakai berulang kali untuk kasus baru
def muat_bank_kasus():
    if not os.path.isfile(FILE_BANK_KASUS):
        with open(FILE_BANK_KASUS, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_KASUS, f, ensure_ascii=False, indent=4)
        return DEFAULT_KASUS
    try:
        with open(FILE_BANK_KASUS, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_KASUS

def simpan_bank_kasus(data_kasus):
    with open(FILE_BANK_KASUS, "w", encoding="utf-8") as f:
        json.dump(data_kasus, f, ensure_ascii=False, indent=4)

# Fungsi menyimpan daftar kehadiran login
def catat_login(nama, absen, kelas):
    file_ada = os.path.isfile(FILE_LOG_LOGIN)
    with open(FILE_LOG_LOGIN, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_ada:
            writer.writerow(["Waktu Masuk", "Nama Lengkap", "NIM / No. Absen", "Kelas / Rombel"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), nama, absen, kelas])

# Fungsi menyimpan hasil evaluasi argumen CER beserta iterasi revisi
def simpan_evaluasi(nama, absen, kelas, kasus, revisi_ke, claim, evidence, reasoning, sc, se, sr, total, feedback):
    file_ada = os.path.isfile(FILE_DATA_ARGUMEN)
    with open(FILE_DATA_ARGUMEN, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_ada:
            writer.writerow([
                "Waktu Submit", "Nama Lengkap", "NIM / No. Absen", "Kelas / Rombel",
                "Sub-Topik Asam-Basa", "Percobaan Ke", "Claim", "Evidence", "Reasoning",
                "Skor Claim", "Skor Evidence", "Skor Reasoning", "Total Skor", "Umpan Balik Socratic AI"
            ])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), nama, absen, kelas,
            kasus, revisi_ke, claim, evidence, reasoning, sc, se, sr, total, feedback
        ])

# Fungsi membaca CSV
def baca_csv(nama_file):
    if not os.path.isfile(nama_file):
        return []
    with open(nama_file, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)

# 2. Injeksi Custom CSS Profesional (Pink Glassmorphism & Animasi Halus)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    .stApp {
        background: linear-gradient(135deg, #fff5f8 0%, #ffeef4 45%, #fce4ec 100%);
    }

    @keyframes float {
        0% { transform: translateY(0px); }
        50% { transform: translateY(-7px); }
        100% { transform: translateY(0px); }
    }

    @keyframes pulseGlow {
        0% { box-shadow: 0 8px 25px rgba(216, 27, 96, 0.22); }
        50% { box-shadow: 0 12px 35px rgba(255, 20, 147, 0.45); }
        100% { box-shadow: 0 8px 25px rgba(216, 27, 96, 0.22); }
    }

    @keyframes popIn {
        0% { opacity: 0; transform: scale(0.94) translateY(10px); }
        100% { opacity: 1; transform: scale(1) translateY(0px); }
    }

    .pink-header {
        background: linear-gradient(110deg, #d81b60 0%, #ff1493 55%, #ec407a 100%);
        color: white;
        padding: 30px 28px;
        border-radius: 22px;
        text-align: center;
        margin-bottom: 28px;
        animation: float 5s ease-in-out infinite, pulseGlow 4s infinite;
    }
    .pink-header h1 {
        color: white !important;
        margin: 0;
        font-size: 2.15rem;
        font-weight: 800;
        letter-spacing: -0.5px;
    }
    .pink-header p {
        color: #ffeef4 !important;
        margin-top: 8px;
        font-size: 1.02rem;
        font-weight: 500;
    }

    .glass-card {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(12px);
        border: 2px solid #f8bbd0;
        border-radius: 22px;
        padding: 30px;
        max-width: 580px;
        margin: 10px auto 25px auto;
        text-align: center;
        box-shadow: 0 12px 32px rgba(194, 24, 91, 0.12);
        animation: popIn 0.5s ease-out;
    }

    .case-card {
        background: rgba(255, 255, 255, 0.96);
        border-left: 8px solid #d81b60;
        border-radius: 18px;
        padding: 24px;
        margin: 15px 0 25px 0;
        box-shadow: 0 6px 20px rgba(194, 24, 91, 0.1);
        transition: all 0.3s ease;
        color: #4a0e2e;
        animation: popIn 0.5s ease-out;
    }
    .case-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 28px rgba(216, 27, 96, 0.2);
    }

    .user-badge {
        background: white;
        border: 1.5px solid #f06292;
        color: #880e4f;
        padding: 10px 22px;
        border-radius: 50px;
        font-weight: 700;
        font-size: 0.95rem;
        display: inline-block;
        margin-bottom: 18px;
        box-shadow: 0 4px 12px rgba(240, 98, 146, 0.18);
    }

    .stTextArea textarea, .stTextInput input {
        border-radius: 14px !important;
        border: 1.8px solid #f48fb1 !important;
        background-color: #ffffff !important;
        transition: all 0.25s ease !important;
    }
    .stTextArea textarea:focus, .stTextInput input:focus {
        border-color: #d81b60 !important;
        box-shadow: 0 0 12px rgba(216, 27, 96, 0.28) !important;
    }

    div.stButton > button:first-child {
        background: linear-gradient(45deg, #c2185b, #ff1493);
        color: white;
        border-radius: 50px;
        border: none;
        padding: 12px 28px;
        font-size: 16px;
        font-weight: 700;
        width: 100%;
        box-shadow: 0 6px 18px rgba(216, 27, 96, 0.3);
        transition: all 0.3s ease;
    }
    div.stButton > button:first-child:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 24px rgba(216, 27, 96, 0.5);
        background: linear-gradient(45deg, #ad1457, #e91e63);
        color: white;
    }

    .score-card {
        background: white;
        border: 2px solid #f8bbd0;
        border-radius: 20px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 6px 16px rgba(194, 24, 91, 0.1);
        animation: popIn 0.5s ease-out;
        transition: all 0.3s ease;
    }
    .score-card:hover {
        transform: translateY(-6px);
        border-color: #d81b60;
    }
    .score-num {
        font-size: 2.2rem;
        font-weight: 800;
        color: #c2185b;
        margin: 6px 0;
    }
    .score-title {
        font-weight: 700;
        color: #880e4f;
        font-size: 0.92rem;
        letter-spacing: 0.5px;
    }

    .feedback-box {
        background: white;
        border-radius: 20px;
        padding: 26px;
        margin-top: 22px;
        border: 2px solid #f48fb1;
        box-shadow: 0 8px 24px rgba(194, 24, 91, 0.12);
        animation: popIn 0.7s ease-out;
    }

    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #f48fb1, #d81b60);
    }
</style>
""", unsafe_allow_html=True)

# 3. Koneksi API & Konfigurasi PIN Rahasia Admin
try:
    api_key = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)
except Exception:
    st.error("Konfigurasi sistem belum lengkap: Pastikan `GEMINI_API_KEY` telah diatur pada `secrets.toml`.")
    st.stop()

# Mengambil kode akses Admin dari secrets.toml (atau fallback ke kode rahasia di balik layar)
KODE_AKSES_ADMIN = st.secrets.get("ADMIN_PIN", "kimia123")

# 4. Inisialisasi Session State
if "sudah_login" not in st.session_state:
    st.session_state.sudah_login = False
if "nama_siswa" not in st.session_state:
    st.session_state.nama_siswa = ""
if "absen_siswa" not in st.session_state:
    st.session_state.absen_siswa = ""
if "kelas_siswa" not in st.session_state:
    st.session_state.kelas_siswa = ""
if "admin_terautentikasi" not in st.session_state:
    st.session_state.admin_terautentikasi = False
if "riwayat_revisi" not in st.session_state:
    st.session_state.riwayat_revisi = []

bank_kasus = muat_bank_kasus()

# 5. Sidebar Navigasi Profesional
with st.sidebar:
    st.markdown("<h3 style='color:#ad1457; text-align:center; margin-bottom:5px;'>🌸 ChemArgue Portal</h3>", unsafe_allow_html=True)
    st.caption("<p style='text-align:center; margin-top:0;'>Intelligent Feedback System — Asam & Basa</p>", unsafe_allow_html=True)
    st.markdown("---")

    mode_pov = st.radio(
        "Pilih Ruang Akses:",
        ["👩‍🎓 Ruang Belajar (Mahasiswa/Siswa)", "👩‍🏫 Portal Dosen / Peneliti (Admin)"]
    )

    st.markdown("---")
    if st.session_state.sudah_login and "Ruang Belajar" in mode_pov:
        st.markdown(f"""
        **👩‍🔬 Pengguna Aktif:**  
        `{st.session_state.nama_siswa}`  
        **🔢 NIM/Absen:** `{st.session_state.absen_siswa}`  
        **🏫 Kelas:** `{st.session_state.kelas_siswa}`
        """)
        if st.button("🚪 Keluar Sesi Belajar"):
            st.session_state.sudah_login = False
            st.session_state.riwayat_revisi = []
            st.rerun()

    with st.expander("📖 Panduan Rubrik CER (Level 1-4)"):
        st.markdown("""
        * **Level 4 (Sangat Baik):** Klaim akurat, bukti kuantitatif/kualitatif (Ka/Kb, pH, spesi ion) lengkap, penalaran mengaitkan teori asam-basa & representasi submikroskopik (partikel) secara logis.
        * **Level 3 (Baik):** Klaim tepat dan menyertakan bukti data, namun penjelasan mekanisme partikel/teori asam-basa belum utuh.
        * **Level 2 (Cukup):** Menyertakan klaim dan data dasar tanpa penalaran penghubung yang jelas.
        * **Level 1 (Dasar):** Hanya menyatakan klaim singkat tanpa bukti dan alasan ilmiah.
        """)

    st.caption("© 2026 Riset Pendidikan Kimia — Materi Asam dan Basa")

# 6. Header Utama
st.markdown("""
<div class="pink-header">
    <h1>🌸 ChemArgue: Intelligent Feedback System 🧪</h1>
    <p>Pengembangan Kemampuan Argumentasi Ilmiah Berbasis <i>Claim, Evidence, & Reasoning (CER)</i> pada Materi Asam dan Basa</p>
</div>
""", unsafe_allow_html=True)

# ==============================================================================
# MODE 1: RUANG BELAJAR MAHASISWA / SISWA
# ==============================================================================
if "Ruang Belajar" in mode_pov:

    # A. HALAMAN LOGIN IDENTITAS
    if not st.session_state.sudah_login:
        st.markdown("""
        <div class="glass-card">
            <h2 style="color:#c2185b; margin-top:0;">🧪 Registrasi Sesi Argumentasi Asam-Basa</h2>
            <p style="color:#6a1b4d; margin-bottom:5px;">Masukkan identitas akademik Anda untuk memulai analisis studi kasus Asam-Basa dan mendapatkan umpan balik formatif secara <i>real-time</i>.</p>
        </div>
        """, unsafe_allow_html=True)

        col_kiri, col_tengah, col_kanan = st.columns([1, 1.8, 1])
        with col_tengah:
            input_nama = st.text_input("🌸 Nama Lengkap:", placeholder="Masukkan nama lengkap Anda")
            input_absen = st.text_input("🔢 NIM / Nomor Presensi:", placeholder="Masukkan NIM atau nomor presensi")
            input_kelas = st.selectbox(
                "🏫 Kelas / Rombongan Belajar:",
                [
                    "-- Pilih Kelas --",
                    "Pendidikan Kimia - Kelas A",
                    "Pendidikan Kimia - Kelas B",
                    "Pendidikan Kimia - Kelas C",
                    "Kelas XI MIPA 1",
                    "Kelas XI MIPA 2",
                    "Kelas Eksperimen"
                ]
            )

            st.write("")
            if st.button("✨ Mulai Sesi Pembelajaran 🚀"):
                if input_nama.strip() and input_absen.strip() and input_kelas != "-- Pilih Kelas --":
                    st.session_state.nama_siswa = input_nama.strip()
                    st.session_state.absen_siswa = input_absen.strip()
                    st.session_state.kelas_siswa = input_kelas
                    st.session_state.sudah_login = True

                    catat_login(input_nama.strip(), input_absen.strip(), input_kelas)
                    st.rerun()
                else:
                    st.warning("🌸 Mohon lengkapi seluruh kolom identitas sebelum melanjutkan.")

    # B. RUANG PENGERJAAN & REVISI ARGUMEN CER ASAM-BASA
    else:
        st.markdown(f"""
        <div class="user-badge">
            👩‍🔬 {st.session_state.nama_siswa} &nbsp;|&nbsp; 🆔 {st.session_state.absen_siswa} &nbsp;|&nbsp; 🏫 {st.session_state.kelas_siswa}
        </div>
        """, unsafe_allow_html=True)

        daftar_judul_kasus = list(bank_kasus.keys())
        kasus = st.selectbox("🧪 Pilih Skenario Studi Kasus Asam-Basa:", daftar_judul_kasus)
        teks_kasus = bank_kasus[kasus]

        st.markdown(f"""
        <div class="case-card">
            <h4 style="margin-top:0; color:#c2185b;">🔬 Skenario Permasalahan Ilmiah (Asam-Basa):</h4>
            <p style="margin-bottom:0; font-size:1.05rem; line-height:1.65;">{teks_kasus}</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<h3 style='color:#ad1457;'>✍️ Konstruksi Argumen Ilmiah (Kerangka CER)</h3>", unsafe_allow_html=True)
        st.caption("Silakan susun argumen Anda. Anda dapat memperbaiki dan mengirimkan ulang argumen berdasarkan umpan balik sistem (*Iterative Revision*).")

        claim = st.text_area(
            "💡 1. Claim (Pernyataan posisi atau kesimpulan ilmiah Anda terhadap kasus di atas):",
            placeholder="Contoh: Saya tidak setuju dengan klaim tersebut karena larutan HCl 0,001 M memiliki pH yang lebih rendah dibandingkan CH3COOH 0,1 M..."
        )
        evidence = st.text_area(
            "📊 2. Evidence (Bukti data kuantitatif/kualitatif seperti nilai Ka/Kb, konsentrasi [H⁺]/[OH⁻], persamaan reaksi ionisasi, atau trayek pH):",
            placeholder="Contoh: Berdasarkan data, HCl adalah asam kuat (α = 1) sehingga [H⁺] = 10⁻³ M (pH = 3), sedangkan CH3COOH adalah asam lemah dengan Ka = 1,8 × 10⁻⁵..."
        )
        reasoning = st.text_area(
            "🧠 3. Reasoning (Penalaran teoretis berdasarkan teori Asam-Basa, derajat ionisasi di level submikroskopik/partikel, hidrolisis, atau prinsip buffer):",
            placeholder="Contoh: Secara submikroskopik, molekul HCl terionisasi sempurna di dalam air menghasilkan ion H⁺ dan Cl⁻ yang bebas bergerak, sedangkan molekul CH3COOH..."
        )

        terisi = sum([1 for x in [claim, evidence, reasoning] if len(x.strip()) > 5])
        st.caption(f"✨ Kelengkapan konstruksi argumen: **{terisi}/3 komponen**")
        st.progress(terisi / 3)

        if st.button("💖 Analisis & Evaluasi Argumen Saya ✨"):
            if claim.strip() and evidence.strip() and reasoning.strip():
                progress_text = st.empty()
                bar = st.progress(0)
                for persen, pesan in [
                    (35, "🌸 Menganalisis struktur Claim dan bukti data Asam-Basa..."),
                    (75, "🧪 Mengevaluasi penalaran konsep & representasi submikroskopik ion..."),
                    (100, "✨ Menyusun umpan balik reflektif (Cognitive Scaffolding)...")
                ]:
                    progress_text.markdown(f"**{pesan}**")
                    bar.progress(persen)
                    time.sleep(0.3)
                progress_text.empty()
                bar.empty()

                # Hitung percobaan revisi ke berapa pada sesi ini
                revisi_ke = sum([1 for r in st.session_state.riwayat_revisi if r["kasus"] == kasus]) + 1

                prompt_siswa = f"""
                Nama: {st.session_state.nama_siswa}
                Sub-Topik Asam-Basa: {kasus}
                Skenario Soal: {teks_kasus}
                Percobaan Revisi Ke: {revisi_ke}
                Argumen yang disusun:
                - Claim: {claim}
                - Evidence: {evidence}
                - Reasoning: {reasoning}
                """

                response = client.models.generate_content(
                    model="gemini-3.8-flash",
                    contents=prompt_siswa,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        system_instruction=(
                            "Kamu adalah Intelligent Feedback System untuk perkuliahan Pendidikan Kimia pada materi ASAM DAN BASA. "
                            "Evaluasilah kemampuan argumentasi ilmiah pengguna berdasarkan kerangka Claim-Evidence-Reasoning (CER) "
                            "dengan meninjau ketepatan konsep makroskopik (pH, daya hantar, indikator), submikroskopik/partikel (derajat ionisasi, spesi ion/molekul dalam larutan, transfer proton/pasangan elektron), "
                            "dan simbolik (persamaan reaksi, perhitungan pH, Ka/Kb, buffer, hidrolisis). "
                            "Berikan umpan balik bersifat cognitive scaffolding (Socratic question) tanpa membocorkan jawaban akhir secara langsung. "
                            "Kembalikan respons HANYA dalam format JSON dengan struktur berikut:\n"
                            "{\n"
                            '  "skor_claim": <angka bulat 1 sampai 4>,\n'
                            '  "skor_evidence": <angka bulat 1 sampai 4>,\n'
                            '  "skor_reasoning": <angka bulat 1 sampai 4>,\n'
                            '  "kekuatan": "<apresiasi spesifik terhadap konsep kimia asam-basa pengguna yang sudah tepat>",\n'
                            '  "pertanyaan_pemicu": "<pertanyaan reflektif Socratic untuk membantu pengguna memperbaiki miskonsepsi asam-basa atau memperkuat kaitan bukti dan teori>",\n'
                            '  "tips_perbaikan": "<saran konkret bagian mana dari Claim, Evidence, atau Reasoning yang perlu direvisi>"\n'
                            "}"
                        )
                    )
                )

                try:
                    hasil = json.loads(response.text)
                    skor_c = int(hasil.get("skor_claim", 1))
                    skor_e = int(hasil.get("skor_evidence", 1))
                    skor_r = int(hasil.get("skor_reasoning", 1))
                    total_skor = skor_c + skor_e + skor_r

                    simpan_evaluasi(
                        st.session_state.nama_siswa,
                        st.session_state.absen_siswa,
                        st.session_state.kelas_siswa,
                        kasus, revisi_ke, claim, evidence, reasoning,
                        skor_c, skor_e, skor_r, total_skor,
                        hasil.get("pertanyaan_pemicu", "-")
                    )

                    st.session_state.riwayat_revisi.append({
                        "kasus": kasus,
                        "revisi_ke": revisi_ke,
                        "skor_c": skor_c,
                        "skor_e": skor_e,
                        "skor_r": skor_r,
                        "total": total_skor
                    })

                    if total_skor >= 10:
                        st.balloons()
                    else:
                        st.toast("🌸 Umpan balik siap! Silakan cermati saran perbaikan di bawah.", icon="🧪")

                    st.markdown("---")
                    st.markdown(f"<h3 style='text-align:center; color:#c2185b;'>🎀 Hasil Evaluasi Formatif (Iterasi Ke-{revisi_ke}) 🎀</h3>", unsafe_allow_html=True)

                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.markdown(f"""
                        <div class="score-card">
                            <div class="score-title">💡 CLAIM (LEVEL {skor_c})</div>
                            <div class="score-num">{skor_c} / 4</div>
                            <div>{"🌸" * skor_c}{"⚪" * (4 - skor_c)}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col2:
                        st.markdown(f"""
                        <div class="score-card">
                            <div class="score-title">📊 EVIDENCE (LEVEL {skor_e})</div>
                            <div class="score-num">{skor_e} / 4</div>
                            <div>{"🌸" * skor_e}{"⚪" * (4 - skor_e)}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col3:
                        st.markdown(f"""
                        <div class="score-card">
                            <div class="score-title">🧠 REASONING (LEVEL {skor_r})</div>
                            <div class="score-num">{skor_r} / 4</div>
                            <div>{"🌸" * skor_r}{"⚪" * (4 - skor_r)}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    st.markdown(f"""
                    <div class="feedback-box">
                        <h4 style="color:#c2185b; margin-top:0;">🌟 Analisis Ketepatan Konsep Asam-Basa:</h4>
                        <p style="color:#4a0e2e; font-size:1.02rem; line-height:1.6;">{hasil.get("kekuatan", "-")}</p>
                        <hr style="border-top: 1px dashed #f48fb1;">
                        <h4 style="color:#ad1457;">🤔 Pertanyaan Pemicu Reflektif (Cognitive Scaffolding):</h4>
                        <p style="color:#4a0e2e; font-size:1.02rem; line-height:1.6; background:#fff5f8; padding:15px; border-radius:12px; border-left:5px solid #d81b60;">
                            {hasil.get("pertanyaan_pemicu", "-")}
                        </p>
                        <p style="color:#880e4f; font-size:0.95rem; margin-bottom:0;">
                            <b>💡 Panduan Revisi Selanjutnya:</b> {hasil.get("tips_perbaikan", "-")}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

                except Exception:
                    st.subheader("📝 Hasil Evaluasi & Umpan Balik:")
                    st.markdown(response.text)
            else:
                st.warning("🌸 Mohon lengkapi ketiga komponen (**Claim, Evidence, dan Reasoning**) sebelum melakukan evaluasi.")

        # Menampilkan Riwayat Iterasi Siswa pada Sesi Ini
        if len(st.session_state.riwayat_revisi) > 0:
            st.markdown("---")
            with st.expander("📈 Lihat Riwayat Perkembangan Revisi Argumen Anda di Sesi Ini"):
                for item in st.session_state.riwayat_revisi:
                    st.markdown(
                        f"- **{item['kasus']}** (Iterasi ke-{item['revisi_ke']}): "
                        f"Claim = **{item['skor_c']}**, Evidence = **{item['skor_e']}**, "
                        f"Reasoning = **{item['skor_r']}** ➡️ **Total Skor: {item['total']}/12**"
                    )

# ==============================================================================
# MODE 2: PORTAL DOSEN / PENELITI (ADMIN) - TANPA MEMBOCORKAN PIN DI LAYAR
# ==============================================================================
else:
    if not st.session_state.admin_terautentikasi:
        st.markdown("""
        <div class="glass-card">
            <h2 style="color:#c2185b; margin-top:0;">🔒 Otentikasi Portal Dosen & Peneliti</h2>
            <p style="color:#6a1b4d;">Halaman ini dikhususkan bagi peneliti dan dosen pengampu untuk memantau aktivitas mahasiswa, mengelola studi kasus Asam-Basa, dan mengunduh data penelitian.</p>
        </div>
        """, unsafe_allow_html=True)

        c_kiri, c_tengah, c_kanan = st.columns([1, 1.5, 1])
        with c_tengah:
            input_pin = st.text_input("🔑 Masukkan Kode Otorisasi Admin:", type="password", placeholder="Masukkan kode akses...")
            if st.button("🔓 Masuk ke Dashboard Peneliti"):
                if input_pin == KODE_AKSES_ADMIN:
                    st.session_state.admin_terautentikasi = True
                    st.rerun()
                else:
                    st.error("❌ Kode otorisasi tidak valid. Akses ditolak.")

    else:
        col_judul, col_logout = st.columns([4, 1])
        with col_judul:
            st.markdown("<h2 style='color:#c2185b; margin-top:0;'>👩‍🏫 Dashboard Manajemen Penelitian: Materi Asam-Basa</h2>", unsafe_allow_html=True)
        with col_logout:
            if st.button("🔒 Kunci Portal Admin"):
                st.session_state.admin_terautentikasi = False
                st.rerun()

        data_login = baca_csv(FILE_LOG_LOGIN)
        data_argumen = baca_csv(FILE_DATA_ARGUMEN)

        # Ringkasan Metrik Utama
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(f"""
            <div class="score-card">
                <div class="score-title">👥 KEHADIRAN MASUK</div>
                <div class="score-num">{len(data_login)}</div>
                <div>Sesi Tercatat</div>
            </div>
            """, unsafe_allow_html=True)
        with m2:
            st.markdown(f"""
            <div class="score-card">
                <div class="score-title">📝 TOTAL SUBMIT CER</div>
                <div class="score-num">{len(data_argumen)}</div>
                <div>Argumen Dianalisis</div>
            </div>
            """, unsafe_allow_html=True)
        with m3:
            rata_rata = 0.0
            if len(data_argumen) > 0:
                total_semua = sum([int(row.get("Total Skor", 0)) for row in data_argumen])
                rata_rata = round(total_semua / len(data_argumen), 2)
            st.markdown(f"""
            <div class="score-card">
                <div class="score-title">🌟 RERATA SKOR TOTAL</div>
                <div class="score-num">{rata_rata} / 12</div>
                <div>Skala Kerangka CER</div>
            </div>
            """, unsafe_allow_html=True)
        with m4:
            st.markdown(f"""
            <div class="score-card">
                <div class="score-title">📚 BANK STUDI KASUS</div>
                <div class="score-num">{len(bank_kasus)}</div>
                <div>Skenario Aktif</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")
        tab_nilai, tab_hadir, tab_kelola_kasus, tab_pengaturan = st.tabs([
            "📊 Data Evaluasi Argumen (CER)",
            "📋 Log Kehadiran Mahasiswa/Siswa",
            "➕ Kelola Bank Studi Kasus",
            "⚙️ Pengaturan Database"
        ])

        # TAB 1: Data Evaluasi & Filter Kelas
        with tab_nilai:
            st.subheader("📊 Rekapitulasi Jawaban & Skor Argumentasi Asam-Basa")
            if len(data_argumen) > 0:
                col_f1, col_f2 = st.columns(2)
                with col_f1:
                    daftar_kelas = ["Semua Kelas"] + sorted(list(set([r.get("Kelas / Rombel", "") for r in data_argumen])))
                    pilih_kelas = st.selectbox("🏫 Filter Berdasarkan Kelas:", daftar_kelas)
                with col_f2:
                    cari_nama = st.text_input("🔍 Cari Nama / NIM:", placeholder="Ketik nama atau NIM...")

                data_terfilter = data_argumen
                if pilih_kelas != "Semua Kelas":
                    data_terfilter = [r for r in data_terfilter if r.get("Kelas / Rombel") == pilih_kelas]
                if cari_nama.strip():
                    kata = cari_nama.strip().lower()
                    data_terfilter = [
                        r for r in data_terfilter
                        if kata in r.get("Nama Lengkap", "").lower() or kata in r.get("NIM / No. Absen", "").lower()
                    ]

                st.dataframe(data_terfilter, use_container_width=True)

                with open(FILE_DATA_ARGUMEN, "rb") as f:
                    st.download_button(
                        label="📥 Unduh Seluruh Data Evaluasi CER Asam-Basa (.CSV / Excel)",
                        data=f,
                        file_name=f"data_penelitian_cer_asambasa_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
            else:
                st.info("🌸 Belum ada data pengiriman argumen yang terekam.")

        # TAB 2: Log Kehadiran
        with tab_hadir:
            st.subheader("📋 Riwayat Masuk Pengguna")
            if len(data_login) > 0:
                st.dataframe(data_login, use_container_width=True)
                with open(FILE_LOG_LOGIN, "rb") as f:
                    st.download_button(
                        label="📥 Unduh Log Kehadiran (.CSV / Excel)",
                        data=f,
                        file_name=f"log_kehadiran_asambasa_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
            else:
                st.info("🌸 Belum ada pengguna yang tercatat masuk.")

        # TAB 3: Kelola Studi Kasus
        with tab_kelola_kasus:
            st.subheader("➕ Tambah atau Kelola Skenario Studi Kasus Asam-Basa")
            st.write("Gunakan fitur ini untuk menambahkan studi kasus Asam-Basa baru tanpa perlu mengubah kode program.")

            judul_baru = st.text_input("📌 Judul Sub-Topik / Kasus Baru:", placeholder="Contoh: Kasus 5: Sifat Asam-Basa Garam Aluminium Sulfat pada Penjernihan Air")
            isi_baru = st.text_area("🔬 Narasi Skenario Kasus & Data Kimia:", placeholder="Tuliskan skenario permasalahan kontekstual beserta data Ka/Kb atau persamaan reaksinya...")

            if st.button("💾 Simpan Studi Kasus Baru"):
                if judul_baru.strip() and isi_baru.strip():
                    bank_kasus[judul_baru.strip()] = isi_baru.strip()
                    simpan_bank_kasus(bank_kasus)
                    st.success(f"Studi kasus '{judul_baru}' berhasil ditambahkan dan langsung tampil di halaman mahasiswa!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.warning("Harap isi judul dan narasi skenario kasus terlebih dahulu.")

            st.markdown("---")
            st.write("**Daftar Studi Kasus Asam-Basa Aktif Saat Ini:**")
            for idx, (jdl, narasi) in enumerate(list(bank_kasus.items()), start=1):
                with st.expander(f"{idx}. {jdl}"):
                    st.markdown(narasi, unsafe_allow_html=True)
                    if len(bank_kasus) > 1:
                        if st.button(f"🗑️ Hapus Kasus Ini", key=f"hapus_{idx}"):
                            del bank_kasus[jdl]
                            simpan_bank_kasus(bank_kasus)
                            st.rerun()

        # TAB 4: Pengaturan Reset Database
        with tab_pengaturan:
            st.subheader("⚙️ Manajemen Penyimpanan Data")
            st.warning("Perhatian: Menghapus rekaman akan mengosongkan tabel kehadiran dan skor evaluasi saat ini. Pastikan Anda sudah mengunduh cadangan file CSV terlebih dahulu.")
            col_r1, col_r2 = st.columns(2)
            with col_r1:
                if st.button("🗑️ Kosongkan Rekaman Kehadiran & Skor Siswa"):
                    if os.path.isfile(FILE_LOG_LOGIN):
                        os.remove(FILE_LOG_LOGIN)
                    if os.path.isfile(FILE_DATA_ARGUMEN):
                        os.remove(FILE_DATA_ARGUMEN)
                    st.success("Seluruh rekaman kehadiran dan evaluasi berhasil dikosongkan.")
                    time.sleep(0.5)
                    st.rerun()
            with col_r2:
                if st.button("🔄 Kembalikan Bank Kasus ke Pengaturan Awal (Default)"):
                    simpan_bank_kasus(DEFAULT_KASUS)
                    st.success("Bank studi kasus berhasil dikembalikan ke 4 kasus bawaan Asam-Basa.")
                    time.sleep(0.5)
                    st.rerun()