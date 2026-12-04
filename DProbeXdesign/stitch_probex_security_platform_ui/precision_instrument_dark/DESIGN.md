---
name: Precision Instrument Dark
colors:
  surface: '#131411'
  surface-dim: '#131411'
  surface-bright: '#393936'
  surface-container-lowest: '#0e0f0c'
  surface-container-low: '#1b1c19'
  surface-container: '#1f201d'
  surface-container-high: '#2a2a27'
  surface-container-highest: '#343531'
  on-surface: '#e4e2dd'
  on-surface-variant: '#c5c9ae'
  inverse-surface: '#e4e2dd'
  inverse-on-surface: '#30312d'
  outline: '#8f937a'
  outline-variant: '#454934'
  surface-tint: '#afd505'
  primary: '#fdffe8'
  on-primary: '#293500'
  primary-container: '#c8f031'
  on-primary-container: '#566b00'
  inverse-primary: '#526600'
  secondary: '#ffb3b0'
  on-secondary: '#68000f'
  secondary-container: '#92011a'
  on-secondary-container: '#ff9996'
  tertiary: '#fffcff'
  on-tertiary: '#432c00'
  tertiary-container: '#ffdba7'
  on-tertiary-container: '#855b00'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#caf233'
  primary-fixed-dim: '#afd505'
  on-primary-fixed: '#171e00'
  on-primary-fixed-variant: '#3d4c00'
  secondary-fixed: '#ffdad8'
  secondary-fixed-dim: '#ffb3b0'
  on-secondary-fixed: '#410006'
  on-secondary-fixed-variant: '#92011a'
  tertiary-fixed: '#ffdeae'
  tertiary-fixed-dim: '#ffba3e'
  on-tertiary-fixed: '#281900'
  on-tertiary-fixed-variant: '#604100'
  background: '#131411'
  on-background: '#e4e2dd'
  surface-variant: '#343531'
typography:
  headline-xl:
    fontFamily: Geist
    fontSize: 36px
    fontWeight: '600'
    lineHeight: 44px
    letterSpacing: -0.03em
  headline-xl-mobile:
    fontFamily: Geist
    fontSize: 28px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Geist
    fontSize: 18px
    fontWeight: '500'
    lineHeight: 24px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Geist
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22px
    letterSpacing: 0em
  body-md:
    fontFamily: Geist
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: 0em
  body-sm:
    fontFamily: Geist
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 18px
    letterSpacing: 0.01em
  mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: -0.01em
  mono-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 18px
    letterSpacing: 0em
  mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '400'
    lineHeight: 16px
    letterSpacing: 0.02em
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.08em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-desktop: 1.5rem
  margin: 1rem
  margin-desktop: 2rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

Sistem desain ini dirancang sebagai instrumen teknis tingkat tinggi (technical precision instrument) yang ditujukan khusus bagi security engineers, penetration testers, dan web developers. Antarmuka mengutamakan densitas data, kecepatan persepsi, dan ketepatan diagnosa tanpa dekorasi visual yang tidak fungsional.

### Karakteristik Visual
- **Gaya Desain**: *Technical / Functional Brutalism* yang terukur. Mengandalkan kontras mikro, hairline borders, dan tipografi monospaced untuk menonjolkan bobot data eksploitasi dan telemetri keamanan.
- **Tone & Mood**: Otoritatif, tenang, tajam, dan tidak kompromistis. Lingkungan kerja didominasi oleh palet warm near-black yang mengurangi kelelahan visual selama investigasi mendalam berjam-jam.
- **Tanpa Distraksi**: Dilarang keras menggunakan glassmorphism berlebihan, efek neon blur tak terarah, drop shadow tebal, gradien hiasan, maupun emoji kasual. Semua elemen visual merepresentasikan status instrumen, parameter request/response, atau level kerentanan aktual.

## Colors

Palet warna dibangun di atas fondasi warm near-black dengan aksen fungsional tinggi. Warna aksen Acid Lime hanya diaktifkan secara selektif untuk mengarahkan atensi pengguna pada target penyerangan, proses pemindaian aktif, atau aksi konfirmasi primer.

### Palet Dasar & Permukaan
- **Canvas Base (`#0E0F0C`)**: Latar belakang utama aplikasi; menghadirkan saturasi hangat yang sangat rendah untuk menghindari efek kontras ekstrem dari pure black.
- **Surface Default (`#161814`)**: Permukaan kartu, panel navigasi samping, dan wrapper instrumen.
- **Surface Subtle / Highlight (`#1C1F19`)**: Baris tabel saat *hover*, header konsol, atau state aktif sekunder.
- **Hairline Border (`#2A2C26`)**: Pembatas modular berkontras rendah (1px solid) untuk mempertahankan struktur arsitektural.

### Tipografi & Kontras Teks
- **Text Primary (`#F2F4EE`)**: Nilai kerentanan, judul temuan, endpoint aktif, dan command input.
- **Text Secondary (`#8B919A`)**: Label metadata, timestamp, status code HTTP, dan instruksi penjelas.
- **Text Muted (`#585D54`)**: Indikator nonaktif, pemisah breadcrumb, dan border pembantu reticle.

### Sinyal & Keparahan Kerentanan (Severity Tokens)
- **Primary / Live Accent (`#C8F031` - Acid Lime)**: Indikator pemindaian berjalan (*live pulse*), tombol eksekusi utama, serta status tautan aktif.
- **Critical & High Severity (`#E5484D`)**: Kerentanan kritis (RCE, SQLi, SSRF) yang memerlukan penanganan darurat.
- **Medium Severity (`#E8A317`)**: Potensi kebocoran informasi atau konfigurasi keliru (XSS, CORS misconfiguration).
- **Low / Informational (`#8B919A`)**: Metadata server, header tidak aman minor, atau respons statis.

## Typography

Sistem tipografi membagi beban antara **Geist** untuk antarmuka hierarkis dan **JetBrains Mono** untuk representasi telemetri teknis (payloads, cURL commands, log stream, header HTTP, dan parameter injection).

### Aturan Penerapan
- **Geist**: Digunakan pada struktur navigasi, nama target, judul vulnerability report, modal konfirmasi, dan ringkasan eksekutif. Menggunakan tight tracking (`-0.02em` hingga `-0.03em`) pada ukuran headline untuk menjaga kekompakan visual instrumen.
- **JetBrains Mono**: Diterapkan secara ketat pada baris log, IP address, CIDR block, raw HTTP requests/responses, token, hashing, nilai CVSS, dan metrik latency.
- **Label Kategori Teknis (`label-caps`)**: Ditulis dalam format uppercase dengan tracking longgar (`0.08em`) untuk menandai kategori inspeksi, misal: `[TARGET]`, `[PAYLOAD]`, `[SEV:HIGH]`.

## Layout & Spacing

Sistem tata letak dirancang berbasis grid modular terikat pada kelipatan 8px (dengan sub-grid 4px untuk perataan token mikro). Kerapatan komponen dimaksimalkan agar pengguna dapat menganalisis puluhan temuan tanpa scrolling berlebihan.

### Struktur Grid & Adaptabilitas
- **Desktop (>= 1280px)**: Menggunakan sistem grid modular multi-panel (split view) 12-kolom dengan gutter `1.5rem` (`24px`). Panel sebelah kiri menampilkan tree-view dari attack surface (250px - 320px fixed/resizable), panel tengah memuat target findings list, dan panel kanan menampilkan detail payload serta raw request inspector.
- **Tablet (768px - 1279px)**: Beralih ke grid 8-kolom; panel inspector berubah menjadi overlay samping (sliding drawer) dengan margin kanvas `1.5rem`.
- **Mobile (< 768px)**: Tampilan stack 4-kolom fluida dengan margin `1rem`. Tampilan data tabular beralih menjadi kartu inspeksi ringkas vertikal.

### Ritme Jarak
- Gunakan `space-xs` (4px) untuk jarak antara icon status dan teks parameter.
- Gunakan `space-sm` (8px) untuk padding internal cell tabel, badge status, dan group filter.
- Gunakan `space-md` (12px) dan `space-lg` (16px) untuk jarak vertikal antar kartu modul dan field form.

## Elevation & Depth

Visual hierarchy pada sistem desain ini tidak menggunakan bayangan difus (drop shadows) multi-warna konvensional. Kedalaman dicapai sepenuhnya melalui **Tonal Layering** dan **Crisp Hairline Borders**.

### Arsitektur Lapisan (Z-Index & Surface Stacking)
1. **Base Surface (`#0E0F0C`)**: Lapisan paling bawah; menampung kanvas kerja utama dan grid background subtle.
2. **Structural Container (`#161814`)**: Kontainer modul, panel list, dan konsol terminal. Diberikan garis tepi tegas `1px solid #2A2C26`.
3. **Elevated Surface (`#1C1F19`)**: Flyout menu, modal dialog eksekusi, tooltip payload, dan baris yang dipilih (*selected row*).
4. **Active Focus Highlight**: Elemen interaktif yang aktif ditandai dengan garis tepi aksen tipis (`1px solid #C8F031`) tanpa shadow blur, mempertahankan presisi grafis.

### Motif Crosshair / Reticle
- Untuk memperkuat nuansa instrumen penargetan, sambungan sudut pada kartu modular utama dapat dilengkapi aksen crosshair tipis `+` di pojok kanan/kiri atas menggunakan warna teks muted (`#585D54`).

## Shapes

Sistem menggunakan tingkat kebulatan soft-to-sharp (`roundedness: 1`), di mana radius standar adalah **4px** (`0.25rem`) hingga maksimal **6px** pada kontainer panel utama.

### Panduan Radius
- **4px (`rounded`)**: Digunakan secara seragam untuk buttons, text inputs, code snippet wrappers, data cells, dan badge tags.
- **6px - 8px (`rounded-lg`)**: Digunakan secara eksklusif untuk modal dialog utama dan master canvas shell.
- **Strict 0px**: Baris tabel data log, splitter panel vertikal/horizontal, dan tabs line indikator.
- **Pill Shape (Full Rounded)**: Tidak digunakan sama sekali untuk tombol maupun tag, guna menghindari kesan estetika kasual.

## Components

### 1. Tombol (Buttons)
- **Primary Action (Scan / Execute)**: Latar belakang Acid Lime (`#C8F031`), teks warna `#0E0F0C` (font JetBrains Mono, weight 600, uppercase). Hover: background `#D8F55C`. Border: none. Radius: 4px.
- **Secondary / Action Panel**: Latar belakang `#161814`, teks `#F2F4EE`, hairline border `1px solid #2A2C26`. Hover: background `#1C1F19`, border `#8B919A`.
- **Destructive (Abort / Purge)**: Latar belakang transparan, teks `#E5484D`, border `1px solid rgba(229, 72, 77, 0.4)`. Hover: background `rgba(229, 72, 77, 0.1)`.

### 2. Badge & Severity Chips
- Disajikan dengan padding kompak (`2px 6px`), font `JetBrains Mono` 11px uppercase.
- **Critical / High**: Background `rgba(229, 72, 77, 0.12)`, border `1px solid #E5484D`, teks `#E5484D`.
- **Medium**: Background `rgba(232, 163, 23, 0.12)`, border `1px solid #E8A317`, teks `#E8A317`.
- **Low / Info**: Background `rgba(139, 145, 154, 0.1)`, border `1px solid #585D54`, teks `#8B919A`.
- **Live Indicator**: Badge khusus dengan dot pulsing Acid Lime (`#C8F031`) berukuran 6px di sisi kiri teks "SCANNING".

### 3. Input & Parameter Fields
- Latar belakang `#0E0F0C`, border `1px solid #2A2C26`, tinggi statis 36px, teks `#F2F4EE` (Geist atau JetBrains Mono sesuai konteks input data).
- **Focus State**: Border transisi ke `1px solid #C8F031` seketika tanpa glow halo (no outline offset ring).
- **Prefix / Target Indicator**: Kolom URL target dilengkapi prefix protokol monospaced (misal: `https://`) berwarna `#585D54`.

### 4. Checkbox & Radio Buttons
- Dimensi 14px x 14px kotak presisi. Latar belakang `#161814` dengan hairline border `#2A2C26`.
- State tercentang: Latar `#C8F031`, icon centang tajam warna `#0E0F0C`.

### 5. Tabel Kerentanan & Data Stream
- Header tabel: Latar `#161814`, border bawah `1px solid #2A2C26`, teks `#8B919A` menggunakan format `label-caps`.
- Baris tabel: Tinggi minimum 38px, sel diisi font `body-md` atau `mono-md`. Garis pemisah horizontal `1px solid #1C1F19`.
- Baris saat hover: Latar `#1C1F19`.

### 6. Code & Raw Packet Inspector (Komponen Tambahan)
- Area khusus payload inspection dengan nomor baris otomatis di sisi kiri.
- Header inspector menampilkan aksi: *Copy cURL*, *Re-send Request*, dan *Raw View Toggle*. Teks kode menggunakan `JetBrains Mono` 12px dengan kontras tinggi terhadap latar `#0E0F0C`.