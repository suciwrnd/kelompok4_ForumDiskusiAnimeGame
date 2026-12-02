"""
Modul evaluasi sistem temu kembali informasi (Bagian E).

Membandingkan tiga konfigurasi Lucene pada query uji yang sama:
    M1  BM25 + custom preprocessing
    M2  TF-IDF (ClassicSimilarity) + custom preprocessing
    B1  BM25 + StandardAnalyzer (baseline)

Masukan:
    - lucene/hasil/ranking_semua_query.json   (keluaran notebook 06, sel ekspor_ranking)
    - lucene/hasil/penilaian_*.csv            (relevance judgment manual 0/1 tiap anggota)

Definisi metrik (cutoff K, default 10):
    Precision@K = (# dokumen relevan di top-K) / K
    Recall@K    = (# dokumen relevan di top-K) / (# seluruh dokumen relevan pada pool)
    F1@K        = 2 * P * R / (P + R)
    AP@K        = sum_{i=1..K} (P@i * rel_i) / (# seluruh dokumen relevan pada pool)
    MAP@K       = rata-rata AP@K atas semua query

Pool relevansi = gabungan top-10 semua konfigurasi (pooling). Dokumen yang tidak
ada di pool dianggap tidak relevan. Relevance judgment SAMA untuk semua konfigurasi.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

KONFIGURASI = ["M1", "M2", "B1"]
NAMA_KONFIGURASI = {
    "M1": "M1: BM25 + custom preprocessing",
    "M2": "M2: TF-IDF + custom preprocessing",
    "B1": "B1: BM25 + StandardAnalyzer (baseline)",
}


def baca_ranking(berkas):
    """Baca ranking_semua_query.json -> (queries, ranking[kode][qid] = [doc_id, ...])."""
    with open(berkas, encoding="utf-8") as f:
        data = json.load(f)
    ranking = {
        kode: {qid: [int(doc) for doc, _skor in daftar] for qid, daftar in per_query.items()}
        for kode, per_query in data["ranking"].items()
    }
    return data["queries"], ranking


def baca_penilaian(folder):
    """Gabungkan semua penilaian_*.csv di `folder`.

    Mengembalikan (nilai, ringkasan) dengan nilai[qid] = {doc_id: 0/1}.
    Berkas arsip "_LAMA_" dan berkas pool_peringkat (berisi peringkat model) diabaikan.
    """
    folder = Path(folder)
    berkas_nilai = sorted(
        p for p in folder.glob("penilaian_*.csv") if "_LAMA_" not in p.name
    )
    if not berkas_nilai:
        raise FileNotFoundError(f"Tidak ada penilaian_*.csv di {folder}")

    bagian = []
    for p in berkas_nilai:
        df = pd.read_csv(p, encoding="utf-8-sig", sep=None, engine="python", dtype=str).fillna("")
        df["berkas"] = p.name
        bagian.append(df)
    df = pd.concat(bagian, ignore_index=True)

    isi = df["relevan"].str.strip()
    kosong = df[isi == ""]
    salah = df[(isi != "") & ~isi.isin(["0", "1"])]
    if len(kosong) or len(salah):
        raise ValueError(
            f"Penilaian belum lengkap: {len(kosong)} baris kosong, {len(salah)} baris bukan 0/1. "
            f"Berkas bermasalah: {sorted(set(kosong['berkas']) | set(salah['berkas']))}"
        )

    df["relevan"] = isi.astype(int)
    df["doc_id"] = df["doc_id"].astype(int)

    konflik = df.groupby(["qid", "doc_id"])["relevan"].nunique()
    konflik = konflik[konflik > 1]
    if len(konflik):
        raise ValueError(f"Ada dokumen yang dinilai berbeda oleh dua berkas: {list(konflik.index)[:5]}")

    df = df.drop_duplicates(["qid", "doc_id"])
    nilai = {qid: dict(zip(g["doc_id"], g["relevan"])) for qid, g in df.groupby("qid")}
    ringkasan = pd.DataFrame(
        {
            "qid": list(nilai),
            "didinilai": [len(v) for v in nilai.values()],
            "relevan": [sum(v.values()) for v in nilai.values()],
            "berkas": [", ".join(sorted(set(df.loc[df.qid == q, "berkas"]))) for q in nilai],
        }
    )
    ringkasan["_urut"] = ringkasan["qid"].str.extract(r"(\d+)").astype(int)
    ringkasan = ringkasan.sort_values("_urut").drop(columns="_urut").reset_index(drop=True)
    return nilai, ringkasan


def metrik_satu_query(peringkat, relevan, k=10):
    """Hitung P@k, R@k, F1@k, AP@k untuk satu daftar peringkat.

    `relevan` = himpunan doc_id relevan (dari pool). Mengembalikan None bila
    query tidak punya dokumen relevan (recall tak terdefinisi).
    """
    jumlah_relevan = len(relevan)
    if jumlah_relevan == 0:
        return None
    top = peringkat[:k]
    ketemu = 0
    jumlah_ap = 0.0
    for i, doc in enumerate(top, start=1):
        if doc in relevan:
            ketemu += 1
            jumlah_ap += ketemu / i
    presisi = ketemu / k
    recall = ketemu / jumlah_relevan
    f1 = 0.0 if ketemu == 0 else 2 * presisi * recall / (presisi + recall)
    ap = jumlah_ap / jumlah_relevan
    return {"P@%d" % k: presisi, "Recall": recall, "F1": f1, "AP": ap, "relevan_ditemukan": ketemu}


def hitung_semua(ranking, nilai, queries, k=10, konfigurasi=KONFIGURASI):
    """DataFrame per-query per-konfigurasi. Query tanpa penilaian dilewati (dilaporkan terpisah)."""
    baris = []
    for qid in queries:
        if qid not in nilai:
            continue
        relevan = {d for d, r in nilai[qid].items() if r == 1}
        for kode in konfigurasi:
            m = metrik_satu_query(ranking[kode][qid], relevan, k)
            if m is None:
                continue
            baris.append({"qid": qid, "query": queries[qid], "model": kode,
                          "total_relevan": len(relevan), **m})
    return pd.DataFrame(baris)


def tabel_rata_rata(df, k=10, konfigurasi=KONFIGURASI):
    """Tabel perbandingan utama: rata-rata P@k, Recall, F1, dan MAP tiap konfigurasi."""
    rata = df.groupby("model")[["P@%d" % k, "Recall", "F1", "AP"]].mean()
    rata = rata.rename(columns={"AP": "MAP"}).reindex(konfigurasi)
    rata.insert(0, "Konfigurasi", [NAMA_KONFIGURASI[c] for c in rata.index])
    rata.index.name = "Kode"
    return rata


def tabel_per_query(df, metrik, konfigurasi=KONFIGURASI):
    """Pivot satu metrik: baris = query, kolom = konfigurasi."""
    p = df.pivot(index="qid", columns="model", values=metrik)[konfigurasi]
    urut = sorted(p.index, key=lambda q: int(q[1:]))
    return p.loc[urut]
