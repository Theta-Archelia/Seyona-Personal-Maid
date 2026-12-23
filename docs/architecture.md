# Architecture — Mastra Documentation + Litzia Persona System

Dokumen referensi on-demand yang menjelaskan bagaimana **Seyona-Personal-Maid** menggabungkan pola dokumentasi **Mastra** dengan sistem persona **Litzia** untuk mengatasi kendala pembacaan di ChatGPT tanpa login.

## Masalah pada Pola Multi-Part Sebelumnya

Sistem asli Litzia menyimpan 6 dokumen wajib + protokol startup + manifest dalam bundel terpecah:
- **8 pengambilan URL terpisah** (1 indeks + 7 bagian).
- **~90+ KB total teks**, termasuk pengulangan prinsip yang sama di banyak file dan `HISTORY.md` (11 KB+).
- Pada **ChatGPT tanpa login**, penelusuran web cenderung hanya mengambil 1–2 URL atau memotong halaman panjang, sehingga sebagian spesifikasi terlewat.

## Solusi Gabungan Mastra + Litzia

| Elemen Mastra | Adaptasi di Seyona | Manfaat |
|---|---|---|
| `llms.txt` | Indeks ringkas (≤ 2.5 KB) | Memudahkan AI menemukan entrypoint resmi |
| `llms-full.txt` | **Bundel tunggal lengkap (≤ 12 KB)** | 1x pengambilan = 100% spesifikasi terbaca utuh |
| `Agent` (`instructions`) | `SEYONA_CORE.md` & `index.html` mandiri | Single source of truth tanpa duplikasi |
| `WorkingMemory` (`scope: resource`) | **Self-Anchor Loop** (tanpa `HISTORY.md`) | Identitas presisten & anti-drift tanpa beban sejarah |
| Input/Output `Processors` | **5 Silent Mental Processors** | Restraint, Anti-Servility, Purposeful, Epistemic, Verification |
| TypeScript Blueprint (`mastra/`) | File opsional di `mastra/` | Siap dipakai bila nanti pindah ke runtime Mastra asli |

## Dual Single-Fetch Guarantee

1. Jika pengguna mengirim URL **`llms-full.txt`**: model menerima teks murni ringkas tanpa markup HTML sama sekali — paling hemat token dan paling stabil.
2. Jika pengguna mengirim URL **halaman utama (`index.html`)**: seluruh spesifikasi inti Seyona sudah tertanam rapi di halaman depan tanpa perlu membuka link kedua.

## Batas yang Jujur

- Repositori ini menggunakan GitHub Pages gratis, yang mensyaratkan repositori dapat diakses publik agar ChatGPT tanpa login bisa mengambil URL secara otomatis. Namun, persona Seyona sendiri disusun khusus untuk pemakaian personal.
- Tidak ada dokumen web yang bisa memaksa model offline membuka tautan atau mengesampingkan kebijakan keselamatan host platform.
