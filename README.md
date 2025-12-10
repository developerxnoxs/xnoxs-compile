# PyCompiler

**Compiler Python ke C Extension Native**

PyCompiler adalah alat yang mengkompilasi kode Python menjadi C extension native (file `.so` di Linux/Mac, `.pyd` di Windows) menggunakan Cython.

## Apa itu PyCompiler?

PyCompiler mengubah file Python (`.py`) Anda menjadi file binary yang dikompilasi. Hasilnya:

- **Dapat diimpor langsung** - File hasil kompilasi dapat diimpor oleh Python seperti modul biasa
- **Tidak bisa di-decompile** - Kode tidak dapat dibaca kembali menggunakan tools seperti uncompyle6 atau decompyle3
- **Lebih cepat** - Kode yang dikompilasi berjalan lebih cepat dari Python biasa
- **Aman** - Mendukung berbagai tingkat obfuscation untuk melindungi kode Anda

## Instalasi

### Persyaratan Sistem

1. **Python 3.11 atau lebih baru**
2. **C Compiler** - GCC (Linux), Clang (Mac), atau MSVC (Windows)
3. **Paket Python yang diperlukan:**

```bash
pip install cython setuptools pyyaml watchdog tqdm
```

| Paket | Fungsi | Wajib? |
|-------|--------|--------|
| cython | Mengkonversi Python ke C | Ya |
| setuptools | Build sistem | Ya |
| pyyaml | Membaca file konfigurasi YAML | Opsional |
| watchdog | Mode watch (auto-compile) | Opsional |
| tqdm | Progress bar visual | Opsional |

## Cara Penggunaan Dasar

### 1. Kompilasi File Tunggal

```bash
python pycompiler.py script.py
```

Perintah ini akan mengkompilasi `script.py` dan menghasilkan file `.so` di folder yang sama.

### 2. Kompilasi dengan Output Tertentu

```bash
python pycompiler.py script.py -o ./compiled
```

Flag `-o` menentukan folder output. File hasil kompilasi akan disimpan di folder `./compiled`.

### 3. Kompilasi Seluruh Folder

```bash
python pycompiler.py ./src -o ./dist
```

Kompilasi semua file Python di folder `./src` dan simpan hasilnya ke `./dist`.

### 4. Kompilasi Rekursif (Termasuk Subfolder)

```bash
python pycompiler.py ./src -r -o ./dist
```

Flag `-r` membuat PyCompiler mengkompilasi semua file Python di folder `./src` dan semua subfoldernya.

### 5. Kompilasi dengan Verifikasi

```bash
python pycompiler.py script.py --verify
```

Flag `--verify` akan menguji apakah modul hasil kompilasi dapat diimpor dengan benar.

## Level Optimisasi

PyCompiler menyediakan 4 level optimisasi yang dapat dipilih sesuai kebutuhan:

```bash
python pycompiler.py script.py -O0  # Debug (tanpa optimisasi)
python pycompiler.py script.py -O1  # Optimisasi dasar
python pycompiler.py script.py -O2  # Optimisasi standar (default)
python pycompiler.py script.py -O3  # Optimisasi maksimum
```

### Penjelasan Level Optimisasi

| Level | Nama | Deskripsi | Kapan Digunakan |
|-------|------|-----------|-----------------|
| `-O0` | Debug | Tidak ada optimisasi, menyertakan info debug | Saat debugging atau development |
| `-O1` | Basic | Optimisasi ringan | Saat testing |
| `-O2` | Standard | Keseimbangan kecepatan dan ukuran | Penggunaan normal (default) |
| `-O3` | Maximum | Optimisasi agresif untuk kecepatan maksimum | Production, aplikasi yang butuh performa tinggi |

## Level Obfuscation (Pengaburan Kode)

Obfuscation membuat kode Anda lebih sulit dibaca jika seseorang mencoba menganalisisnya:

```bash
python pycompiler.py script.py --obfuscate none    # Tanpa obfuscation
python pycompiler.py script.py --obfuscate light   # Hapus docstring/komentar
python pycompiler.py script.py --obfuscate medium  # Light + hapus info baris
python pycompiler.py script.py --obfuscate heavy   # Obfuscation maksimum
```

### Penjelasan Level Obfuscation

| Level | Apa yang Dilakukan |
|-------|-------------------|
| `none` | Tidak ada pengaburan, kode dikompilasi apa adanya |
| `light` | Menghapus semua docstring (dokumentasi dalam kode) dan komentar |
| `medium` | Seperti light + menghapus informasi nomor baris (line numbers) |
| `heavy` | Seperti medium + menonaktifkan embedsig (signature embedding) |

**Rekomendasi:** Untuk distribusi komersial, gunakan `-O3 --obfuscate heavy`.

## Fitur Lanjutan

### 1. File Konfigurasi

Agar tidak perlu mengetik opsi berulang kali, Anda bisa membuat file konfigurasi:

```bash
# Buat file konfigurasi contoh
python pycompiler.py --init

# Gunakan file konfigurasi
python pycompiler.py --config pycompiler.yaml
```

Contoh isi `pycompiler.yaml`:

```yaml
sources:
  - ./src                    # Folder sumber
output: ./dist               # Folder output
recursive: true              # Kompilasi rekursif
optimize: 2                  # Level optimisasi (0-3)
obfuscate: none              # Level obfuscation
parallel: 4                  # Jumlah worker paralel
incremental: true            # Hanya kompilasi file yang berubah
generate_stubs: false        # Generate file .pyi
exclude:                     # Folder yang dikecualikan
  - ./src/tests
hooks:
  pre_compile: ""            # Perintah sebelum kompilasi
  post_compile: ""           # Perintah setelah kompilasi
logging:
  level: INFO                # Level logging
  file: ""                   # File log (kosong = tidak ada)
```

### 2. Mode Watch (Auto-Compile)

Mode ini memantau perubahan file dan otomatis mengkompilasi ulang:

```bash
python pycompiler.py --watch ./src -o ./dist
```

Sangat berguna saat development - setiap kali Anda menyimpan file, PyCompiler akan otomatis mengkompilasi ulang.

Tekan `Ctrl+C` untuk menghentikan mode watch.

### 3. Kompilasi Inkremental

Hanya mengkompilasi file yang berubah, menghemat waktu untuk project besar:

```bash
python pycompiler.py ./src -r -o ./dist --incremental
```

PyCompiler akan menyimpan checksum (MD5) setiap file dan hanya mengkompilasi ulang file yang checksumnya berubah.

### 4. Kompilasi Paralel

Gunakan beberapa CPU core untuk mempercepat kompilasi:

```bash
python pycompiler.py ./src -r -o ./dist -j4
```

Flag `-j4` berarti menggunakan 4 worker paralel. Sesuaikan dengan jumlah core CPU Anda.

### 5. Mode Dry-Run (Preview)

Lihat apa yang akan dikompilasi tanpa benar-benar mengkompilasi:

```bash
python pycompiler.py ./src -r --dry-run
```

Berguna untuk memverifikasi file mana saja yang akan diproses.

### 6. Output JSON (untuk CI/CD)

Dapatkan hasil dalam format JSON untuk integrasi dengan sistem otomasi:

```bash
# Output ke stdout
python pycompiler.py ./src -r --json

# Simpan ke file
python pycompiler.py ./src -r --json-file report.json
```

Contoh output JSON:
```json
{
  "total_files": 5,
  "success": 5,
  "failed": 0,
  "total_time_seconds": 12.5,
  "files": [...]
}
```

### 7. Generate Stub Files (.pyi)

Untuk menjaga dukungan IDE (autocomplete, type checking):

```bash
python pycompiler.py script.py --stubs -o ./dist
```

File `.pyi` berisi type hints yang dapat dibaca oleh IDE seperti VSCode atau PyCharm.

### 8. Pre/Post Hooks

Jalankan perintah kustom sebelum dan sesudah kompilasi:

```bash
python pycompiler.py script.py --pre-hook "echo Mulai kompilasi" --post-hook "echo Selesai"
```

Berguna untuk:
- Menjalankan test sebelum kompilasi
- Membersihkan file temporary
- Mengirim notifikasi setelah selesai

### 9. Buat Wheel Package

Buat paket Python yang dapat didistribusikan via pip:

```bash
python pycompiler.py ./src -r --wheel -o ./dist --package-name namapaket --package-version 1.0.0
```

### 10. Logging

Atur level logging dan simpan ke file:

```bash
# Level logging: DEBUG, INFO, WARNING, ERROR
python pycompiler.py script.py --log-level DEBUG

# Simpan log ke file
python pycompiler.py script.py --log-file compile.log
```

### 11. Mode Clean

Hapus semua artifact build:

```bash
python pycompiler.py --clean              # Folder saat ini
python pycompiler.py --clean ./output     # Folder tertentu
python pycompiler.py --clean ./project -r # Rekursif
```

## Contoh Penggunaan Lengkap

### Untuk Development
```bash
python pycompiler.py ./src -r -o ./dist --incremental --watch
```

### Untuk Production
```bash
python pycompiler.py ./src -r -o ./dist -O3 --obfuscate heavy -j4 --verify --stubs
```

### Untuk CI/CD Pipeline
```bash
python pycompiler.py ./src -r -o ./dist -O3 --json-file build-report.json --incremental
```

## Menggunakan Modul yang Sudah Dikompilasi

Setelah kompilasi, impor modul seperti biasa:

```python
import sys
sys.path.insert(0, './output')  # Tambahkan folder output ke path
import example                   # Impor modul yang dikompilasi

# Gunakan seperti modul biasa
print(example.greet("Dunia"))
print(example.calculate_factorial(10))
```

## Daftar Lengkap Opsi Command Line

| Opsi | Deskripsi |
|------|-----------|
| `sources` | File atau folder Python sumber |
| `-o, --output` | Folder output (default: sama dengan sumber) |
| `-v, --verbose` | Tampilkan output detail |
| `-r, --recursive` | Kompilasi folder secara rekursif |
| `-O, --optimize` | Level optimisasi (0-3, default: 2) |
| `--obfuscate` | Level obfuscation (none/light/medium/heavy) |
| `-j, --jobs` | Jumlah worker paralel |
| `--keep-c` | Simpan file C yang dihasilkan |
| `--verify` | Verifikasi modul dapat diimpor |
| `--exclude` | Kecualikan path tertentu |
| `--clean` | Bersihkan artifact build |
| `--config` | Path ke file konfigurasi |
| `--init` | Buat file konfigurasi contoh |
| `--watch` | Mode watch (auto-compile) |
| `--incremental` | Hanya kompilasi file yang berubah |
| `--dry-run` | Preview tanpa kompilasi |
| `--json` | Output sebagai JSON |
| `--json-file` | Simpan laporan JSON ke file |
| `--stubs` | Generate file .pyi |
| `--wheel` | Buat paket wheel |
| `--package-name` | Nama paket untuk wheel |
| `--package-version` | Versi paket untuk wheel |
| `--pre-hook` | Perintah sebelum kompilasi |
| `--post-hook` | Perintah setelah kompilasi |
| `--log-level` | Level logging (DEBUG/INFO/WARNING/ERROR) |
| `--log-file` | Path file log |
| `--no-progress` | Nonaktifkan progress bar |

## Lisensi

MIT License
