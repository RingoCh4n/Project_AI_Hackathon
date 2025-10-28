import os
import time
import random
import json
from flask import Flask, render_template, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from sqlalchemy.exc import SQLAlchemyError # Import error SQLAlchemy
from utils.ai_processor import extract_text_from_file, process_text_with_ai
# from dotenv import load_dotenv

# load_dotenv() # Uncomment jika pakai .env

# --- Konfigurasi Aplikasi ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

app = Flask(__name__)
# Ganti secret key ini di production! Bisa generate random string.
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'default-dev-secret-12345!@#$')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(BASE_DIR, "talentpulse.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16MB limit

db = SQLAlchemy(app)

# Pastikan folder uploads ada
if not os.path.exists(UPLOAD_FOLDER):
    try:
        os.makedirs(UPLOAD_FOLDER)
        print(f"✅ Folder '{UPLOAD_FOLDER}' berhasil dibuat.")
    except OSError as e:
        print(f"❌ Gagal membuat folder '{UPLOAD_FOLDER}': {e}")
        # Pertimbangkan apakah aplikasi harus berhenti jika folder upload gagal dibuat
        # exit(1)

# --- Model Database ---
# (Definisi model User, SKP, Evidence sama seperti di jawaban sebelumnya)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    nip = db.Column(db.String(20), unique=True, nullable=False)
    jabatan = db.Column(db.String(150))
    unit_kerja = db.Column(db.String(150))
    penilai_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    penilai = db.relationship('User', remote_side=[id], backref='bawahan')
    skps = db.relationship('SKP', backref='user', lazy='dynamic', cascade="all, delete-orphan")
    evidences = db.relationship('Evidence', backref='user', lazy='dynamic', cascade="all, delete-orphan")

    def __repr__(self): return f'<User {self.name}>'

class SKP(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    periode = db.Column(db.String(10), nullable=False, default="2025")
    jenis = db.Column(db.String(10), nullable=False)
    rencana_hasil_kerja = db.Column(db.Text, nullable=False)
    ekspektasi = db.Column(db.Text, nullable=True)

    def __repr__(self): return f'<SKP {self.id} for User {self.user_id}>'

class Evidence(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    skp_id = db.Column(db.Integer, db.ForeignKey('skp.id'), nullable=True)
    periode = db.Column(db.String(10), nullable=False, default="2025")
    sumber = db.Column(db.String(100))
    nama_file = db.Column(db.String(255), nullable=True)
    teks_bukti = db.Column(db.Text)
    hasil_ai = db.Column(db.JSON)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())

    skp = db.relationship('SKP', backref='evidences')

    def __repr__(self): return f'<Evidence {self.id} for User {self.user_id}>'


# --- Fungsi Bantuan ---
def allowed_file(filename):
    """Memeriksa apakah ekstensi file diizinkan."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- Fungsi Seeding Dummy Data (Robust) ---
def seed_database():
    """Mengisi database dengan data dummy jika tabel User kosong."""
    print("⏳ Mencoba seeding database...")
    if User.query.first() is None:
        print("   Database kosong, memulai seeding...")
        try:
            # Data sama seperti sebelumnya...
            users_data = [
                {'name': 'Budi Santoso', 'nip': '198501012010121001', 'jabatan': 'Analis Kebijakan Ahli Muda', 'unit_kerja': 'Biro Perencanaan'},
                {'name': 'Citra Lestari', 'nip': '199003152015032002', 'jabatan': 'Pranata Komputer Ahli Pertama', 'unit_kerja': 'Pusdatin'},
                {'name': 'Agus Wijaya', 'nip': '198807202014111003', 'jabatan': 'Pengelola Keuangan', 'unit_kerja': 'Biro Keuangan', 'penilai_nip': '198501012010121001'},
                {'name': 'Dewi Anggraini', 'nip': '199211052018012004', 'jabatan': 'Analis SDM Aparatur Ahli Pertama', 'unit_kerja': 'Biro SDM', 'penilai_nip': '198501012010121001'},
                {'name': 'Eko Prasetyo', 'nip': '199502282020121005', 'jabatan': 'Pengadministrasi Umum', 'unit_kerja': 'Bagian Tata Usaha', 'penilai_nip': '199211052018012004'},
                {'name': 'Fitriani Rahayu', 'nip': '198909102013052006', 'jabatan': 'Arsiparis Ahli Muda', 'unit_kerja': 'Biro Umum'},
                {'name': 'Gunawan Setya', 'nip': '199304182019031007', 'jabatan': 'Teknisi Jaringan', 'unit_kerja': 'Pusdatin', 'penilai_nip': '199003152015032002'},
                {'name': 'Herlina Sari', 'nip': '199108252017022008', 'jabatan': 'Perancang Peraturan Ahli Muda', 'unit_kerja': 'Biro Hukum'},
                {'name': 'Indra Permana', 'nip': '198706022012081009', 'jabatan': 'Auditor Ahli Pertama', 'unit_kerja': 'Inspektorat'},
                {'name': 'Joko Susilo', 'nip': '199412302021011010', 'jabatan': 'Calon Analis Kebijakan', 'unit_kerja': 'Biro Perencanaan', 'penilai_nip': '198501012010121001'}
            ]
            user_objects = {}
            for data in users_data:
                penilai_nip = data.pop('penilai_nip', None)
                user = User(**data)
                user_objects[user.nip] = {'obj': user, 'penilai_nip': penilai_nip}
                db.session.add(user)
            db.session.commit() # Commit user dulu

            # Set penilai_id setelah semua user punya ID
            for nip, data in user_objects.items():
                if data['penilai_nip'] and data['penilai_nip'] in user_objects:
                    try:
                        penilai_user_obj = user_objects[data['penilai_nip']]['obj']
                        # Pastikan penilai_user_obj sudah punya ID (harusnya sudah setelah commit)
                        if penilai_user_obj.id:
                             data['obj'].penilai_id = penilai_user_obj.id
                        else:
                             print(f"   ⚠️ Peringatan: Gagal menemukan ID untuk penilai NIP {data['penilai_nip']}")
                    except KeyError:
                        print(f"   ⚠️ Peringatan: NIP Penilai {data['penilai_nip']} tidak ditemukan di data user.")


            # Data SKP sama seperti sebelumnya...
            skp_data = [
                 {'user_nip': '198501012010121001', 'jenis': 'utama', 'rencana_hasil_kerja': 'Laporan Analisis Kebijakan X Selesai', 'ekspektasi': 'Selesai tepat waktu sesuai standar kualitas A'},
                 {'user_nip': '198501012010121001', 'jenis': 'utama', 'rencana_hasil_kerja': 'Koordinasi Penyusunan Rencana Strategis Unit Y', 'ekspektasi': 'Dokumen Renstra disetujui Pimpinan'},
                 {'user_nip': '198501012010121001', 'jenis': 'tambahan', 'rencana_hasil_kerja': 'Menjadi Narasumber Kegiatan Z', 'ekspektasi': 'Materi tersampaikan dengan baik'},
                 {'user_nip': '199003152015032002', 'jenis': 'utama', 'rencana_hasil_kerja': 'Pengembangan Fitur Aplikasi SIMPEG', 'ekspektasi': 'Fitur A dan B selesai diimplementasi'},
                 {'user_nip': '199003152015032002', 'jenis': 'utama', 'rencana_hasil_kerja': 'Pemeliharaan Server Database', 'ekspektasi': 'Uptime server 99%'},
                 {'user_nip': '198807202014111003', 'jenis': 'utama', 'rencana_hasil_kerja': 'Verifikasi Laporan Keuangan Bulanan', 'ekspektasi': 'Verifikasi selesai maks tanggal 5 bulan berikutnya'},
                 {'user_nip': '199211052018012004', 'jenis': 'utama', 'rencana_hasil_kerja': 'Analisis Kebutuhan Pelatihan ASN', 'ekspektasi': 'Laporan analisis kebutuhan disajikan'},
                 {'user_nip': '199502282020121005', 'jenis': 'utama', 'rencana_hasil_kerja': 'Pengelolaan Surat Masuk dan Keluar', 'ekspektasi': 'Semua surat teradministrasi H+1'},
                 {'user_nip': '198909102013052006', 'jenis': 'utama', 'rencana_hasil_kerja': 'Penataan Arsip Dinamis Aktif', 'ekspektasi': 'Arsip tertata sesuai standar kearsipan'},
                 {'user_nip': '199304182019031007', 'jenis': 'utama', 'rencana_hasil_kerja': 'Troubleshooting Jaringan Internal', 'ekspektasi': 'Masalah jaringan terselesaikan < 1 jam'},
                 {'user_nip': '199108252017022008', 'jenis': 'utama', 'rencana_hasil_kerja': 'Penyusunan Draft Peraturan Menteri X', 'ekspektasi': 'Draft selesai harmonisasi'},
                 {'user_nip': '198706022012081009', 'jenis': 'utama', 'rencana_hasil_kerja': 'Audit Kinerja Unit Z', 'ekspektasi': 'Laporan Hasil Audit diterbitkan'},
                 {'user_nip': '199412302021011010', 'jenis': 'utama', 'rencana_hasil_kerja': 'Membantu Penyusunan Bahan Analisis Kebijakan X', 'ekspektasi': 'Bahan analisis valid dan relevan'},
            ]
            for data in skp_data:
                user_nip = data.pop('user_nip')
                # Ambil ID user dari objek yang sudah di-commit
                try:
                    user_id = user_objects[user_nip]['obj'].id
                    if user_id: # Pastikan ID ada
                        skp = SKP(user_id=user_id, **data)
                        db.session.add(skp)
                    else:
                         print(f"   ⚠️ Peringatan: Gagal mendapatkan ID untuk NIP {user_nip} saat membuat SKP.")
                except KeyError:
                     print(f"   ⚠️ Peringatan: NIP {user_nip} tidak ditemukan di data user saat membuat SKP.")


            db.session.commit() # Commit semua user dan skp
            print("✅ Seeding database berhasil.")
        except SQLAlchemyError as e: # Tangkap error database spesifik
            db.session.rollback()
            print(f"❌ Seeding database GAGAL (SQLAlchemy Error): {e}")
        except Exception as e:
            db.session.rollback()
            print(f"❌ Seeding database GAGAL (Error Umum): {e}")
            # raise e # Opsional: Hentikan aplikasi jika seeding gagal total
    else:
        print("   Database sudah berisi data, seeding dilewati.")


# --- Rute Flask ---
@app.route('/')
def index():
    """Menampilkan halaman utama dengan daftar ASN."""
    users = [] # Default list kosong
    try:
        # Query data ASN
        users = User.query.order_by(User.name).all()
        if not users:
            print("   ⚠️ Peringatan: Tidak ada data user ditemukan di database.")
    except Exception as e:
        print(f"❌ Error saat query data users: {e}")
        # flash("Gagal memuat data ASN dari database. Coba refresh.", "danger") # Tampilkan pesan error di UI
    return render_template('index.html', page_title="Dashboard TalentPulse AI Pro", users=users)

@app.route('/get_skp/<int:user_id>')
def get_skp(user_id):
    """API untuk mengambil data SKP seorang ASN."""
    user = db.session.get(User, user_id)
    if not user:
         print(f"❌ User ID {user_id} tidak ditemukan saat get_skp.")
         abort(404, description="User tidak ditemukan")

    try:
        # Ambil SKP untuk periode '2025'
        skps = user.skps.filter_by(periode="2025").order_by(SKP.jenis.desc()).all() # Gunakan relasi lazy='dynamic'
        skp_list = [
            {
                "id": s.id,
                "jenis": s.jenis,
                "rencana_hasil_kerja": s.rencana_hasil_kerja,
                "ekspektasi": s.ekspektasi
            } for s in skps
        ]
        return jsonify(skp_list)
    except Exception as e:
        print(f"❌ Error saat query SKP untuk user {user_id}: {e}")
        abort(500, description="Gagal memuat data SKP.")


@app.route('/process_evidence', methods=['POST'])
def process_evidence_api():
    """API untuk memproses teks bukti dan menyimpannya."""
    if not request.is_json: abort(400, description="Request harus format JSON")
    data = request.get_json()
    evidence_text, user_id = data.get('text', '').strip(), data.get('user_id')

    if not evidence_text or not user_id: abort(400, description="Parameter 'text' dan 'user_id' diperlukan.")
    try:
        user_id_int = int(user_id)
        user = db.session.get(User, user_id_int)
        if not user: abort(404, description=f"User ID {user_id_int} tidak ditemukan.")
    except ValueError:
        abort(400, description="'user_id' harus berupa angka.")

    # Ambil SKP user untuk konteks AI
    user_skps = user.skps.filter_by(periode="2025").all()

    # Panggil fungsi AI
    try:
        ai_result = process_text_with_ai(evidence_text, user_skps)
        if isinstance(ai_result, dict) and "error" in ai_result:
             print(f"⚠️ AI returned error: {ai_result['error']}")
             # Jangan abort, simpan saja errornya di DB
             # abort(500, description=f"Gagal memproses AI: {ai_result['error']}")
    except Exception as e:
        print(f"❌ Exception during AI Processing: {e}")
        ai_result = {"error": "Terjadi kesalahan internal saat pemrosesan AI."}
        # abort(500, description="Terjadi kesalahan internal saat pemrosesan AI.")

    # Simpan ke database
    try:
        evidence_entry = Evidence(
            user_id=user.id,
            skp_id=ai_result.get('related_skp_prediction_id'),
            sumber="Input Teks",
            teks_bukti=evidence_text,
            hasil_ai=ai_result, # Simpan hasil AI (termasuk error jika ada)
            periode="2025"
        )
        db.session.add(evidence_entry)
        db.session.commit()
        print(f"✅ Bukti teks berhasil disimpan untuk user {user_id}")
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"❌ Database error saat menyimpan bukti teks: {e}")
        abort(500, description="Gagal menyimpan bukti ke database.")

    return jsonify(ai_result)

@app.route('/upload_extract', methods=['POST'])
def upload_extract_file_api():
    """API untuk upload file, ekstrak teks, proses AI, dan simpan."""
    user_id_str = request.form.get('user_id') # user_id dikirim via FormData
    if not user_id_str: abort(400, description="Parameter 'user_id' diperlukan dalam form data.")

    try:
        user_id = int(user_id_str)
        user = db.session.get(User, user_id)
        if not user: abort(404, description=f"User dengan ID {user_id} tidak ditemukan.")
    except ValueError:
        abort(400, description="'user_id' harus berupa angka.")

    if 'evidenceFile' not in request.files: return jsonify({"error": "Tidak ada bagian file 'evidenceFile'"}), 400
    file = request.files['evidenceFile']
    if not file or file.filename == '': return jsonify({"error": "Tidak ada file yang dipilih"}), 400

    if allowed_file(file.filename):
        original_filename = secure_filename(file.filename)
        # Ekstrak teks (pastikan file pointer di awal)
        file.seek(0)
        extracted_text = extract_text_from_file(file)

        # Handle error ekstraksi
        if isinstance(extracted_text, str) and extracted_text.startswith("Error:"):
             print(f"❌ Error ekstraksi file '{original_filename}': {extracted_text}")
             return jsonify({"error": extracted_text}), 400

        # Ambil SKP user untuk konteks AI
        user_skps = user.skps.filter_by(periode="2025").all()

        # Proses dengan AI
        ai_result = {}
        try:
            ai_result = process_text_with_ai(extracted_text, user_skps)
            if isinstance(ai_result, dict) and "error" in ai_result:
                 print(f"⚠️ AI returned error after upload: {ai_result['error']}")
        except Exception as e:
             print(f"❌ Exception during AI Processing after upload: {e}")
             ai_result = {"error": "Terjadi kesalahan internal saat pemrosesan AI teks file."}

        # Simpan bukti ke database
        db_error_msg = None
        try:
            evidence_entry = Evidence(
                user_id=user.id,
                skp_id=ai_result.get('related_skp_prediction_id'),
                sumber="Upload File",
                nama_file=original_filename,
                teks_bukti=extracted_text,
                hasil_ai=ai_result,
                periode="2025"
            )
            db.session.add(evidence_entry)
            db.session.commit()
            print(f"✅ Bukti file '{original_filename}' berhasil disimpan untuk user {user_id}")
        except SQLAlchemyError as e:
             db.session.rollback()
             print(f"❌ Database error saat menyimpan bukti file: {e}")
             db_error_msg = "Gagal menyimpan bukti ke database."

        # Siapkan respons
        response_data = {"extracted_text": extracted_text, "ai_result": ai_result}
        status_code = 200 # Default OK
        if db_error_msg:
            response_data["db_error"] = db_error_msg
            status_code = 500 # Internal Server Error jika DB gagal
        elif ai_result.get("error"): # Jika ada error dari AI
            # Pertimbangkan status 207 (Multi-Status) jika teks terekstrak tapi AI error
            status_code = 207 if extracted_text else 500

        return jsonify(response_data), status_code

    else:
        return jsonify({"error": "Tipe file tidak diizinkan (.pdf atau .docx)."}), 400


# --- Error Handlers (Contoh) ---
@app.errorhandler(400)
def bad_request(error):
    return jsonify(error=str(error.description)), 400

@app.errorhandler(404)
def not_found(error):
    return jsonify(error=str(error.description)), 404

@app.errorhandler(500)
def internal_server_error(error):
    # Log error detail di server
    print(f"❌ Internal Server Error: {error}")
    # Beri pesan generik ke client
    return jsonify(error=str(error.description) if hasattr(error, 'description') else "Terjadi kesalahan internal server."), 500


# --- Menjalankan Aplikasi & Seeding ---
if __name__ == '__main__':
    # Pastikan dijalankan dalam konteks aplikasi untuk akses db
    with app.app_context():
        print("⏳ Memastikan tabel database ada...")
        try:
            db.create_all() # Buat tabel jika belum ada
            print("✅ Tabel database siap.")
            seed_database() # Coba isi data dummy jika perlu
        except SQLAlchemyError as e: # Tangkap error DB spesifik
            print(f"❌ CRITICAL: Gagal saat inisialisasi database: {e}")
            print("   Pastikan file database tidak corrupt atau terkunci.")
            # Pertimbangkan exit jika DB gagal total
            # exit(1)
        except Exception as e: # Tangkap error umum lainnya
             print(f"❌ CRITICAL: Gagal saat inisialisasi aplikasi: {e}")
             # exit(1)

    print("\n🚀 Menjalankan server Flask...")
    # Gunakan host='0.0.0.0' agar bisa diakses dari device lain di jaringan yg sama
    # debug=True HANYA untuk development, matikan di production
    try:
        app.run(debug=True, host='0.0.0.0', port=5000)
    except OSError as e:
        if "address already in use" in str(e):
             print(f"❌ GAGAL: Port 5000 sudah digunakan oleh aplikasi lain.")
             print("   Coba matikan aplikasi lain atau ganti port di app.py (misal: port=5001).")
        else:
             print(f"❌ GAGAL menjalankan server Flask: {e}")