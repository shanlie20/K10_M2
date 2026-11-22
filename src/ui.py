# Antarmuka percakapan lokal (B04): python src/ui.py [port], lalu buka http://127.0.0.1:8000 di browser.
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import korpus
from ask import jalankan
from llm import OllamaError

HALAMAN = Path(__file__).with_name("ui.html")
GALAT_WAJAR = (OllamaError, FileNotFoundError, NotImplementedError, ValueError, RuntimeError)

# Chunk dimuat sekali saat pertanyaan pertama masuk.
CHUNKS = None


def muat_chunks():
    global CHUNKS
    if CHUNKS is None:
        CHUNKS = korpus.muat_chunk()
    return CHUNKS


# Jalankan satu pertanyaan dan sertakan isi chunk terambil agar sitasi dapat dibuka di halaman.
def tanya(pertanyaan, tanpa_retrieval):
    chunks = None if tanpa_retrieval else muat_chunks()
    keluaran, peringatan = jalankan(pertanyaan, tanpa_retrieval=tanpa_retrieval, chunks=chunks)
    teks = {c["id"]: c["teks"] for c in (chunks or [])}
    isi_chunk = {i: teks[i] for i in keluaran.get("chunk_terambil", []) if i in teks}
    return {"keluaran": keluaran, "peringatan": peringatan, "chunk": isi_chunk}


class Penangan(BaseHTTPRequestHandler):
    def _kirim(self, kode, isi, jenis):
        data = isi if isinstance(isi, bytes) else isi.encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", jenis)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _kirim_json(self, kode, objek):
        self._kirim(kode, json.dumps(objek, ensure_ascii=False), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self._kirim(200, HALAMAN.read_bytes(), "text/html; charset=utf-8")
        else:
            self._kirim_json(404, {"galat": "tidak ditemukan"})

    def do_POST(self):
        if self.path != "/tanya":
            self._kirim_json(404, {"galat": "tidak ditemukan"})
            return
        try:
            panjang = int(self.headers.get("Content-Length", 0))
            isi = json.loads(self.rfile.read(panjang) or b"{}")
            pertanyaan = str(isi.get("pertanyaan", "")).strip()
            if not pertanyaan:
                raise ValueError("Pertanyaan kosong.")
            self._kirim_json(200, tanya(pertanyaan, bool(isi.get("tanpa_retrieval", False))))
        except GALAT_WAJAR as e:
            self._kirim_json(500, {"galat": str(e)})

    def log_message(self, format, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = HTTPServer(("127.0.0.1", port), Penangan)
    print(f"Antarmuka berjalan di http://127.0.0.1:{port} (Ctrl+C untuk berhenti)", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
