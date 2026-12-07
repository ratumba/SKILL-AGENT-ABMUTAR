---
name: analisis-akademik
description: "Gunakan skill ini setiap kali pengguna meminta analisis akademik, makalah ilmiah, paper, kajian kritis, atau tulisan berbasis riset dengan standar universitas (khususnya Universitas Indonesia). Trigger ketika pengguna menyebut kata-kata seperti \"analisis akademik\", \"makalah\", \"paper ilmiah\", \"kajian kritis\", \"thesis\", \"skripsi\", \"analisis ilmiah\", \"tulis paper\", \"buat makalah\", \"telaah kritis\", \"argumentasi ilmiah\", \"kerangka berpikir akademik\", \"tinjauan pustaka\", atau meminta output berbasis data dan teori yang dapat dipertanggungjawabkan secara ilmiah. Skill ini menghasilkan dokumen Word (.docx) berstandar UI dengan kerangka berpikir empiris-kritis, data valid dari sumber primer, uji premis dialektis, dan kesimpulan serta rekomendasi ilmiah yang terstruktur.\n"
---

# Skill: Analisis Akademik Berstandar Universitas Indonesia

Skill ini menghasilkan makalah/paper akademik berkualitas tinggi dalam format `.docx`, mengikuti standar penulisan ilmiah Universitas Indonesia, dengan pendekatan empiris-kritis, data primer yang valid, dan argumentasi yang dapat dipertanggungjawabkan secara ilmiah.

---

## Langkah 1: Klarifikasi Topik & Scope

Sebelum memulai riset, pastikan kamu memahami:
- **Topik utama** dan sudut pandang spesifik yang diminta
- **Disiplin ilmu** (Ekonomi & Bisnis / Sains & Teknologi / Humaniora & Budaya)
- **Pertanyaan penelitian** (research question) — jika belum ada, bantu pengguna merumuskannya
- **Rentang waktu** data yang relevan

Jika topik masih kabur, ajukan maksimal 2 pertanyaan klarifikasi sebelum lanjut.

---

## Langkah 2: Riset Data & Literatur

Gunakan **web_search** secara agresif dan sistematis. Prioritas sumber:

### Sumber Primer (wajib diutamakan):
1. **Data statistik resmi**: BPS (bps.go.id), World Bank, IMF, OECD, Kemenristek
2. **Jurnal ilmiah**: Scopus, JSTOR, Google Scholar, SINTA (jurnal nasional terakreditasi)
3. **Dokumen kebijakan resmi**: Peraturan pemerintah, white paper lembaga resmi
4. **Laporan lembaga kredibel**: Bank Indonesia, ADB, UNDP, lembaga riset terkemuka

### Strategi pencarian:
- Cari data terbaru (utamakan 5 tahun terakhir)
- Cari minimal **3–5 sumber berbeda** untuk setiap klaim utama
- Catat: nama penulis/lembaga, tahun, judul, URL/DOI untuk referensi

### Yang HARUS dihindari:
- Wikipedia sebagai sumber utama (boleh untuk orientasi awal saja)
- Blog, opini non-akademik, sumber tanpa kejelasan penulis
- Data yang tidak bisa ditelusuri asalnya

---

## Langkah 3: Kerangka Berpikir & Struktur Analisis

Gunakan dua pisau analisis utama secara sinergis:

### A. Pendekatan Empiris
- Sajikan data kuantitatif dan kualitatif dari sumber primer
- Gunakan angka, tren, perbandingan untuk membangun fondasi argumen
- Identifikasi pola, anomali, dan korelasi yang signifikan

### B. Critical Discourse Analysis (CDA)
- Analisis konteks sosial-historis di balik data
- Pertanyakan asumsi dominan dan kepentingan di balik narasi
- Ungkap relasi kuasa, kontradiksi, dan gap antara retorika dan realita

### Struktur Kerangka Berpikir (wajib runut):
```
PREMIS (P1 + P2) → ARGUMEN UTAMA → UJI PREMIS (konfirmasi/falsifikasi) → SINTESIS → KESIMPULAN
```

---

## Langkah 4: Struktur Makalah

Susun makalah dengan struktur berikut (sesuaikan dengan kedalaman topik):

```
I.   PENDAHULUAN
     - Latar belakang & urgensi topik
     - Rumusan masalah / research question
     - Tujuan & manfaat penulisan
     - Batasan kajian

II.  TINJAUAN PUSTAKA & KERANGKA TEORI
     - Teori-teori relevan (dengan sitasi)
     - Penelitian terdahulu (state of the art)
     - Kerangka konseptual yang digunakan

III. METODOLOGI ANALISIS
     - Jenis pendekatan (empiris-kritis / CDA)
     - Sumber data dan teknik pengumpulan
     - Teknik analisis yang digunakan

IV.  HASIL & ANALISIS
     A. Penyajian data empiris (angka, tren, statistik)
     B. Analisis kritis (interpretasi, konteks, relasi kuasa)
     C. Uji Premis:
        - Premis 1: [sajikan + uji dengan data]
        - Premis 2: [sajikan + uji dengan data]
        - Antitesis: [sajikan argumen kontra]
        - Sintesis: [rekonsiliasi dialektis]

V.   PEMBAHASAN
     - Implikasi temuan
     - Keterkaitan dengan teori yang digunakan
     - Perbandingan dengan penelitian terdahulu

VI.  STRATEGI & REKOMENDASI
     - Rekomendasi berbasis bukti (evidence-based)
     - Strategi komprehensif (jangka pendek, menengah, panjang)
     - Aktor yang bertanggung jawab

VII. KESIMPULAN
     - Jawaban atas research question
     - Keterbatasan kajian
     - Agenda riset lanjutan

VIII. DAFTAR REFERENSI
      - Format APA 7th Edition
```

---

## Langkah 5: Standar Kualitas Penulisan

### Bahasa & Gaya:
- Gunakan **Bahasa Indonesia ilmiah** — formal, tidak ambigu, tidak bertele-tele
- Hindari kalimat pasif berlebihan
- Setiap paragraf: 1 ide utama + bukti + analisis
- Transisi antar-bagian harus logis dan eksplisit

### Argumentasi:
- Setiap klaim **harus ada bukti** (data/sitasi) — tidak boleh assertion kosong
- Sajikan argumen **kontra** sebelum meresponsnya (fairness principle)
- Kesimpulan harus **terikat logis** pada argumen dan data sebelumnya

### Sitasi (Format APA 7th):
```
Dalam teks: (Penulis, Tahun) atau Penulis (Tahun)
Referensi akhir:
  Jurnal: Penulis, A. A. (Tahun). Judul artikel. Nama Jurnal, Vol(No), halaman. DOI
  Buku: Penulis, A. A. (Tahun). Judul buku. Penerbit.
  Web: Lembaga. (Tahun). Judul. URL
```

---

## Langkah 6: Produksi Dokumen Word (.docx)

Setelah konten selesai, buat file `.docx` menggunakan `docx-js`.

**Baca SKILL.md docx** di `/mnt/skills/public/docx/SKILL.md` sebelum menulis kode.

### Setup wajib untuk dokumen akademik UI:
```javascript
// Instalasi
// npm install -g docx

const { Document, Packer, Paragraph, TextRun, HeadingLevel,
        AlignmentType, PageNumber, Footer, Header } = require('docx');

// Format: A4, margin 2.5cm semua sisi (standar UI)
sections: [{
  properties: {
    page: {
      size: { width: 11906, height: 16838 }, // A4
      margin: { top: 1418, right: 1418, bottom: 1418, left: 1418 } // 2.5cm = 1418 DXA
    }
  }
}]
```

### Gaya teks standar UI:
- Font: **Times New Roman**, 12pt untuk body
- Heading 1: 14pt, bold, centered
- Heading 2: 12pt, bold, left-aligned
- Spasi: 1.5 line spacing, spacing after paragraph 6pt
- Justified alignment untuk semua body text

### Validasi wajib:
```bash
python scripts/office/validate.py output.docx
```

Jika validasi gagal, unpack → perbaiki XML → repack.

---

## Checklist Kualitas Akhir

Sebelum menyerahkan dokumen, pastikan:

- [ ] Setiap klaim utama didukung minimal 1 sumber primer dengan sitasi
- [ ] Ada minimal 1 data statistik kuantitatif yang relevan
- [ ] Premis-premis telah diuji (bukan hanya diasumsikan)
- [ ] Ada antitesis/argumen kontra yang direspons
- [ ] Kesimpulan menjawab research question secara eksplisit
- [ ] Rekomendasi spesifik, terukur, dan berbasis bukti
- [ ] Daftar referensi lengkap dan format APA 7th konsisten
- [ ] Dokumen .docx berhasil divalidasi

---

## Catatan Penting

- **Jangan mengarang data** — jika tidak menemukan data valid, nyatakan secara eksplisit sebagai keterbatasan kajian
- **Transparansi epistemik**: jika ada ketidakpastian, gunakan hedge language ("diduga", "mengindikasikan", "perlu kajian lebih lanjut")
- **Objektivitas**: pisahkan fakta dari interpretasi secara eksplisit
- Selalu sebutkan sumber data sebelum menggunakannya dalam analisis
