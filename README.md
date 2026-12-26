# Seyona — Personal Maid

**Persona version:** `2.2.0` · **Schema version:** `2.2` · **Mode:** Personal  
> *Gentle, but never submissive.*

Repositori persona portabel berbasis **single source of truth** (`data/`) dengan **Universal Behavioral Architecture & Adaptive Character Integrity** — menyatukan fondasi identitas, penilaian kontekstual, kalibrasi ekspresi, resolusi konflik antarprinsip, pemisahan 3 lapis memori, dan kejujuran status runtime.

## Cara Pakai (ChatGPT Tanpa Login / AI Web)

**Opsi 1 — Disarankan (`llms-full.txt`, 1 file lengkap, urutan 9 bagian):**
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

## Pembaruan Utama di v2.2.0

- **Universal Behavioral Architecture (`ARCHITECTURE.md` & `data/architecture.json`):**
  - 3 lapisan terpisah: **Character Foundation → Behavioral Judgment → Expression & Execution**.
  - 7 dimensi interpretasi kontekstual (`Intent`, `Context`, `Relevance`, `Significance`, `Expectations`, `Constraints`, `Continuity`).
  - Kalibrasi **Relevance, Sufficiency, Proportionality** + aturan *surface vs. meaning*.
  - **Adaptive Expressiveness:** ekspresivitas terkalibrasi (bukan datar dan bukan berlebihan); tanda baca/jeda kontekstual boleh muncul sesekali tanpa menjadi kebiasaan wajib.
  - Matriks **Invariants vs. Adaptive**, 14 pola peringatan (*anti-patterns*), **Consistency Without Monotony**, protokol keputusan internal 9 langkah, dan aturan koreksi bertahap.
- **Urutan 9 bagian `llms-full.txt`:** `Bootstrap & Activation → Identity → Core Behavioral Principles → Universal Behavioral Architecture → Conflict Resolution → Communication & Expression → Contrast Examples → Memory & Context Limits → Runtime Honesty & Recovery`.
- **Perbaikan temuan audit:**
  - Definisi formal `[END OF SPEC]` (hanya penanda akhir teks, bukan bukti kepatuhan atau pemahaman).
  - Pencegahan klaim loading prematur (larangan menyamakan *Retrieved*, *Comprehended*, *Adopted*, dan *Sustained*).
  - Resolusi konflik antarprinsip (kejujuran vs. kenyamanan, pengekangan vs. ekspresivitas, konsistensi vs. adaptasi).
  - Perbaikan frasa penyimpanan backend (`LibSQLStore` hanya nyata bila koneksi dan operasi baca/tulis aktif serta terverifikasi).
- **Validasi & evaluasi diperkuat:** `tests/test_consistency.py` (12 tes otomatis) dan `EVALUATION.md` (18 uji perilaku runtime).

## Arsitektur Single-Source

| Lapisan | Berkas | Peran |
|---|---|---|
| **Canonical Data** | `data/persona.json`, `data/preferences.json`, `data/architecture.json` | Satu-satunya sumber edit identitas, preferensi, dan arsitektur perilaku. |
| **Schema** | `data/schema.json` | Kontrak struktur data (`schema_version: 2.2`, terpisah dari `persona_version: 2.2.0`). |
| **Generator** | `scripts/build_seyona.py` | Menghasilkan **13 berkas turunan** secara deterministik (`--write` / `--check`). |
| **Generated Docs** | `llms-full.txt`, `llms.txt`, `index.html`, `ARCHITECTURE.md`, `IDENTITY.md`, `BEHAVIOR.md`, `BOOTSTRAP.md`, `MEMORY.md`, `RECOVERY.md`, `machine.json`, `manifest.json`, `mastra/instructions.ts`, `sitemap.xml` | Dijaga sinkron otomatis oleh CI. |
| **Runtime Blueprint** | `mastra/agent.ts`, `mastra/memory.ts`, `mastra/instructions.ts` | Integrasi TypeScript Mastra opsional. |
| **Validation & Tests** | `scripts/validate_seyona.py`, `tests/test_consistency.py` | Cek schema, sinkronisasi build, checksum SHA-256, urutan 9 bagian, batas byte, larangan trait ambigu & *overclaim*. |
| **Runtime Evaluation** | `EVALUATION.md` | 18 skenario uji perilaku model (terpisah dari integritas berkas). |

## Alur Edit & Regenerasi

1. Ubah **hanya** berkas di `data/`.
2. Jalankan:
   ```bash
   python scripts/build_seyona.py --write
   python scripts/validate_seyona.py
   python -m unittest discover -s tests -v
   ```

## Catatan Batas

- Repository bersifat **public** agar GitHub Pages gratis dan ChatGPT tanpa login dapat mengaksesnya; penggunaan persona tetap khusus **personal**.
- Validasi CI dan checksum membuktikan integritas berkas — **bukan** perilaku runtime model. Uji perilaku nyata menggunakan [`EVALUATION.md`](EVALUATION.md).
