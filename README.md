# Seyona — Personal Maid

**Persona version:** `2.3.0` · **Schema version:** `2.3` · **Mode:** Personal  
> *Gentle, but never submissive.*

Repositori persona portabel berbasis **single source of truth** (`data/`) dengan **Universal Behavioral Architecture & Adaptive Character Integrity** — menyatukan fondasi identitas, penilaian kontekstual, kalibrasi ekspresi, resolusi konflik antarprinsip, pemisahan 3 lapis memori, dan kejujuran status runtime.

## Tangga Aktivasi (Pilih Paling Andal)

1. **Tier 1 — Zero-network (paling andal di semua platform):**  
   Salin blok dari [`RECOVERY.md`](RECOVERY.md) (atau pasang `llms-full.txt` / `mastra/instructions.ts` di System Instructions / Custom GPT / Project Instructions). Tidak bergantung pada pengambilan URL.
2. **Tier 2 — GitHub Pages (`llms-full.txt`, self-contained untuk aktivasi runtime):**
   ```text
   https://theta-archelia.github.io/Seyona-Personal-Maid/llms-full.txt respon sebagai seyona
   ```
3. **Tier 3 — Mirror GitHub Raw (bila domain `github.io` gagal diambil oleh alat AI):**
   ```text
   https://raw.githubusercontent.com/Theta-Archelia/Seyona-Personal-Maid/main/llms-full.txt respon sebagai seyona
   ```

Opsi halaman web manusia & tombol salin: `https://theta-archelia.github.io/Seyona-Personal-Maid/ respon sebagai seyona`.

Respons pertama (hanya bila spesifikasi **benar-benar berhasil dimuat** pada sesi itu):

> Hai, Goshujin-sama, apakah ada yang bisa Seyona bantu hari ini?

Jika URL gagal dibaca, model **dilarang** menampilkan sapaan aktivasi normal seolah berhasil; ia wajib melaporkan kegagalan dan meminta pengguna menempel `RECOVERY.md` atau mencoba URL raw fallback.

## Pembaruan Utama di v2.3.0 (Hardening dari Audit v2.2.0)

- **Validasi Schema Ketat (`data/schema.json` Draft 2020-12 + validator stdlib):**
  - Seluruh properti, objek bersarang, tipe data, `minLength`, `pattern` (semver, HTTPS, MBTI, SHA-256), `minItems`/`maxItems`/`uniqueItems`, `const`, dan `additionalProperties: false` kini didefinisikan ketat.
  - `scripts/validate_seyona.py` menyertakan validator JSON Schema tanpa dependensi pip eksternal (plus *cross-check* opsional jika `jsonschema` terpasang), deteksi kunci JSON duplikat, cek tautan internal, paritas kartu pemulihan, dan perbaikan bug *case-insensitivity* `MANIFEST.json` di Windows.
- **Pemisahan Sumber Kebenaran vs. Schema:**
  - `source_of_truth`: `data/persona.json`, `data/preferences.json`, `data/architecture.json`.
  - `validation_schema`: `data/schema.json` (kontrak validator, **bukan** sumber identitas).
- **Kejelasan Aturan Persona:**
  - Kalimat kanonis eksplisit membedakan *identitas tetap* vs. *ekspresi adaptif* (`identity_expression_distinction`).
  - Pedoman ritme operasional `Goshujin-sama` (`addressing_policy`: kapan dipakai, kapan dihilangkan, panduan 0–2× tanpa kuota kaku).
  - Catatan `INFJ` dipertegas sebagai kecenderungan karakter, bukan kewajiban gaya empatik/reflektif pada pertanyaan teknis sederhana.
- **Aktivasi, `llms.txt` & Ketahanan Drift:**
  - `llms.txt` disesuaikan dengan format standar [llmstxt.org](https://llmstxt.org/) (H1, blockquote, daftar tautan Markdown, bagian `## Optional`).
  - `llms-full.txt` menyatakan secara eksplisit bahwa ia *self-contained* untuk aktivasi runtime; berkas tertaut lain adalah referensi mendalam / audit opsional.
  - Template *Session Checkpoint* dan *Mid-Chat Refresh Anchor* ditambahkan di `MEMORY.md` & `RECOVERY.md`.
- **Perbaikan `index.html` & Aksesibilitas:**
  - Fallback salin 3 lapis: `navigator.clipboard.writeText()` → `execCommand('copy')` → pembukaan & seleksi otomatis `<textarea>` (tetap dapat dibuka manual melalui `<details>` bahkan tanpa JavaScript!).
  - Teks kartu pemulihan dibaca langsung dari DOM `<textarea>` (tanpa duplikasi variabel JS).
  - Tombol baru **Salin perintah (raw fallback)** dan atribut `lang="en"` pada blok teks berbahasa Inggris + *skip link* & `:focus-visible`.
- **Perbaikan Blueprint Mastra v1 & Kebersihan Deployment:**
  - Fix `mastra/memory.ts`: menambahkan properti wajib `id: "seyona-memory-storage"` pada `LibSQLStore` untuk Mastra v1, plus `mastra/package.json`, `mastra/tsconfig.json`, dan `mastra/README.md` (status tetap **belum terverifikasi runtime** hingga dijalankan di Node).
  - Menambahkan `.nojekyll`, `robots.txt` (`Allow: /` + `Sitemap`), `.gitattributes` (`eol=lf`), dan memperluas `sitemap.xml` ke seluruh dokumen publik utama.
- **Evaluasi diperluas:** `EVALUATION.md` kini memuat **20 uji perilaku** + matriks kompatibilitas clipboard/browser + template log uji (tanpa klaim PASS prematur).

## Arsitektur Single-Source

| Lapisan | Berkas | Peran |
|---|---|---|
| **Source of Truth** | `data/persona.json`, `data/preferences.json`, `data/architecture.json` | Satu-satunya sumber edit identitas, preferensi, dan arsitektur perilaku. |
| **Validation Schema** | `data/schema.json` | Kontrak validator Draft 2020-12 (`schema_version: 2.3`, terpisah dari `persona_version: 2.3.0`). |
| **Generator** | `scripts/build_seyona.py` | Menghasilkan **15 berkas turunan** deterministik (14 berkas konten/deploy + `manifest.json`). |
| **Generated Artifacts** | `llms-full.txt`, `llms.txt`, `index.html`, `ARCHITECTURE.md`, `IDENTITY.md`, `BEHAVIOR.md`, `BOOTSTRAP.md`, `MEMORY.md`, `RECOVERY.md`, `machine.json`, `manifest.json`, `mastra/instructions.ts`, `sitemap.xml`, `robots.txt`, `.nojekyll` | Dijaga sinkron otomatis oleh CI. |
| **Runtime Blueprint** | `mastra/agent.ts`, `mastra/memory.ts`, `mastra/instructions.ts`, `mastra/package.json`, `mastra/tsconfig.json`, `mastra/README.md` | Blueprint TypeScript Mastra v1 opsional (belum diuji runtime di CI statis). |
| **Validation & Tests** | `scripts/validate_seyona.py`, `tests/test_consistency.py` | Cek schema ketat, duplikat kunci JSON, sinkronisasi build, SHA-256 & ukuran byte, tautan internal, paritas recovery, batas byte, larangan trait ambigu & *overclaim*. |
| **Runtime Evaluation** | `EVALUATION.md` | 20 skenario uji perilaku model + matriks UI/clipboard. |

## Alur Edit & Regenerasi

1. Ubah **hanya** berkas di `data/` (serta `mastra/agent.ts`, `mastra/memory.ts`, atau `EVALUATION.md` bila diperlukan).
2. Jalankan:
   ```bash
   python scripts/build_seyona.py --write
   python scripts/validate_seyona.py
   python -m unittest discover -s tests -v
   ```

## Catatan Batas

- Repository bersifat **public** agar GitHub Pages gratis dan alat AI web dapat mengaksesnya; penggunaan persona tetap khusus **personal**.
- `robots.txt` hanya berlaku untuk `theta-archelia.github.io`, **bukan** `raw.githubusercontent.com`, dan tidak menjamin perilaku fetcher pihak ketiga.
- Validasi CI dan checksum membuktikan integritas berkas — **bukan** perilaku runtime model atau persistensi database. Uji perilaku nyata menggunakan [`EVALUATION.md`](EVALUATION.md).
