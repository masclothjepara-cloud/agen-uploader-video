---
name: skill-animationytArifin
description: "Buat video explainer 9:16 durasi 30 sampai 60 detik dengan karakter maskot kartun bernama stickman (kepala bulat besar berwajah putih polos, topi baseball kuning, hoodie kuning, jogger abu-abu gelap, sneakers putih) yang benar-benar bergerak (tangan, kaki, kepala, mata, alis, mulut). Beri 15 ide topik, narasi bertag [ ] siap tempel ke ElevenLabs v3 dengan CTA subscribe, love dan komentar, lalu MP4 1080x1920 siap unduh."
---

# skill-animationytArifin

```
┌──────────────────────┐
│   ✦ dunia cerah,     │  latar digambar dengan kode, warna lembut-premium
│   transisi ZOOM      │  antaradegan: zoom in → zoom out (tanpa geser ke samping)
│       ▄█████▄        │  stickman: topi baseball kuning, lidah melengkung
│       ( ◖ ◗ )        │  kepala bulat besar putih polos, mata oval, tanpa hidung
│      o[▓▓▓]o         │  hoodie kuning + kantong, jogger abu-abu, tangan putih
│        / \           │  semua sendi bergerak ikut emosi & suara
│     teks layar       │  1-2 kata, huruf kecil, di ~70% tinggi layar
└──────────────────────┘
```

Skill ini menghasilkan **video MP4 1080 × 1920 siap unduh**. Prosesnya: Claude menulis blok REEL (adegan) ke `reel.js`, merakitnya dengan template skill jadi satu file `.html`, menanam MP3 narasi ElevenLabs, lalu merender file itu jadi MP4. File HTML ikut diserahkan sebagai cadangan.

`SKILL_DIR` = folder skill ini (ditampilkan sebagai "Base directory" saat skill dimuat). Semua skrip ada di `SKILL_DIR/scripts`, template di `SKILL_DIR/assets/template.html`. Kerjakan di folder kerja sendiri, bukan di folder skill atau folder unggahan.

Ketentuan channel (wajib):
- **Karakter = "stickman" bawaan skill**: maskot kartun bergaya ilustrasi 2D dengan shading lembut (kepala besar berwajah putih polos, topi baseball kuning, hoodie kuning, celana jogger abu-abu gelap, sneakers putih). Tidak perlu mengunggah gambar apa pun. Jangan pernah meminta pengguna mengirim gambar karakter.
- **Karakter benar-benar bergerak**: bahu, siku, pinggul, lutut, dan leher berputar di sendinya; mata berkedip dan melirik; alis dan mulut ikut emosi; mulut bergerak mengikuti suara.
- Durasi **30 sampai 60 detik** per judul, **bervariasi** antarvideo.
- **Transisi antaradegan = zoom** (zoom in ke adegan lama, adegan baru mundur pelan ke posisi normal). Jangan pakai geser/slide ke samping.
- **Tanpa musik latar.** Efek suara saja, volume **60%** (`sfxVol: .6`).
- **Tanpa watermark atau logo.**
- **CTA subscribe yang natural tepat setelah hook.**
- **Di akhir narasi:** ajakan klik **tombol love** dan **tinggalkan komentar**, natural lewat pertanyaan yang berkaitan dengan topik.
- Narasi selalu diberikan **dengan tag [ ] untuk ElevenLabs v3**, siap salin.

## Alur percakapan

Ikuti langkah ini tanpa bertanya ulang:

1. **Pengguna minta ide topik**: beri **15 pilihan bernomor**.
   - Kalau pengguna menyebut niche, ke-15 ide dari niche itu. Kalau tidak, campur niche: sejarah, fakta unik, sains, teknologi, tutorial, psikologi, dan lainnya.
   - Tiap pilihan = judul pendek yang bikin penasaran + satu kalimat hook. Jangan tulis narasi dulu.
   - Tutup dengan: "Pilih nomornya, atau ketik niche/ide kamu sendiri."
2. **Pengguna memilih nomor atau memberi ide sendiri**: tulis narasinya (Langkah 1 dan 2).
   - Tampilkan narasi **bertag [ ] dalam satu blok kode saja** (satu paragraf, tanpa nomor). Jangan menulis narasinya dua kali.
   - Di bawahnya tulis perkiraan durasi (jumlah kata tanpa tag ÷ 2,6 = detik).
   - Akhiri dengan: "Tempel ke ElevenLabs (model **Eleven v3**), generate, lalu kirim MP3-nya dan ketik **buat video**."
3. **Pengguna mengirim MP3 dan mengetik "buat video"**: langsung buat videonya (Langkah 3 sampai 8) memakai narasi terakhir, persis kata per kata. Jangan bertanya lagi.
   - Kalau pengguna mengirim narasinya sendiri, pakai teks itu persis sama.
   - Kalau "buat video" tanpa MP3: minta MP3-nya dalam satu kalimat. Kalau pengguna tetap tidak punya MP3, serahkan file HTML saja supaya suaranya bisa direkam sendiri di HP (tombol 🎙 di halaman).

## Langkah kerja Claude

1. **Naskah.**
   - Durasi target **30 sampai 60 detik**, pilih angka berbeda dari video sebelumnya di percakapan ini (mis. 45, lalu 35, lalu 55). Jumlah kata (tanpa tag) = detik × 2,6, jadi sekitar **80 sampai 155 kata** (sekitar 9 sampai 18 kalimat).
   - Kalimat pendek (sebaiknya ≤ 15 kata), satu ide per kalimat, enak diucapkan. Bahasa Indonesia santai-sopan ("kamu"), kecuali pengguna minta lain.
   - Struktur:
     1. **Hook** (1 sampai 2 kalimat): pertanyaan mengejutkan, klaim yang terdengar mustahil, atau "bagaimana kalau…". Langsung ke inti, tanpa salam pembuka.
     2. **CTA subscribe natural** (1 kalimat, tepat setelah hook), dikaitkan dengan topik. Variasikan kalimatnya.
     3. **Isi:** anggapan umum → belokan ("Padahal…", "Tapi…") → contoh kuat → mekanisme singkat. Untuk tutorial: masalah → langkah bernomor yang diucapkan → hasil. Karena durasinya pendek, pilih 1 sampai 2 poin terkuat saja.
     4. **Jawaban** yang menutup hook.
     5. **CTA love** (1 kalimat, natural).
     6. **CTA komentar** (kalimat terakhir): pertanyaan spesifik terkait topik, lalu ajakan menulis di kolom komentar.
   - Angka ditulis dengan huruf ("empat belas") supaya dibaca benar oleh suara AI. Ubah tampilannya lewat `captions`.
   - **Tag ElevenLabs v3:** satu tag emosi di awal setiap kalimat, huruf kecil bahasa Inggris dalam kurung siku. Pakai hanya tag nada bicara berikut (tag bunyi seperti [laughs], [sighs], [applause] dilarang karena merusak penyelarasan):

     | Tag | Mood karakter |
     |---|---|
     | `[excited]` `[happy]` `[cheerful]` `[warm]` `[friendly]` | `happy` |
     | `[playful]` `[mischievously]` `[amused]` | `laugh` |
     | `[surprised]` `[shocked]` `[amazed]` | `shock` |
     | `[curious]` `[thoughtful]` | `think` |
     | `[sad]` `[disappointed]` | `sad` |
     | `[worried]` `[nervous]` | `worried` |
     | `[serious]` `[confident]` `[calm]` | `explain` |
     | `[frustrated]` `[annoyed]` | `angry` |
     | CTA love / jawaban yang memuaskan | `cheer` (tag tetap `[excited]`) |
2. **Fakta.** Cek setiap klaim (pakai pencarian web kalau ada). Teori ditulis hati-hati ("ilmuwan menduga…"). Jangan mengarang angka.
3. **Script, mood, dan rencana adegan.**
   - `REEL.script` = narasi **tanpa tag** (hapus semua `[...]` beserta spasi sesudahnya), dipecah per kalimat. Harus sama persis dengan yang dibaca di MP3.
   - `REEL.mood` = satu entri per kalimat dari tabel tag. Kalau emosi berganti di tengah kalimat, pakai objek `{ 0: 'think', 7: 'happy' }` (kunci = indeks kata). Ekspresi wajah, pose tangan, dan gerak kepala otomatis mengikuti ini.
   - Buat tabel singkat untuk dirimu sendiri: nomor kalimat → tempat, gerak karakter, properti, kata pemicu aksi/SFX, arah zoom.
   - Satu adegan per kalimat. Kalimat panjang boleh dibagi 2 adegan dengan `w`. Variasikan sudut kamera, ukuran dan posisi karakter, dan properti.
   - CTA subscribe → studio pastel dengan `subscribeBtn` + `bell`. CTA love → `loveBtn`. CTA komentar → `commentBox`.
4. **Tulis dan rakit.** Tulis **isi blok REEL saja** ke `reel.js`: objek `REEL`, fungsi bantu khusus video, `scene(...)`, dan `sfx(...)`. Badan, hoodie, celana, dan sepatu karakter sudah ada di template, jadi `reel.js` tidak perlu menambah modul baju. Lalu:
   `python3 -I SKILL_DIR/scripts/make_html.py SKILL_DIR/assets/template.html reel.js judul-pendek.html "Judul Video"`
   ENGINE dan MODUL KARAKTER diambil otomatis dari template. Jangan menyalin atau mengubahnya. Nama file pendek, huruf kecil, pakai tanda hubung.
5. **Tanam suara.**
   `python3 -I SKILL_DIR/scripts/embed.py judul-pendek.html vo=/path/ke/suara.mp3`
   Saat dibuka, ENGINE mendeteksi jeda antarkalimat dan menyelaraskan animasi, ekspresi, mulut, dan teks layar ke suara.
6. **Periksa sendiri.**
   - `node SKILL_DIR/scripts/snap.js judul-pendek.html lembar.jpg scenes` lalu `Read` lembarnya. Status harus "Suara dipakai: … dtk, N kalimat" dengan N = jumlah kalimat, dan tanpa error adegan.
   - Perbaiki yang tumpang tindih, keluar layar, atau menutupi wajah. Untuk memeriksa ekspresi, pakai mode `moods` dengan crop.
   - Kalau durasi suara di luar 30 sampai 60 detik, beri tahu pengguna.
7. **Render MP4.** Jalankan **di latar belakang** (sekitar 3 sampai 4 menit per menit video):
   `node SKILL_DIR/scripts/render_mp4.js judul-pendek.html judul-pendek.mp4 FOLDER_FONT`
   - `FOLDER_FONT` = folder berisi `poppins-latin-700-normal.woff2` dan `poppins-latin-800-normal.woff2`. Kalau belum ada, ambil lewat npm: `npm pack @fontsource/poppins@5.0.8 && tar xzf fontsource-poppins-5.0.8.tgz` lalu pakai `package/files`.
   - Error halaman "undefined is not iterable" di log render muncul saat halaman memuat sebelum suara diselaraskan dan bisa diabaikan kalau status dan MP4-nya benar.
   - Setelah selesai, cek dengan `ffprobe` (1080×1920, ada audio, durasi benar) dan lihat 2 sampai 3 frame hasil ekstraksi.
8. **Serahkan** file **MP4** (utama) dan **HTML** (cadangan) dengan `SendUserFile`, plus satu atau dua kalimat soal isi videonya dan cara unduh: "Ketuk kartu file MP4, pilih Unduh. Videonya masuk ke folder Download dan bisa langsung diunggah."
9. **Revisi.** Kalau pengguna minta ubah adegan, ubah `reel.js`, rakit ulang (Langkah 4), tanam ulang (Langkah 5), render ulang, lalu kirim ulang MP4.

## Gaya (wajib)

- **stickman** (maskot kartun bertopi baseball kuning dan berhoodie kuning) adalah tokoh utama di hampir setiap adegan, digambar dengan `drawChar`.
- **Karakter selalu hidup.** Di setiap adegan minimal ada:
  - **Kamera hidup:** `camFlow` (zoom in pelan dan zoom out pelan bergantian antaradegan, plus punch-in otomatis saat mood kuat).
  - **Gerak tubuh** yang dikunci ke kata dengan `T()`: berjalan masuk (`walk: true` sambil `x` bergerak lewat `kf`), lompat (`air`), membesar (`scale`), berbalik (`flip`), atau pose tambahan (`pose`) seperti menunjuk properti.
  - **Ekspresi mengikuti narasi** lewat `REEL.mood`: mata, alis, mulut, pose tangan, dan kepala berubah otomatis. Mulut bergerak mengikuti suara.
- **Transisi:** biarkan default (`tr` kosong = zoom). `tr: 'cut'` untuk adegan terakhir atau potongan keras, `tr: 'flash'` untuk benturan besar. Jangan menambah transisi geser buatan sendiri.
- **Cerah tapi premium:** warna lembut, gradasi langit halus, pastel hangat untuk studio, saturasi sedang. Paling banyak 3 sampai 4 elemen penting per adegan. Bayangan lembut, garis tepi tipis gelap. Color grade dan film grain otomatis di ENGINE.
- Teks layar otomatis dari naskah: 1 sampai 2 kata, huruf kecil. Teks lain di layar hanya untuk nama konsep penting (`label()`), plus teks tombol CTA dan kolom komentar.
- Benturan = `burst` + `shake` + `flash` + `sfx('impact')`. Muncul = `popIn` + `sfx('swish')`. Ketemu jawaban = `sparkle` + `sfx('ding')`. Tekan subscribe/love = `sfx('tap')` + `ding`/`sparkle`.
- **Tanpa musik latar. Efek suara 60%. Tanpa watermark atau logo.** Jangan pakai bunyi seperti laser. Tanpa em dash di layar.

## Tata letak (kanvas 1080 × 1920)

- **Pita teks layar y 1250 sampai 1420. Wajah karakter tidak boleh masuk.** Untuk `drawChar` di `y` dengan tinggi `s`: dagu = `y − 0.57·s`. Pastikan dagu ≤ 1235 (lebih kecil lagi kalau kamera di-zoom atau karakter melompat). Contoh aman: `s: 1000, y: 1790` (dekat), `s: 900, y: 1740` (paling sering), `s: 640, y: 1590` (jauh). Kaki boleh terpotong di bawah layar.
- Saat bersorak, lengan naik melewati kepala, jadi sisakan ruang di atas kepala (properti jangan menempel di atas kepala pada kalimat `cheer`).
- Area aman Shorts/Reels/TikTok: x 100 sampai 980, y 220 sampai 1500. Properti penting harus di dalamnya.
- Lebar karakter sekitar `0.5·s` (kepala besar `0.4·s`); lengan yang terbuka (kaget, bersorak) melebar sampai sekitar `0.7·s`.
- CTA: `subscribeBtn` di sekitar (500, 560) dengan `bell` di (880, 560). `loveBtn` di sekitar (760, 560). `commentBox` di sekitar (540, 560). Karakter `s: 900, y: 1740` di bawahnya.

## Karakter stickman

Nama karakter: **stickman**. Maskot kartun orisinal milik channel (3D-look bergaya ilustrasi 2D), digambar penuh dengan kode di MODUL KARAKTER template (`drawChar`), tanpa gambar unggahan. Tampilannya sederhana, lucu, dan menggemaskan: kepala besar, badan sederhana, outline hitam tebal, warna cerah, shading lembut, tampilan bersih. Ciri tetapnya, jangan diubah kecuali pengguna minta:
- **kepala**: bulat besar, wajah **putih polos** (tanpa hidung, tanpa pipi merona),
- **wajah**: mata oval hitam dengan kilau kecil, alis hitam sederhana, senyum tipis yang ramah,
- **topi**: topi baseball **kuning cerah**, lidah topi di depan melengkung, tombol di puncak, jahitan panel,
- **pakaian**: **hoodie kuning cerah** dengan tudung di belakang leher, tali hoodie, kantong besar di depan, manset rib di pergelangan,
- **celana**: **jogger abu-abu gelap** dengan manset di pergelangan kaki,
- **sepatu**: **sneakers putih** dengan sol dan garis detail hitam,
- **tangan**: putih bulat tanpa jari,
- proporsi kartun (kepala besar, badan sederhana), selalu bertopi kuning dan berhoodie kuning, desain dan warna konsisten di setiap adegan.

Warna bisa diatur lewat `pal`: `{ ink, face, glove, cap, cap2, hoodie, hoodie2, hoodie3, pants, pants2, shoe, shoe2, cord, hair, bow, tuft }` (`hoodie` = warna utama, `hoodie2` = bayangan, `hoodie3` = sorot terang). Semua bagian tubuh sudah ada di template, jadi `reel.js` **tidak** perlu modul baju apa pun.

## API ringkas (untuk menulis blok REEL)

**Isi REEL**
```js
const REEL = { title, file, lang: 'id-ID', sfxVol: .6, script: [ 'kalimat 1', ... ], mood: [ 'think', 'happy', { 0: 'explain', 7: 'laugh' }, ... ], captions: { 'hampir empat': 'hampir 14' }, speed: 1 };
```
- `captions` = ganti teks layar. Teks layar dipotong per 2 kata (maksimal 13 huruf) dan tidak pernah melewati tanda baca. Kunci `captions` harus cocok dengan potongan itu. Contoh: "sekitar empat belas kali" terpotong jadi "sekitar empat" | "belas kali", jadi kuncinya `{'sekitar empat': 'sekitar 14', 'belas kali': 'kali'}`.
- `speed` < 1 mempercepat, > 1 memperlambat perkiraan tempo kalau suara belum ada.

**Adegan**
```js
scene({ s: 3, w: 0, off: 0, tr: 'zoom'|'cut'|'flash', draw(ctx, lt, t, d) { ... } });
```
- Adegan mulai saat kata ke-`w` kalimat ke-`s` diucapkan (adegan pertama selalu di 0). `tr` = transisi KELUAR adegan ini (default `zoom`). Adegan terakhir pakai `tr: 'cut'`.
- `lt` = detik sejak adegan mulai, `t` = detik global, `d` = durasi adegan.
- `T(s, w)` = detik saat kata ke-w kalimat ke-s mulai. `w` negatif dihitung dari belakang. `TE(s, w)` = saat kata itu selesai. **Selalu pakai `T()` untuk mengunci aksi ke kata.**
- Kata dihitung dengan memisah kalimat per spasi; tanda baca menempel di kata.
- `sfx(jenis, s, w, offset = 0, gain = 1)` ditulis di luar `scene`. Jenis: `whoosh swish thud impact tap ding sparkle rise step cash buzz`. Whoosh untuk transisi zoom sudah otomatis.

**Kamera & gerak**
- `CAM(ctx, {x, y, z, r}, par)`: titik (x,y) dunia di tengah layar, `z` zoom, `r` miring. Panggil `CAM(ctx, cam, .05)` untuk langit, `.2` awan, `.5` bukit jauh, `1` dunia depan (parallax).
- `handheld(t, amp)`, `shake(t, amp, freq)`.
- `kf(t, [[t0, v0], [t1, v1, easing?], ...])`, `popIn(t, t0, dur)`, `inv(a, b, v)`, `lerp`, `clamp`, `ease`, `easeOut`, `easeIn`, `backOut`, `elastic`, `rng(seed)`, `hexA(hex, alpha)`.

**stickman (karakter utama)**
```js
const c = drawChar(ctx, { x, y, s, t, mood, walk, look, pose, flip, air, scale, lean, alpha, shadow, talk, fx });
```
- `x` = tengah karakter, `y` = telapak kaki, `s` = tinggi karakter dari kaki sampai puncak topi, dalam piksel. Selalu isi `t`.
- `mood` **dikosongkan** = otomatis dari `REEL.mood` (wajah, pose tangan, dan kepala berganti halus dalam 0,3 detik). Isi hanya untuk memaksa ekspresi tertentu.
- Mood: `neutral explain happy smile laugh cheer sad worried shock think angry`. Pose otomatis per mood: menjelaskan (tangan kanan bergerak mengikuti ucapan), senang (tangan terbuka bergoyang), tertawa (badan terguncang), bersorak (kedua tangan ke atas), kaget (tangan terbuka lebar), berpikir (tangan naik ke dekat wajah, mata melirik ke atas), sedih (merunduk), cemas (tangan di dada, gemetar), marah (siku keluar, gemetar).
- `walk: true` = kaki dan lengan berayun seperti berjalan. Pakai saat karakter masuk atau berpindah: `x: kf(lt, [[0, 1250], [1.2, 540, easeOut]]), walk: lt < 1.2`.
- `look: [x, y]` (-1..1) = arah lirikan mata, mis. `[1, 0]` melirik ke properti di kanan. Kosong = melirik acak sesekali.
- `pose: { uaL, faL, uaR, faR, thL, shL, thR, shR, head, torso }` (derajat) ditambahkan ke pose mood. L = sisi kiri layar, R = sisi kanan layar. Lengan/kaki: positif = ke luar dan ke atas; lengan bawah di atas 180 = melipat ke dalam (ke dada). Contoh menunjuk ke kanan atas: `pose: { uaR: 70, faR: 20 }`. Contoh menunjuk ke kanan datar: `pose: { uaR: 75, faR: 5 }`.
- `hold(ctx, hx, hy, ang)` menggambar benda di tangan (satuan tinggi karakter = 1; `holdHand: 'L'` untuk tangan kiri layar). `acc(ctx, 0, 0, r)` menggambar aksesori di kepala (titik 0,0 = tengah kepala, `r` = jari-jari kepala).
- `air` = piksel melompat (kaki otomatis menekuk), `scale` = ukuran tambahan, `flip: -1` = cermin, `lean` = miring (radian).
- Kembalian `c = { x, top, w, h, mood, face: [x, y] }`; `c.face` = posisi tengah wajah di layar untuk menempatkan properti atau fokus kamera.
- Pola lompat di kata tertentu: `air: t > T(s, w) ? Math.abs(Math.sin((t - T(s, w)) * 6)) * 70 * (1 - inv(T(s, w), T(s, w) + 1.5, t)) : 0`.

**Kamera hidup**
```js
const cam = camFlow(t, lt, d, { dir, from, to, focus: [x, y], punch: [detik], auto, shake });
```
- `dir: 1` = zoom in pelan sepanjang adegan, `dir: -1` = zoom out pelan. **Gantian antaradegan.**
- Punch-in otomatis setiap mood kuat (`shock laugh cheer angry`). `punch: [T(s, w)]` menambah punch-in, `auto: false` mematikan yang otomatis.

**Tokoh tambahan (opsional)**
- Figuran memakai `drawChar` juga, dengan gaya berbeda dan mood dipaksa supaya tidak ikut narasi: `drawChar(ctx, { ...CAST.RINA, x, y, s, t, mood: 'happy', talk: false, fx: false })`.
- Tersedia `CAST.RINA` (hoodie pink, rambut kuncir hitam dengan pita pink, tanpa topi), `CAST.BUDI` (topi dan hoodie biru), `CAST.PAK` (hoodie abu-abu, botak beruban, kacamata, kumis). Bisa juga buat sendiri: `{ cap: false, hair: 'pony'|'tuft', glasses: true, mustache: true, pal: { cap: '#ff7a3d' } }`.
- Tokoh utama tetap stickman. Figuran otomatis ikut berhoodie dan berjogger; beri warna lain lewat `pal: { hoodie, hoodie2, hoodie3, pants, pants2 }` supaya beda dari tokoh utama.

**Properti CTA**
- `subscribeBtn(ctx, x, y, skala, done)`: tombol merah "SUBSCRIBE" → "SUBSCRIBED" saat `done` mencapai 1. Pola: `popIn` di kata "subscribe", `done = inv(T(s,w), T(s,w) + .25, t)` di kata berikutnya.
- `bell(ctx, x, y, skala, t, ring)`: lonceng notifikasi, bergoyang kalau `ring` > 0.
- `commentBox(ctx, x, y, skala, teks, progres)`: kolom komentar dengan efek mengetik.
- `loveBtn(ctx, x, y, skala, t, done)`: tombol love; saat `done` mencapai 1, hati terisi merah dan hati kecil beterbangan.

**Dunia** (koordinat dunia, panggil setelah `CAM`)
`sky(ctx, atas, bawah)`, `sky3(ctx, a, b, c)`, `sun(ctx, x, y, r, t, warna, glow)`, `cloud(ctx, x, y, s, seed, alpha)`, `ground(ctx, y, c1, c2)`, `hill(ctx, cx, y, w, h, warna)`, `tree(ctx, x, y, s, t)`, `bush(ctx, x, y, s)`, `house(ctx, x, y, s, dinding, atap)`, `city(ctx, dasarY, seed, warna)`, `room(ctx, { floorY, wall, floor, window, winX, winY, winSky, frame })`, `table(ctx, x, y, s)`, `laptop(ctx, x, y, s, layar(ctx, w, h))`, `phone(ctx, x, y, s, rot, layar(ctx, w, h))`, `board(ctx, x, y, w, h, judul, warna)`, `arrow(ctx, x1, y1, x2, y2, progres, warna, tebal, lengkung)`, `bars(ctx, x, y, w, h, nilai[], progres, warna[])`, `label(ctx, teks, x, y, size, bg, fg, skala)`, `icon(ctx, nama, x, y, s, t)` dengan nama `q ex check cross bulb heart coin money clock star zzz fire`.

**Efek**
`burst(ctx, x, y, r, n, warna)`, `flash(ctx, alpha)`, `sparkle(ctx, x, y, r, a)`, `puff(ctx, x, y, r, a)`, `sweat(ctx, x, y, s, a)`, `speedLines(ctx, t, a)`, `motionLines(ctx, x, y, arah, panjang)`.

**Bentuk dasar**
`circle`, `ellipse`, `rrect`, `poly`, `line`, `fs(ctx, isi, tebal, garis)`, `text(ctx, str, x, y, size, isi, garis, tebalGaris, berat, rata)`. Properti khusus video (peta, pesawat, planet, dll.) ditulis sebagai fungsi di `reel.js`. Contoh blok REEL lengkap ada di bagian REEL `assets/template.html` ("Kenapa langit malam gelap?": `stars()`, `galaxy()`, `photon()`, `nightScene()`, `studio()`).

## Daftar cek sebelum menyerahkan

- [ ] Naskah 80 sampai 155 kata (30 sampai 60 detik), durasi berbeda dari video sebelumnya. Ada hook, CTA subscribe tepat setelah hook, CTA love, dan pertanyaan + CTA komentar di kalimat terakhir.
- [ ] Narasi untuk pengguna bertag [ ] (hanya tag nada bicara) dalam satu blok kode; `script` = narasi tanpa tag, sama persis dengan MP3.
- [ ] `REEL.mood` satu entri per kalimat, cocok dengan tag.
- [ ] Karakter di lembar `snap.js` tampil sebagai stickman: topi baseball kuning, hoodie kuning, jogger abu-abu, sneakers putih, wajah putih polos tanpa hidung.
- [ ] Jumlah `scene` ≈ jumlah kalimat. Indeks `s` urut naik, semua `s` < jumlah kalimat, `w` < jumlah kata kalimat itu.
- [ ] Setiap adegan memakai `camFlow` (arah zoom bergantian), menggambar latar penuh dulu, dan punya gerak karakter yang dikunci ke kata.
- [ ] Tidak ada transisi geser; `tr` kosong (zoom), `cut`, atau `flash` saja.
- [ ] Dagu karakter ≤ 1235 di setiap adegan.
- [ ] `sfxVol: .6`, tanpa musik, tanpa watermark atau logo.
- [ ] `snap.js`: status jumlah kalimat benar, tanpa error adegan.
- [ ] MP4 1080×1920 dengan audio, durasi sama dengan suara.

## Masalah umum

- *Layar hitam atau tidak bergerak*: ada error di `reel.js`. `snap.js` menampilkan detik dan pesan error adegan. Paling sering: `s` adegan melebihi jumlah kalimat, atau properti dipanggil sebelum didefinisikan.
- *Teks atau ekspresi tidak sinkron*: kalimat di `script` harus sama persis dengan yang dibaca (tanpa tag), dan harus ada jeda jelas di setiap titik.
- *ElevenLabs membacakan tag*: pengguna memakai model selain Eleven v3. Minta generate ulang dengan Eleven v3.
- *Video di luar 30 sampai 60 detik*: sesuaikan panjang naskah, minta pengguna membuat ulang suaranya, lalu buat ulang video.