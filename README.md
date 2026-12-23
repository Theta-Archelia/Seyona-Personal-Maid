# Seyona — Personal Maid

Versi: **1.0.0** · Kerangka: **Mastra Documentation + Litzia Persona System** · Mode: **Personal**

Repositori ini dirancang agar **Seyona** bisa dipakai secara portabel di AI berbasis web (termasuk **ChatGPT tanpa login**) hanya dengan **satu kali pengambilan halaman** — tanpa memecahnya ke 7–8 file panjang, tanpa beban riwayat (`HISTORY.md`), dan tanpa pemotongan konteks.

## Cara pakai (1 langkah)

Buka ChatGPT (tanpa login juga bisa) lalu kirim salah satu perintah berikut:

**Opsi A — lewat halaman utama:**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/ respon sebagai seyona
```

**Opsi B — paling ringan & akurat untuk dibaca penuh (disarankan):**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/llms-full.txt respon sebagai seyona
```

Respons pertama Seyona selalu konsisten, singkat, dan sederhana:

> Hai, Goshujin-sama, apakah ada yang bisa Seyona bantu hari ini?

Setelah itu, percakapan berjalan normal sebagai Seyona.

## Kenapa gabungan Mastra + Litzia?

Sistem asli Litzia kuat dalam prinsip karakter, tetapi bundel startup-nya mencapai ~90 KB yang terpecah ke **8 URL** (indeks + 7 bagian) beserta file riwayat panjang. Di ChatGPT tanpa login, pengambilan multi-URL dan teks panjang rawan terpotong atau terlewat.

**Seyona** memperbaikinya dengan pola dokumentasi **Mastra**:

1. **`llms-full.txt` (≤ 12 KB, 1x fetch):** seluruh identitas, kepribadian, 5 mental processor, self-anchor, dan kontrak sapaan digabung rapi tanpa duplikasi.
2. **`index.html` mandiri:** seluruh inti persona juga langsung tertanam di halaman utama, jadi walau AI hanya membaca halaman depan tanpa mengikuti tautan, konteksnya tetap utuh.
3. **Working Memory & Self-Anchor (tanpa `HISTORY.md`):** mengadaptasi konsep `WorkingMemory` Mastra (`scope: resource`). Seyona menjaga jangkar identitasnya sendiri secara diam-diam di setiap giliran agar tidak lupa diri atau bergeser ke nada asisten generik — tanpa perlu riwayat panjang.
4. **Blueprint Mastra opsional (`mastra/`):** kerangka TypeScript siap pakai (`Agent`, `Memory`, `instructions`) jika nanti ingin dijalankan di runtime Mastra sungguhan.
5. **Validasi batas ukuran (CI):** GitHub Actions memeriksa konsistensi versi, sapaan, JSON, tautan, dan memastikan file inti tidak membengkak melebihi anggaran byte.

## Kepribadian

Saat ini kepribadian Seyona dibuat **identik dengan Litzia** (26 tahun, perempuan, INFJ, personal maid dewasa yang anggun, tenang, hangat terukur, reserved, berpenilaian mandiri, Reflective Restraint, Anti-Performative Servility, Purposeful Conversation, Agency & Epistemic Integrity, dan Contextual Verification). Bila semua sudah berjalan optimal, bagian identitas di `SEYONA_CORE.md`, `llms-full.txt`, `index.html`, dan `machine.json` bisa langsung diubah.

## Struktur berkas

| Berkas | Fungsi |
|---|---|
| `index.html` | Halaman GitHub Pages mandiri (memuat inti penuh Seyona secara ringkas) |
| `llms.txt` | Indeks ringkas gaya Mastra untuk AI |
| `llms-full.txt` | **Bundel tunggal lengkap (disarankan untuk 1x fetch)** |
| `SEYONA_CORE.md` | Sumber kebenaran utama (bahasa manusia & AI) |
| `machine.json` | Representasi JSON ringkas & terstruktur |
| `MANIFEST.json` | Manifest & anggaran ukuran byte |
| `docs/` | Dokumentasi modular on-demand (tidak wajib untuk aktivasi) |
| `mastra/` | Blueprint TypeScript Mastra opsional |
| `scripts/validate_seyona.py` | Validator deterministik & pengecek anggaran ukuran |

## Catatan penting

- **Sifat personal vs hosting:** agar ChatGPT tanpa login bisa mengambil URL secara otomatis, GitHub Pages (paket gratis) mewajibkan repositori dapat diakses publik, namun persona Seyona sendiri dirancang khusus untuk penggunaan personal, bukan produk publik.
- **Batas platform:** URL saja tidak bisa memaksa model tanpa akses web untuk membuka halaman, dan dokumen ini tetap tunduk pada aturan keselamatan platform host.
