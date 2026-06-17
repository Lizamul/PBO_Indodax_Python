import streamlit as strl
import mysql.connector
import pandas as pd
from decimal import Decimal

# --- 1. CLASS INDUK (PARENT CLASS) ---
class DatabaseConnection:
    def __init__(self):
        self.config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'db_indodax'
        }

    def connect_db(self):
        return mysql.connector.connect(**self.config)


# --- 2. CLASS ANAK (CHILD CLASS) ---
class TickerRepository(DatabaseConnection):
    def __init__(self):
        super().__init__()

    def get_sample_data(self, limit_amount):
        conn = self.connect_db()
        cursor = conn.cursor(dictionary=True)
        query = "SELECT id, pair, last_price, high_24h, created_at FROM indodax_tickers LIMIT %s"
        cursor.execute(query, (limit_amount,))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result

    def get_data_by_pair(self, pair_name, limit_amount):
        conn = self.connect_db()
        cursor = conn.cursor(dictionary=True)
        query = """
            SELECT id, pair, last_price, high_24h, created_at 
            FROM indodax_tickers 
            WHERE pair = %s 
            LIMIT %s
        """
        cursor.execute(query, (pair_name, limit_amount))
        result = cursor.fetchall()
        cursor.close()
        conn.close()
        return result


# --- 3. CLASS UTAMA DASHBOARD ---
class IndodaxDashboard:
    def __init__(self):
        self.repo = TickerRepository()

    @staticmethod
    def reset_callback():
        """Fungsi pembantu (Callback) untuk membersihkan form sebelum render ulang"""
        strl.session_state.search_word = ""
        if "my_search_key" in strl.session_state:
            strl.session_state.my_search_key = ""

    def render(self):
        strl.set_page_config(page_title="Indodax Ticker Dashboard", layout="wide")
        strl.title("📊 Indodax Ticker Dashboard (Python - Streamlit)")

        # --- INISIALISASI MEMORI STATE ---
        if "search_word" not in strl.session_state:
            strl.session_state.search_word = ""

        strl.markdown("### Fitur Penyaringan Aset")

        # --- PANEL UTAS: FORM FILTER ---
        with strl.form(key='search_form'):
            col1, col2 = strl.columns([3, 1])
            with col1:
                search_input = strl.text_input(
                    "Masukkan Nama Pair (contoh: btc_idr):",
                    value=strl.session_state.search_word,
                    key="my_search_key"
                ).strip().lower()
            with col2:
                strl.markdown("<div style='padding-top: 28px;'></div>", unsafe_allow_html=True)
                submit_button = strl.form_submit_button(label="Filter Aset")

        # --- TOMBOL RESET DENGAN CALLBACK RESMI ---
        # Menggunakan parameter 'on_click' untuk menjamin eksekusi pembersihan yang aman
        strl.button("Reset Data", on_click=self.reset_callback)

        # --- LOGIKA PEMILIHAN DATA ---
        is_filtered = False
        data_mentah = []

        if submit_button and search_input:
            strl.session_state.search_word = search_input
            with strl.spinner('Sedang menyaring data koin...'):
                data_mentah = self.repo.get_data_by_pair(search_input, 50000)
                is_filtered = True
        else:
            if strl.session_state.search_word:
                data_mentah = self.repo.get_data_by_pair(strl.session_state.search_word, 50000)
                is_filtered = True
                search_input = strl.session_state.search_word
            else:
                data_mentah = self.repo.get_sample_data(10000)

        # --- PROSES RENDER DATA ---
        if data_mentah:
            df = pd.DataFrame(data_mentah)
            df.columns = ["ID", "Pair Aset", "Last Price", "High 24h", "Created At"]

            df["Last Price"] = df["Last Price"].apply(lambda x: str(Decimal(str(x))))
            df["High 24h"] = df["High 24h"].apply(lambda x: str(Decimal(str(x))))

            strl.dataframe(df, use_container_width=True)

            total_rows = len(df)
            if is_filtered:
                strl.info(f"ℹ️ Berhasil memuat {total_rows:,} baris data hasil penyaringan untuk pair '{search_input}'.")
            else:
                strl.success(f"ℹ️ Menampilkan {total_rows:,} data default awal.")
        else:
            strl.warning("⚠️ Data tidak ditemukan atau kolom pencarian kosong! Silakan masukkan nama pair yang valid.")


# --- RUNNING APPLICATION ---
if __name__ == "__main__":
    app = IndodaxDashboard()
    app.render()