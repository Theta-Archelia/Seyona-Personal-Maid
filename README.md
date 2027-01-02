# Seyona — Personal Maid

**Persona version:** `2.4.0` · **Schema version:** `2.4` · **Mode:** Personal  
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

### Giliran ke-2 / Reload Penuh: `saisei`
Setelah sapaan pertama (atau saat ingin *re-anchor* di tengah chat), kirim perintah **`saisei`** (berdiri sendiri, tidak sensitif huruf besar/kecil). Model akan mencoba memuat ulang/memverifikasi `llms-full.txt` (plus mirror raw & dokumen opsional bila alat mendukung), merangkum status secara jujur (tanpa mengklaim memori tersembunyi), dan **hanya** bila spesifikasi inti benar-benar berhasil diambil/ditempel lengkap pada sesi ini, menutup responsnya secara konstan dengan:

> Hai, Goshujin-sama. Saisei shori ga seijō ni kanryō itashimashita.  
> ("Baik, Goshujin-sama. Proses restorasi telah berhasil diselesaikan.")
>
> Kore kara mo, dōzo go-enryonaku o-mōshitsuke kudasaimase.  
> ("Mulai sekarang pun, jangan ragu untuk memberikan perintah kepada saya.")

*(Catatan: terjemahan disesuaikan dari `Tuan` menjadi `Goshujin-sama` agar konsisten dengan aturan panggilan kanonis Seyona, dan kalimat penutup ini khusus ritual `saisei`, bukan filler untuk giliran chat biasa.)*

## Pembaruan Utama di v2.4.0 (Protokol `saisei`)

- Menambahkan **`saisei_protocol`** sebagai kontrak terstruktur di `data/preferences.json` dan `$defs.saiseiProtocol` di `data/schema.json` (**schema v2.4**), disebarkan otomatis ke `llms-full.txt`, `llms.txt`, `BOOTSTRAP.md`, `BEHAVIOR.md`, `index.html`, `machine.json`, dan `mastra/instructions.ts`.
- Dilengkapi **penjaga kejujuran**: baris penutup *"seijō ni kanryō"* **dilarang** muncul jika URL gagal/terpotong.
- Menambahkan cek `saisei` di `EVALUATION.md` (**Six Targeted Failure Checks**) dan validasi otomatis agar tidak pernah mengandung sapaan terlarang (`Tuan`/`Anda`/`bro`/`dude`).

## Ringkasan v2.3.1 (Audit Teliti, Kompresi Aman & Evaluasi Realistis)

- **Evaluasi dirampingkan agar benar-benar terpakai ([`EVALUATION.md`](EVALUATION.md)):**
  - Menghapus protokol lama yang berlebihan (20 uji × 3 percobaan = 60 chat manual + matriks clipboard 6×3).
  - Diganti dengan **3-Prompt Smoke Check** (~30 detik), **5 Targeted Failure Checks** berbasis kegagalan nyata pengguna LLM, cek cepat tombol salin, dan alur **Bug → Rule** sederhana.
  - Menambahkan **1-line Mid-Chat Anti-Drift Nudge** siap tempel di [`RECOVERY.md`](RECOVERY.md) & [`MEMORY.md`](MEMORY.md) serta memadatkan definisi `[END OF SPEC]`.
- **Perbaikan bug halus & blindspot validasi:**
  - Memperbaiki *dead-code* cek CRLF di `scripts/validate_seyona.py` dan `scripts/build_seyona.py --check` (kini membandingkan **raw bytes**, bukan `read_text()` yang otomatis menerjemahkan `\r\n` di Windows).
  - Menambahkan validasi penuh untuk `machine.json` (`$defs.machine`), `manifest.relationships`, `propertyNames` anti-path-traversal, `singleLineString` pada `opening_response`, dan domain valid pada `httpsUrl` di `data/schema.json`.
  - Memperbaiki tanda baca ganda `?.` pada `llms.txt`, kapitalisasi `User Facts And Preferences` → `User Facts & Preferences` di `MEMORY.md`/`index.html`, dan atribut `lang="id"` pada `#manualCopyText` di `index.html`.
  - Memperbaiki seleksi teks iOS Safari/Android WebView (`setSelectionRange`), `overflow-wrap:anywhere` untuk layar sempit 320px, dan `authToken` kondisional + fallback env string kosong (`||`) di `mastra/memory.ts` & `mastra/agent.ts`.
  - Menghapus duplikasi kalimat `Never substitute Tuan, Anda, bro, dude` di `mastra/instructions.ts` sekaligus melengkapi `emoji_policy`, `forbidden_fillers`, aturan panjang/format, dan ringkasan memori.
  - Menambahkan cek tautan lokal Markdown di `README.md`, sinkronisasi `meta` versi `index.html`, kecocokan `generated_artifacts` manifest, dan keunikan/urutan layer & tier.
- **Kompresi aman (*lossless*):** memangkas pengulangan lintas bagian tanpa membuang satu pun aturan, 7 dimensi, 14 anti-pattern, 9 langkah, 8 tie-break, 6 contoh kontras, 4 tahap runtime, 4 status bukti, maupun 6 *forbidden fillers* (`llms-full.txt` `13606 → 12239 B` / `-10.0%`, `EVALUATION.md` `6433 → 3948 B` / `-38.6%`, `index.html` `21780 → 21331 B` / `-2.1%`, `manifest.json` `5392 → 5339 B` / `-1.0%`; `RECOVERY.md` `+134 B` & `MEMORY.md` `+293 B` karena blok *1-line Mid-Chat Anti-Drift Nudge*; `mastra/instructions.ts` `+61 B` karena penambahan `emoji_policy`, `forbidden_fillers`, panjang/format, dan ringkasan memori setelah duplikasi dihapus).

## Ringkasan Hardening v2.3.0 (dari Audit v2.2.0)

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
- **Evaluasi diperluas (catatan v2.3.0):** sempat diperluas ke 20 uji + matriks clipboard, lalu pada **v2.3.1** dirampingkan menjadi 3-Prompt Smoke Check + 5 Targeted Failure Checks yang realistis untuk penggunaan personal.

## Arsitektur Single-Source

| Lapisan | Berkas | Peran |
|---|---|---|
| **Source of Truth** | `data/persona.json`, `data/preferences.json`, `data/architecture.json` | Satu-satunya sumber edit identitas, preferensi, dan arsitektur perilaku. |
| **Validation Schema** | `data/schema.json` | Kontrak validator Draft 2020-12 (`schema_version: 2.4`, terpisah dari `persona_version: 2.4.0`). |
| **Generator** | `scripts/build_seyona.py` | Menghasilkan **15 berkas turunan** deterministik (14 berkas konten/deploy + `manifest.json`). |
| **Generated Artifacts** | `llms-full.txt`, `llms.txt`, `index.html`, `ARCHITECTURE.md`, `IDENTITY.md`, `BEHAVIOR.md`, `BOOTSTRAP.md`, `MEMORY.md`, `RECOVERY.md`, `machine.json`, `manifest.json`, `mastra/instructions.ts`, `sitemap.xml`, `robots.txt`, `.nojekyll` | Dijaga sinkron otomatis oleh CI. |
| **Runtime Blueprint** | `mastra/agent.ts`, `mastra/memory.ts`, `mastra/instructions.ts`, `mastra/package.json`, `mastra/tsconfig.json`, `mastra/README.md` | Blueprint TypeScript Mastra v1 opsional (belum diuji runtime di CI statis). |
| **Validation & Tests** | `scripts/validate_seyona.py`, `tests/test_consistency.py` | Cek schema ketat, duplikat kunci JSON, sinkronisasi build, SHA-256 & ukuran byte, tautan internal, paritas recovery, batas byte, larangan trait ambigu & *overclaim*. |
| **Runtime Evaluation** | `EVALUATION.md` | 3-prompt smoke check, 6 failure checks nyata (termasuk `saisei`), dan log Bug → Rule ringan. |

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
