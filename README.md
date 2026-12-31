# SWMM5 Mac

Antarmuka macOS (Python + PySide6) untuk mesin hitung resmi EPA SWMM 5.2.4, dengan tampilan yang mengikuti EPA SWMM versi Windows. Ini port independen, bukan rilis resmi EPA dan tidak didukung oleh EPA.

## Memasang

1. Unduh `SWMM5-Mac-arm64.zip` dari halaman **Releases** dan buka zip-nya.
2. Pindahkan `SWMM5 Mac.app` ke folder Applications, lalu buka.

Aplikasi ini untuk Mac Apple Silicon dengan macOS 14.4 atau lebih baru. Sejauh ini baru diuji di macOS 27. Aplikasinya belum disahkan (notarized) oleh Apple, jadi macOS akan menolak saat pertama kali dibuka. Izinkan lewat **System Settings > Privacy & Security > Open Anyway**.

## Menjalankan dari sumber

    python3 -m venv venv
    venv/bin/pip install -r requirements.txt
    venv/bin/python main.py

## Isi

- `swmmgui/`: kode antarmuka
- `engine/`: sumber mesin C EPA SWMM 5.2.4 dan `build.sh`
- `tests/`: uji otomatis
- `build_app/build.sh [python]`: membuat ulang aplikasi

## Keterbatasan

- Salinan gambar format EMF tidak tersedia; gunakan PDF atau PNG.
- Isi Help lebih ringkas daripada versi Windows.
- Belum diuji dengan printer fisik, dan belum dibandingkan berdampingan dengan EPA SWMM di Windows.

## Lisensi

- **Kode antarmuka macOS** (kode Python di `swmmgui/`, `tests/`, `tools/`, dan `build_app/`): lisensi MIT, lihat [LICENSE](LICENSE).
- **Bagian yang berasal dari EPA SWMM 5.2.4** (mesin hitung di `engine/src/` dan `swmmgui/bin/`, serta tata letak formulir, teks, ikon, dan gambar di `swmmgui/res/`): karya U.S. EPA yang berstatus domain publik. Lisensi MIT di atas tidak mengklaim hak cipta atas bagian ini.
- **Aplikasi jadi** juga memuat Qt/PySide6 (LGPLv3) dan Python (PSF License).
