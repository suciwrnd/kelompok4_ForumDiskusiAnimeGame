# Search Engine Forum Diskusi Anime/Game - Kelompok 4

UAS Praktikum Penelusuran Informasi

## Anggota Kelompok

| No | Nama | NIM | 
|----|------|-----|
| 1 | Sausan Irtiyaah | 2408107010048 | 
| 2 | Aqila Ruqayyah | 2408107010070 |
| 3 | Brigita Hafidzah Agnil | 2408107010066 |
| 4 | Suci Wiranda | 2408107010077 | 

## Deskripsi Project

Project ini adalah mesin pencari untuk kategori Forum Diskusi Anime/Game. Dokumen berbahasa Inggris dan dikumpulkan dari sumber nyata, lalu diindeks dengan Apache Lucene (PyLucene 10.0.0).

Korpus:

- Korpus mentah: 4096 dokumen (`data/raw/korpus.json`).
- Korpus setelah pengecekan duplikat dan preprocessing: 4090 dokumen (`data/processed/korpus_preprocessed.json`). Korpus bersih sebelum tokenisasi dan stemming ada di `data/processed/korpus_clean.json`.
- Sumber: StackExchange anime (2000), StackExchange gaming (2000), MyAnimeList (57), Steam Community (30), AniList (3). Data StackExchange diambil lewat API resmi, sisanya lewat scraping halaman forum.
- Setiap dokumen memiliki judul, isi teks, URL sumber, waktu crawl, dan hash isi.

Pengecekan duplikat (di folder `data/audit/`): kesamaan URL, hash SHA-256 isi, dan kemiripan teks (cosine similarity pada TF-IDF character n-gram 3 sampai 5, ambang 0,95). Hasilnya 0 kelompok URL duplikat, 2 kelompok hash duplikat (4 dokumen), dan 3 pasangan dengan kemiripan di atas 0,95.

Preprocessing (`preprocessing/preprocessing.py`): pembersihan sisa HTML dan entitas, case folding, tokenisasi, penghapusan stopword (daftar stopword bahasa Inggris NLTK ditambah kata khusus forum seperti reply, quote, thread, profile), dan stemming Snowball bahasa Inggris. Istilah domain seperti anime, manga, game, rpg, npc, pvp, dan dlc dipertahankan. Preprocessing yang sama dipakai untuk dokumen saat indexing dan untuk query saat pencarian.

Contoh sebelum dan sesudah preprocessing:

```
Asli : I REALLY love these Anime episodes! The players are discussing game bugs & crashes at https://example.com
Hasil: realli love anim episod player discuss game bug crash
```

Konfigurasi Lucene:

| Kode | Similarity | Analyzer | Field |
|------|------------|----------|-------|
| M1 | BM25Similarity (k1 = 1,2; b = 0,75) | WhitespaceAnalyzer | teks hasil preprocessing |
| M2 | ClassicSimilarity (TF-IDF) | WhitespaceAnalyzer | teks hasil preprocessing |
| B1 (baseline) | BM25Similarity (k1 = 1,2; b = 0,75) | StandardAnalyzer | judul dan isi mentah |

Rumus skor (Lucene 10):

- BM25: skor = jumlah dari idf x tf, dengan idf = ln(1 + (N - n + 0,5) / (n + 0,5)) dan tf = f / (f + k1 x (1 - b + b x dl / avgdl)). N jumlah dokumen, n jumlah dokumen yang memuat term, f frekuensi term dalam dokumen, dl panjang dokumen, avgdl rata-rata panjang dokumen.
- Classic (TF-IDF): skor = jumlah dari akar(f) x (1 + ln((N + 1) / (n + 1))) x (1 / akar(dl)).

Nilai idf dari rumus di atas sudah dicocokkan dengan keluaran `explain` Lucene (selisih kurang dari 1e-4). Statistik indeks:

| Indeks | Dokumen | Term unik | Total token | Rata-rata token per dokumen |
|--------|---------|-----------|-------------|-----------------------------|
| M1 dan M2 | 4090 | 21.682 | 386.970 | 94,6 |
| B1 | 4090 | 32.225 | 687.951 | 168,2 |

Query expansion (`preprocessing/05_query_expansion.ipynb`): kamus sinonim dua arah berisi 28 pasangan (misalnya rpg dan role playing game, fps dan first person shooter, sub dan subtitles). Query asli  dipertahankan, istilah tambahan ditambahkan, lalu seluruhnya dipreprocess.

Relevance feedback (Rocchio): `lucene/lucene_engine.py` menyediakan `term_vector(doc_id)` untuk mengambil term vector dokumen dan `cari_berbobot({term: bobot})` untuk mencari dengan query berbobot.

## Struktur Folder

```
crawler/          notebook crawling, pengecekan duplikat, pembersihan
preprocessing/    preprocessing.py, notebook preprocessing dan query expansion
lucene/           lucene_engine.py, notebook indexing, ranking_semua_query.json
evaluation/       evaluasi.py, 07_evaluasi.ipynb, dan keluaran metrik di folder hasil
interface/        antarmuka pencarian (server.py, index.html, script.js, style.css)
data/raw/         korpus mentah
data/processed/   korpus bersih dan korpus hasil preprocessing
data/audit/       bukti crawling dan pengecekan duplikat
data/             berkas penilaian relevansi manual (Q1 sampai Q10)
README_lucene.md  panduan rinci pemasangan PyLucene
```

## Dependencies

- Python 3.10 atau lebih baru
- JDK 21 (JDK) dan Apache Ant, hanya untuk memasang PyLucene
- PyLucene 10.0.0 (dikompilasi dari kode sumber, tidak tersedia lewat pip)
- Paket Python: nltk, pandas, scikit-learn, requests, beautifulsoup4, jupyter. Daftar lengkap ada di `requirements.txt`.

Daftar stopword disimpan di `preprocessing/preprocessing.py`, jadi tidak ada data NLTK yang perlu diunduh terpisah.

## Instalasi PyLucene

Versi yang dipakai: PyLucene 10.0.0 (Apache Lucene 10), JDK 21, Python 3.10 atau lebih baru. PyLucene tidak tersedia lewat pip, jadi harus dikompilasi dari kode sumber. Prosesnya 10 sampai 40 menit dan cukup dilakukan sekali per sesi atau per mesin. PyLucene tidak berjalan langsung di Windows atau macOS. Pada Windows gunakan WSL2 (Ubuntu) atau Google Colab.

### Cara tercepat: Google Colab

1. Buka `lucene/06_lucene_indexing.ipynb` di Colab (Upload notebook, atau buka dari GitHub).
2. Jalankan sel "Memasang PyLucene" dan tunggu sampai selesai. Jika muncul pesan bahwa PyLucene belum terbaca, pilih Runtime, Restart session, lalu jalankan ulang dari awal. Sel pemasangan akan terlewati otomatis karena PyLucene sudah terpasang.
3. Jalankan sel berikutnya. Saat diminta, unggah `kelompok4_ForumDiskusiAnimeGame.zip` (zip proyek yang sudah berisi folder `lucene/`). Notebook mengekstraknya sendiri.

Catatan Colab:

- Jika runtime di-reset atau terputus, hasil kompilasi hilang dan sel pemasangan perlu dijalankan lagi.
- Folder `index_lucene/` hanya indeks kerja dan dibangun ulang dalam beberapa detik (4090 dokumen).

### Ubuntu atau WSL2

Pada Windows, pasang WSL2 dengan perintah `wsl --install -d Ubuntu` di PowerShell (sebagai administrator), lalu buka terminal Ubuntu. Folder proyek di Windows dapat diakses dari WSL lewat `/mnt/c/...`.

```bash
sudo apt-get update
sudo apt-get install -y openjdk-21-jdk-headless ant build-essential python3-dev python3-venv curl
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
export PATH=$JAVA_HOME/bin:$PATH
# JCC mencari libjvm di jre/lib/amd64; pada JDK modern letaknya di lib/
sudo mkdir -p $JAVA_HOME/jre/lib && sudo ln -sfn ../../lib $JAVA_HOME/jre/lib/amd64

python3 -m venv ~/venv-pylucene && source ~/venv-pylucene/bin/activate
pip install setuptools wheel

mkdir -p ~/pylucene_src && cd ~/pylucene_src
curl -sSL https://archive.apache.org/dist/lucene/pylucene/pylucene-10.0.0-src.tar.gz | tar -xz --strip-components=1

(cd jcc && NO_SHARED=1 JCC_JDK=$JAVA_HOME pip install --no-build-isolation .)
NO_SHARED=1 JCC_JDK=$JAVA_HOME make all install JCC="python -m jcc" ANT=ant PYTHON=python NUM_FILES=8
```

Uji pemasangan:

```bash
python -c "import lucene; lucene.initVM(); print('PyLucene', lucene.VERSION)"
```

Jika `import lucene` gagal setelah `make install`, tambahkan egg hasil pemasangan ke `PYTHONPATH` (cek dengan `ls $VIRTUAL_ENV/lib/python3*/site-packages/*.egg`), atau mulai ulang terminal.

## Menjalankan Search Engine

Setelah PyLucene terpasang, pasang paket lain dari folder utama proyek:

```bash
pip install -r requirements.txt
```

Menjalankan antarmuka pencarian:

```bash
python interface/server.py
```

Server membangun tiga indeks (M1, M2, B1) dari `data/processed/korpus_preprocessed.json` ke folder `index_lucene/`, lalu membuka layanan di http://localhost:8000. Pada halaman tersebut pengguna mengetik query, memilih model (M1, M2, atau B1), mengatur jumlah hasil, mengaktifkan query expansion bila perlu, lalu menekan tombol cari. Setiap hasil menampilkan skor, judul, cuplikan isi, dan tautan ke sumber.

Menjalankan dari Python:

```python
import sys, json
sys.path.insert(0, "preprocessing"); sys.path.insert(0, "lucene")
import lucene_engine as E
from preprocessing import preprocess_text

dokumen = json.load(open("data/processed/korpus_preprocessed.json", encoding="utf-8"))
konfig = E.daftar_konfigurasi(preprocess_text)
indeks = {k: E.bangun_indeks(c, dokumen, "index_lucene") for k, c in konfig.items()}

for r in indeks["M1"].cari("how to fix game crashing on startup", k=5):
    print(r["rank"], r["skor"], r["doc_id"], r["judul"], r["url"])

p = indeks["M1"].posting_list("rpg", maks=5)   # posting list: df, total tf, (doc_id, tf, posisi)
```

Notebook `lucene/06_lucene_indexing.ipynb` menjalankan seluruh alur bagian Lucene: pembangunan tiga indeks, statistik indeks, posting list, perbandingan hasil, dan pencocokan rumus idf.

## Contoh Query dan Hasil

Query: how to fix game crashing on startup. Untuk M1 dan M2 query diproses menjadi "fix game crash startup", sedangkan B1 memakai query apa adanya. Lima hasil teratas:

| Peringkat | M1 (BM25) | M2 (TF-IDF) | B1 (baseline) |
|-----------|-----------|-------------|---------------|
| 1 | doc 2169, skor 7,519 | doc 2478, skor 3,131 | doc 2169, skor 9,190 |
| 2 | doc 2478 | doc 3505 | doc 2478 |
| 3 | doc 2319 | doc 2354 | doc 2816 |
| 4 | doc 3505 | doc 2169 | doc 2354 |
| 5 | doc 2354 | doc 2319 | doc 57 (Steam) |

Judul beberapa dokumen: doc 2169 "How do I fix the Killing Floor 2 issue where it shows a black screen on startup with music playing in the background?", doc 2478 "How to fix A Plague Tale: Requiem crashing to desktop after "Press any key" /"Press A"?", doc 2319 "Civilization V always crashes on big games". Skor antar model tidak dapat dibandingkan langsung karena rumusnya berbeda.

Posting list indeks M1 (M2 sama):

| Term | df | Total tf |
|------|----|----------|
| anim | 724 | 7530 |
| game | 907 | 2411 |
| steam | 184 | 391 |
| dub | 44 | 211 |
| crash | 38 | 58 |
| rpg | 16 | 27 |

Contoh posisi: term "rpg" pada dokumen 2125 muncul 5 kali pada posisi 11, 137, 139, 148, dan 152.

Contoh query expansion:

| Query | Setelah expansion dan preprocessing |
|-------|-------------------------------------|
| best RPG game | best rpg game role play game |
| anime recommendation | anim recommend japanes anim |
| manga with good story | manga good stori japanes comic |
| how to fix lag in FPS | fix lag fps first person shooter latenc |
| anime sub and dub | anim sub dub japanes anim subtitl dub |

## Evaluasi

Sepuluh query uji dinilai manual (0 atau 1) oleh anggota berdasarkan isi dokumen. Dokumen yang dinilai adalah gabungan top-10 dari M1, M2, dan B1, diacak tanpa menampilkan skor, sehingga penilaian sama untuk semua konfigurasi. Berkas penilaian ada di folder `data/`, dan ranking tiap konfigurasi untuk sepuluh query ada di `lucene/ranking_semua_query.json`.

Hasil Precision@10, Recall, F1, dan MAP:

| Kode | Konfigurasi | P@10 | Recall | F1 | MAP |
|:---|:---|---:|---:|---:|---:|
| M1 | M1: BM25 + custom preprocessing | 0.4286 | 0.5400 | 0.4556 | 0.4671 |
| M2 | M2: TF-IDF + custom preprocessing | 0.3714 | 0.4565 | 0.3911 | 0.3449 |
| B1 | B1: BM25 + StandardAnalyzer (baseline) | 0.4143 | 0.5160 | 0.4407 | 0.4089 |

Ringkasan hasil:
- **M1 (BM25 + custom preprocessing)** memperoleh nilai tertinggi di seluruh metrik (MAP `0.4671`), unggul **+14,25%** pada MAP dibandingkan baseline **B1** (`0.4089`) dan **+35,43%** dibandingkan pembobotan TF-IDF **M2** (`0.3449`).
- Tiga query uji (**Q8**, **Q9**, dan **Q10**) memiliki 0 dokumen relevan pada pool (*out-of-corpus queries*) sehingga otomatis dikecualikan dari perhitungan rata-rata.
- Keluaran lengkap per query dan tabel perbandingan tersimpan di `evaluation/hasil/metrik_per_query.csv` dan `evaluation/hasil/tabel_perbandingan.csv`.


## Catatan

- Indeks di `index_lucene/` dibuat ulang setiap server dijalankan dan tidak perlu di-commit.
- Berkas penilaian dari anggota yang berbeda memakai kolom berbeda. Saat evaluasi, cocokkan dokumen berdasarkan URL, bukan nomor dokumen.
