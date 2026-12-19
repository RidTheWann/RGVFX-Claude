# RGVFX — Rancangan VFX Prompt Enhancer (premium)

Tanggal: 2026-12-19 · Status: keputusan user sudah masuk, menunggu persetujuan akhir
Sumber riset: `docs/research/` (4 file, ~29 ribu kata, bersumber)

---

## 1. Maksud & alasan

RGVFX adalah **plugin Claude Code** (didistribusikan lewat marketplace plugin; repo ini sekaligus marketplace-nya) yang membantu user **membuat efek VFX game**. User menulis permintaan pendek dan kabur ("tebasan pedang api", "aura heal"), lalu skill:

1. **Meng-enhance** permintaan itu menjadi spesifikasi VFX setara buatan artis VFX senior, sehingga hasil akhirnya **lebih maksimal dari yang user tulis**, tanpa menggeser maksud user.
2. **Membangun** efeknya lewat MCP di aplikasi milik user: **Blender** (simulasi, mesh, flipbook), **After Effects** (efek 2D stylized, glow, perakitan sprite sheet), dan **Roblox Studio** (rig ParticleEmitter/Beam/Trail + modul playback).

Prasyarat user: Claude Code berjalan **di mesin yang sama** dengan Blender, After Effects, dan Roblox Studio, ketiganya tersambung via MCP. Serah-terima file antar-app lewat folder lokal bergantung pada hal ini; claude.ai versi web bukan target. Roblox (MCP bawaan Studio) dan Blender sudah matang; MCP After Effects masih komunitas dan belum sempurna, jadi skill harus menutup kekurangannya.

Desain enhancer meniru prinsip `enhance_prompt` ForgeGUI yang sudah dibedah — **edit minimal, deteksi niat → cabang, isi terpisah dari gaya, tambalan untuk kegagalan yang diketahui** — lalu dinaikkan kelasnya dengan pengetahuan VFX profesional (Riot/realtimevfx/VFX Apprentice/dokumen Roblox).

## 2. Tujuan, non-tujuan, anti-tujuan

**Tujuan**
- Dari 1 kalimat user, hasilkan spesifikasi lengkap: cabang efek, fase, susunan layer, timing (frame @30fps), palet, bentuk, tier intensitas, budget performa, rute produksi per layer, dan tambalan.
- Hasil terasa "premium": hierarki jelas, timing tajam, terbaca di gameplay — bukan sekadar menumpuk layer.
- Transparan: setiap nilai yang **ditebak** skill ditandai, sehingga user bisa mengoreksi satu baris tanpa mengulang semuanya.
- Konsisten antar-efek dalam satu game (profil gaya proyek yang dipakai ulang).
- Tetap berguna walau salah satu MCP tidak tersambung (fallback ke skrip yang dijalankan user).

**Non-tujuan (v1)**
- Unity/Unreal (hanya catatan; target v1 = Roblox).
- Integrasi ke gameplay: replikasi client/server, menempel ke karakter/Tool, dipicu kode combat, membaca hitbox asli. v1 hanya membuat rig + `play()` untuk pratinjau dan dipakai developer di kodenya sendiri.
- Build otomatis untuk cabang/tier di luar cakupan v1 (lihat §6): enhancer tetap menghasilkan brief + spec lengkap untuk semuanya.
- Generate karakter/model 3D umum, musik, SFX.
- Menjalankan After Effects di cloud / container (AE hanya Windows/macOS, di mesin user).

**Anti-tujuan (gagal walau "jalan")**
- Enhancer mengubah maksud user (minta api → keluar es; minta simpel → jadi ledakan sinematik).
- Efek terlalu panjang, terlalu ramai, atau tidak terbaca ("kalau terasa panjang, berarti terlalu panjang").
- Menjanjikan hal yang Roblox tidak bisa (mis. distorsi/refraksi sungguhan).
- Upload aset ke Roblox, mengaktifkan eksekusi skrip, atau render panjang **tanpa konfirmasi user**.

## 3. Batasan (dari riset, sudah diverifikasi)

- **Roblox**: flipbook ≤30 fps, layout Grid2x2/4x4/8x8/Custom, tekstur praktis ≤1024², ukuran tekstur harus kelipatan pas grid, Lifetime ≤20 s, Rate ≤400/s desktop & ≤100/s mobile, Number/ColorSequence ≤20 keypoint, `LightEmission=1` = additive, `LightInfluence` default 0 via `Instance.new`, skrip butuh **image ID bukan decal ID**, flipbook dimatikan di perangkat low-memory, tidak ada distorsi sungguhan.
- **Blender**: target minimum 5.2 LTS, terbaru 5.3. API 5.x berubah (`scene.node_tree` dihapus, `compositing_node_group`, GN modifier `mod.properties`, `media_type` sebelum `file_format`) — sudah dicek di Blender 5.3.1. Untuk tekstur game render dengan view transform **Standard**, bukan AgX. MCP timeout 180 s (komunitas) / 300 s (Lab) → render panjang harus di Blender background.
- **After Effects**: otomasi via ExtendScript (ES3); efek dipanggil via **matchName** (tahan locale); format output tidak bisa diset penuh via skrip → butuh template output module (PNG RGBA Straight); tidak ada MCP resmi Adobe.
- **MCP**: tidak ada transfer file antar-MCP → semua serah-terima lewat folder lokal bersama. Ketiga MCP = eksekusi kode bebas → wajib titik konfirmasi.

## 4. Pendekatan yang dipertimbangkan

| | Pendekatan | Untung | Rugi |
|---|---|---|---|
| **A** | Satu skill besar (enhance + build) | Sederhana, satu pintu | SKILL.md gemuk; user tanpa MCP lengkap tidak bisa pakai sebagian; pemicu (trigger) kabur |
| **B** ⭐ | **Satu plugin, dua skill**: `vfx-enhance` (berdiri sendiri) + `vfx-build` (butuh MCP), berbagi folder referensi | Enhancer bisa dipakai siapa saja (bahkan hanya untuk brief); build terpisah dan bisa dites per-app; progressive disclosure rapi | Dua deskripsi skill harus dijaga agar tidak tumpang tindih |
| C | Enhancer sebagai layanan/LLM eksternal (seperti ForgeGUI) | Mirip ForgeGUI | Butuh hosting & biaya API; tidak perlu karena skill sudah berjalan di dalam Claude |

**Dipilih user: B.**

## 5. Desain enhancer (`vfx-enhance`)

### 5.1 Pipeline 6 tahap (satu kali jalan di dalam Claude)

ForgeGUI mengklaim "3-pass" tapi sebenarnya 1 call. RGVFX benar-benar menjalankan tahapan berikut secara berurutan dan tahap terakhir adalah pemeriksaan nyata.

| # | Tahap | Isi | Padanan ForgeGUI |
|---|---|---|---|
| 0 | **Kunci kata user** | Ambil kata benda & sifat user apa adanya ("pedang", "api", "gagang emas") → *locked terms*, tidak boleh hilang/berganti makna. Terima input bahasa apa pun. | Edit minimal |
| 1 | **Klasifikasi** | Cabang (12: slash, projectile, AoE, aura, explosion, beam, summon/portal, heal/pickup, ambience, UI/screen, hit-spark, death/dissolve), peran gameplay (telegraph/payoff/state/feedback/ambience), elemen, tier T1–T5, gaya, loop vs one-shot. | Deteksi teks / mode icon-thumbnail |
| 2 | **Ekspansi** | Fase (telegraph → anticipation → impact → sustain → dissipation), anatomi layer sesuai cabang+tier, timing dalam frame @30fps, palet gradien elemen, bahasa bentuk, karakter gerak, variasi 3-3-3. | Penambahan material/detail |
| 3 | **Rute produksi** | Per layer: `roblox_native` (partikel + tekstur dasar), `blender_flipbook`, `blender_mesh`, `ae_flipbook`, `ae_texture`. Disesuaikan dengan MCP yang tersambung. | Routing `type` |
| 4 | **Tambalan** | Tambalan universal + per-cabang + per-platform Roblox + per-tool (Blender/AE). Diambil dari ~70 failure mode hasil riset. | `no text` + aturan per mode |
| 5 | **Swa-periksa** | Rubrik wajib lolos: satu primary saja; impact ≤25% umur; durasi dalam rentang cabang; budget dalam tier; hitbox = visual; tidak ada janji distorsi; setiap tebakan ditandai; kata terkunci masih ada. Gagal → perbaiki sebelum ditampilkan. | (diklaim ForgeGUI, tidak nyata) |

### 5.2 Aturan inti (prinsip "premium")

1. **Maksud user menang.** Kata terkunci tidak boleh hilang; elemen/cabang yang disebut user tidak boleh diganti. Kalau user menyebut angka (durasi, warna, ukuran), angka itu dipakai.
2. **Tambah hanya yang hilang**, dan tandai setiap tambahan sebagai *default* beserta alasannya.
3. **Keterbacaan di atas tontonan.** Perhatian efek sebanding dengan pentingnya; satu primary, sisanya secondary yang lebih redup/blur/transparan.
4. **Premium = timing dulu, baru layer.** Urutan peningkatan: pertajam timing → gerak sekunder → grounding (decal, debris, light) → flipbook custom → reaksi layar/kamera (T4+) → struktur multi-tahap (T5).
5. **Isi terpisah dari gaya.** Gaya berasal dari *profil gaya proyek* (lihat 5.5), bukan dikarang per efek.
6. **Batas platform adalah hukum**, bukan saran (tabel §3).
7. **Paling banyak satu pertanyaan**, dan hanya jika jawabannya mengubah cabang atau untuk tier T4+. Selain itu jalan dengan default.

### 5.3 Tier intensitas (pengungkit "premium")

| Tier | Contoh | Layer | Tambahan | Budget Roblox |
|---|---|---|---|---|
| T1 Common | serangan dasar | 2–3 | – | ≤3 emitter, ≤40 partikel hidup |
| T2 Uncommon | skill standar | 4–5 | glow, spark ber-drag, asap, gradien | ≤5, ≤80 |
| T3 Rare (**default**) | skill khas | 6–8 | shockwave, decal, light flash, flipbook, timing bertahap 2–3 f | ≤8 + 1 light, ≤150 |
| T4 Epic | ultimate, boss | 9–14 | fase charge, debris mesh, gerak sekunder, sub-burst, layar | ≤12 + 2 light, ≤250, fallback mobile |
| T5 Legendary | finisher sinematik | 15–20+ | intro→klimaks→outro, flipbook dari sim Blender, reaksi lingkungan, koreografi kamera | LOD eksplisit |

Kata kunci → tier: "simple/basic" → T1–T2; tanpa keterangan → T3; "ultimate/boss/epic" → T4; "legendary/cinematic/finisher" → T5.

### 5.4 Output enhancer

Dua bentuk sekaligus:

**(a) VFX Brief** — kartu ringkas untuk manusia, dalam **bahasa user**:
- satu kalimat tujuan; cabang · tier · durasi · loop/one-shot
- garis waktu fase (frame)
- tabel layer (peran, blend, sumber produksi, warna)
- palet, bentuk, catatan keterbacaan
- daftar tambalan yang dipasang
- **"Yang saya tebak"**: daftar default + alasan, siap dikoreksi

**(b) `spec.json`** — kontrak mesin untuk tahap build (bahasa Inggris, skema tetap):
```
id, purpose, branch, sub_phases, gameplay{role, hitbox, importance{caster,ally,enemy}},
look{element, style, shape_language, palette{core,mid,edge,smoke}, value_structure},
tier, timing{fps:30, total_s, phases[{name,start_f,end_f}], easing},
camera{distance, screen_fx}, budget{devices, max_emitters, max_alive, textures},
layers[{id, role, phase, start_f, dur_f, blend, source, texture{grid,frames,loop,bg}, roblox{class, props}}],
patches[], assumptions[{field, value, reason}], locked_terms[], acceptance[]
```

### 5.5 Profil gaya proyek (padanan `style_brief` ForgeGUI)

File `RGVFX/style.json` di folder proyek user: gaya (toon/anime/semi-real/pixel), palet faksi/tim, aturan bentuk, kepadatan noise, ketebalan outline, referensi. Dibuat sekali (ditanyakan saat efek pertama atau di-infer lalu dikonfirmasi), lalu **dipakai ulang di semua efek** → efek-efek dalam satu game terasa satu keluarga. Gaya profil boleh dikalahkan oleh kata user yang eksplisit.

### 5.6 Contoh (ilustrasi target kualitas)

Input: `tebasan pedang api`

- Cabang: **slash** · peran: payoff · elemen: fire · tier: **T3** (default) · one-shot · total **0.55 s** (17 f @30fps)
- Fase: anticipation f0–2 (kilau kecil di bilah) → arc f3–8 (tepi depan paling terang) → hit-spark f4–6 (sinkron frame damage) → dissipation f8–17 (bara naik, asap tipis)
- Layer: arc core (additive, flipbook Blender 4×4) · arc body/soft (additive) · ekor memudar · hit-spark star (1–3 f) · spark ber-drag (VelocityParallel) · bara melayang · asap tipis gelap (alpha, latar kontras) · light flash (PointLight 0.15 s) · micro shake
- Palet: `#FFF7D6 → #FFC23A → #FF6A13 → #B3200A`, asap `#2B2220`
- Tambalan: arc mengikuti jalur ayunan & hitbox; impact ≤25% umur; jangan putih 100% di body; tekstur grayscale diwarnai ColorSequence; render di latar hitam untuk additive; flipbook 1024², ≤30 fps; fallback 1 frame untuk mobile
- Yang saya tebak: tier T3, ukuran arc 5 stud, gaya toon, kamera orang-ketiga — koreksi kapan saja

## 6. Desain build (`vfx-build`) — ringkas

**Cakupan build v1 (dipilih user):** cabang **slash, projectile, AoE, aura, hit-spark** pada tier **T1–T3**. Cabang lain dan tier T4–T5 berhenti di brief + `spec.json` (skill menyatakannya dengan jelas dan menawarkan membangun bagian yang masuk cakupan).

**Hasil di Roblox (dipilih user):** rig di `ReplicatedStorage/RGVFX/<Efek>` + ModuleScript `play(template, cframe, parent)` untuk pratinjau di Studio dan dipanggil developer dari kodenya sendiri. Hitbox dan frame damage di spec menjadi **panduan ukuran/timing** untuk developer, bukan disambungkan otomatis.

- **Deteksi MCP** berdasarkan nama tool (Roblox: `execute_luau`; Blender: `execute_blender_code`; AE: `run_jsx` / `ae_do` / `execute-script`), termasuk mencari tool yang tertunda (deferred) sebelum menyimpulkan tidak ada.
- **Kontrak kemampuan**: C1 eksekusi kode, C2 baca state, C3 lihat hasil (screenshot/render frame), C4 render panjang di background, C5 impor frame, C6 upload tekstur, C7 simpan. Minimum per app: C1 + C3.
- **Urutan**: Blender (sim/mesh → render PNG/EXR → flipbook) → AE (komposit, glow, sheet comp → PNG RGBA Straight) → Roblox (upload setelah konfirmasi → `execute_luau` membangun rig di `ReplicatedStorage/RGVFX/<Efek>` + modul `play()` → `screen_capture` untuk verifikasi).
- **Skrip berpotongan & idempoten**: satu urusan per potongan, cari-atau-buat dengan tag `RGVFX_<id>_<role>`, input eksplisit di atas, kembalikan payload verifikasi, baca balik state, cek visual di frame kunci.
- **Kekurangan MCP AE ditutup** dengan: satu tool "jalankan ExtendScript" + `.jsx` per langkah; probe efek pihak ketiga dan fallback ke efek bawaan; `saveFrameToPng` untuk cek visual; mode serah-terima `.jsx` + laporan JSON bila tak ada tool eksekusi.
- **Folder serah-terima**: `<root>/RGVFX/<efek>/{spec.json, blender/, ae/, roblox/}`.
- **Titik konfirmasi**: sebelum tulis pertama di tiap app (simpan salinan), sebelum upload ke Roblox (permanen), sebelum mengaktifkan eksekusi skrip AE, sebelum render panjang.
- **Fallback per app**: tool khusus → tool eksekusi umum → minta user mengaktifkan → serahkan skrip untuk dijalankan manual.

## 7. Struktur paket

```
.claude-plugin/marketplace.json          # repo ini sebagai marketplace
plugins/rgvfx/
  .claude-plugin/plugin.json
  skills/vfx-enhance/
    SKILL.md                             # pipeline 6 tahap + aturan inti (ramping)
    references/ taxonomy.md  timing.md  elements.md  tiers.md
                patches.md  roblox-limits.md  spec-schema.md  examples.md
  skills/vfx-build/
    SKILL.md                             # deteksi MCP, urutan, konfirmasi, fallback
    references/ mcp-contract.md  blender-recipes.md  ae-recipes.md
                roblox-recipes.md  handoff.md
    scripts/    (potongan bpy, .jsx, modul Luau, pack_sheet)
docs/research/                           # sumber, tidak ikut dikirim
```

SKILL.md dibuat ramping; detail dimuat bertahap dari `references/` sesuai cabang yang terdeteksi.

## 8. Verifikasi

- **Set evaluasi enhancer**: ±20 permintaan (Indonesia + Inggris; kabur → detail; tiap cabang; tiap tier; kasus jebakan seperti "aura api tapi simpel", "tebasan es dengan durasi 2 detik") dinilai dengan rubrik tahap 5 + "kata terkunci utuh" + "tidak menggeser maksud".
- **Resep Blender** dites nyata di container ini (Blender 5.3.1 headless sudah terpasang, Cycles & EEVEE jalan).
- **Resep AE & Roblox** tidak bisa dites di container → dites user di mesin sendiri; skrip wajib mengembalikan laporan verifikasi.

## 9. Diputuskan oleh user vs diserahkan ke builder

**Sudah diputuskan user**: target Roblox; tiga app via MCP; enhancer harus memberi hasil lebih maksimal dari permintaan; paket = plugin Claude Code; Roblox v1 = rig + `play()` saja; cakupan build v1 = slash/projectile/AoE/aura/hit-spark T1–T3; pendekatan B (dua skill).

**Keputusan saya (bisa dikoreksi)**: tier default T3; bahasa brief mengikuti user, spec dalam bahasa Inggris; maksimal satu pertanyaan klarifikasi; gaya default toon/stylized untuk Roblox; profil gaya proyek.

**Diserahkan ke builder**: isi tepat file referensi (dipadatkan dari riset); nama tool persis yang dicocokkan; detail skrip per app; format marketplace.json sesuai dokumentasi plugin Claude Code terbaru.
