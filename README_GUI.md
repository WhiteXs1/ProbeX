# ProbeX GUI v2.0 — CTF Web Exploitation Platform
**Hackaton Codepolitan TNI — Web Exploitation Track**

## Instalasi

```bash
# 1. Install dependensi Python
pip install -r requirements.txt

# 2. Jalankan GUI
python3 run_gui.py

# (opsional) Cek dependensi dulu
python3 run_gui.py --check
```

## Fitur Halaman

| Halaman | Deskripsi |
|---------|-----------|
| **Pemindai** | Scanner OWASP Top 10 — connect langsung ke `probex.py` core via CLI/API |
| **Injeksi** | Payload injection engine: SQLi, XSS, SSTI, SSRF, LFI, Command Injection |
| **SSH Crack** | Brute force SSH dengan wordlist (rockyou, custom) via paramiko |
| **Analisis AI** | Hasil scan + ringkasan temuan |
| **Monitor** | Apache cache & header poisoning real-time monitor |
| **Pengaturan** | API keys, proxy (Burp Suite / ZAP), header global |

## Koneksi ke Core CLI

Engine GUI otomatis mencari `probex.py` di:
1. `./probex.py`
2. `./extracted_probe/ProbeX/probex.py`

Jika modul Python core tersedia (`probex.core.*`), engine menggunakannya langsung.
Jika tidak, engine memanggil CLI via `subprocess.Popen`.

## Mode CLI (tanpa GUI)

```bash
python3 probex.py scan --target https://target.com --threads 5 --safe
```

## Requirement

- Python 3.10+
- PyQt6 (GUI)
- requests, paramiko, beautifulsoup4

## Legal

**Gunakan hanya pada target yang Anda miliki izin tertulis untuk diuji.**
