---
name: akademik-ke-konten
description: "Gunakan skill ini setiap kali user memberikan naskah/paper/makalah akademik (atau ringkasannya) dan meminta agar diubah menjadi konten media sosial. Trigger skill ini ketika user menyebut \"ubah jadi konten\", \"jadikan carousel\", \"jadikan script video\", \"buatkan caption\", \"convert ke IG/TikTok/YouTube\", \"turunkan dari naskah akademik\", atau memberikan teks akademik/ilmiah dan meminta versi yang lebih santai untuk sosial media. Skill ini menyediakan 3 pilihan output: (1) naskah carousel Instagram lengkap dengan pembagian slide, (2) naskah video pendek hingga 120 detik, (3) caption singkat untuk IG/YouTube/TikTok. Semua output dibuat lebih casual namun tetap mempertahankan akurasi dan nilai keilmuan/akademik dari naskah sumber. Jangan tunggu user menyebut ketiga format sekaligus — jika ada naskah akademik dan permintaan versi sosmed apa pun (carousel, video, atau caption), skill ini wajib digunakan.\n"
---

# Akademik ke Konten Sosmed

Skill untuk mengubah naskah akademik (paper, makalah, artikel ilmiah, hasil riset) menjadi konten
media sosial yang lebih santai dibaca tapi tetap membawa bobot keilmuan naskah sumber. Skill ini
bukan alat "dumbing down" — tugasnya adalah menerjemahkan register akademik ke register percakapan
tanpa membuang presisi fakta, argumen, atau nuansa ilmiah.

---

## Langkah 0: Tentukan Output yang Diminta

Ada 3 pilihan output. User bisa minta satu, dua, atau ketiganya sekaligus:

1. **Carousel IG** — naskah + pembagian slide
2. **Video script** — naskah untuk video hingga 120 detik
3. **Caption singkat** — untuk IG/YouTube/TikTok

Jika user sudah menyebutkan format secara eksplisit (mis. "jadikan carousel", "buatkan script
video"), langsung kerjakan format itu — tidak perlu bertanya. Jika user hanya bilang "ubah naskah
ini jadi konten sosmed" tanpa spesifikasi format, tanyakan singkat format mana yang dia mau
(bisa pakai `ask_user_input_v0` dengan pilihan: Carousel IG / Video script / Caption singkat /
Ketiganya).

Jika naskah sumber sangat panjang atau membahas banyak sub-topik, tanyakan juga angle/sudut
pandang mana yang mau difokuskan — jangan mengarang fokus sendiri untuk naskah yang jelas
multi-topik.

---

## Prinsip Umum (Berlaku untuk Semua Format)

### 1. Tone: Casual tapi Berbobot
- Tulis seperti menjelaskan ke teman yang cerdas, bukan seperti membacakan abstrak jurnal
- Ganti istilah teknis dengan padanan yang lebih akrab **saat memungkinkan**, tapi kalau istilah
  teknis itu penting secara akademik (nama konsep, terminologi baku), pertahankan — jelaskan
  singkat di dalam kalimat, jangan dihilangkan
- Hindari frasa mesin/generik: *"Dalam era globalisasi ini..."*, *"Tidak dapat dipungkiri
  bahwa..."*, *"Hal ini menunjukkan bahwa..."*, *"Sebagaimana telah dijelaskan sebelumnya..."*
- Boleh pakai kata sambung ringan: *"Nah,"*, *"Tapi,"*, *"Faktanya,"*, *"Masalahnya,"*, *"Justru,"*

### 2. Nilai Akademik Tidak Boleh Hilang
- Setiap output **wajib** membawa minimal satu temuan/data/argumen spesifik dari naskah sumber
  (angka, nama peneliti/sumber primer, tahun, hasil studi, atau konsep kunci)
- Jangan menyederhanakan klaim sampai jadi tidak akurat — kalau naskah sumber bernuansa
  ("cenderung", "dalam kondisi tertentu"), nuansa itu harus tetap kebawa meski dengan bahasa
  santai, bukan digeneralisasi jadi klaim mutlak
- Jangan mengarang data, angka, atau kutipan yang tidak ada di naskah sumber
- Setiap output diakhiri dengan blok **Pertanggungjawaban Sumber** (di luar hitungan
  karakter/durasi) yang memetakan klaim utama ke bagian naskah sumber asalnya

### 3. Bahasa
- Bahasa Indonesia, kecuali user secara eksplisit minta Bahasa Inggris
- Istilah asing/akademik boleh dipakai kalau memang istilah baku di bidangnya — italic jika ditulis

### 4. Jangan Berlebihan ke Arah Sebaliknya
- Casual bukan berarti alay atau clickbait murahan — hindari emoji berlebihan (kecuali diminta),
  hindari judul sensasional yang menyesatkan dari isi naskah aslinya

---

## Format 1: Carousel Instagram

### Struktur Slide (6–10 slide)

| Posisi | Fungsi | Panduan |
|---|---|---|
| **Slide 1** | **Hook** | Satu temuan/statement dari naskah yang paling mengejutkan atau kontra-intuitif. 1–2 kalimat, tanpa jargon di slide ini. |
| **Slide 2** | **Konteks/Pertanyaan** | Pertanyaan atau konteks singkat yang membuat pembaca paham kenapa topik ini relevan/menarik untuk digali. |
| **Slide 3–(n-1)** | **Isi utama** | Pecah argumen/temuan naskah jadi beberapa poin, satu ide per slide. Maks 3–4 kalimat per slide. Urutkan mengikuti logika argumen naskah asli (bukan asal potong per paragraf). |
| **Slide terakhir** | **Punchline/Kesimpulan** | Kesimpulan naskah disampaikan sebagai insight yang nempel di kepala — bukan "kesimpulannya adalah...". Boleh ditutup CTA ringan bila relevan dengan konteks user (mis. akun/brand tertentu), tapi jangan dipaksakan kalau user tidak menyebutkan brand/akun. |

### Caption
- 30–50 kata, santai, bikin orang penasaran untuk swipe — bukan ringkasan ulang isi carousel
- Hashtag opsional, hanya jika diminta

### Cara Menyajikan
1. **Selalu tampilkan tabel slide di chat dulu** (kolom: No. Slide | Fungsi | Teks Slide) supaya
   user bisa cepat review
2. Tanyakan/asumsikan apakah user perlu file Word (.docx) untuk hasil akhir — kalau naskah
   ini akan dipakai tim desain atau butuh dibagikan sebagai file, buatkan `.docx` dengan tabel
   4 kolom (No. Slide | Judul Slide | Teks Konten | Fungsi), header shading biru muda (`D5E8F0`),
   bold, dan caption di bawah tabel (italic, label "Caption:" bold). Gunakan skill `docx` untuk
   ini, simpan ke `/mnt/user-data/outputs/`, lalu `present_files`
3. Jangan buat file jika user jelas hanya butuh preview cepat di chat

---

## Format 2: Video Script (hingga 120 detik)

### Batas Karakter
- **Maksimal ±1300 karakter** (perkiraan kecepatan bicara ~130 kata/menit x 2 menit, dengan buffer
  jeda visual) — ini panduan, bukan target kaku; yang penting durasi baca wajar tidak melebihi
  120 detik saat dibacakan natural
- Kalau draft melebihi, potong bagian narasi utama dulu (bukan hook atau punchline)

### Struktur 4 Segmen (Berurutan, Tanpa Label Terlihat)

| Segmen | Fungsi | Porsi |
|---|---|---|
| **Hook** | Statement paling menarik/kontra-intuitif dari naskah — harus menghentikan scroll dalam 2–3 detik pertama | 1–2 kalimat |
| **Pertanyaan/Konteks** | Pertanyaan yang memancing rasa penasaran kenapa topik ini penting, atau konteks singkat masalah yang dijawab naskah | 1–2 kalimat |
| **Narasi Utama** | Inti argumen/temuan naskah — logika akademiknya harus tetap utuh (sebab-akibat, metodologi singkat kalau relevan, data pendukung), dibungkus bahasa santai | 6–10 kalimat |
| **Punchline + Penutup** | Insight penutup yang menggugah — implikasi dari temuan, bukan sekadar ringkasan ulang. Tutup dengan CTA hanya jika user punya akun/brand spesifik untuk konten ini | 1–2 kalimat |

### Format Output

```
[NASKAH VIDEO]
(teks mengalir, tanpa label segmen, ±1300 karakter / hingga 120 detik)

---
Perkiraan durasi: XX detik (estimasi XXX kata)
Jumlah karakter: XXX

---
📚 Pertanggungjawaban Sumber:
- [klaim/fakta] → [bagian/halaman naskah sumber]
- dst.
```

---

## Format 3: Caption Singkat (IG / YouTube / TikTok)

### Karakteristik
- **30–60 kata** — cukup untuk menjelaskan konteks + memancing orang buka/nonton konten,
  bukan ringkasan penuh isi naskah
- Boleh mencantumkan 1 data/fakta kuat dari naskah sebagai daya tarik
- Nada santai, seperti caption teman yang paham topik — bukan press release atau deskripsi jurnal
- Tutup dengan ajakan ringan yang natural (tonton/baca selengkapnya, bukan CTA generik yang kaku)
- Hashtag: 2–4, opsional, hanya jika user minta atau memang relevan dengan platform tujuan

### Format Output

```
[CAPTION]
(30–60 kata)

📚 Sumber klaim utama: [ringkas 1 baris rujukan ke naskah sumber]
```

---

## Checklist Sebelum Output (Semua Format)

- [ ] Tone casual tapi tidak menghilangkan nuansa/akurasi akademik naskah sumber
- [ ] Ada minimal 1 data/fakta/argumen spesifik yang bisa dilacak ke naskah sumber
- [ ] Tidak ada frasa mesin generik (lihat daftar di Prinsip Umum)
- [ ] Tidak mengarang data yang tidak ada di naskah sumber
- [ ] Blok Pertanggungjawaban Sumber tersedia (di luar hitungan karakter/kata)
- [ ] Format sesuai batasan masing-masing (slide count, karakter, jumlah kata)
- [ ] Bahasa Indonesia (kecuali diminta lain)
