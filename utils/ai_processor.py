# utils/ai_processor.py

import io
import os
import time
import random
from PyPDF2 import PdfReader
from docx import Document
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

# --- Fungsi Ekstraksi Teks (Robust) ---
def extract_text_from_pdf(file_stream):
    """Mengekstrak teks dari file PDF stream dengan penanganan error."""
    text = ""
    try:
        reader = PdfReader(file_stream)
        if not reader.pages:
            return "Error: File PDF tidak memiliki halaman atau corrupt."
        for page in reader.pages:
            try:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
            except Exception as page_e:
                print(f"Warning: Gagal ekstrak halaman PDF: {page_e}")
                continue # Lanjut ke halaman berikutnya
        text = ' '.join(text.split()) # Bersihkan spasi
        return text if text else "Tidak ada teks terbaca dari PDF (mungkin gambar?)."
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return f"Error: Gagal memproses file PDF. ({e})"

def extract_text_from_docx(file_stream):
    """Mengekstrak teks dari file DOCX stream dengan penanganan error."""
    text_list = []
    try:
        document = Document(file_stream)
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                text_list.append(paragraph.text.strip())
        # Ekstrak dari tabel juga
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        text_list.append(cell_text)
        text = "\n".join(text_list)
        text = ' '.join(text.split()) # Bersihkan spasi
        return text if text else "Tidak ada teks yang bisa diekstrak dari DOCX ini."
    except Exception as e:
        print(f"Error extracting DOCX: {e}")
        return f"Error: Gagal memproses file DOCX. ({e})"

def extract_text_from_file(file_storage):
    """Mendeteksi tipe file dan memanggil fungsi ekstraksi."""
    filename = file_storage.filename
    # Cek file kosong
    file_storage.seek(0, os.SEEK_END)
    if file_storage.tell() == 0:
        return "Error: File yang diunggah kosong."
    file_storage.seek(0)

    try:
        # Baca ke memory stream agar aman
        file_stream = io.BytesIO(file_storage.read())
        file_storage.seek(0) # Kembalikan pointer asli
    except Exception as e:
        print(f"Error reading file to stream: {e}")
        return f"Error: Gagal membaca file. ({e})"

    if filename.lower().endswith('.pdf'):
        return extract_text_from_pdf(file_stream)
    elif filename.lower().endswith('.docx'):
        return extract_text_from_docx(file_stream)
    else:
        return "Error: Tipe file tidak didukung (.pdf atau .docx)."

# --- Setup AI ---
NLP_MODEL = None
try:
    NLP_MODEL = spacy.load("en_core_web_sm")
    print("✅ Model spaCy 'en_core_web_sm' berhasil dimuat.")
except OSError:
    print("⚠️ PERINGATAN: Model spaCy 'en_core_web_sm' belum diunduh.")
    print("   Ekstraksi keyword mungkin kurang optimal.")
    print("   Untuk mengunduh, jalankan: python -m spacy download en_core_web_sm")

# --- Placeholder Model Sentimen (PERLU DATA TRAINING!) ---
X_TRAIN_SENTIMENT = ["kerja bagus sekali!", "sangat mengecewakan", "laporan sudah sesuai", "perlu perbaikan detail", "kinerja melampaui harapan"]
Y_TRAIN_SENTIMENT = ["Positive", "Negative", "Neutral", "Negative", "Positive"]
SENTIMENT_PIPELINE = make_pipeline(TfidfVectorizer(), MultinomialNB())
IS_SENTIMENT_TRAINED = False
try:
    if X_TRAIN_SENTIMENT and Y_TRAIN_SENTIMENT:
         SENTIMENT_PIPELINE.fit(X_TRAIN_SENTIMENT, Y_TRAIN_SENTIMENT)
         IS_SENTIMENT_TRAINED = True
         print("✅ Placeholder model sentimen 'dilatih' (data SANGAT minimal!).")
    else:
         print("⚠️ Data training sentimen kosong, model sentimen tidak dilatih.")
except Exception as e:
    print(f"❌ Gagal melatih model sentimen: {e}")

# --- Fungsi Analisis AI ---
def process_text_with_ai(text, user_skps=[]):
    """Fungsi Analisis AI menggunakan spaCy & scikit-learn dasar."""
    if not text or not isinstance(text, str):
        return {"error": "Teks input tidak valid."}

    ai_result = {}
    print(f"⏳ Memproses teks (awal): {text[:100]}...")
    start_time = time.time()

    # 1. Analisis Sentimen
    try:
        if IS_SENTIMENT_TRAINED:
            ai_result["sentiment"] = SENTIMENT_PIPELINE.predict([text])[0]
        else:
             ai_result["sentiment"] = "Model Belum Dilatih"
    except Exception as e:
        ai_result["sentiment"] = "Error Analisis"
        print(f"❌ Error prediksi sentimen: {e}")

    # 2. Ekstraksi Kata Kunci (spaCy)
    keywords = []
    if NLP_MODEL:
        try:
            max_len = NLP_MODEL.max_length - 100 # Buffer
            doc = NLP_MODEL(text[:max_len])
            keywords = list(set([chunk.text.lower().strip() for chunk in doc.noun_chunks if 1 < len(chunk.text.split()) <= 3]))[:5]
            if not keywords:
                 keywords = list(set([token.lemma_.lower().strip() for token in doc if token.pos_ in ('NOUN', 'ADJ', 'VERB') and not token.is_stop and len(token.lemma_) > 3]))[:5]
        except Exception as e:
            keywords = ["Error spaCy"]
            print(f"❌ Error ekstraksi keyword spaCy: {e}")
    else:
         keywords = list(set([word for word in text.lower().split() if len(word) > 5 and word.isalpha()]))[:5]
    ai_result["keywords"] = keywords if keywords else ["Tidak ditemukan"]

    # 3. Prediksi Kaitan SKP
    matched_skp_id = None
    max_score = 0
    text_words_set = set(ai_result["keywords"]) if ai_result["keywords"] != ["Error spaCy"] and ai_result["keywords"] != ["Tidak ditemukan"] else set()
    if not text_words_set and len(text.split()) < 200: # Buat set hanya jika teks tidak terlalu panjang
         text_words_set = set([word.lower() for word in text.split() if len(word)>3 and word.isalpha()])

    ai_result["related_skp_prediction_text"] = "Tidak Terkait Langsung (prediksi)"
    for skp in user_skps:
        skp_text_to_match = f"{skp.rencana_hasil_kerja} {skp.ekspektasi or ''}".lower()
        skp_words_set = set(skp_text_to_match.split())
        score = len(text_words_set.intersection(skp_words_set))
        if score > max_score and score > 0:
             max_score = score
             matched_skp_id = skp.id
             ai_result["related_skp_prediction_text"] = f"{skp.jenis.capitalize()}: {skp.rencana_hasil_kerja}"
    ai_result["related_skp_prediction_id"] = matched_skp_id

    # 4. Deteksi Kompetensi
    kompetensi_map = {
        "Komunikasi": ["jelas", "presentasi", "menulis", "laporan", "bicara", "respon", "kontak", "koordinasi", "diskusi", "negosiasi"],
        "Kerjasama Tim": ["tim", "bersama", "kolaborasi", "membantu", "dukungan", "kontribusi", "kelompok", "kooperatif"],
        "Orientasi Hasil": ["target", "capai", "selesai", "hasil", "kualitas", "tepat waktu", "efektif", "efisien", "output", "outcome"],
        "Inisiatif": ["usul", "ide", "proaktif", "solusi", "baru", "mandiri", "mengembangkan", "inovasi", "antisipasi"],
        "Analisis Data": ["analisis", "data", "evaluasi", "laporan", "temuan", "kesimpulan", "riset", "kajian", "identifikasi", "telaah"],
        "Pelayanan Publik": ["pelayanan", "masyarakat", "klien", "respon", "membantu", "solusi", "ramah", "sopan", "kebutuhan"]
    }
    detected_kompetensi = []
    text_lower = f" {text.lower()} "
    for komp, keys in kompetensi_map.items():
        if any(f" {key} " in text_lower for key in keys):
            detected_kompetensi.append(komp)
    ai_result["kompetensi_terdeteksi"] = detected_kompetensi if detected_kompetensi else ["Tidak terdeteksi"]

    end_time = time.time()
    print(f"✅ Hasil AI aktual (process_text_with_ai): {ai_result} (Waktu: {end_time - start_time:.2f} detik)")
    return ai_result