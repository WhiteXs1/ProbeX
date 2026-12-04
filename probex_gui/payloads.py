"""ProbeX GUI - Payloads and Wordlists Management.

Actual payload strings are stored in D:/ProbeX/payloads/*.txt files.
This module only loads them from disk — no inline payload strings here.
"""
import os
from typing import List, Dict

_HERE          = os.path.dirname(os.path.abspath(__file__))
WORDLIST_DIR   = os.path.join(_HERE, "..", "payloads")
ROCKYOU_PATH   = os.path.join(_HERE, "..", "rockyou", "rockyou.txt")
PASSWORDS_PATH = os.path.join(_HERE, "..", "passwords.txt")

# File name map: type key -> txt filename
_FILES: Dict[str, str] = {
    "sql":    "sqli_payloads.txt",
    "xss":    "xss_payloads.txt",
    "ssti":   "ssti_payloads.txt",
    "cmd":    "cmd_payloads.txt",
    "html":   "html_payloads.txt",
    "idor":   "idor_payloads.txt",
    "csrf":   "csrf_payloads.txt",
    "lfi":    "lfi_payloads.txt",
    "ssrf":   "ssrf_payloads.txt",
    "xxe":    "xxe_payloads.txt",
    "apache": "apache_payloads.txt",
    "php":    "php_payloads.txt",
}

# Minimal safe fallbacks (no attack strings)
_FALLBACKS: Dict[str, List[str]] = {
    "sql":    ["PAYLOAD_FILE_MISSING"],
    "xss":    ["PAYLOAD_FILE_MISSING"],
    "ssti":   ["PAYLOAD_FILE_MISSING"],
    "cmd":    ["PAYLOAD_FILE_MISSING"],
    "html":   ["PAYLOAD_FILE_MISSING"],
    "idor":   ["1", "2", "3", "admin"],
    "csrf":   ["PAYLOAD_FILE_MISSING"],
    "lfi":    ["PAYLOAD_FILE_MISSING"],
    "ssrf":   ["PAYLOAD_FILE_MISSING"],
    "xxe":    ["PAYLOAD_FILE_MISSING"],
    "apache": ["PAYLOAD_FILE_MISSING"],
    "php":    ["PAYLOAD_FILE_MISSING"],
}


def _load(filename: str, fallback: List[str]) -> List[str]:
    """Load lines from a payload txt file; return fallback if file missing."""
    path = os.path.join(WORDLIST_DIR, filename)
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
            if lines:
                return lines
        except Exception:
            pass
    return fallback


class PayloadManager:
    """Loads all payloads from the payloads/ directory."""

    _cache: Dict[str, List[str]] = {}

    @classmethod
    def _get(cls, key: str) -> List[str]:
        if key not in cls._cache:
            cls._cache[key] = _load(_FILES[key], _FALLBACKS.get(key, []))
        return cls._cache[key]

    @classmethod
    def get_sqli(cls)   -> List[str]: return cls._get("sql")
    @classmethod
    def get_xss(cls)    -> List[str]: return cls._get("xss")
    @classmethod
    def get_ssti(cls)   -> List[str]: return cls._get("ssti")
    @classmethod
    def get_cmd(cls)    -> List[str]: return cls._get("cmd")
    @classmethod
    def get_html(cls)   -> List[str]: return cls._get("html")
    @classmethod
    def get_idor(cls)   -> List[str]: return cls._get("idor")
    @classmethod
    def get_csrf(cls)   -> List[str]: return cls._get("csrf")
    @classmethod
    def get_lfi(cls)    -> List[str]: return cls._get("lfi")
    @classmethod
    def get_ssrf(cls)   -> List[str]: return cls._get("ssrf")
    @classmethod
    def get_xxe(cls)    -> List[str]: return cls._get("xxe")
    @classmethod
    def get_apache(cls) -> List[str]: return cls._get("apache")
    @classmethod
    def get_php(cls)    -> List[str]: return cls._get("php")

    @classmethod
    def get_all_payloads(cls) -> Dict[str, List[str]]:
        return {k: cls._get(k) for k in _FILES}

    @classmethod
    def get_payloads_for_type(cls, inj_type: str) -> List[str]:
        return cls._get(inj_type) if inj_type in _FILES else []

    @classmethod
    def load_custom_wordlist(cls, path: str) -> List[str]:
        """Load an arbitrary wordlist file."""
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return [ln.strip() for ln in f if ln.strip()]
        except Exception:
            return []

    @classmethod
    def load_all_wordlists(cls) -> None:
        """Pre-warm all caches."""
        cls.get_all_payloads()

    # Class-level convenience lists (loaded lazily on first access)
    @classmethod
    def _prop(cls, k):
        return cls._get(k)

    SQLI_PAYLOADS   = []
    XSS_PAYLOADS    = []
    SSTI_PAYLOADS   = []
    CMD_PAYLOADS    = []
    HTML_PAYLOADS   = []
    IDOR_PAYLOADS   = ["1", "2", "3"]
    CSRF_PAYLOADS   = []
    LFI_PAYLOADS    = []
    SSRF_PAYLOADS   = []
    XXE_PAYLOADS    = []
    APACHE_PAYLOADS = []
    PHP_PAYLOADS    = []
