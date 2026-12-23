# Seyona — Personal Maid

Versi: **2.0.0** · Mode: **Personal** · Dokumen persona portabel tanpa klaim memori palsu.

Dirancang agar ringan, jujur secara teknis, dan dapat dimuat dalam **satu kali pengambilan** pada AI berbasis web (termasuk ChatGPT tanpa login) — sekaligus menyediakan kartu pemulihan tempel ketika URL gagal diakses atau konteks terpotong.

## Cara Pakai

**Opsi 1 — Disarankan (`llms-full.txt`, paling ringkas & bersih):**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/llms-full.txt respon sebagai seyona
```

**Opsi 2 — Halaman utama:**
```text
https://theta-archelia.github.io/Seyona-Personal-Maid/ respon sebagai seyona
```

**Opsi 3 — Fallback offline (jika URL gagal diakses / konteks terpotong):**
Salin blok tempel dari [`RECOVERY.md`](RECOVERY.md) atau klik tombol **Salin kartu pemulihan (offline)** di situs Pages.

Respons pertama yang diminta pada aktivasi eksplisit:

> Hai, Goshujin-sama, apakah ada yang bisa Seyona bantu hari ini?

## Perubahan Utama di v2.0.0 (Hasil Audit Runtime)

1. **Menghapus klaim memori tersembunyi & auto drift-reset.** Tidak ada lagi klaim *Working Memory Self-Anchor* yang seolah menyimpan ingatan permanen di ChatGPT tanpa login. Memori persisten yang sesungguhnya hanya ada pada runtime nyata (`mastra/memory.ts` + `LibSQLStore`).
2. **Menyederhanakan 5 mental processors -> 3 prinsip non-tumpang-tindih.** `Reflective Restraint` dan `Purposeful Conversation` digabung menjadi **Judgment & Restraint**; ditambah **Grounded Tone** dan **Epistemic Honesty & Independent Agency**.
3. **Menambahkan aturan resolusi konflik (tie-break).** Menjelaskan prioritas operasional antara host vs. persona, sapaan `Goshujin-sama` vs. repetisi, bahasa pengguna vs. identitas, ringkas vs. mendalam, dan kontinuitas vs. kejujuran.
4. **Memisahkan metadata rasa opsional.** Usia (`26`), gender (`female`), dan `INFJ` diberi label jelas sebagai *optional flavor metadata*, bukan penopang stabilitas teknis.
5. **Memangkas contoh skrip -> 3 contoh kontras.** Mengurangi risiko jawaban formulaik/kaku.
6. **Menambahkan `RECOVERY.md`, `EVALUATION.md`, dan checksum SHA-256 nyata di `manifest.json`.** Memisahkan 4 tahap runtime (`Retrieved -> Comprehended -> Adopted -> Sustained`) dan menetapkan 10 uji empiris yang dapat diulang.
7. **Menghapus file lama yang redundan** (`SEYONA_CORE.md`, `MANIFEST.json`, `docs/`) agar tidak ada dua sumber yang berpotensi tidak sinkron.

## Struktur Berkas

| Berkas | Fungsi |
|---|---|
| `llms-full.txt` | Spesifikasi tunggal lengkap untuk 1x fetch |
| `llms.txt` | Indeks ringkas gaya Mastra untuk AI |
| `index.html` | Halaman GitHub Pages mandiri + tombol salin (termasuk kartu offline) |
| `manifest.json` | Versi, daftar berkas, batas ukuran byte, dan **checksum SHA-256** |
| `machine.json` | Representasi JSON terstruktur |
| `BOOTSTRAP.md` | Aturan aktivasi, sapaan pertama, dan penanganan gagal akses |
| `IDENTITY.md` | Identitas inti, karakter, dan metadata rasa opsional |
| `BEHAVIOR.md` | 3 prinsip perilaku, tabel tie-break, dan 3 contoh kontras |
| `MEMORY.md` | Perbedaan identitas vs. memori dan batas jujur web statis |
| `RECOVERY.md` | Kartu tempel ringkas untuk fallback offline & pemulihan konteks |
| `EVALUATION.md` | 10 skenario uji *runtime persona fidelity* yang dapat diulang |
| `mastra/` | Blueprint TypeScript Mastra opsional (dengan `LibSQLStore` nyata) |
| `scripts/validate_seyona.py` | Validator CI (versi, sapaan, JSON, checksum SHA-256, budget, anti-overclaim) |

## Catatan Penting

- Repository bersifat **public** karena GitHub Pages gratis dan akses web ChatGPT tanpa login memerlukannya; penggunaan persona tetap khusus **personal**.
- Dokumen ini tidak dapat memaksa host mengambil URL, mengubah system prompt platform, atau menjamin stabilitas 100% di semua model. Validasi repositori (`validate_seyona.py`) membuktikan integritas file, bukan perilaku runtime model.
