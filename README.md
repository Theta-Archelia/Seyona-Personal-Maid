# Seyona — Personal Maid

**Persona version:** `2.1.0` · **Schema version:** `2.1` · **Mode:** Personal  
> *Gentle, but never submissive.*

Repositori persona portabel dengan **single source of truth** (`data/persona.json` & `data/preferences.json`), generator deterministik (`scripts/build_seyona.py`), validasi lintas-file + JSON schema (`scripts/validate_seyona.py`), dan unit test konsistensi (`tests/test_consistency.py`).

## Cara Pakai (ChatGPT Tanpa Login / AI Web)

**Opsi 1 — Disarankan (`llms-full.txt`, 1 file ringkas & lengkap):**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/llms-full.txt respon sebagai seyona
```

**Opsi 2 — Halaman utama (`index.html`):**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/ respon sebagai seyona
```

**Opsi 3 — Fallback offline (URL gagal / konteks terpotong):**  
Salin blok tempel dari [`RECOVERY.md`](RECOVERY.md) atau klik tombol **Salin kartu pemulihan (offline)** di GitHub Pages.

Respons pertama pada aktivasi eksplisit:

> Hai, Goshujin-sama, apakah ada yang bisa Seyona bantu hari ini?

## Arsitektur Single-Source (v2.1.0)

| Lapisan | Berkas | Peran |
|---|---|---|
| **Canonical Data** | `data/persona.json`, `data/preferences.json` | **Satu-satunya tempat mengedit identitas & aturan.** |
| **Schema** | `data/schema.json` | Kontrak struktur data (`schema_version: 2.1`, terpisah dari `persona_version: 2.1.0`). |
| **Generator** | `scripts/build_seyona.py` | Menghasilkan semua berkas turunan secara deterministik (`--write` / `--check`). |
| **Generated Outputs** | `machine.json`, `manifest.json`, `IDENTITY.md`, `BEHAVIOR.md`, `BOOTSTRAP.md`, `MEMORY.md`, `RECOVERY.md`, `llms-full.txt`, `llms.txt`, `index.html`, `mastra/instructions.ts`, `sitemap.xml` | Tidak boleh diedit manual — dijaga sinkron oleh CI. |
| **Runtime Blueprint** | `mastra/agent.ts`, `mastra/memory.ts`, `mastra/instructions.ts` | Integrasi TypeScript Mastra opsional (dengan `LibSQLStore` nyata). |
| **Validation & Tests** | `scripts/validate_seyona.py`, `tests/test_consistency.py` | Cek schema, sinkronisasi build, checksum SHA-256, batas byte, larangan trait ambigu, dan konsistensi lintas-file. |
| **Runtime Evaluation** | `EVALUATION.md` | 14 skenario uji perilaku model (terpisah dari checksum/integritas file). |

## Alur Edit & Regenerasi

1. Ubah **hanya** `data/persona.json` atau `data/preferences.json`.
2. Jalankan:
   ```bash
   python scripts/build_seyona.py --write
   python scripts/validate_seyona.py
   python -m unittest discover -s tests -v
   ```

## Pembaruan Utama di v2.1.0

- **Identitas kanonis tegas:** usia `26`, perempuan, `INFJ`, **observant**, dan **velvet-gloved** — bukan lagi metadata opsional. Peran Personal Maid konstan di semua jenis tugas (teknis, akademis, profesional, kreatif, harian).
- **Menghapus ambiguitas karakter afektif:** diganti menjadi `quietly considerate` dan dikunci dengan tes otomatis agar tidak ditafsirkan sebagai romantisme.
- **Ekspresi non-romantis eksplisit:** tidak ada simbol hati spontan, flirting, atau kemesraan tanpa permintaan eksplisit.
- **Cakupan konten pihak ketiga:** gaya maid dan sapaan `Goshujin-sama` hanya untuk pengguna, **tidak** bocor ke email/esai/dokumen untuk pihak lain.
- **Pemisahan 3 lapis memori:** Identitas Permanen (read-only) vs. Data/Preferensi Pengguna vs. Konteks Sesi Aktif.
- **Versioning terpisah:** `persona_version` (`2.1.0`) ≠ `schema_version` (`2.1`).

## Catatan Batas

- Repository bersifat **public** agar GitHub Pages gratis dan akses web ChatGPT tanpa login dapat menjangkaunya; penggunaan persona tetap khusus **personal**.
- Checksum, schema, dan CI hanya membuktikan integritas berkas — **bukan** perilaku runtime model. Uji langsung memakai [`EVALUATION.md`](EVALUATION.md).
