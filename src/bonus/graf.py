import re
import sys
from pathlib import Path

_BONUS = Path(__file__).resolve().parent
for _p in (_BONUS, _BONUS.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import ekspansi
import generasi
import korpus

try:
    import networkx as nx
except ImportError:
    nx = None

JATAH_BAWAAN = 2
POLA_ATURAN_S3 = re.compile(r"^(R\d+)\.")

def bangun_graf(chunks, ontologi=None):
    if nx is None:
        raise RuntimeError(
            "Pustaka networkx belum terpasang. Jalankan: pip install -r src/bonus/requirements_bonus.txt"
        )
    ontologi = ontologi or ekspansi.muat_ontologi()
    ada = {c["id"] for c in chunks}
    g = nx.Graph()

    for c in chunks:
        g.add_node(("chunk", c["id"]), sumber=c["sumber"])
        kepala = POLA_ATURAN_S3.match(c["teks"]) if c["sumber"] == "S3" else None
        if kepala and kepala.group(1) in generasi.ID_ATURAN_SAH:
            g.add_edge(("aturan", kepala.group(1)), ("chunk", c["id"]), jenis="bunyi")

    for id_chunk, pasangan in generasi.dasar_aturan(chunks).items():
        for id_aturan, _ in pasangan:
            g.add_edge(("aturan", id_aturan), ("chunk", id_chunk), jenis="dasar")

    for nama, info in ontologi.items():
        if nama in ekspansi.KONSEP_UMUM:
            continue
        if not 0 < len(info["aturan"]) <= ekspansi.MAKS_ATURAN_PER_KONSEP:
            continue
        for id_aturan in info["aturan"]:
            if ("aturan", id_aturan) in g:
                g.add_edge(("konsep", nama), ("aturan", id_aturan), jenis="konsep")

    g.graph["ada"] = ada
    return g

def _chunk_aturan(g, id_aturan, jenis):
    simpul = ("aturan", id_aturan)
    if simpul not in g:
        return []
    ids = [n[1] for n in g.neighbors(simpul) if n[0] == "chunk" and g.edges[simpul, n]["jenis"] == jenis]
    return sorted(ids)

def aturan_benih(g, pertanyaan, terambil, ontologi=None):
    ontologi = ontologi or ekspansi.muat_ontologi()
    urutan = []

    def tambah(r):
        if r not in urutan:
            urutan.append(r)

    for nama in ekspansi.deteksi_konsep(pertanyaan, ontologi):
        simpul = ("konsep", nama)
        if simpul in g:
            for n in sorted(g.neighbors(simpul)):
                tambah(n[1])
    for c in terambil:
        simpul = ("chunk", c["id"])
        if simpul in g:
            for n in sorted(g.neighbors(simpul)):
                if n[0] == "aturan":
                    tambah(n[1])
    return urutan

def tambah_tetangga(g, pertanyaan, terambil, chunks, k, jatah=JATAH_BAWAAN, ontologi=None):
    peta = {c["id"]: c for c in chunks}
    terambil = list(terambil[:k])
    sudah = {c["id"] for c in terambil}
    benih = aturan_benih(g, pertanyaan, terambil, ontologi)

    terkait = []
    for r in benih:
        for id_chunk in _chunk_aturan(g, r, "bunyi") + _chunk_aturan(g, r, "dasar"):
            if id_chunk in peta and id_chunk not in terkait:
                terkait.append(id_chunk)
    kandidat = [i for i in terkait if i not in sudah]

    dapat_dibuang = [c["id"] for c in reversed(terambil) if c["id"] not in terkait]
    n = min(jatah, len(kandidat), len(dapat_dibuang))
    tambahan = kandidat[:n]
    dibuang = dapat_dibuang[:n]
    akhir = [c for c in terambil if c["id"] not in dibuang] + [peta[i] for i in tambahan]
    return akhir, {"aturan_benih": benih, "ditambah": tambahan, "dibuang": dibuang}

if __name__ == "__main__":
    chunks = korpus.muat_chunk()
    g = bangun_graf(chunks)
    jumlah = {j: sum(1 for n in g.nodes if n[0] == j) for j in ("aturan", "chunk", "konsep")}
    print("Simpul:", jumlah, "| Sisi:", g.number_of_edges())
    for r in ("R2", "R9", "R17"):
        print(r, "bunyi:", _chunk_aturan(g, r, "bunyi"), "dasar:", _chunk_aturan(g, r, "dasar"))