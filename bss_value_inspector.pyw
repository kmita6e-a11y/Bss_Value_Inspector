import ast
import base64
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import ctypes
import difflib
import gc
import glob
import hashlib
import io
import json
import math
import os
import queue
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
import winreg
import zlib
from datetime import datetime, timezone
from html.parser import HTMLParser
from tkinter import filedialog, messagebox, ttk

# ═════════════ ВЕРСИЯ И АВТООБНОВЛЕНИЕ ПРОГРАММЫ ═════════════
# При сборке через build_exe.bat настройки GitHub и резервная ссылка Google Диска вшиваются
# в .exe автоматически из update_config.json.
# Для выпуска обновления кода достаточно поднять APP_VERSION и обновить manifest.json (prepare_update.bat).
APP_VERSION = "1.36"
MIN_LAUNCHER_VERSION = "4.1"
GITHUB_REPO = "kmita6e-a11y/Bss_Value_Inspector"
GITHUB_BRANCH = "main"
UPDATE_LINK = "https://drive.google.com/file/d/1EAXxBvvCeUd4qJOpWzRVwhGiSXbuvrTD/view?usp=sharing"
MANIFEST_URL = ""      # Optional direct HTTPS link to manifest.json
APP_UPDATE_CHECK_INTERVAL = 2 * 3600  # Silent app update check every 2 hours
LIVE_PRICES_CHECK_INTERVAL = 20 * 60  # Silent live market price sync every 20 min
# ═════════════════════════════════════════════════════════════

# ───────────── DPI awareness (точные координаты при масштабе 125% / 150%) ─────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

# ───────────── Опциональный быстрый OCR (ленивая загрузка — 0% нагрузки при старте) ─────────────
RAPID_OCR_LIBS = False
try:
    import importlib.util
    if (
        importlib.util.find_spec("mss")
        and importlib.util.find_spec("PIL")
        and importlib.util.find_spec("rapidocr_onnxruntime")
    ):
        RAPID_OCR_LIBS = True
except Exception:
    pass

# ───────────── Константы ─────────────
IS_FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if IS_FROZEN else __file__))
INSTALL_DIR = globals().get("BSS_INSTALL_DIR") or os.path.join(os.path.expanduser("~"), "BSS Value Inspector")
DATA_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "BSS_Value_Inspector",
)
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except Exception:
    DATA_DIR = APP_DIR

CACHE_PATH = os.path.join(DATA_DIR, "values_cache.json")
LIVE_PRICES_PATH = os.path.join(DATA_DIR, "prices_live_cache.json")
SETTINGS_PATH = os.path.join(DATA_DIR, "inspector_settings.json")
INVENTORY_PATH = os.path.join(DATA_DIR, "inventory.json")
ICON_URLS_PATH = os.path.join(DATA_DIR, "icon_urls_cache.json")
ICONS_CACHE_DIR = os.path.join(DATA_DIR, "icons_cache")
ICON_SIGS_PATH = os.path.join(DATA_DIR, "icon_signatures.json")
ICON_BANK_V2_PATH = os.path.join(DATA_DIR, "icon_bank_v2.zlib")

BEEQUIP_ICON_KEYS = frozenset({
    "autumnsunhat", "bandage", "bangsnap", "beadlizard", "beesmastop",
    "beesmastreehat", "beret", "bottlecap", "bubblelight", "camobandana",
    "camphorlipbalm", "candyring", "charmbracelet", "demontalisman",
    "electriccandle", "elfcap", "festivewreath", "icicles", "kazoo", "lei",
    "lumpofcoal", "paperangel", "paperclip", "peppermintantennas", "pinecone",
    "pinkeraser", "pinkshades", "poinsettia", "reindeerantlers", "roseheadband",
    "singlemitten", "smileysticker", "snowglobe", "snowtiara", "sweatband",
    "thimble", "thumbtack", "toydrum", "toyhorn", "warmscarf", "whistle",
})

EXTRA_REPO_ICON_KEYS = frozenset({
    "hextrimhiveskin", "blackcrownedhiveskin",
})

BUILTIN_EXTRA_ITEMS = [
    {
        "key": "hextrimhiveskin",
        "name": "Hex Trim Hive Skin",
        "type": "sticker",
        "category": "Скины ульев",
        "price_raw": "18-20",
        "price_disp": "18-20",
        "price_pretty": "18–20 signs",
        "low": 18.0,
        "high": 20.0,
        "demand": "High",
        "is_per_sign": False,
        "aliases": ["Hex Trim", "Hex Trim Hive", "Hex Trim Hive Skin"],
    },
    {
        "key": "blackcrownedhiveskin",
        "name": "Black Crowned Hive Skin",
        "type": "sticker",
        "category": "Скины ульев",
        "price_raw": "TBD",
        "price_disp": "TBD",
        "price_pretty": "TBD",
        "low": None,
        "high": None,
        "demand": "—",
        "is_per_sign": False,
        "aliases": ["Black Crowned", "Black Crowned Hive", "Black Crowned Hive Skin"],
    },
]

BEESMAS_QUEST_KEYS = frozenset({
    "droopystubbornbee", "wobblylookerbee", "honeybeebear", "walkingsticknymph",
    "flyingninjabee", "flyingbravebee", "flyingradbee", "pinkcupcake",
    "barcodesticker", "petalwand", "waxingmooncrescent", "simplesun",
    "diamondcluster", "wallcrack", "lightning", "window",
    "shruggingheart", "pinkchair", "trafficlight", "rosefieldstamp",
    "bamboofieldstamp", "blackdiamond", "cyanhiltedsword",
    "comfortingnectaricon", "invigoratingnectaricon", "motivatingnectaricon",
    "refreshingnectaricon", "satisfyingnectaricon",
    "obliqueleaf", "hastateleaf", "lanceoteleaf", "cordateleaf",
    "cunateleaf", "lyrateleaf", "reniformleaf", "rhomboidleaf",
    "spatulateleaf", "ellipticleaf", "hextrimhiveskin", "wavyfestivehiveskin",
})

WAX_ICONS_B64 = {
    "soft": "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAGJUlEQVR42o1VWW9dVxX+9nDme8+5o6dcp57iIXFok4ZWbmzSqiWtS4hUHopAqJWqMlaKhBAP9ImH/gCExBMCCalvVEhQCSrRRkmK0kAhxUOi1I5n17V9c4dzp3PPtDcP16lSSFDX49LW+vb6vm+txXCfIIRgYmzslw8NDP5Z1/XVarUyrygKYYwRQgiklPiiwR+QJ9l89hvnnn8Kf3z7vV+omv40gfgyY0Ct1vyXEFiSUrxfLO6/H4ah+MIAd38nJUApEbOzU3jv4hVbU5yXf/Ljb2FoeBJLy+tHr31wTXzwj0WaSqevrK2uPO15XvQgAHa/pGWZXNWM1y1TM85//SlMneqPv3buUTg65NhYIX7muXPx+HDem5+7eSSMaa5Wq/1FCPH/ARhjcJxUXzKZPJ/N5X/f3d1V6M6mxcz0w9S2OV2/9SHZ318iO1s3qWXqbOz4KfXkZLoxd2P7dKlUf6fZbGwTQh5MUX+h/9XBgcO/PnniWDBxdER95Hgf2vVF2mreAqNdEFJCUzUEfoBWq45028PI5BCdemwCly9/qN1L8f8AWJalp1L2r1770XfE+RdejBhr0I/+9hu+tTaP/sHjMJwkYhYj9CVURUcmXYAUIQhCaigcjHEbwH3dRTvqItHVnVPPPHkaCvNMr1bixf0dcEVF+c429ncWoRspZLI9GD4yCTPhQCIBrud1zQBs2/7DkdHRn6mqyu6rgaGbVi6X+ens2SmZzmaJygyYVgKt5h1wVcP4w8/hyMRZpNI2FEZAeA6M60DoIpeRSCVE0GzJZxutaNV1q3P3asEBQNP0kUzagp3wA8RtXYKh99BhdGVmQSgDswYh4xAiCoA4RuzvQlIKKltImCrOzY7TwJf498LWIwB+dy9VHADCKFLGRvvh2FSEjU1QSiCEBwqCOI4g6itgjIOICJIAEHUgBiRhsO00rs/N49pH2xAQHz/ARQRSEEACkC1IARAQgDDIOITb2AVjGlRVh6knISQFpxSxEFAUIorFWF1ZLQu3Wnzzv93EAMAyTUXE5ML0E+My35NhcRR3ACBBKYWiaJBSIAg8KFyDlBJ7+9uo1kpQFEoUTRfvXp6jgY+i5zX/Hsfx50WO46hqO/Zrj518KNmTY8JvB0TTTHRaImBMhaaa4EzF2sYt7O1vIPTbSKezUNUkurpzJJWwotur+89z1ThUrZTfvtsB7cxBsocxngv8kqhUtmmnMDoABJAQECIG5xpEHMKxbRQKQ0g5eWiqDioIXvz2M/znr3+z0dOVfjWbzR/73BzYtnNhZuZRzDz5bJRKj8CyHEgpcFAdkASMcZTLn6LZqEPXEhASEEIevANCt47pJ47y0eE+EMKGPgMwLdPs7c5+/4c/eAVW5ktcNw91CgO46zZKBVx3D5tby9B0E0xRD7oTHVcRgBKKsF1X+3s1ZDLObx3HcQCA64Y5NToxkBoc6AsQNtWO/yQIpQjCNu7c2YEftFCvVmHoSfQfHgbjHApXQCiFAECkBFNVrK8s0WNjRDx+8lDun4z/yXUXzvCMk3rj8RODoEqRh7UaIH10JlGAcw6v7cH328h3F9DV1QeVGxBSQAoJKSQACcY5KuU9rK58jKTB6JmZEXFzuTYNADSXTZ2amhoXJKpRRC1QUIAwCBGDcQX9hUH0FwZhJWz4vo9YRJBSgDICxtgBjwRrmytwqxWks92QhCOKYwEAtB1EjUuXFtCsNALKpJCyLVz3k4gTIPQ9eF4TcRSBMwJVIZAihIgjuPUySuVdKIoCahoYKBzG2OiYSKSy7cUb+7RR9y4CAOOcXV9eLb40t7DEotAlt1fWybuXFqlmOFFvX0IojMIwdbK2sSeuz28Q01ACyJbc210T9XolarTa8a0bW2x1Y0ts7rh456/LypWra9jZ2T7reV6FAEAymTDT6fyFlJN4mVLRbjQjtyvvTH1lelwdGe6GBPDWW1fF1k45GBrs1SePFWAnTBSLZdxe3cX6ZqltGJrqee21Riu46FYrb5RLpU185seD/cEYI52DD5nJZE9omvU9XdO/qhvKsOtWv1sqld60rORpTdNfIISng8C7GkXRdb/dWpCQLAiChu/78b376D/gB8G81OP0cwAAAABJRU5ErkJggg==",
    "hard": "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAFxklEQVR42o2US2xcZxXH/9/jPmfunTtvu34ldpvExaJuU9NQQooQpTGVQAptxQJU2g0L1CUsyga2rGDdFTukSkgEikqhlAUSCJG2RIHixHWiOrEzHo+v5965c1/fo4tSk9QO6tl90if9zv+cnw5wRJmmyZaWln776MpK0mo27qOUwqsFrc7U9GqtXp/ijOLTFr/zQQiB1hqcG83PPLjw9ORUG/3+7mv1RvPtiaD23fsDh27GCa6Hya/iYfTTvf7O34WU+lMDPv7pef5zmlG1vHhcWftnlr/yyOKyf+My5utuNqCW/fv13oU33+9fuBrUf7F+be2F/wdhd3YPrdHpTpx9ZPHEq88uz8uVlSX+VNdRi/GmNKMtWpYFb7gWzkwF4gGPj/85KD7Xi5JX8iyNCSH3BhAQaGi0250Tx6dn3v7BhXPZN+yY50lEeo5Frr75O2oTDSYV0jiGNh061wrQD/fJv2PUh+HgIvTRIehHo9GwLIu1ms03Xlx9Qq3O1vjW+hW68cc/IC0UxNnzSHMBk2iQIoUqSyhmml/q2upYy3vRC4L79MdTOAoAAI1W85nTJ+bnvn1uWQzeu8QjodDPJbZefx2252FL2djKNSTRIGUKISSmLKE+3zDRaHV/TP8ryD0BJjce+/oXV5S58z5GvS0MSwIJApmP0XvrT4jGGdb2M/TGJVBkkCIHy1PzfBtiOnC/Y1cqFRyR4n8WEZaMPrhGR2MFq9qEL/fhJDmEJigHIQgEGkEDsw99FoZMkfY2kQmClqHFgm/Z/yCsAiC5p0Wm48DS8vmzk24ZLJziwbFTaDsGfE6QiRSddgsPn/syKo6NZHMD6TDEWphjayzE5YTx9V74syI/bNMBgDE28hv1Hz4eMOpTRWg1gDc9D7dqoWtxzCw8ADncR7h2CXocYyyBzVEBoimuF5ruwqgNB4PffHIPBwApytSvN7+5ErDuZBGq6NYGybauQ6YZCGPIwh6SWxugmoDaDrgssF8AUknasYi4rSuPDnNxcZyMbt+Z4mAHtmUZUSawnZcwqzWkcQJkCWSWoNAaihIYjgPkJaAJODNQsxSGRYmOoemFLhdhPv3nUTzspOM0P2SR6/lPPL18YumpJ786Fn6LWq6HYQFciwoUYOCMg5oONKfQkCCMomYRcArkoqQPVqU67pk+M+32kZqWUmZ1E6qJMYSWII6BPaHwQVRiL5UgSkMrgBADUAAIgcsZbMohJQGFQmBCGZY9eyRACrFx+cY23V77l61HEUAoDMsGp8BISEgoKFmAMAatJEAIlAJMzqEJ4JuEyrKgnud/izNGDico8r2wVAgVp4wbSkmgXbHhMIpSKTAAWhQAI4AUIKAYlQKUKMw3A0x2u/zJY41iodN8yfNrU4cAeZqme0l26eZIglMKpQDXIFhsOpitWtCaAKIEtAY4hygK2CZFwzUx0W3Aas/gayensRQwRU3r/sO3qF6fLED8ME4EgwIogRYCnkFQsxhAAQoGlBKaUGglUGHApO/A4hzjOEQxGmDBN6hjWw/dpalXrVY70zN/XZ1w5x6rCpFEEdWUQxY5AAIpNeJSQRKg41VAoaAohc4ziHQMKUqAchCu+BQT8Kv+8wB+fgCYmZ179XSnOve9kxVR0znP8hIGCggA/bREqSiE1nANpSyZKea4PDNr0K4PGQ2BokCixirWUhnKEJ5rPXxXAtNg559ZOZktzFbp3o31wtEayShBb5xTCXCDA0lBRJhRvtNPKTMgTk+3lVshpmBQO1Ek3tkuzY3UoFcSjUKIq3cBCoG/vfHezTOIqxgmCu/uJNhJJTIh8Hidw+ZE/WUPfD0qUIjkP66Vn1rZzvGFCReKgL61VZhX+hKDUfzr0Tj9Zbi7c/HgSH+0A89rdjrfV1rZhBJaCnUzS7N3ar632g4aP1HQaj8evdK/fetHaZqGbqXSCRqtl4Kg9nJZ5td2B8OXo3D3tTxNU/WJY/chQRTVd8e0dbcAAAAASUVORK5CYII=",
    "caustic": "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAGD0lEQVR42o1VTWxcVxk99+fdeTPvzYztGY/HMx67SYyD6zTCJSkgUgJtBKYSoqKVGsoGCbXdtLtKCFij7kBCbBCsYAkLfhaAGkFARY0qkkghtpOW/NQez2RsT2bem3l/9913bxdV2iRNq57lp0/36JzzXR2GB4AQAsvidPHQ4k+Xlw+fsbjoDoaD8x8uvL/zaUA/MqAUxhgwLiaOHX/kR88+86QulUuv5e1CXoicxTknMIAx5lMR8PsHWmvYts0c2/luozqlDs5Pak3TidWvfD5UaYpxd/iGP47+CZhef3/3N1EcJ59EQO62xRiDanV6sTHb+FPxUPnhx58+rp9cWKavD66g9dgKskAi24/BvH2cO/M/XD5z/d+bG+tfzVT2sXLY3Y9XpioLDx1YuL728remn/nxaZkcYXwq52AhP4GN3A5CV0HVoFqLRjlzpeTq2e1FK6VXhr53+RMJAKBUKhVbzbkLX/vBmvvUC0+nYxqIG94WznlX8Qhm4W33cF5uoX5jRIc3R6wz51rupBPH74anuebrnu9tfGwGIidoY6bxl4ceP9xce3FNdtIdcWl3E73bO6DeHq7ZZbToJITpA4wBJoOVs7B8+qgIRoHUv8t+P/SHk77nDe+4cY+Cer357eZnKj9cfemwlM2c2Oy9g1v7HYxu+6gkEZzAQgCKXiFG3wF6eQWaKLiuSwqNYtp7q011P70+8IcX7j9fDgCVyuSvnnhqWrcaCf/XOxehMwOdaiSRxNuwECgfsfExHig4jgPbFgjiELt7u5ianKKFukuhSRX46PlSACi4vDa/XKf1uRO0OdkE5UCqUkADFhg6PMTAhEhHCZIgAmBAKQfJKBKdUqsuwHN0iTL64JBLhcnjAbA0e3xZH6wfJvm8DV+NMRqNYABwi4MwgNsClmtDU4rZ2gyqlRqiJEAYRSbeGD3q9/2fSymTu21iAKBBgpMnFk8XV5Lk8sjjjlOAXcyDsvc1NlsNrBxYwedaR7BQLKBkZeClCYRRhN5uj8AiSbju83Hb++M4DHbuJqAAoJSiSyvT+sh0Ht1bb+Py1ibCcQC3VIKV46Ccw865cAnwMA2wVLAwHA6wu9fDsD/AeOxRVhUoOM7a/TkwAJgoTyyKvP29+YbQsME6UiMIRhjHETJDEEcBdgYdBP2boEEf//ElFtoK+1EEK/Zx0gGRUpPe1fizY9/7hVJK30NgoLeCAX/2yjibyY5WNDghAEFRK5SJhjQEmSGowqBMNbYzhpRTeEyhlMZYsjIT5hh5dz1w+lt7r6VKqTs2UQAIgzBO0vjsyokm5qtFJRUgjMajLMMqTWGogWZAmxC8oQViStG2M8Cx0eN5/H3M6RVjaXCCerX5cs7OsTs2MQCo1Wor07Xpn7kNR/CW4BEBNCUYaIabhGDWEzjgMXTdDAQAMQSTxoBBwx9L+IlBJigpTpeMFeEbrnG/nmXqb1EUjSgAuIXiT04+f2riO6+8oHsh4HsedKYxgIFPGA56QEESaEJgwLBIFE6xEMd4ArdggVKAEKD6RIMeevVIXD81/8WFubk3P/jJGplHp0ZaYQurExybQ4GYMTi5HKIowtmFDJpoCM0QS4kCl8hTgGUUtmuhJPIgRiMNUjSW52z9TaL6b+60PiBgPFe2w7Yq7cZ6KdO8k+OgjouFxiy22x3s9fsQnCFJM3gDH+cLOdyuuPAyhkRrJGEAISxYQqC/tasHb93iRNMPMyjkHa4i8ZwMKW+Dq55jK5kqNrjtgQyHmB958IMYg0iCgoBwoQYgehhGiILEpDIxMk0yyqBuvb4t9/6wHe10u18IgnGPAUAQjNZHQ/mP/18KCp2N8Ghw0WPjvq+CKaXyMsqOFRnrZhSe4OC+VoPftnl01aNsShBiNFHXE4L9lMbXYib/O7K61zrPd7qds/dUJgAwRlFyyzOOXXissdT888SXa7DqHJwpxDaHiYwOznl0fKF/MTNZJzfjfIkKpKqfSplElwyYisP4r9ud7V+nMtUP7OQ7mKnPrJbd4nNGE+KUS9+3bFolSmM0DH95Y/vGqzKVqWCWpbUxoMRImWQParT3APIKCNrth4hHAAAAAElFTkSuQmCC",
    "swirled": "iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAFtklEQVR42o2VTWxcVxmG33Puufd6/mc8d8Zje+xxnDqNp2kcWkESm0RVQkVDcdo0bBCbsEK0IZuKqEgUgViAhGDFki1SChWbSEFqJKJQdZGfWqkdiGvHblzP2OOxPZ6ZO/f/3HO6QKEKntR8q6OzOI/e833v+yl4So2MlL4/Xj44J0L5gWmaFQDQdY2m070notGYwblfE0Jgr6LdLgmhtFQavvzyy0eRSqX+wJiKdCbdNzo6+tH0ayduvnTqxbtDQ6NXDSM/thdA2fU4CCSRMplITp8/960DrVa7aJp+Lm8Yv3v70vShn7591j1+PC0C/mi83Uz9xDStP3qe6xBC/j8AAPTl8/sZUy+122bq3OunUKluHj045qffvJgRzfZtNZ3IKJPHI+78QgW1jdgLlt26Eoah2BPAGENfvnAmlzNuvfXjM9nz5yZg9Kbo84dzfOrkGlrNHdpq1ZFJD8P1fBbKTf/RI/VZqxN+ZJrtpW4qnujBcLH0ztGvP3vt3V++5L9+vih2dhZgWYsoDmis0YjTpcUs4rHTyOVOobKWQtsibLysi2QycVlRFEgpdwHY40MimTIGB43f/PzytP/C1AH22fKn9P6DT6GoFGNjZRAyjGOToyj0lWA5Llx/ByLUmabGhGEEp2u1RH+z2VwnhDwB+hKQSFw88+1xTEzsp04nSUulU5g+W8Nm/Sb6+1PIGqOQYRX1+vswLQcq1aDSCDxHFdFIBEyhvQDWn6pAU7UDpYEEqBRQFIkwDDA8NIn+3ACkFLCcOXQ68xCiASnjAHKoVgn8gEPXVColCb/SB5bt/P3+/KaQUggBASAElRk4bgcb29dhdj4GgQQj/aiu9+LW7RDLKwKMESiUQgJd5/S/CmzLvrGyuk1d6JqmqAh8E3bnFrbN62DEhd02cG/OgNWRmJ21YFkUqqKD0gCEdSBJV89+CQhDv764tLWy+GChVJ4oiq3GDWp7/wIQQlV0zM4m8OGHChyrDYVRKISAUoF0NhTNNiBD+dVR4bqOv17bvvLg3xXwYN13vYcgkoMRwAtUVNYpshkf42WC4aLEUBF4ZkxBb4bDd4L/hMBeWdQyO3+bX2qAgFFCoxCCAATwXAWSezj5TYHXzmqYnFJx+AjD4ACBpknBVIJoJFreEyB4UGubAdqWQiMRHbouwBQJVZWIxgT0KIVth2BqiMIARzIDCKnQSExFLB47C2CX2Z6IinQ6M/W1I+UflEr7/I26yWrrDgIRQSTuIR6hWF9VwZhAIikgJCAlUKsKZaehimYzPKJpasW2rU/CUMhdTQYASklSVQk478HM3SyWlyzoEQXPTzRw8kQbfX0CjHEICWzUNXCfw7UVJBOUTk718Puz+T8pTCstPVz4xa4v0vUels32/uzgIY58YUfLGRs4dKiDZFRgeSEG06LQdA5VZ/h8pQebdaDRtGE5AYpDEq+8kmJvvBH3C32Jd7uOaTabv3js2Mjh6e8e5I49S48eX0QyFWJmhuP+Jz0QIcFmw4djS8zMSOQNFyEBVDWG/c/oSKcFymVKNa3R3Qf7ho3fX7iQF53OXWZ1NkWrxXD7bhIDBeA7r0pU1gIEnoJkHBgpCSw81DD+nIZCgSGX9X3P5fza1Va0Xuf3ugIkJdSy6r6iuiwSDeHzHs6oxjIZBYrmoNDXi9BnXFGAVNpl+8YIBGH8/SufU9OUmmVybXbOvFOprL7adYpUNY7PHgWnU2mN+G6E/OW9bWo7Lia/kQXnBNtbCr96dZPNzTtU79F816Lyg+tt9s+bJrlzp/qjB/P1d2ob1d/atm11VbCysvwrzyvOr676v1Ypodvb/j/SBv/hyKDF+ocj4sp7a+zmjY1bjDF2717vi54boFrZudZobF3a2tpaetrS32VvTdMUgBDOfT5YHPreyEj/XxmDqK61/ryyvHxBSik1PZYWgnPPs83Hq/h/F83j+gIX5KVVT/6tygAAAABJRU5ErkJggg==",
}
UPDATE_META_PATH = os.path.join(DATA_DIR, "update_meta.json")
CORE_PATH = globals().get("BSS_CORE_PATH") or os.path.join(DATA_DIR, "app_core.py")
BACKUP_PATH = globals().get("BSS_BACKUP_PATH") or os.path.join(DATA_DIR, "app_core_backup.py")
STAGING_DIR = globals().get("BSS_STAGING_DIR") or os.path.join(DATA_DIR, "staging")
CRASH_LOG_PATH = globals().get("BSS_CRASH_LOG_PATH") or os.path.join(DATA_DIR, "crash.log")
LAUNCHER_ACTIVE = bool(globals().get("BSS_LAUNCHER_ACTIVE", False))
LAUNCHER_VERSION = str(globals().get("BSS_LAUNCHER_VERSION", "1.0") or "1.0")
AUTO_CHECK_INTERVAL = 3 * 3600    # Тихая автопроверка даты раз в 3 часа
FULL_RESYNC_INTERVAL = 24 * 3600  # Полная пересверка раз в 24 часа (на случай, если дату забыли поменять)
SHEET_ID = "1s442ZexdU2sBVeZSbAl3c6y3rht7o8MiQhaC0He-YDw"
HTTP_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
TURP_COST = 1.5

LOG_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "logs")
LOG_PATTERN = re.compile(
    r"Type: (.+?) \((\d+)\).*?CreatorID: (\d+), CreationID: (\d+), "
    r"CreationTime: (\d+).*?\bRID: (\d+).*?TradeCount: (\d+).*?Flag1: (true|false)",
    re.I,
)
DEDUP_SECONDS = 1.0
LOCK_WINDOW_START = 1784160000
LOCK_WINDOW_END = 1785542400

HOVER_DELAY = 0.60
HOVER_RADIUS = 12
FONT = "Segoe UI"

# Win32 модификаторы горячих клавиш
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000

DEFAULT_SETTINGS = {
    "theme_idx": 0,
    "phoenix_theme": "phoenix",
    "lang": "en",
    "scan_debug": False,
    "install_dismissed": False,
    # Laptop-friendly hotkeys (work without Fn and on any keyboard layout)
    "snip_hotkey": {"mod": MOD_ALT, "vk": 0x51, "label": "Alt+Q"},
    "scan_hotkey": {"mod": MOD_ALT, "vk": 0x58, "label": "Alt+X"},
}

# ───────────── Localization (English default + RU toggle) ─────────────
CURRENT_LANG = "en"

UI_STRINGS = {
    "en": {
        "snip": "✂ Snip ({hk})",
        "scan": "Scan ({hk})",
        "search_ph": "Search item…",
        "tab_values": "Inspector",
        "tab_classic": "Sticker Log",
        "tab_trade": "Trade Calc",
        "mini": "Mini",
        "full": "Full",
        "on_top": "On Top",
        "hover": "Hover",
        "ready": "Ready to inspect",
        "hero_hint": "SCAN ({hk}) WORKS ON ANY SCREEN • CTRL+V",
        "why_hdr": "VALUE BREAKDOWN",
        "why_init": "Press {hk} (or click 'Scan Area') and drag around any item card.",
        "extra_init": "Auto-detects stars (0–5★), wax types (Caustic/Hard/Soft/Swirled), live market prices & icons.",
        "btn_give": "+ Give",
        "btn_get": "+ Get",
        "btn_save": "★ Save",
        "btn_copy": "📋 Copy",
        "btn_tbl_show": "Table ▾",
        "btn_tbl_hide": "Table ▴",
        "copied": "Value copied to clipboard!",
        "lbl_pot": "Stars:",
        "lbl_waxes": "Waxes:",
        "lbl_wax_hint": "Left-click slot = change • Right-click = clear",
        "wax_unw": "0/5 Unwaxed",
        "wax_1c": "1/5 Caustic",
        "wax_5": "5/5 Waxed",
        "lbl_variant": "Type:",
        "lbl_cond": "Bonus:",
        "lbl_stat": "Stat %:",
        "lbl_unw_stat": "Base Stat:",
        "lbl_hb2": "2nd Bonus:",
        "recent_hdr": "RECENT ITEMS",
        "clear": "Clear",
        "fast_ocr": "Fast OCR",
        "col_item": "Item",
        "col_price": "Value (signs)",
        "col_info": "Details (Del — remove)",
        "unwaxed_title": "UNWAXED (0/5)",
        "stats_title": "ROLLED STATS",
        "live_market_title": "LIVE MARKET",
        "turp_better": "TURPENTINE ({pot}★) ↑ BETTER",
        "turp_sub": "TURPENTINE ({pot}★)",
        "turp_unprof": "Not worth",
        "ev_title": "CAUSTIC / GAMBLE EV",
        "demand": "Demand",
        "sheet_ref": "Sheet",
        "trend_down": "📉 Dropping",
        "trend_up": "📈 Rising",
        "trend_stable": "⚖ Stable",
        "trade_init": "Add items using '+ Give' / '+ Get' buttons",
        "trade_reset": "Reset",
        "trade_give": "GIVING",
        "trade_get": "GETTING",
        "trade_total": "Total",
        "trade_col_item": "Item (double-click to remove)",
        "classic_title": "Sticker Log Inspector",
        "classic_sub": "  Click a sticker in Roblox — live log details appear here",
        "classic_wait": "Waiting for sticker click…",
        "classic_hist": "STICKER HISTORY",
        "export_csv": "Export CSV",
        "copy": "Copy",
        "roblox_profile": "Roblox Profile",
        "mini_sub_init": "{hk} — snip • Ctrl+V — paste",
        "upd_later": "Later",
        "upd_details": "Details",
        "upd_now": "Now",
        "upd_center": "Update Center",
        "upd_cur_ver": "Current version:",
        "upd_gh": "Primary channel (GitHub):",
        "upd_gd": "Backup channel (Google Drive):",
        "upd_check_btn": "Check now",
        "upd_checking": "Checking…",
        "upd_apply_btn": "Install now",
        "upd_close": "Close",
        "upd_rollback": "Rollback to v{v}",
        "upd_rollback_b": "Rollback to bundled",
        "upd_open_gh": "Open GitHub",
        "upd_crash_log": "Crash Log",
        "menu_lang": "Language: English → Русский",
        "menu_theme": "Next Theme ({name})",
        "menu_hotkeys": "Hotkeys…",
        "menu_updates": "Check Updates…",
        "menu_live_sync": "Sync Live Prices Now",
        "menu_debug": "Scan Debug Info: {state}",
        "status_db": "DB",
        "status_icons": "Icons",
        "status_live": "Live",
        "status_snip": "Snip",
        "status_scan": "Scan",
        "tbd": "TBD (no price)",
        "na": "N/A (untradable)",
        "pot_dep": "Pot-dependant (★)",
        "zero_common": "0 signs (common)",
        "dem_high": "High",
        "dem_mid": "Medium",
        "dem_low": "Low",
        "cat_map": {
            "Стикер": "Sticker", "Биквип": "Beequip", "Скин улья": "Hive Skin",
            "Скины ульев": "Hive Skins", "Скин мишки": "Cub Skin", "Кубы": "Cub Skins",
            "Ваучер": "Voucher", "Ваучеры / Сервисы": "Vouchers", "Сервис": "Services",
            "Грибы": "Mushrooms", "Медведи": "Bears", "Пчёлы": "Bees",
            "Штампы": "Stamps", "Beesmas": "Beesmas", "Прочее": "Other",
        },
        "wax_names": {
            "": "Empty", "caustic": "Caustic", "hard": "Hard",
            "soft": "Soft", "swirled": "Swirled", "other": "Wax",
        },
    },
    "ru": {
        "snip": "✂ Рамка ({hk})",
        "scan": "Скан ({hk})",
        "search_ph": "Поиск…",
        "tab_values": "Ценник",
        "tab_classic": "Логи стикеров",
        "tab_trade": "Трейд",
        "mini": "Мини",
        "full": "Полное",
        "on_top": "Поверх",
        "hover": "Авто",
        "ready": "Готов к оценке",
        "hero_hint": "РАМКА ({hk}) РАБОТАЕТ НА ЛЮБОМ ЭКРАНЕ • CTRL+V",
        "why_hdr": "РАЗБОР ЦЕНЫ",
        "why_init": "Нажмите {hk} (или кнопку «Выделить») и обведите любую карточку предмета.",
        "extra_init": "Автодетект звёзд (0–5★), типов воска (Caustic/Hard/Soft/Swirled), живых цен и иконок.",
        "btn_give": "+ Отдаю",
        "btn_get": "+ Получаю",
        "btn_save": "★ Сохр.",
        "btn_copy": "📋 Копировать",
        "btn_tbl_show": "Таблица ▾",
        "btn_tbl_hide": "Таблица ▴",
        "copied": "Скопировано в буфер!",
        "lbl_pot": "Звёзды:",
        "lbl_waxes": "Воски:",
        "lbl_wax_hint": "ЛКМ по слоту — сменить • ПКМ — очистить",
        "wax_unw": "0/5 Без воска",
        "wax_1c": "1/5 Caustic",
        "wax_5": "5/5 С воском",
        "lbl_variant": "Тип:",
        "lbl_cond": "Бонус:",
        "lbl_stat": "Знач. %:",
        "lbl_unw_stat": "Стат 0/5:",
        "lbl_hb2": "2-й бонус:",
        "recent_hdr": "НЕДАВНИЕ ПРЕДМЕТЫ",
        "clear": "Очистить",
        "fast_ocr": "Ускорить OCR",
        "col_item": "Предмет",
        "col_price": "Цена (signs)",
        "col_info": "Детали (Del — удалить)",
        "unwaxed_title": "БЕЗ ВОСКА (0/5)",
        "stats_title": "ПО СТАТАМ",
        "live_market_title": "ЖИВОЙ РЫНОК",
        "turp_better": "TURPENTINE ({pot}★) ↑ ВЫГОДНЕЕ",
        "turp_sub": "ПОД TURPENTINE ({pot}★)",
        "turp_unprof": "Невыгодно",
        "ev_title": "CAUSTIC / ШАНСОВЫЙ EV",
        "demand": "Спрос",
        "sheet_ref": "Таблица",
        "trend_down": "📉 Падает",
        "trend_up": "📈 Растёт",
        "trend_stable": "⚖ Стабильно",
        "trade_init": "Добавляйте предметы кнопками «+ Отдаю» / «+ Получаю»",
        "trade_reset": "Сброс",
        "trade_give": "ОТДАЮ",
        "trade_get": "ПОЛУЧАЮ",
        "trade_total": "Итого",
        "trade_col_item": "Предмет (двойной клик — удалить)",
        "classic_title": "Логи стикеров",
        "classic_sub": "  Кликните стикер в Roblox — детали из логов появятся здесь",
        "classic_wait": "Ожидание клика по стикеру…",
        "classic_hist": "ИСТОРИЯ СТИКЕРОВ",
        "export_csv": "Экспорт CSV",
        "copy": "Копировать",
        "roblox_profile": "Профиль Roblox",
        "mini_sub_init": "{hk} — рамка • Ctrl+V — скрин",
        "upd_later": "Отложить",
        "upd_details": "Детали",
        "upd_now": "Сейчас",
        "upd_center": "Центр обновлений",
        "upd_cur_ver": "Текущая версия:",
        "upd_gh": "Основной канал (GitHub):",
        "upd_gd": "Резерв (Google Диск):",
        "upd_check_btn": "Проверить сейчас",
        "upd_checking": "Проверяю…",
        "upd_apply_btn": "Установить сейчас",
        "upd_close": "Закрыть",
        "upd_rollback": "Откатить на v{v}",
        "upd_rollback_b": "Откатить на встроенную",
        "upd_open_gh": "Открыть GitHub",
        "upd_crash_log": "Лог ошибок",
        "menu_lang": "Язык: Русский → English",
        "menu_theme": "Сменить тему ({name})",
        "menu_hotkeys": "Горячие клавиши…",
        "menu_updates": "Проверить обновления…",
        "menu_live_sync": "Обновить живые цены сейчас",
        "menu_debug": "Отладка скана: {state}",
        "status_db": "База",
        "status_icons": "Иконки",
        "status_live": "Рынок",
        "status_snip": "Рамка",
        "status_scan": "Скан",
        "tbd": "TBD (нет цены)",
        "na": "N/A (не торгуется)",
        "pot_dep": "Зависит от звёзд (★)",
        "zero_common": "0 signs (обычный)",
        "dem_high": "Высокий",
        "dem_mid": "Средний",
        "dem_low": "Низкий",
        "cat_map": {
            "Стикер": "Стикер", "Биквип": "Биквип", "Скин улья": "Скин улья",
            "Скин мишки": "Скин мишки", "Ваучер": "Ваучер", "Прочее": "Прочее",
        },
        "wax_names": {
            "": "Пусто", "caustic": "Caustic", "hard": "Hard",
            "soft": "Soft", "swirled": "Swirled", "other": "Воск",
        },
    },
}


def tr(key, **kw):
    pack = UI_STRINGS.get(CURRENT_LANG, UI_STRINGS["en"])
    val = pack.get(key, UI_STRINGS["en"].get(key, key))
    if isinstance(val, str) and kw:
        try:
            return val.format(**kw)
        except Exception:
            return val
    return val


def tr_cat(cat):
    cmap = UI_STRINGS.get(CURRENT_LANG, UI_STRINGS["en"]).get("cat_map", {})
    return cmap.get(cat, cat)


# ───────────── Живой слой рыночных цен (prices_live.json из GitHub) ─────────────
DEFAULT_WAX_EV_CFG = {
    "caustic_survive_chance": 0.25,
    "hard_success_chance": 0.60,
    "caustic_cost_signs": 0.30,
    "swirl_cost_signs": 0.25,
    "pot_hit_chance_per_swirl": {
        "0": 0.04, "1": 0.06, "2": 0.09, "3": 0.13, "4": 0.18, "5": 0.24,
    },
}

LIVE_MARKET_LOCK = threading.Lock()
LIVE_MARKET_SIG = ""
LIVE_MARKET = {
    "updated_at": "",
    "turp_cost": TURP_COST,
    "wax_ev_config": dict(DEFAULT_WAX_EV_CFG),
    "overrides": {},
    "unwaxed_overrides": {},
    "waxed_overrides": {},
    "waxed_scales": {},
    "caustic_overrides": {},
}


def _round_market_val(v):
    if v is None:
        return None
    v = max(0.0, float(v))
    if v >= 10.0:
        return float(round(v))
    if v >= 3.0:
        return round(v * 2.0) / 2.0
    if v >= 0.5:
        return round(v * 4.0) / 4.0
    return round(v, 2)


_TOP_WAX_CACHE = {}
_QUICK_TRADE_CACHE = {}


def apply_live_market_dict(data):
    if not isinstance(data, dict):
        return False
    _TOP_WAX_CACHE.clear()
    _QUICK_TRADE_CACHE.clear()
    with LIVE_MARKET_LOCK:
        if isinstance(data.get("turp_cost"), (int, float)) and 0.1 <= float(data["turp_cost"]) <= 20.0:
            LIVE_MARKET["turp_cost"] = float(data["turp_cost"])
        if isinstance(data.get("wax_ev_config"), dict):
            merged_ev = dict(DEFAULT_WAX_EV_CFG)
            merged_ev.update(data["wax_ev_config"])
            if isinstance(data["wax_ev_config"].get("pot_hit_chance_per_swirl"), dict):
                pm = dict(DEFAULT_WAX_EV_CFG["pot_hit_chance_per_swirl"])
                pm.update(data["wax_ev_config"]["pot_hit_chance_per_swirl"])
                merged_ev["pot_hit_chance_per_swirl"] = pm
            LIVE_MARKET["wax_ev_config"] = merged_ev
        if isinstance(data.get("overrides"), dict):
            LIVE_MARKET["overrides"] = {
                norm_compact(k): v for k, v in data["overrides"].items()
                if isinstance(v, dict) and not str(k).startswith("_")
            }
        if isinstance(data.get("unwaxed_overrides"), dict):
            LIVE_MARKET["unwaxed_overrides"] = {
                str(k).strip().lower(): v for k, v in data["unwaxed_overrides"].items()
                if isinstance(v, dict) and not str(k).startswith("_")
            }
        if isinstance(data.get("waxed_overrides"), dict):
            LIVE_MARKET["waxed_overrides"] = {
                norm_compact(k): [r for r in v if isinstance(r, dict)]
                for k, v in data["waxed_overrides"].items()
                if isinstance(v, list) and not str(k).startswith("_")
            }
        if isinstance(data.get("waxed_scales"), dict):
            LIVE_MARKET["waxed_scales"] = {
                norm_compact(k): [r for r in v if isinstance(r, dict)]
                for k, v in data["waxed_scales"].items()
                if isinstance(v, list) and not str(k).startswith("_")
            }
        if isinstance(data.get("caustic_overrides"), dict):
            LIVE_MARKET["caustic_overrides"] = {
                str(k).strip().lower(): v for k, v in data["caustic_overrides"].items()
                if isinstance(v, dict) and not str(k).startswith("_")
            }
        LIVE_MARKET["updated_at"] = str(data.get("updated_at") or "")
    return True


def load_live_market_cache():
    global LIVE_MARKET_SIG
    candidates = [LIVE_PRICES_PATH]
    if not IS_FROZEN:
        candidates.append(os.path.join(APP_DIR, "prices_live.json"))
    for p in candidates:
        if os.path.isfile(p):
            try:
                with open(p, "rb") as f:
                    raw = f.read()
                d = json.loads(raw.decode("utf-8", "strict"))
                if apply_live_market_dict(d):
                    LIVE_MARKET_SIG = hashlib.sha256(raw).hexdigest()
                    return True
            except Exception:
                pass
    return False


def get_turp_cost():
    with LIVE_MARKET_LOCK:
        return float(LIVE_MARKET.get("turp_cost", TURP_COST))


def get_wax_ev_config():
    with LIVE_MARKET_LOCK:
        return dict(LIVE_MARKET.get("wax_ev_config", DEFAULT_WAX_EV_CFG))


def get_live_override(item_key):
    if not item_key:
        return None
    with LIVE_MARKET_LOCK:
        return LIVE_MARKET.get("overrides", {}).get(norm_compact(item_key))


def get_unwaxed_override(item_key, pot, stat_raw=""):
    if not item_key:
        return None
    k = norm_compact(item_key)
    st = norm_compact(stat_raw) if stat_raw else ""
    with LIVE_MARKET_LOCK:
        uo = LIVE_MARKET.get("unwaxed_overrides", {})
        if st:
            hit = uo.get(f"{k}:{pot}:{st}")
            if hit:
                return hit
        return uo.get(f"{k}:{pot}")


def get_waxed_adjustment(item_key, sub_title, row_lbl, col_lbl, base_lo, base_hi):
    if not item_key:
        return None
    k = norm_compact(item_key)
    s_norm = norm_compact(sub_title or "")
    r_norm = norm_compact(row_lbl or "")
    c_norm = norm_compact(col_lbl or "")
    with LIVE_MARKET_LOCK:
        rules = list(LIVE_MARKET.get("waxed_overrides", {}).get(k, []))
        scales = list(LIVE_MARKET.get("waxed_scales", {}).get(k, []))
    for rule in rules:
        if rule.get("low") is None:
            continue
        rs = norm_compact(rule.get("sub", ""))
        rr = norm_compact(rule.get("row", ""))
        rc = norm_compact(rule.get("col", ""))
        if rs and rs not in s_norm:
            continue
        if rr and rr != r_norm:
            continue
        if rc and rc != c_norm:
            continue
        lo = float(rule["low"])
        hi = float(rule.get("high", lo))
        return {
            "low": lo,
            "high": hi,
            "trend": str(rule.get("trend") or ""),
            "note": str(rule.get("note") or ""),
            "kind": "override",
        }
    if base_lo is not None and scales:
        b_hi = base_lo if base_hi is None else base_hi
        b_mid = (base_lo + b_hi) / 2.0
        for sc_rule in scales:
            ss = norm_compact(sc_rule.get("sub", ""))
            sr = norm_compact(sc_rule.get("row_contains", ""))
            sc_c = norm_compact(sc_rule.get("col_contains", ""))
            if ss and ss not in s_norm:
                continue
            if sr and sr not in r_norm:
                continue
            if sc_c and sc_c not in c_norm:
                continue
            min_p = float(sc_rule.get("min_price", 0.0) or 0.0)
            if b_mid < min_p:
                continue
            factor = float(sc_rule.get("scale", 1.0) or 1.0)
            if abs(factor - 1.0) < 1e-4:
                continue
            nlo = _round_market_val(base_lo * factor)
            nhi = _round_market_val(b_hi * factor)
            if nhi < nlo:
                nhi = nlo
            return {
                "low": nlo,
                "high": nhi,
                "trend": str(sc_rule.get("trend") or ("down" if factor < 1.0 else "up")),
                "note": str(sc_rule.get("note") or ""),
                "kind": "scale",
            }
    return None


def get_caustic_override(item_key, pot):
    if not item_key:
        return None
    k = norm_compact(item_key)
    with LIVE_MARKET_LOCK:
        co = LIVE_MARKET.get("caustic_overrides", {})
        return co.get(f"{k}:{pot}") or co.get(k)


def get_live_override_count():
    with LIVE_MARKET_LOCK:
        return (
            len(LIVE_MARKET.get("overrides", {}))
            + len(LIVE_MARKET.get("unwaxed_overrides", {}))
            + sum(len(v) for v in LIVE_MARKET.get("waxed_overrides", {}).values())
            + len(LIVE_MARKET.get("caustic_overrides", {}))
        )


def fetch_and_save_live_market(cfg):
    global LIVE_MARKET_SIG
    repo = (cfg or {}).get("github_repo", "")
    branch = (cfg or {}).get("github_branch", "main") or "main"
    if not repo:
        return False, False
    url = _add_cache_buster(f"https://raw.githubusercontent.com/{repo}/{branch}/prices_live.json")
    try:
        raw = _http_get_bytes(url, APP_VERSION, max_bytes=512 * 1024, timeout=15)
        if not raw:
            return False, False
        new_sig = hashlib.sha256(raw).hexdigest()
        d = json.loads(raw.decode("utf-8", "strict"))
        if not apply_live_market_dict(d):
            return False, False
        changed = (new_sig != LIVE_MARKET_SIG)
        LIVE_MARKET_SIG = new_sig
        if changed:
            os.makedirs(DATA_DIR, exist_ok=True)
            tmp = LIVE_PRICES_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
            os.replace(tmp, LIVE_PRICES_PATH)
        return True, changed
    except Exception:
        return False, False

IGNORE_TABS = {"home page", "beequip value list", "stickers value list", "[ignore]"}

CATEGORY_TABS = {
    "all": "Стикер",
    "bears": "Медведи",
    "bees": "Пчёлы",
    "beesmas stickers": "Beesmas",
    "cubs": "Кубы",
    "hive skins": "Скины ульев",
    "puffshrooms": "Грибы",
    "stamps": "Штампы",
    "vouchers & services": "Ваучеры / Сервисы",
}

NON_ITEM_WORDS = {
    "return to stickers", "vouchers", "services", "n/a", "place holder",
    "placeholder", "s", "all", "bears", "bees", "beesmas stickers",
    "cub skins", "hive skins", "puffshrooms", "stamps", "vouchers & services",
}

# Discord-сленг и сокращения названий предметов (для скана чата и подписей вроде "4ar mel charm", "72 ca headband")
DISCORD_SLANG_ALIASES = {
    "charm": "charmbracelet",
    "bracelet": "charmbracelet",
    "headband": "roseheadband",
    "rose": "roseheadband",
    "shades": "pinkshades",
    "wreath": "festivewreath",
    "antlers": "reindeerantlers",
    "reindeer": "reindeerantlers",
    "tiara": "snowtiara",
    "lipbalm": "camphorlipbalm",
    "lip balm": "camphorlipbalm",
    "balm": "camphorlipbalm",
    "camphor": "camphorlipbalm",
    "drum": "toydrum",
    "horn": "toyhorn",
    "angel": "paperangel",
    "lizard": "beadlizard",
    "smiley": "smileysticker",
    "tree hat": "beesmastreehat",
    "mitten": "singlemitten",
    "scarf": "warmscarf",
    "eraser": "pinkeraser",
    "coal": "lumpofcoal",
    "snap": "bangsnap",
    "candle": "electriccandle",
    "talisman": "demontalisman",
    "antennas": "peppermintantennas",
    "peppermint": "peppermintantennas",
    "sunhat": "autumnsunhat",
    "bandana": "camobandana",
    "candy": "candyring",
    "elf": "elfcap",
    "pine": "pinecone",
    "poin": "poinsettia",
    "bbv": "bearbeevoucher",
    "cbv": "cubbuddyvoucher",
    "bgv": "beegathervoucher",
    "csv": "2xconvertspeedvoucher",
    "ggb": "gingerbreadcub",
    "ppm": "peppermintcub",
}

# Обязательные способности для дорогих таблиц конкретных биквипов:
# key -> (ability_id, ru_label, short_tag, en_label)
REQUIRED_ABILITY_RULES = {
    "charmbracelet": ("melody", "Есть способность +Melody (обязательно для цены)", "+Melody", "Has +Melody ability (required for value)"),
    "bangsnap": ("any_bomb_plus", "Есть способность Bomb+ (Red/Blue/Buzz Bomb+)", "Bomb+", "Has Bomb+ ability (Red/Blue/Buzz Bomb+)"),
    "bottlecap": ("buzz_bomb", "Есть способность +Buzz Bomb", "+Buzz Bomb", "Has +Buzz Bomb ability"),
    "lei": ("any_boost", "Есть способность +Blue / Red Boost Token", "+Boost Token", "Has +Blue / Red Boost Token ability"),
}


def req_ability_label(rule):
    if not rule:
        return ""
    if CURRENT_LANG == "en" and len(rule) >= 4:
        return rule[3]
    return rule[1]

ABBR_RU = {
    "bap": "Bee Ability Pollen (пыльца способностей)",
    "ap": "Ability Pollen (баз. пыльца способностей)",
    "hah": "Honey At Hive (мёд в улье)",
    "hft": "Honey From Tokens (мёд с токенов)",
    "hpg": "Honey Per Goo (мёд за липкость)",
    "ar": "Ability Rate (частота способностей)",
    "bar": "Bee Ability Rate (частота способностей)",
    "scp": "Super-Crit Power (сила супер-крита)",
    "scc": "Super-Crit Chance (шанс супер-крита)",
    "crp": "Crit Power (сила крита)",
    "crc": "Crit Chance (шанс крита)",
    "crah": "Convert Rate At Hive (конвертация в улье)",
    "cr": "Convert Rate (конвертация)",
    "ca": "Convert Amount (объём конвертации)",
    "bp": "Bubble Pollen (пыльца пузырей)",
    "gbp": "Gold Bubble Pollen (золотые пузыри)",
    "gbc": "Gather Bubble Chance (шанс пузыря)",
    "gfc": "Gather Flame Chance (шанс огня)",
    "fp": "Flame Pollen (пыльца огня)",
    "wfc": "White Field Capacity (вместимость белых полей)",
    "bfc": "Blue Field Capacity (вместимость синих полей)",
    "rfc": "Red Field Capacity (вместимость красных полей)",
    "wp": "White Pollen (белая пыльца)",
    "rp": "Red Pollen (красная пыльца)",
    "blp": "Blue Pollen (синяя пыльца)",
    "bgp": "Bee Gather Pollen (сбор пыльцы пчёлами)",
    "wga": "White Gather Amount",
    "rga": "Red Gather Amount",
    "bga": "Blue Gather Amount",
    "md": "Mark Duration (длительность меток)",
    "hm": "Honey Mark (медовая метка)",
    "atl": "Ability Token Lifespan (время жизни токенов)",
    "bms": "Bee Movespeed (скорость пчёл)",
    "pms": "Player Movespeed (скорость игрока)",
    "mrt": "Monster Respawn Time (возрождение мобов)",
    "rba": "Red Bee Attack (атака красных пчёл)",
    "ba": "Bee Attack (атака пчёл)",
    "irbc": "Instant Red Bomb Conv.",
    "irc": "Instant Red Conversion",
    "ic": "Instant Conversion (мгновенная конвертация)",
    "ppp": "Pepper Patch Pollen",
    "pfp": "Pollen From Planters (пыльца с плантеров)",
    "pfb": "Pollen From Bees (пыльца с пчёл)",
    "pft": "Pollen From Tools (пыльца с инструментов)",
    "hfic": "Honey From Instant Conv.",
    "mbe": "Max Bee Energy (энергия пчёл)",
    "bft": "Bond From Treats (опыт от лакомств)",
    "tc": "Ticket Chance (шанс тикетов)",
    "ll": "Loot Luck (удача дропа)",
    "rfp": "Rose Field Pollen (пыльца Rose Field)",
    "gp": "Gather Pollen (сбор пыльцы)",
    "rbp": "Red Bomb Pollen (пыльца красных бомб)",
    "bbp": "Blue Bomb Pollen (пыльца синих бомб)",
    "bzbp": "Buzz Bomb Pollen (пыльца жужж. бомб)",
    "bmp": "Bomb Pollen (пыльца бомб)",
    "gpol": "Gather Pollinate (опыление)",
    "en": "Energy (энергия)",
    "ms": "Movespeed (скорость)",
    "atk": "Attack (атака)",
    "ga": "Gather Amount (объём сбора)",
    "tl": "Token Link",
    "hb": "Hive Bonus",
    "cap": "Capacity (вместимость)",
    "pol": "Pollen (пыльца)",
}

ABBR_SHORT = {
    "bap": "Bee Ability Pollen [HB]",
    "ap": "Ability Pollen",
    "hah": "Honey At Hive [HB]",
    "hft": "Honey From Tokens [HB]",
    "hpg": "Honey Per Goo [HB]",
    "ar": "Ability Rate",
    "bar": "Bee Ability Rate [HB]",
    "scp": "Super-Crit Power [HB]",
    "scc": "Super-Crit Chance [HB]",
    "crp": "Crit Power [HB]",
    "crc": "Crit Chance",
    "crah": "Convert Rate At Hive [HB]",
    "cr": "Convert Rate",
    "ca": "Convert Amount",
    "bp": "Bubble Pollen [HB]",
    "gbp": "Gold Bubble Pollen [HB]",
    "gbc": "Gather Bubble Chance",
    "gfc": "Gather Flame Chance",
    "fp": "Flame Pollen [HB]",
    "wfc": "White Field Capacity [HB]",
    "bfc": "Blue Field Capacity [HB]",
    "rfc": "Red Field Capacity [HB]",
    "wp": "White Pollen [HB]",
    "rp": "Red Pollen [HB]",
    "blp": "Blue Pollen [HB]",
    "bgp": "Bee Gather Pollen [HB]",
    "wga": "White Gather Amount",
    "rga": "Red Gather Amount",
    "bga": "Blue Gather Amount",
    "md": "Mark Duration",
    "hm": "Honey Mark",
    "atl": "Ability Token Lifespan [HB]",
    "bms": "Bee Movespeed [HB]",
    "pms": "Player Movespeed [HB]",
    "mrt": "Monster Respawn Time [HB]",
    "rba": "Red Bee Attack [HB]",
    "ba": "Bee Attack [HB]",
    "irbc": "Instant Red Bomb Conv.",
    "irc": "Instant Red Conversion [HB]",
    "ic": "Instant Conversion [HB]",
    "ppp": "Pepper Patch Pollen [HB]",
    "pfp": "Pollen From Planters [HB]",
    "pfb": "Pollen From Bees [HB]",
    "pft": "Pollen From Tools [HB]",
    "hfic": "Honey From Instant Conv.",
    "mbe": "Max Bee Energy [HB]",
    "bft": "Bond From Treats [HB]",
    "tc": "Ticket Chance [HB]",
    "ll": "Loot Luck [HB]",
    "rfp": "Rose Field Pollen [HB]",
    "gp": "Gather Pollen [HB]",
    "rbp": "Red Bomb Pollen [HB]",
    "bbp": "Blue Bomb Pollen [HB]",
    "bzbp": "Buzz Bomb Pollen [HB]",
    "bmp": "Bomb Pollen [HB]",
    "gpol": "Gather Pollinate",
    "en": "Energy",
    "ms": "Movespeed",
    "atk": "Attack",
    "ga": "Gather Amount",
    "tl": "Token Link",
    "cap": "Capacity",
    "pol": "Pollen",
}

STAT_PATTERNS = [
    (r"honey\s*at\s*hive", "hah"),
    (r"b[ec]e\s*ab[il1t]{2,4}ty\s*po[lt1]{2}en", "bap"),
    (r"ab[il1t]{2,4}ty\s*[po0][o0][lt1]{2}[aeo]n", "ap"),
    (r"bee\s*ability\s*rate", "bar"),
    (r"ability\s*rate", "ar"),
    (r"super[-\s]*crit\s*power", "scp"),
    (r"super[-\s]*c[rl1i]{1,3}t\s*chance|super[l1i]{2,4}t\s*chance", "scc"),
    (r"critical\s*power|crit\s*power", "crp"),
    (r"critical\s*chance|crit\s*chance", "crc"),
    (r"convert\s*rate\s*at(?:\s*hive)?", "crah"),
    (r"convert\s*rate", "cr"),
    (r"convert\s*a[mrnt]{1,3}[o0]unt", "ca"),
    (r"gold\s*bubble\s*pollen", "gbp"),
    (r"bubble\s*pollen", "bp"),
    (r"gather(?:ing|mg|ng)?\s*[b8]ubbles?(?:\s*chance)?", "gbc"),
    (r"gather(?:ing|mg|ng)?\s*flames?(?:\s*chance)?", "gfc"),
    (r"flames?\s*pollen", "fp"),
    (r"white\s*(?:[fh][il1e]{1,3}ld(?:\s*capacity)?|capacity)", "wfc"),
    (r"blue\s*(?:[fh][il1e]{1,3}ld(?:\s*capacity)?|capacity)", "bfc"),
    (r"red\s*(?:[fh][il1e]{1,3}ld(?:\s*capacity)?|capacity)", "rfc"),
    (r"white\s*pollen", "wp"),
    (r"red\s*pollen", "rp"),
    (r"blue\s*pollen", "blp"),
    (r"red\s*bomb\s*pollen", "rbp"),
    (r"blue\s*bomb\s*pollen", "bbp"),
    (r"buzz\s*bomb\s*pollen", "bzbp"),
    (r"bomb\s*pollen", "bmp"),
    (r"rose\s*field\s*pollen", "rfp"),
    (r"bee\s*gather\s*pollen", "bgp"),
    (r"gather\s*pollen", "gp"),
    (r"gather\s*pollinate", "gpol"),
    (r"white\s*gather\s*a[mrnt]{1,3}[o0]unt", "wga"),
    (r"red\s*gather\s*a[mrnt]{1,3}[o0]unt", "rga"),
    (r"blue\s*gather\s*a[mrnt]{1,3}[o0]unt", "bga"),
    (r"mark\s*duration", "md"),
    (r"ability\s*token(?:\s*lifespan)?", "atl"),
    (r"bee\s*movespeed", "bms"),
    (r"player\s*movespeed|movement\s*speed", "pms"),
    (r"monster\s*respawn(?:\s*time)?", "mrt"),
    (r"red\s*bee\s*attack", "rba"),
    (r"bee\s*attack", "ba"),
    (r"instant\s*red\s*bomb(?:\s*conversion)?", "irbc"),
    (r"instant\s*red(?:\s*conversion)?(?!\s*bomb)", "irc"),
    (r"honey\s*from\s*instant(?:\s*conversion)?", "hfic"),
    (r"instant\s*conversion", "ic"),
    (r"honey\s*from(?:\s*tokens)?(?!\s*instant)", "hft"),
    (r"honey\s*per\s*goo", "hpg"),
    (r"pepper\s*patch\s*pollen", "ppp"),
    (r"pollen\s*from\s*planters", "pfp"),
    (r"pollen\s*from\s*bees", "pfb"),
    (r"pollen\s*from\s*tools", "pft"),
    (r"bond\s*from\s*treats", "bft"),
    (r"ticket\s*chance", "tc"),
    (r"loot\s*luck", "ll"),
    (r"max\s*bee\s*energy", "mbe"),
    (r"pine\s*tre[eo0]\s*forest\s*capacity", "cap"),
    (r"pine\s*tre[eo0]\s*forest\s*pollen", "pol"),
    (r"rose\s*field\s*capacity", "rfc"),
    (r"\bcapacity\b", "cap"),
    (r"\bpollen\b", "pol"),
    (r"\bgather\s*a[mrnt]{1,3}[o0]unt\b", "ga"),
    (r"\benergy\b", "en"),
    (r"\bmovespeed\b", "ms"),
    (r"\battack\b", "atk"),
]

ABILITY_PATTERNS = [
    (r"token\s*link|\btl\b", "tl"),
    (r"honey\s*mark|\bhm\b", "hm"),
    (r"\bmelody\b|\bmel\b", "melody"),
    (r"\bfocus\b", "focus"),
    (r"blue\s*bomb\+", "blue_bomb_plus"),
    (r"red\s*bomb\+", "red_bomb_plus"),
    (r"buzz\s*bomb\+", "buzz_bomb_plus"),
    (r"blue\s*bomb(?!\+)", "blue_bomb"),
    (r"red\s*bomb(?!\+)", "red_bomb"),
    (r"buzz\s*bomb(?!\+)", "buzz_bomb"),
    (r"blue\s*boost", "blue_boost"),
    (r"red\s*boost", "red_boost"),
    (r"\binferno\b", "inferno"),
    (r"baby\s*love", "baby_love"),
    (r"ticket\s*chance", "ticket_chance"),
    (r"\bhaste\b", "haste"),
    (r"\bimpale\b", "impale"),
    (r"\bpollinate\b", "pollinate"),
    (r"\bsnowstorm\b", "snowstorm"),
    (r"festive\s*mark", "festive_mark"),
]

HB_ONLY_KEYS = {
    "scp", "scc", "bap", "hah", "hft", "hpg", "bar", "crp", "crah", "cr",
    "bp", "gbp", "fp", "wfc", "bfc", "rfc", "wp", "rp", "blp", "bgp", "atl",
    "bms", "pms", "mrt", "rba", "ba", "irc", "ic", "ppp", "pfp", "pfb", "pft",
    "hfic", "mbe", "bft", "tc", "ll", "rfp", "gp", "rbp", "bbp", "bzbp", "bmp",
}

# Статы, которые в таблицах (если нет слова HB) берутся из базовых статов
BASE_FIRST_KEYS = {"md", "cap", "pol", "ca", "wga", "rga", "bga", "gbc", "gfc", "irbc", "ar", "ap", "en", "ms", "atk", "ga", "gpol"}

CLASSIC_FIELDS = [
    ("sticker_name", "Sticker", "Стикер"),
    ("number", "Number", "Номер"),
    ("creator", "Creator", "Создатель"),
    ("display", "Display Name", "Отображаемое имя"),
    ("creator_id", "Creator ID", "Creator ID"),
    ("acc_created", "Account Created", "Аккаунт создан"),
    ("created", "Created (UTC)", "Создан (UTC)"),
    ("trades", "Trades", "Обмены"),
    ("duped", "Duped", "Duped"),
    ("locked", "Locked", "Locked"),
    ("rid", "RandomID", "RandomID"),
    ("client", "Client", "Клиент"),
]

# ───────────── Сохранение/загрузка настроек ─────────────
def load_settings():
    cfg = json.loads(json.dumps(DEFAULT_SETTINGS))
    src_path = SETTINGS_PATH if os.path.isfile(SETTINGS_PATH) else os.path.join(APP_DIR, "inspector_settings.json")
    if os.path.isfile(src_path):
        try:
            with open(src_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k in ("theme_idx", "phoenix_theme", "lang", "scan_debug", "install_dismissed", "snip_hotkey", "scan_hotkey"):
                    if k in data:
                        cfg[k] = data[k]
            if src_path != SETTINGS_PATH:
                save_settings(cfg)
        except Exception:
            pass
    return cfg


def save_settings(cfg):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# ───────────── Инвентарь, категории и анализ ликвидности трейда ─────────────
HIGH_LIQUIDITY_KEYS = frozenset({
    "bearbeevoucher", "cubbuddyvoucher", "x2beegathervoucher", "x2convertvoucher",
    "critvoucher", "offlinevoucher", "beecub", "snowcub", "noobcub", "stickcub",
    "robocub", "starcub", "doodlecub", "peppermintrobocub", "gingerbreadcub",
    "brownbearcub", "starrycub", "galaxysign", "starsign",
})


def load_inventory():
    if not os.path.isfile(INVENTORY_PATH):
        return []
    try:
        with open(INVENTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            clean = []
            for row in data:
                if isinstance(row, dict) and row.get("key"):
                    clean.append({
                        "id": str(row.get("id") or f"{row['key']}_{len(clean)}"),
                        "key": str(row["key"]),
                        "name": str(row.get("name") or row["key"]),
                        "type": str(row.get("type") or "item"),
                        "qty": max(1, min(999, int(row.get("qty") or 1))),
                        "state": row.get("state") if isinstance(row.get("state"), dict) else None,
                    })
            return clean
    except Exception:
        pass
    return []


def save_inventory(items):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = INVENTORY_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        os.replace(tmp, INVENTORY_PATH)
    except Exception:
        pass


def classify_item_group(item):
    if not item:
        return "stickers"
    if item.get("type") == "beequip":
        return "beequips"
    cat = str(item.get("category") or "").lower()
    nm = str(item.get("name") or "").lower()
    if "cub" in cat or "куб" in cat or "мишк" in cat or " cub" in nm:
        return "cubs"
    if "voucher" in cat or "ваучер" in cat or "сервис" in cat or "voucher" in nm:
        return "vouchers"
    return "stickers"


def _parse_demand_score(item):
    if not item:
        return None
    d = str(item.get("demand") or "").strip()
    m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*10", d)
    if m:
        try:
            return float(m.group(1))
        except Exception:
            return None
    dl = d.lower()
    if "high" in dl or "высок" in dl:
        return 8.0
    if "low" in dl or "низк" in dl:
        return 3.0
    if "med" in dl or "сред" in dl:
        return 5.5
    return None


def classify_trade_liquidity(entry, db_items=None):
    """Возвращает 'high' (ликвид/pure), 'mid' или 'low' (тяжелее продать)."""
    mid = (float(entry.get("low") or 0.0) + float(entry.get("high") or 0.0)) / 2.0
    key = str(entry.get("key") or "").strip().lower()
    it = (db_items or {}).get(key) if key else None
    if not it and db_items:
        nm_base = re.sub(r"\s*\(.*\)$", "", str(entry.get("name") or "")).strip()
        nk = norm_compact(nm_base)
        it = db_items.get(nk)
        if it:
            key = it.get("key", nk)
    if key in HIGH_LIQUIDITY_KEYS or "sign" in key or "voucher" in key:
        return "high"
    grp = classify_item_group(it) if it else ""
    if grp == "vouchers":
        return "high"
    if grp == "cubs" and mid >= 15.0:
        return "high"
    dscore = _parse_demand_score(it)
    if dscore is not None:
        if dscore >= 7.0:
            return "high"
        if dscore <= 4.0:
            return "low"
    if mid < 1.5 and grp != "vouchers":
        return "low"
    return "mid"


def analyze_trade(give_list, get_list, db_items=None, lang="en"):
    """Считает итоговый вердикт W/F/L, % разницы и предупреждение по ликвидности."""
    en = (lang == "en")
    g_lo = sum(float(x.get("low") or 0.0) for x in give_list)
    g_hi = sum(float(x.get("high") or 0.0) for x in give_list)
    r_lo = sum(float(x.get("low") or 0.0) for x in get_list)
    r_hi = sum(float(x.get("high") or 0.0) for x in get_list)
    g_mid = (g_lo + g_hi) / 2.0
    r_mid = (r_lo + r_hi) / 2.0
    tot = g_mid + r_mid
    prog = 0.5 if tot <= 0.001 else max(0.05, min(0.95, r_mid / tot))

    if not give_list and not get_list:
        return {
            "g_lo": 0.0, "g_hi": 0.0, "r_lo": 0.0, "r_hi": 0.0,
            "g_mid": 0.0, "r_mid": 0.0, "diff": 0.0, "pct": 0.0,
            "prog": 0.5, "code": "empty", "color": "GOLD",
            "verdict": "Add items below to compare trade" if en else "Добавьте предметы ниже для расчёта",
            "hint": "", "hint_color": "MUTED",
        }

    diff = r_mid - g_mid
    base_ref = max(g_mid, 0.01)
    pct = (diff / base_ref * 100.0) if g_mid > 0.001 else (100.0 if r_mid > 0 else 0.0)
    fair_tol = max(0.25, g_mid * 0.05)

    if not give_list and get_list:
        code, color = "win", "GREEN"
        verdict = f"GETTING {fmt_signs(r_lo, r_hi)}" if en else f"ПОЛУЧАЕТЕ {fmt_signs(r_lo, r_hi)}"
    elif give_list and not get_list:
        code, color = "lose", "RED"
        verdict = f"GIVING {fmt_signs(g_lo, g_hi)}" if en else f"ОТДАЁТЕ {fmt_signs(g_lo, g_hi)}"
    elif abs(diff) <= fair_tol:
        code, color = "fair", "GOLD"
        if abs(diff) < 0.05:
            verdict = "FAIR — Even trade" if en else "FAIR — Ровный трейд"
        else:
            sgn = "+" if diff > 0 else ""
            verdict = (
                f"FAIR ({sgn}{fmt_num(diff)}s / {sgn}{pct:.0f}%)"
                if en else f"FAIR ({sgn}{fmt_num(diff)}s / {sgn}{pct:.0f}%)"
            )
    elif diff > 0:
        big = (pct >= 25.0 and diff >= 3.0)
        code, color = ("big_win" if big else "win"), "GREEN"
        tag = "BIG WIN" if big else "WIN"
        verdict = f"{tag} (+{fmt_num(diff)} signs • +{pct:.0f}%)"
    else:
        big = (pct <= -25.0 and abs(diff) >= 3.0)
        code, color = ("big_lose" if big else "lose"), "RED"
        tag = "BIG LOSE" if big else "LOSE"
        verdict = f"{tag} ({fmt_num(diff)} signs • {pct:.0f}%)"

    # Анализ ликвидности (если заполнены обе стороны)
    hint, hint_color = "", "MUTED"
    if give_list and get_list:
        g_liqs = [classify_trade_liquidity(x, db_items) for x in give_list]
        r_liqs = [classify_trade_liquidity(x, db_items) for x in get_list]
        r_small = [x for x in get_list if ((float(x.get("low") or 0) + float(x.get("high") or 0)) / 2.0) < 2.0]
        g_small = [x for x in give_list if ((float(x.get("low") or 0) + float(x.get("high") or 0)) / 2.0) < 2.0]
        g_max = max(((float(x.get("low") or 0) + float(x.get("high") or 0)) / 2.0) for x in give_list)
        r_max = max(((float(x.get("low") or 0) + float(x.get("high") or 0)) / 2.0) for x in get_list)
        r_low_cnt = sum(1 for q in r_liqs if q == "low")
        r_hi_cnt = sum(1 for q in r_liqs if q == "high")
        g_hi_cnt = sum(1 for q in g_liqs if q == "high")

        if len(r_small) >= 3 and len(give_list) <= 2 and g_max >= 10.0:
            hint = (
                f"⚠ Liquidity: Getting {len(r_small)} small items (<2s) for high-tier value — harder to resell."
                if en else
                f"⚠ Ликвидность: получаете {len(r_small)} мелких предметов (<2s) за крупный — сложнее продать."
            )
            hint_color = "GOLD"
        elif len(g_small) >= 3 and len(get_list) <= 2 and r_max >= 10.0:
            hint = (
                "💎 Clean upgrade: Consolidating small items into high-tier value."
                if en else
                "💎 Хороший апгрейд: меняете мелочь на крупный предмет."
            )
            hint_color = "GREEN"
        elif r_low_cnt >= max(1, (len(get_list) + 1) // 2) and g_hi_cnt > 0 and r_hi_cnt == 0:
            hint = (
                "⚠ Liquidity: Trading high-demand/liquid items for slower-moving items."
                if en else
                "⚠ Ликвидность: отдаёте ликвидные предметы за менее ходовые."
            )
            hint_color = "GOLD"
        elif r_hi_cnt > 0 and r_low_cnt == 0 and g_hi_cnt == 0:
            hint = (
                "💎 High liquidity: Receiving easy-to-trade items (vouchers / top cubs / signs)."
                if en else
                "💎 Высокая ликвидность: получаете ходовые предметы (ваучеры / топ-кубы / сигны)."
            )
            hint_color = "GREEN"
        elif (g_hi - g_lo) > max(4.0, g_mid * 0.25) or (r_hi - r_lo) > max(4.0, r_mid * 0.25):
            hint = (
                f"Range: Give {fmt_signs(g_lo, g_hi)}  ⇄  Get {fmt_signs(r_lo, r_hi)}"
                if en else
                f"Диапазон: Отдаю {fmt_signs(g_lo, g_hi)}  ⇄  Получаю {fmt_signs(r_lo, r_hi)}"
            )
            hint_color = "MUTED"

    bal_hint = suggest_trade_balance(give_list, get_list, db_items=db_items, lang=lang)
    return {
        "g_lo": g_lo, "g_hi": g_hi, "r_lo": r_lo, "r_hi": r_hi,
        "g_mid": g_mid, "r_mid": r_mid, "diff": diff, "pct": pct,
        "prog": prog, "code": code, "color": color,
        "verdict": verdict, "hint": hint, "hint_color": hint_color,
        "balance_hint": bal_hint,
    }

def suggest_trade_balance(give_list, get_list, db_items=None, lang="en"):
    """Suggests liquid add items (vouchers, cubs, star signs) to balance an uneven trade."""
    if not give_list or not get_list:
        return ""
    en = (lang == "en")
    g_mid = sum((float(x.get("low") or 0.0) + float(x.get("high") or 0.0)) / 2.0 for x in give_list)
    r_mid = sum((float(x.get("low") or 0.0) + float(x.get("high") or 0.0)) / 2.0 for x in get_list)
    diff = r_mid - g_mid
    fair_tol = max(0.35, g_mid * 0.05)
    if abs(diff) <= fair_tol:
        return ""

    need = abs(diff)
    # Liquid benchmark items ordered high -> low
    bench_keys = [
        ("snowcub", "Snow Cub"),
        ("noobcub", "Noob Cub"),
        ("offlinevoucher", "Offline Voucher"),
        ("doodlecub", "Doodle Cub"),
        ("bearbeevoucher", "Bear Bee Voucher"),
        ("robocub", "Robo Cub"),
        ("cubbuddyvoucher", "Cub Buddy Voucher"),
        ("beegathervoucher", "Bee Gather Voucher"),
        ("2xconvertspeedvoucher", "2x Convert Voucher"),
    ]
    benchmarks = []
    for bk, bname in bench_keys:
        ov = get_live_override(bk)
        val = None
        if ov and ov.get("low") is not None:
            lo = float(ov["low"])
            hi = float(ov.get("high", lo))
            val = (lo + hi) / 2.0
        elif db_items and bk in db_items:
            it = db_items[bk]
            if it.get("low") is not None:
                lo = float(it["low"])
                hi = float(it.get("high", lo))
                val = (lo + hi) / 2.0
        if val and val >= 2.0:
            benchmarks.append((val, bname))
    benchmarks.sort(key=lambda x: -x[0])

    # Build up to 2 crisp, human-friendly liquid suggestions
    options = []
    if need < 2.75:
        n_lo = max(1, int(math.floor(need)))
        n_hi = max(n_lo, int(math.ceil(need)))
        s_txt = f"{n_lo}× Star Sign" if n_lo == n_hi else f"{n_lo}–{n_hi}× Star Signs"
        if need < 0.85:
            s_txt = "small sticker add" if en else "небольшой стикер"
        options.append(s_txt)
    else:
        # Option A: Closest single liquid item (or 1-2x same voucher) within 18%
        best_single = None
        for val, nm in benchmarks:
            for qty in (1, 2):
                tot = val * qty
                err = abs(tot - need) / max(need, 0.1)
                if err <= 0.16:
                    score = err + (0.04 if qty == 2 else 0.0)
                    if best_single is None or score < best_single[0]:
                        best_single = (score, f"{qty}× {nm}")
        if best_single:
            options.append(best_single[1])

        # Option B: Largest liquid item <= need + remainder in Star Signs
        for val, nm in benchmarks:
            if val <= need * 0.96 and val >= max(2.8, need * 0.32):
                qty = int(need // val)
                if qty > 4:
                    qty = 4
                rem = need - qty * val
                if rem < 0.65:
                    cand = f"{qty}× {nm}"
                elif rem < 3.0:
                    cand = f"{qty}× {nm} + {fmt_num(rem)}s"
                else:
                    # Try second smaller liquid voucher for remainder
                    sub = None
                    for v2, n2 in benchmarks:
                        if v2 < val and abs(v2 - rem) <= max(0.75, rem * 0.22):
                            sub = f"1× {n2}"
                            break
                    cand = f"{qty}× {nm} + {sub}" if sub else f"{qty}× {nm} + {fmt_num(rem)}s"
                if cand not in options:
                    options.append(cand)
                break

        # Fallback: Star Signs count
        if not options or (len(options) == 1 and need <= 16.0 and "Star Sign" not in options[0]):
            ss = int(round(need))
            if ss >= 2:
                options.append(f"~{ss}× Star Signs")

    if not options:
        return ""
    sep = "  or  " if en else "  или  "
    combo = sep.join(options[:2])
    if diff > 0:
        return (
            f"⚖ To balance (you add +{fmt_num(need)}s): {combo}"
            if en else
            f"⚖ Для ровного (вам добить +{fmt_num(need)}s): {combo}"
        )
    return (
        f"⚖ Ask them to add (+{fmt_num(need)}s): {combo}"
        if en else
        f"⚖ Попросите добить (+{fmt_num(need)}s): {combo}"
    )




# ───────────── Парсинг цен и понятные подписи ─────────────
PRICE_CELL_RE = re.compile(
    r"^\s*(?:"
    r"tbd|n/a|"
    r"(?:\d+/\d+(?:/\d+)?\s+)?"
    r"[<>~]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?[+~kK]?"
    r"(?:\s*(?:true\s*value|value|demand|per\s+\w+|\d+/10\s*demand|gumdrops\s*per\s*sign|signs?|pot-dependant|\(only.*\)).*)?"
    r")\s*$",
    re.I,
)
NUM_RANGE_RE = re.compile(r"([<>~])?\s*(\d+(?:\.\d+)?)\s*(?:[-–]\s*(\d+(?:\.\d+)?))?\s*([+~])?")
DEMAND_RE = re.compile(r"(\d+(?:\.\d+)?\s*/\s*10)\s*demand", re.I)


def clean_tab_name(name):
    s = re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), name)
    return " ".join(s.split()).strip()


def norm_text(s):
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9+ ]+", " ", s)
    return " ".join(s.split())


def norm_compact(s):
    return norm_text(s).replace(" ", "")


def is_price_cell(val):
    if not val:
        return False
    s = val.strip()
    return len(s) <= 48 and bool(PRICE_CELL_RE.match(s))


def fmt_num(x):
    if x is None:
        return "—"
    if abs(x - round(x)) < 1e-6:
        return str(int(round(x)))
    return f"{x:.2f}".rstrip("0").rstrip(".")


def fmt_signs(lo, hi, suffix=""):
    if lo is None:
        return "—"
    hi = lo if hi is None else hi
    if lo <= 0 and hi <= 0:
        return "0 signs"
    if abs(lo - hi) < 1e-6:
        unit = "sign" if abs(lo - 1.0) < 1e-6 and not suffix else "signs"
        return f"{fmt_num(lo)}{suffix} {unit}"
    return f"{fmt_num(lo)}–{fmt_num(hi)}{suffix} signs"


def pretty_price(raw, lo=None, hi=None, is_per_sign=False):
    s = " ".join(str(raw).split()).strip()
    if not s or s == "—":
        return "—"
    low_s = s.lower()
    if low_s == "tbd":
        return tr("tbd")
    if low_s == "n/a":
        return tr("na")
    if "pot-dependant" in low_s:
        return tr("pot_dep")
    if is_per_sign:
        return s
    if lo is not None:
        suf = "+" if s.endswith("+") else ("~" if s.endswith("~") else "")
        if lo == 0 and (hi is None or hi == 0):
            return tr("zero_common")
        return fmt_signs(lo, hi, suf)
    return s


def price_color_key(lo, hi):
    if lo is None:
        return "MUTED"
    mid = (lo + (hi if hi is not None else lo)) / 2
    if mid <= 0.01:
        return "MUTED"
    if mid < 1:
        return "TEXT"
    if mid < 15:
        return "GOLD"
    if mid < 100:
        return "GREEN"
    return "PURPLE"


def pretty_demand(dem):
    if not dem or dem == "—":
        return "—", "MUTED"
    m = re.match(r"(\d+(?:\.\d+)?)\s*/\s*10", dem)
    if not m:
        return dem, "MUTED"
    v = float(m.group(1))
    if v >= 7:
        return f"{dem} ({tr('dem_high')})", "GREEN"
    if v >= 4:
        return f"{dem} ({tr('dem_mid')})", "GOLD"
    return f"{dem} ({tr('dem_low')})", "RED"


def parse_price_info(raw):
    raw = " ".join(str(raw).split()).strip()
    if not raw:
        return "—", None, None, "—", False
    raw_stripped = re.sub(r"^\d+/\d+(?:/\d+)?\s+", "", raw)
    demand_m = DEMAND_RE.search(raw_stripped)
    demand = demand_m.group(1).replace(" ", "") if demand_m else "—"
    clean = DEMAND_RE.sub("", raw_stripped).strip()

    low_s = clean.lower()
    if low_s in ("tbd", "n/a") or "pot-dependant" in low_s:
        return clean, None, None, demand, False
    if "per sign" in low_s or "per drive" in low_s or "per use" in low_s:
        return clean, None, None, demand, True
    if "true value" in low_s or low_s == "0 value":
        return "0", 0.0, 0.0, demand, False

    m = NUM_RANGE_RE.search(clean)
    if not m:
        return clean, None, None, demand, False
    prefix = m.group(1) or ""
    lo = float(m.group(2))
    hi = float(m.group(3)) if m.group(3) else lo
    suffix = m.group(4) or ""
    if prefix == "<":
        lo = 0.0
    clean_num = f"{fmt_num(lo)}-{fmt_num(hi)}{suffix}" if hi != lo else f"{fmt_num(lo)}{suffix}"
    return clean_num, lo, hi, demand, False


def expand_stat_readable(lbl, item_key=""):
    s = " ".join(str(lbl).split()).strip()
    is_en = (CURRENT_LANG == "en")
    ik = str(item_key or "").lower().strip()
    if not s:
        return "Base" if is_en else "Базовый"
    low = s.lower()
    if is_en:
        exact_map = {
            "value": "Base value",
            "value:": "Base value",
            "базовая цена": "Base value",
            "no scc or focus": "No Super-Crit Chance or Focus",
            "scc+focus": "+Super-Crit Chance [HB] & +Focus",
            "scc": "+Super-Crit Chance [HB]",
            "focus": "+Focus (ability)",
            "no hb": "No Hive Bonus",
            "no other hb": "No extra Hive Bonus",
            "no ar no hb": "No Ability Rate & no Hive Bonus",
            "ar no hb": "+Ability Rate (no Hive Bonus)",
            "bar hb": "+Bee Ability Rate [HB]",
            "bms": "+Bee Movespeed [HB]",
            "bms+pms": "+Bee & Player Movespeed [HB]",
            "hah": "+Honey At Hive [HB]",
            "hft": "+Honey From Tokens [HB]",
            "hah+hft": "+Honey At Hive & +Honey From Tokens [HB]",
            "0 cr": "No Convert Rate",
            "with cr": "With Convert Rate",
            "ticket chance": "+Ticket Chance [HB]",
            "0 md hb with hm": "0% Mark Duration [HB] + Honey Mark",
            "1 md hb with hm": "+1% Mark Duration [HB] + Honey Mark",
            ">12 bp": "≤12% Bubble Pollen",
            "any md": "Any Mark Duration",
            "any wfc": "Any White Field Capacity",
            "any rfc": "Any Red Field Capacity",
            "baby love": "+Ability: Baby Love",
            "bond from treats": "+Bond From Treats [HB]",
            "buzz bomb": "+Ability: Buzz Bomb",
            "blue boost": "+Ability: Blue Boost",
            "red boost": "+Ability: Red Boost",
            "melody": "+Ability: Melody",
            "inferno": "+Ability: Inferno",
        }
    else:
        exact_map = {
            "value": "Базовая цена",
            "value:": "Базовая цена",
            "базовая цена": "Базовая цена",
            "no scc or focus": "Без Super-Crit Chance и Focus",
            "scc+focus": "+Super-Crit Chance [HB] и +Focus",
            "scc": "+Super-Crit Chance [HB]",
            "focus": "+Focus (способность)",
            "no hb": "Без Hive Bonus",
            "no other hb": "Без доп. Hive Bonus",
            "no ar no hb": "Без Ability Rate и без Hive Bonus",
            "ar no hb": "+Ability Rate (без Hive Bonus)",
            "bar hb": "+Bee Ability Rate [HB]",
            "bms": "+Bee Movespeed [HB]",
            "bms+pms": "+Bee и Player Movespeed [HB]",
            "hah": "+Honey At Hive [HB]",
            "hft": "+Honey From Tokens [HB]",
            "hah+hft": "+Honey At Hive и +Honey From Tokens [HB]",
            "0 cr": "Без Convert Rate",
            "with cr": "С Convert Rate",
            "ticket chance": "+Ticket Chance [HB]",
            "0 md hb with hm": "0% Mark Duration [HB] + Honey Mark",
            "1 md hb with hm": "+1% Mark Duration [HB] + Honey Mark",
            ">12 bp": "≤12% Bubble Pollen",
            "any md": "Любой Mark Duration",
            "any wfc": "Любой White Field Capacity",
            "any rfc": "Любой Red Field Capacity",
            "baby love": "+Способность: Baby Love",
            "bond from treats": "+Bond From Treats [HB]",
            "buzz bomb": "+Способность: Buzz Bomb",
            "blue boost": "+Способность: Blue Boost",
            "red boost": "+Способность: Red Boost",
            "melody": "+Способность: Melody",
            "inferno": "+Способность: Inferno",
        }
    if low in exact_map:
        return exact_map[low]

    def _abbr_name(ab, force_hb=False):
        if ab == "bp" and (ik == "sweatband" or force_hb):
            # На Sweatband '0bp HB' / '1bp HB' — это Blue Pollen [HB]!
            return "Blue Pollen [HB]"
        nm = ABBR_SHORT.get(ab, ab.upper())
        if force_hb and "[HB]" not in nm:
            nm = f"{nm} [HB]"
        return nm

    # 1) Комбинированные строки вида "1bp + 1bap" (Bead Lizard)
    m_comb = re.match(r"^(\d+(?:\.\d+)?)\s*([a-z]{2,4})\s*\+\s*(\d+(?:\.\d+)?)\s*([a-z]{2,4})$", low)
    if m_comb and m_comb.group(2) in ABBR_SHORT and m_comb.group(4) in ABBR_SHORT:
        n1, a1, n2, a2 = m_comb.groups()
        nm1 = ABBR_SHORT[a1].replace(" [HB]", "")
        nm2 = ABBR_SHORT[a2].replace(" [HB]", "")
        return f"{n1}% {nm1} + {n2}% {nm2} [HB]"

    # 2) Множители вида "1.06x ppp x HFIC", "1.06x ppp", "1.01x crah"
    m_mult_hfic = re.match(r"^(\d+(?:\.\d+)?)x\s*ppp\s*x\s*hfic$", low)
    if m_mult_hfic:
        return f"{m_mult_hfic.group(1)}x Pepper Patch Pollen + HFIC [HB]"
    m_mult = re.match(r"^(\d+(?:\.\d+)?)x\s*([a-z]{2,5})$", low)
    if m_mult and m_mult.group(2) in ABBR_SHORT:
        return f"{m_mult.group(1)}x {ABBR_SHORT[m_mult.group(2)]}"

    # 3) Pinecone колонки "8% Pollen / no AR", "10% Pollen / AR", "11% Pollen / 2 AR"
    m_pine = re.match(r"^(\d+%\s*pollen)\s*/\s*(no ar|ar|2 ar)$", low)
    if m_pine:
        pol_p = m_pine.group(1).title()
        ar_p = m_pine.group(2)
        if ar_p == "no ar":
            ar_s = "no Ability Rate" if is_en else "без Ability Rate"
        elif ar_p == "2 ar":
            ar_s = "+2% Ability Rate"
        else:
            ar_s = "+1% Ability Rate"
        return f"{pol_p} ({ar_s})"

    # 4) Festive Wreath строки "1 hah (no ar)", "2 hah (with ar)", "3md (no ar)", "3md (with ar)"
    m_fw = re.match(r"^(\d+(?:\.\d+)?)\s*(hah|md)\s*\(\s*(no ar|with ar)\s*\)$", low)
    if m_fw:
        n_v, ab_v, ar_flag = m_fw.groups()
        nm = ABBR_SHORT[ab_v]
        ar_txt = ("no AR" if is_en else "без AR") if ar_flag == "no ar" else "+Ability Rate"
        unit = "%" if ab_v == "hah" else ""
        return f"{n_v}{unit} {nm} ({ar_txt})"

    # 5) Warm Scarf "1% Capacity HB", "2+% Capacity HB"
    m_wcap = re.match(r"^(\d+\+?%)\s*capacity\s*hb$", low)
    if m_wcap:
        return f"{m_wcap.group(1)} Capacity [HB]"

    # 6) Строки со значком '%' и/или 'HB': "0wp HB", "1rp HB", "1bp HB", "0% BA HB", "2% IRC", "0-1 FP%", "0 md HB", "2md HB"
    m_hb = re.match(r"^([<>~]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\+?)\s*%?\s*([a-z]{2,5})\s*%?(?:\s+hb)?\.?$", low)
    if m_hb and m_hb.group(2) in ABBR_SHORT:
        num, ab = m_hb.group(1).replace("-", "–"), m_hb.group(2)
        has_hb = low.endswith(" hb") or low.endswith(" hb.")
        has_pct_src = "%" in low
        unit = "%" if (has_pct_src or ab not in ("ca", "md", "mbe", "ba", "rba") or (ab == "md" and has_hb)) else ""
        return f"{num}{unit} {_abbr_name(ab, force_hb=has_hb)}"
    return s


# ───────────── Парсер таблиц биквипов ─────────────
def trim_grid(rows):
    if not rows:
        return []
    max_c = max(len(r) for r in rows)
    padded = [r + [""] * (max_c - len(r)) for r in rows]
    ne_rows = [r for r in padded if any(c.strip() for c in r)]
    if not ne_rows:
        return []
    keep_cols = [c for c in range(max_c) if any(r[c].strip() for r in ne_rows)]
    if not keep_cols:
        return []
    return [[r[c].strip() for c in keep_cols] for r in ne_rows]


def parse_pot_range(text):
    s = text.strip().lower()
    if not s or len(s) > 20 or "depend" in s or "turp" in s:
        return []
    if "any pot" in s:
        return [0, 1, 2, 3, 4, 5]
    stars = text.count("★")
    if 1 <= stars <= 5:
        return [stars]
    m_rng = re.search(r"(\d)\s*[-–]\s*(\d)\s*pot", s)
    if m_rng:
        a, b = int(m_rng.group(1)), int(m_rng.group(2))
        lo, hi = min(a, b), max(a, b)
        return [p for p in range(lo, hi + 1) if 0 <= p <= 5]
    m_one = re.search(r"\b([0-5])\s*pot(?:ential)?\b", s)
    if m_one:
        return [int(m_one.group(1))]
    return []


def extract_unwaxed_by_pot(rows, unwaxed_grid):
    pots = {}

    def put(p, raw_val):
        if p in pots and pots[p][1] is not None:
            return
        if not raw_val:
            return
        low_v = raw_val.lower().strip()
        if any(w in low_v for w in ("wax it", "caustic it", "do not wax")):
            pots[p] = ("0", 0.0, 0.0)
            return
        c, lo, hi, _, ips = parse_price_info(raw_val)
        if lo is not None and not ips:
            pots[p] = (c, lo, hi)
        elif low_v == "tbd" and p not in pots:
            pots[p] = ("TBD", None, None)

    for r in rows:
        for cell in r:
            cl = cell.strip()
            if not cl:
                continue
            if re.match(r"^unwaxed\s*:\s*0$", cl, re.I):
                for p in range(6):
                    put(p, "0")
                continue
            for m in re.finditer(r"(\d(?:\s*[-–]\s*\d)?\s*pot)\s*:\s*([<>~]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?[+~]?|tbd)", cl, re.I):
                for p in parse_pot_range(m.group(1)):
                    put(p, m.group(2))

    for r_idx, r in enumerate(rows):
        pot_cols = []
        for c_idx, cell in enumerate(r):
            ps = parse_pot_range(cell)
            if ps:
                pot_cols.append((c_idx, ps))
        if not pot_cols:
            continue
        row_low_all = " ".join(r).lower()
        if len(pot_cols) == 1 and "unwaxed" not in row_low_all and "any pot" not in row_low_all:
            continue
        if r_idx + 1 >= len(rows):
            continue
        val_row = rows[r_idx + 1]
        direct_hits = sum(1 for ci, _ in pot_cols if ci < len(val_row) and is_price_cell(val_row[ci]))
        shift_hits = sum(1 for ci, _ in pot_cols if 0 <= ci - 1 < len(val_row) and is_price_cell(val_row[ci - 1]))
        shift = -1 if (shift_hits > direct_hits and direct_hits < len(pot_cols)) else 0
        for ci, ps in pot_cols:
            vi = ci + shift
            if 0 <= vi < len(val_row):
                v = val_row[vi].strip()
                if v:
                    for p in ps:
                        put(p, v)

    if unwaxed_grid and len(unwaxed_grid) >= 2:
        for r in unwaxed_grid[1:]:
            ps = parse_pot_range(r[0]) if r else []
            # Берём ТОЛЬКО базовый столбец r[1] (первая колонка статов) — никогда не подставляем редкий стат (напр. 1.05x PPP) как обычную 3★ цену!
            if ps and len(r) >= 2 and is_price_cell(r[1]):
                for p in ps:
                    put(p, r[1])

    # Если у какого-то pot (напр. 3★ на Camphor Lipbalm) нет отдельной базовой ячейки, наследуем <= соседнего снизу;
    # и гарантируем монотонность: более низкий pot не может стоить дороже более высокого базового pot (защита от подхвата редкой строки вроде 1.05x PPP)
    for p in range(4, -1, -1):
        if p in pots and (p + 1) in pots and pots[p][1] is not None and pots[p + 1][2] is not None:
            if pots[p][1] > pots[p + 1][2] + 0.01:
                pots[p] = pots[p + 1]
    for p in range(1, 6):
        if p not in pots and (p - 1) in pots and pots[p - 1][1] is not None:
            has_higher = any((hp in pots and pots[hp][1] is not None) for hp in range(p + 1, 6))
            if has_higher:
                pots[p] = pots[p - 1]

    if not pots and len(rows) <= 2:
        joined = " ".join(" ".join(r) for r in rows).lower()
        if "no matter what, 0" in joined:
            for p in range(6):
                pots[p] = ("0", 0.0, 0.0)
        else:
            for r in rows:
                for c in r:
                    if is_price_cell(c):
                        for p in range(6):
                            put(p, c)
                        break
    return pots


def extract_unwaxed_matrix(rows, unwaxed_grid, tab_name):
    """
    Извлекает 2D-таблицу цен БЕЗ ВОСКА (Potential × Базовый стат) для биквипов,
    у которых цена Unwaxed зависит от стата (Kazoo, Candy Ring, Snow Tiara,
    Festive Wreath, Beesmas Tree Hat, Camphor Lipbalm, Thumbtack, Pinecone).
    Возвращает {"stats": [str, ...], "prices": {(pot, stat_idx): (clean, lo, hi)}} или None.
    """
    low_name = tab_name.lower().strip()
    stats = []
    prices = {}

    def add_stat(lbl):
        lbl = " ".join(str(lbl).split()).strip()
        if not lbl:
            return None
        if lbl not in stats:
            stats.append(lbl)
        return stats.index(lbl)

    def set_price(p, sidx, raw_val):
        if raw_val is None or sidx is None:
            return
        v = raw_val.strip()
        if not v:
            return
        if any(w in v.lower() for w in ("wax it", "caustic it", "do not wax")):
            prices[(p, sidx)] = ("0", 0.0, 0.0)
            return
        # Особый случай Candy Ring "0.25, 0.5, 1" для 0-3 pot
        if "," in v and re.match(r"^\d", v):
            nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", v)]
            if nums:
                prices[(p, sidx)] = (f"{fmt_num(min(nums))}-{fmt_num(max(nums))}", min(nums), max(nums))
            return
        c, lo, hi, _, ips = parse_price_info(v)
        if lo is not None and not ips:
            prices[(p, sidx)] = (c, lo, hi)

    # Особый случай 0: Smiley Sticker имеет обычную 1-строчную Unwaxed таблицу по звёздам (0..5★),
    # а правее/ниже лежит waxed-ветка "No HM" (0 mbe / 1 mbe), которую нельзя смешивать с Unwaxed!
    if low_name == "smiley sticker":
        return None

    # Особый случай 1: Festive Wreath (unwaxed | 3md..8md, rows: no ar / with ar, +1 sign for 5 pot)
    if low_name == "festive wreath":
        for r_idx, r in enumerate(rows):
            if r and r[0].strip().lower() == "unwaxed":
                md_cols = [(ci, r[ci].strip()) for ci in range(1, len(r)) if r[ci].strip() and "md" in r[ci].lower()]
                for sub_r in rows[r_idx + 1:r_idx + 3]:
                    if not sub_r:
                        continue
                    ar_tag = sub_r[0].strip()
                    for ci, md_lbl in md_cols:
                        if ci < len(sub_r) and sub_r[ci].strip():
                            raw_v = sub_r[ci].strip()
                            only5 = "only for 5 pot" in raw_v.lower()
                            si = add_stat(f"{md_lbl} ({ar_tag})")
                            c, lo, hi, _, ips = parse_price_info(raw_v)
                            if lo is not None and not ips:
                                for p in range(6):
                                    if only5 and p < 5:
                                        continue
                                    bonus = 1.0 if (p == 5 and not only5) else 0.0
                                    p_lo, p_hi = lo + bonus, hi + bonus
                                    p_c = f"{fmt_num(p_lo)}-{fmt_num(p_hi)}" if p_hi != p_lo else fmt_num(p_lo)
                                    prices[(p, si)] = (p_c, p_lo, p_hi)
                break
        return {"stats": stats, "prices": prices} if len(stats) >= 2 else None

    # Особый случай 2: Pinecone (Unwaxed Values справа)
    if low_name == "pinecone":
        cur_cap = ""
        for r in rows:
            for ci, cell in enumerate(r):
                cl = cell.strip()
                if not cl:
                    continue
                m_cap = re.match(r"^(1[345])\s*cap\s*\((\d+%?\s*pol)", cl, re.I)
                if m_cap:
                    cur_cap = m_cap.group(1)
                    pol_txt = m_cap.group(2).strip()
                    ar_v = r[ci + 1].strip() if ci + 1 < len(r) else ""
                    noar_v = r[ci + 2].strip() if ci + 2 < len(r) else ""
                    if is_price_cell(ar_v):
                        set_price(5, add_stat(f"{cur_cap}% Cap / {pol_txt} / AR"), ar_v)
                    if is_price_cell(noar_v):
                        set_price(5, add_stat(f"{cur_cap}% Cap / {pol_txt} / no AR"), noar_v)
                elif cur_cap and re.match(r"^[89]%\s*pol$", cl, re.I):
                    ar_v = r[ci + 1].strip() if ci + 1 < len(r) else ""
                    noar_v = r[ci + 2].strip() if ci + 2 < len(r) else ""
                    if is_price_cell(ar_v):
                        set_price(5, add_stat(f"{cur_cap}% Cap / {cl} / AR"), ar_v)
                    if is_price_cell(noar_v):
                        set_price(5, add_stat(f"{cur_cap}% Cap / {cl} / no AR"), noar_v)
        return {"stats": stats, "prices": prices} if len(stats) >= 2 else None

    # Общий случай A: unwaxed_grid — Потенциал в строке 0 (колонки), Стат в столбце 0 (строки)
    # Примеры: Candy Ring, Beesmas Tree Hat, Camphor Lipbalm, Thumbtack
    if unwaxed_grid and len(unwaxed_grid) >= 3:
        pot_headers = {}
        for r_idx, r in enumerate(unwaxed_grid):
            pcols = [(ci, parse_pot_range(r[ci])) for ci in range(1, len(r)) if parse_pot_range(r[ci])]
            if len(pcols) >= 2:
                pot_headers[r_idx] = pcols
        if pot_headers:
            cur_pcols = []
            cur_shift = 0
            for r_idx, r in enumerate(unwaxed_grid):
                if r_idx in pot_headers:
                    cur_pcols = pot_headers[r_idx]
                    # Авто-детекция сдвига колонок влево (напр. Thumbtack: '0-4 pot','5 pot' в cols 2..3, а цены в cols 1..2)
                    cur_shift = 0
                    for nxt in unwaxed_grid[r_idx + 1:r_idx + 5]:
                        if not nxt or not nxt[0].strip():
                            continue
                        d_hits = sum(1 for ci, _ in cur_pcols if ci < len(nxt) and (is_price_cell(nxt[ci]) or "wax it" in nxt[ci].lower()))
                        s_hits = sum(1 for ci, _ in cur_pcols if 1 <= ci - 1 < len(nxt) and (is_price_cell(nxt[ci - 1]) or "wax it" in nxt[ci - 1].lower()))
                        if s_hits > d_hits and d_hits < len(cur_pcols):
                            cur_shift = -1
                            break
                        if d_hits > 0:
                            break
                    continue
                if not cur_pcols or not r or not r[0].strip():
                    continue
                r0 = r[0].strip()
                if r0.lower() in ("value", "value:", "legend") or len(r0) > 24:
                    continue
                row_has_price = any(
                    0 <= (ci + cur_shift) < len(r)
                    and (is_price_cell(r[ci + cur_shift]) or "wax it" in r[ci + cur_shift].lower() or ("," in r[ci + cur_shift] and re.match(r"^\d", r[ci + cur_shift].strip())))
                    for ci, _ in cur_pcols
                )
                if not row_has_price:
                    continue
                si = add_stat(r0)
                for ci, ps in cur_pcols:
                    vi = ci + cur_shift
                    if 0 <= vi < len(r) and r[vi].strip():
                        for p in ps:
                            set_price(p, si, r[vi])
            # Camphor Lipbalm: в текстовой ячейке есть '0-2 Pot: 1' — дополняем матрицу для 0..2★
            if low_name == "camphor lipbalm" and stats:
                for rw in rows:
                    for cell in rw:
                        m_c02 = re.search(r"0\s*[-–]\s*2\s*pot\s*:\s*([0-9.\-+~]+)", str(cell), re.I)
                        if m_c02:
                            for sidx_c, sl_c in enumerate(stats):
                                if "ppp" not in sl_c.lower():
                                    for p in (0, 1, 2):
                                        if (p, sidx_c) not in prices:
                                            set_price(p, sidx_c, m_c02.group(1))
            if len(stats) >= 2:
                return {"stats": stats, "prices": prices}

    # Общий случай B: unwaxed_grid — Стат в строке 0 (колонки), Потенциал в столбце 0 (строки)
    # Примеры: Kazoo (0crp..5crp × 5/4/3 pot), Snow Tiara (1-4.4 bfc..5 bfc × 5/4 pot)
    if unwaxed_grid and len(unwaxed_grid) >= 3:
        hdr = unwaxed_grid[0]
        stat_cols = [(ci, hdr[ci].strip()) for ci in range(1, len(hdr)) if hdr[ci].strip() and "legend" not in hdr[ci].lower()]
        pot_rows = [(r_idx, parse_pot_range(r[0]), r) for r_idx, r in enumerate(unwaxed_grid[1:], 1) if r and parse_pot_range(r[0])]
        if len(stat_cols) >= 2 and pot_rows:
            for ci, slbl in stat_cols:
                # Дополняем единицу измерения для Snow Tiara ("4.5-4.6" -> "4.5-4.6 bfc")
                if re.match(r"^\d+(?:\.\d+)?(?:\s*-\s*\d+(?:\.\d+)?)?$", slbl) and "bfc" in " ".join(hdr).lower():
                    slbl = slbl + " bfc"
                si = add_stat(slbl)
                for _ri, ps, r in pot_rows:
                    if ci < len(r) and r[ci].strip():
                        for p in ps:
                            set_price(p, si, r[ci])
            if len(stats) >= 2:
                return {"stats": stats, "prices": prices}

    return None


def find_best_unwaxed_stat_for_ocr(item, info):
    """Подбирает индекс базового стата в unwaxed_matrix по данным OCR."""
    um = item.get("unwaxed_matrix")
    if not um or not um.get("stats"):
        return 0
    best_sc, best_i = -999, 0
    ik = item["key"]
    for idx, slbl in enumerate(um["stats"]):
        sc = _score_axis(slbl, info, ik)
        if sc > best_sc:
            best_sc, best_i = sc, idx
    # Для Pinecone матрица отсортирована от лучшего (15% Cap = 100-105s) к худшему (13% Cap):
    # если ни одна база не совпала (напр. 12% Cap), не возвращаем col 0 (15% god-roll)!
    if ik == "pinecone" and best_sc < 0:
        return len(um["stats"]) - 1
    return best_i


def find_prewax_unwaxed_stat_for_ocr(item, info):
    """Определяет исходную (до вощения) базу предмета из (base+wax) для точного расчёта Turpentine.
    Возвращает:
      - int: точный индекс в unwaxed_matrix;
      - 'below': OCR подтвердил, что исходная база ниже таблицы (Turp невыгоден);
      - None: исходная база неизвестна (напр. нет скобок (A+B) на скрине).
    """
    um = item.get("unwaxed_matrix")
    if not um or not um.get("stats") or not info:
        return None
    ik = item["key"]
    pw_hb = info.get("prewax_hb") or {}
    pw_base = info.get("prewax_base") or {}
    exact_keys = info.get("exact_prewax_keys") or set()
    has_parens = bool(info.get("has_parens_breakdown"))
    waxes = info.get("waxes")

    if ik == "pinecone":
        cap_v = pw_hb.get("cap", pw_base.get("cap"))
        # На Pinecone макс. базовая Capacity = 15%. Если текущая Cap > 15% и скобок (A+B) для Cap не было,
        # мы НЕ можем угадать исходную базу (15+3 vs 14+4 vs 13+5) — возвращаем None!
        if cap_v is None:
            return None
        if cap_v > 15.05:
            return None
        if waxes and waxes > 0 and ("cap" not in exact_keys) and not has_parens:
            return None
        if cap_v < 12.95:
            return "below"
        pw_info = {"hb_stats": pw_hb, "base_stats": pw_base, "abilities": info.get("abilities") or set()}
        best_sc, best_i = -999, 0
        for idx, slbl in enumerate(um["stats"]):
            sc = _score_axis(slbl, pw_info, ik)
            if sc > best_sc:
                best_sc, best_i = sc, idx
        if best_sc < 10:
            return "below"
        return best_i

    if ik == "snowtiara":
        # На Snow Tiara Roblox округляет десятичные в скобках до целых (напр. 4.9 + 1.8 = +6.7% (5+2)).
        # Если точной базы нет, но в скобках округл. база >= 4.5 (напр. 5), она точно НЕ 1–4.4% (3s)!
        if "bfc" in exact_keys and "bfc" in pw_hb:
            pw_info = {"hb_stats": pw_hb, "base_stats": pw_base, "abilities": info.get("abilities") or set()}
            best_sc, best_i = -999, 0
            for idx, slbl in enumerate(um["stats"]):
                sc = _score_axis(slbl, pw_info, ik)
                if sc > best_sc:
                    best_sc, best_i = sc, idx
            if best_sc >= 15:
                return best_i
        rounded_pw = info.get("rounded_prewax") or {}
        rb = rounded_pw.get("bfc")
        if rb is not None:
            if rb >= 4.5:
                return "snowtiara_hi_base"
            if rb <= 4.0:
                return 0
        return None

    if not has_parens:
        return None
    pw_info = {"hb_stats": pw_hb, "base_stats": pw_base, "abilities": info.get("abilities") or set()}
    best_sc, best_i = -999, 0
    for idx, slbl in enumerate(um["stats"]):
        sc = _score_axis(slbl, pw_info, ik)
        if sc > best_sc:
            best_sc, best_i = sc, idx
    if best_sc >= 15:
        return best_i
    return None


def build_waxed_subtables(grid, tab_name):
    if not grid:
        return []
    low_name = tab_name.lower().strip()

    if len(grid) == 1:
        r0 = [c.strip() for c in grid[0] if c.strip()]
        if len(r0) >= 2 and (not is_price_cell(r0[0])) and is_price_cell(r0[1]):
            return [{"title": "Main", "cols": ["Value"], "rows": [(r0[0], [r0[1]])]}]
        for c in r0:
            if is_price_cell(c):
                return [{"title": "Main", "cols": ["Value"], "rows": [("Any stats", [c])]}]
        return []

    if low_name == "pinecone" and len(grid) >= 3:
        pol_row, ar_row = grid[0], grid[1]
        cols, cur_pol = [], ""
        for i in range(1, max(len(pol_row), len(ar_row))):
            p = pol_row[i].strip() if i < len(pol_row) else ""
            if p:
                cur_pol = p
            a = ar_row[i].strip() if i < len(ar_row) else ""
            cols.append(f"{cur_pol} / {a}".strip(" /"))
        data_rows = []
        for r in grid[2:]:
            if r and "capacity" in r[0].lower():
                vals = [r[i] if i < len(r) else "" for i in range(1, len(cols) + 1)]
                data_rows.append((r[0], vals))
        if data_rows:
            return [{"title": "Pinecone (Cap × Pollen × AR)", "cols": cols, "rows": data_rows}]

    if low_name == "beesmas tree hat":
        rows_out = []
        for r in grid[1:]:
            if len(r) >= 2 and r[0] and is_price_cell(r[1]):
                rows_out.append((r[0], [r[1]]))
            if len(r) >= 4 and r[2] and is_price_cell(r[3]):
                rows_out.append((r[2], [r[3]]))
        if rows_out:
            return [{"title": "CRAH", "cols": ["Value"], "rows": rows_out}]

    if low_name == "reindeer antlers" and len(grid) >= 4:
        cols = [c for c in grid[0][1:] if c] + [c for c in grid[2] if c]
        vals = [grid[1][i] for i in range(1, len(grid[0])) if grid[0][i]] + [c for c in grid[3] if c]
        if cols and vals:
            return [{"title": "Capacity", "cols": cols[:len(vals)], "rows": [("Base value", vals[:len(cols)])]}]

    # Rose Headband имеет особый формат пар "65 CA: 1.5-2 66 CA: 2-2.5"
    if low_name == "rose headband":
        subtables = []
        # BA HB + IRC HB + Convert Amount
        ba_cols, ba_vals = [], []
        irc_cols, irc_vals = [], []
        ca_rows = []
        for r in grid:
            joined = " ".join(r)
            if "0% ba hb" in joined.lower():
                ba_cols = [c for c in r if "ba hb" in c.lower()]
            elif "any rfp/rfc" in joined.lower() and ba_cols and not ba_vals:
                ba_vals = [c for c in r[2:] if c][:len(ba_cols)]
            elif "0% irc" in joined.lower():
                irc_cols = [c for c in r if "irc" in c.lower() and "values" not in c.lower()]
            elif "any rfp/rfc" in joined.lower() and irc_cols and not irc_vals:
                irc_vals = [c for c in r[1:] if c][:len(irc_cols)]
            for cell in r:
                for m in re.finditer(r"(\d+(?:-\d+)?\s*CA)\s*:\s*([0-9.\-+~]+|TBD)", cell, re.I):
                    ca_rows.append((m.group(1), [m.group(2)]))
        if ba_cols and ba_vals:
            subtables.append({"title": "Bee Attack HB", "cols": ba_cols, "rows": [("Rose Headband", ba_vals)]})
        if irc_cols and irc_vals:
            subtables.append({"title": "Instant Red Conversion HB", "cols": irc_cols, "rows": [("Rose Headband", irc_vals)]})
        if ca_rows:
            subtables.append({"title": "Convert Amount (CA)", "cols": ["Value"], "rows": ca_rows})
        if subtables:
            return subtables

    subtables, cur_title, cur_cols, cur_rows = [], "Main", [], []

    def _is_junk_col(col_lbl, col_vals):
        cl = col_lbl.strip().lower()
        if not cl:
            return True
        if cl in ("legend", "notes", "note", "wfc", "white field capacity", "hfic", "bp") and not any(is_price_cell(v) or "pot-dependant" in v.lower() for v in col_vals):
            return True
        if "legend" in cl or "ignore it" in cl or "garunteed" in cl or "guaranteed" in cl or len(cl) > 36:
            return True
        if not any(is_price_cell(v) or "pot-dependant" in v.lower() for v in col_vals):
            return True
        return False

    def flush():
        if cur_cols and cur_rows:
            keep_idx = [
                ci for ci, c in enumerate(cur_cols)
                if not _is_junk_col(c, [vals[ci] if ci < len(vals) else "" for _, vals in cur_rows])
            ]
            if keep_idx:
                f_cols = [cur_cols[ci] for ci in keep_idx]
                f_rows = [(rl, [vals[ci] if ci < len(vals) else "" for ci in keep_idx]) for rl, vals in cur_rows]
                subtables.append({"title": cur_title, "cols": f_cols, "rows": f_rows})

    for idx, r in enumerate(grid):
        ne_right = [c for c in r[1:] if c.strip()]
        price_cnt = sum(1 for c in ne_right if is_price_cell(c))
        is_hdr = (
            idx == 0
            or (
                len(ne_right) >= 2 and price_cnt == 0
                and any(re.search(r"[a-z]", c, re.I) for c in ne_right)
                and not any(len(c) > 32 for c in ne_right)
            )
        )
        if is_hdr:
            flush()
            cur_title = r[0].strip() or (f"Table {len(subtables) + 1}" if subtables else "Main")
            cur_cols = [c.strip() for c in r[1:] if c.strip()]
            cur_rows = []
        else:
            if not cur_cols:
                continue
            r_lbl = r[0].strip() or "Value"
            vals = [r[i].strip() if i < len(r) else "" for i in range(1, len(cur_cols) + 1)]
            if any(is_price_cell(v) or "pot-dependant" in v.lower() for v in vals):
                cur_rows.append((r_lbl, vals))
    flush()
    # Festive Wreath: разворачиваем строки вида "2 hah (Add +3-5 if ar)" в чистые пары "(no ar)" и "(with ar)" с прибавкой
    if low_name == "festive wreath" and subtables:
        for sub in subtables:
            exp_rows = []
            for r_lbl, vals in sub.get("rows", []):
                m_add = re.match(r"^(\d+\s*hah)\s*\(\s*add\s*\+?(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*if\s*ar\s*\)$", r_lbl.strip(), re.I)
                if m_add:
                    base_lbl = m_add.group(1).strip()
                    add_lo = float(m_add.group(2))
                    add_hi = float(m_add.group(3)) if m_add.group(3) else add_lo
                    exp_rows.append((f"{base_lbl} (no ar)", vals))
                    ar_vals = []
                    for v in vals:
                        _, vlo, vhi, _, ips = parse_price_info(v)
                        if vlo is not None and not ips:
                            nlo = vlo + add_lo
                            nhi = (vhi if vhi is not None else vlo) + add_hi
                            ar_vals.append(f"{fmt_num(nlo)}-{fmt_num(nhi)}" if abs(nhi - nlo) > 1e-6 else fmt_num(nlo))
                        else:
                            ar_vals.append(v)
                    exp_rows.append((f"{base_lbl} (with ar)", ar_vals))
                else:
                    exp_rows.append((r_lbl, vals))
            sub["rows"] = exp_rows
    return subtables


def extract_extra_subtables(rows, tab_name):
    """Извлекает дополнительные ветки цен, которые в таблице лежат правее или ниже блока Unwaxed."""
    low = tab_name.lower().strip()
    extras = []

    if low == "whistle":
        for i, r in enumerate(rows):
            for ci, cell in enumerate(r):
                if cell.strip().lower() == "whistle" and ci >= 3 and i + 1 < len(rows):
                    raw_cols = [c.strip() for c in r[ci + 1:] if c.strip()]
                    nxt = rows[i + 1]
                    if raw_cols and ci < len(nxt) and "melody" in nxt[ci].lower():
                        raw_vals = [nxt[ci + 1 + k].strip() if (ci + 1 + k) < len(nxt) else "" for k in range(len(raw_cols))]
                        paired = [(c, v) for c, v in zip(raw_cols, raw_vals) if is_price_cell(v) or "pot-dependant" in v.lower()]
                        if paired:
                            extras.append({"title": "Melody (+Melody)", "cols": [c for c, _ in paired], "rows": [("Melody", [v for _, v in paired])]})
                            return extras

    elif low == "candy ring":
        for i, r in enumerate(rows):
            if not r:
                continue
            r0 = r[0].strip().lower()
            if r0 in ("with hft", "hpg") and i + 1 < len(rows):
                cols = [c.strip() for c in r[1:] if c.strip()]
                nxt = rows[i + 1]
                vals = [nxt[1 + k].strip() if (1 + k) < len(nxt) else "" for k in range(len(cols))]
                title = "With HFT (+Honey From Tokens)" if r0 == "with hft" else "HPG (Honey Per Goo)"
                if cols and any(is_price_cell(v) for v in vals):
                    extras.append({"title": title, "cols": cols, "rows": [("Value", vals)]})

    elif low == "smiley sticker":
        # Ветка No HM (0 mbe / 1 mbe × 0/1/2 md HB) и ветка Blue Bomb (0.75-1)
        for i, r in enumerate(rows):
            for ci, cell in enumerate(r):
                cl = cell.strip().lower()
                if cl == "no hm":
                    cols = []
                    for c in r[ci + 1:]:
                        if not c.strip():
                            break
                        cols.append(c.strip())
                    sub_rows = []
                    for nxt in rows[i + 1:i + 4]:
                        if ci < len(nxt) and "mbe" in nxt[ci].lower():
                            vals = [nxt[ci + 1 + k].strip() if (ci + 1 + k) < len(nxt) else "" for k in range(len(cols))]
                            vals = [v if is_price_cell(v) else "TBD" for v in vals]
                            sub_rows.append((nxt[ci].strip(), vals))
                    if cols and sub_rows:
                        extras.append({"title": "No HM (no Honey Mark)", "cols": cols, "rows": sub_rows})
                elif "blue bomb" in cl and "smiley" in cl and i + 1 < len(rows):
                    nxt = rows[i + 1]
                    val = nxt[ci + 1].strip() if (ci + 1) < len(nxt) else ""
                    if is_price_cell(val):
                        extras.append({"title": "Blue Bomb", "cols": ["Blue Bomb"], "rows": [("any md", [val])]})

    elif low == "beret":
        for i, r in enumerate(rows):
            for ci, cell in enumerate(r):
                if cell.strip().lower() == "blue boost" and i + 1 < len(rows):
                    nxt = rows[i + 1]
                    if ci < len(nxt) and is_price_cell(nxt[ci]):
                        extras.append({"title": "Blue Boost", "cols": ["Value"], "rows": [("Blue Boost", [nxt[ci].strip()])]})
                        return extras

    elif low == "bead lizard":
        for i, r in enumerate(rows):
            for ci, cell in enumerate(r):
                if ci >= 5 and cell.strip().lower() == "with token link":
                    # Ищем заголовки fp правее (могут быть через 1 пустую ячейку)
                    fp_cols = [(k, r[k].strip()) for k in range(ci + 1, len(r)) if r[k].strip()]
                    if not fp_cols:
                        continue
                    lbl_col = fp_cols[0][0] - 1
                    sub_rows = []
                    for nxt in rows[i + 1:i + 5]:
                        if lbl_col < len(nxt) and "bap" in nxt[lbl_col].lower():
                            vals = [nxt[k].strip() if k < len(nxt) else "" for k, _ in fp_cols]
                            if any(is_price_cell(v) for v in vals):
                                sub_rows.append((nxt[lbl_col].strip(), vals))
                    if sub_rows:
                        extras.append({
                            "title": "Token Link + Flame Pollen (BAP)",
                            "cols": [c for _, c in fp_cols],
                            "rows": sub_rows,
                        })
                        return extras

    elif low == "sweatband":
        for i, r in enumerate(rows):
            for ci, cell in enumerate(r):
                if cell.strip().lower() == "bga values" and ci >= 6:
                    cols = [c.strip() for c in r[ci + 1:] if c.strip()]
                    sub_rows = []
                    for nxt in rows[i + 1:i + 4]:
                        if ci < len(nxt) and nxt[ci].strip():
                            vals = [nxt[ci + 1 + k].strip() if (ci + 1 + k) < len(nxt) else "" for k in range(len(cols))]
                            if any(is_price_cell(v) for v in vals):
                                sub_rows.append((nxt[ci].strip(), vals))
                    if cols and sub_rows:
                        extras.append({"title": "Blue Gather (BGA Values)", "cols": cols, "rows": sub_rows})
                        return extras

    elif low == "warm scarf":
        cap_rows = []
        for r in rows:
            for cell in r:
                cs = cell.strip()
                m_c = re.match(r"^(\d+\+?%)\s*:\s*([0-9.\-+~]+|TBD)$", cs, re.I)
                if m_c:
                    cap_rows.append((f"{m_c.group(1)} Capacity HB", [m_c.group(2)]))
        if cap_rows:
            extras.append({"title": "Capacity [HB]", "cols": ["Value"], "rows": cap_rows})

    elif low == "reindeer antlers":
        rare_rows = []
        joined = " ".join(" ".join(r) for r in rows)
        m_bl = re.search(r"baby\s*love\s*(?:is|=|:)\s*([0-9.\-+~]+)", joined, re.I)
        m_bft = re.search(r"bft\s*(?:is|=|:)\s*([~0-9.\-+]+)", joined, re.I)
        if m_bl:
            rare_rows.append(("Baby Love", [m_bl.group(1)]))
        if m_bft:
            rare_rows.append(("Bond From Treats", [m_bft.group(1)]))
        if rare_rows:
            extras.append({"title": "Rare Wax Rolls", "cols": ["Value"], "rows": rare_rows})

    return extras


def enrich_beequip_subtables(item_key, subtables):
    """
    Дополняет подтаблицы биквипов достижимыми с восками промежуточными и верхними тирами,
    упорядочивает строки (Beesmas Tree Hat), убирает мусорные ячейки ('Legend') и различает
    одноимённые ветки ('with token link' у Bead Lizard), сохраняя совместимость с LIVE_MARKET.
    """
    if not subtables:
        return subtables

    def _has_row(sub, norm_target):
        return any(norm_compact(r[0]) == norm_target for r in sub["rows"])

    def _has_col(sub, norm_target):
        return any(norm_compact(c) == norm_target for c in sub["cols"])

    def _append_rows(sub, labels):
        ncols = len(sub["cols"])
        for lb in labels:
            if not _has_row(sub, norm_compact(lb)):
                sub["rows"].append((lb, ["TBD"] * ncols))

    def _insert_row_after(sub, after_norm, new_label):
        if _has_row(sub, norm_compact(new_label)):
            return
        ncols = len(sub["cols"])
        for i, (rl, _) in enumerate(sub["rows"]):
            if norm_compact(rl) == after_norm:
                sub["rows"].insert(i + 1, (new_label, ["TBD"] * ncols))
                return
        sub["rows"].append((new_label, ["TBD"] * ncols))

    def _append_cols(sub, labels):
        for lb in labels:
            if not _has_col(sub, norm_compact(lb)):
                sub["cols"].append(lb)
                for _, vals in sub["rows"]:
                    vals.append("TBD")

    def _insert_col_after(sub, after_norm, new_label):
        if _has_col(sub, norm_compact(new_label)):
            return
        for i, cl in enumerate(sub["cols"]):
            if norm_compact(cl) == after_norm:
                sub["cols"].insert(i + 1, new_label)
                for _, vals in sub["rows"]:
                    while len(vals) < i + 1:
                        vals.append("TBD")
                    vals.insert(i + 1, "TBD")
                return
        _append_cols(sub, [new_label])

    # Базовая нормализация длины строк и очистка артефактов таблицы ('Legend', пустых ячеек)
    for sub in subtables:
        ncols = len(sub.get("cols") or [])
        cleaned_rows = []
        for rl, vals in sub.get("rows") or []:
            vlist = list(vals[:ncols])
            while len(vlist) < ncols:
                vlist.append("TBD")
            clean_v = []
            for v in vlist:
                vs = str(v or "").strip()
                clean_v.append("TBD" if (not vs or vs.lower() == "legend") else vs)
            cleaned_rows.append((rl, clean_v))
        sub["rows"] = cleaned_rows

    ik = norm_compact(item_key)
    if ik == "sweatband":
        for sub in subtables:
            tl = sub["title"].lower()
            if "wga" in tl:
                _append_rows(sub, ["2wp HB", "3wp HB"])
                _append_cols(sub, ["30 wga"])
            elif "rga" in tl:
                _append_rows(sub, ["2rp HB", "3rp HB"])
                _append_cols(sub, ["30 rga"])
            elif "bga" in tl:
                _append_rows(sub, ["2bp HB", "3bp HB"])
                _append_cols(sub, ["30 BGA"])
    elif ik == "thimble":
        for sub in subtables:
            _insert_col_after(sub, "2cr", "3 CR")
            _append_rows(sub, ["1.02x crah", "1.03x crah"])
    elif ik == "roseheadband":
        for sub in subtables:
            tl = sub["title"].lower()
            if "bee attack" in tl:
                _insert_col_after(sub, "0bahb", "1% BA HB")
            elif "instant red" in tl:
                _insert_col_after(sub, "0irc", "1% IRC")
    elif ik == "pinkshades":
        for sub in subtables:
            _insert_col_after(sub, "0scp", "1scp")
    elif ik == "camphorlipbalm":
        for sub in subtables:
            if sub["title"].lower() == "main":
                _insert_row_after(sub, "0gbp", "1 gbp")
    elif ik == "smileysticker":
        for sub in subtables:
            tl = sub["title"].lower()
            if "with hm" in tl:
                _append_cols(sub, ["2 MD HB With HM"])
            elif "no hm" in tl:
                _append_cols(sub, ["3md HB"])
    elif ik == "beesmastreehat":
        for sub in subtables:
            def _crah_sort_key(pair):
                rl = pair[0].lower()
                if "<" in rl:
                    return -1.0
                m = re.search(r"(\d+(?:\.\d+)?)", rl)
                return float(m.group(1)) if m else 999.0
            sub["rows"].sort(key=_crah_sort_key)
            _append_rows(sub, ["7.9-8.0 crah", "8.1+ crah"])
    elif ik == "poinsettia":
        for sub in subtables:
            _append_cols(sub, ["15rp", "16rp"])
    elif ik == "beadlizard":
        for sub in subtables:
            tl = sub["title"].lower()
            if tl == "main":
                _append_rows(sub, ["3bp"])
            elif tl == "with token link":
                cols_j = " ".join(sub["cols"]).lower()
                rows_j = " ".join(r[0] for r in sub["rows"]).lower()
                if "gfc" in cols_j:
                    sub["title"] = "With Token Link (GFC / Flame)"
                elif "bap" in rows_j:
                    sub["title"] = "With Token Link (GBC / BAP)"
                    _append_cols(sub, ["18gbc", "19gbc", "20gbc"])
                else:
                    sub["title"] = "With Token Link (GBC / Bubble)"
    elif ik == "snowtiara":
        for sub in subtables:
            _append_rows(sub, ["5.3-5.8 WFC", "5.9+ WFC"])
            _append_cols(sub, ["7.0 bfc", "7.1+ bfc"])
    elif ik == "thumbtack":
        for sub in subtables:
            _append_cols(sub, ["2 bee attack"])
    elif ik == "electriccandle":
        for sub in subtables:
            _append_cols(sub, ["3 FP%", "4 FP%"])
    elif ik == "bandage":
        for sub in subtables:
            _append_rows(sub, ["1.02x Bee Attack", "1.03x Bee Attack"])
    elif ik == "beret":
        for sub in subtables:
            if sub["title"].lower() == "main":
                _append_rows(sub, ["3 Capacity"])
                _append_cols(sub, ["5 BFC"])
    elif ik == "bubblelight":
        for sub in subtables:
            _append_rows(sub, ["3 BMS"])
            _append_cols(sub, ["4 BP"])
    elif ik == "paperclip":
        for sub in subtables:
            if "token link" in sub["title"].lower():
                _append_rows(sub, ["6 atl", "7 atl"])
    elif ik == "kazoo":
        for sub in subtables:
            _append_rows(sub, ["3 scp"])
            _append_cols(sub, ["8crp"])
    elif ik == "candyring":
        for sub in subtables:
            if "with hft" in sub["title"].lower():
                _append_cols(sub, ["4 hpg", "5+ hpg"])
    elif ik == "whistle":
        for sub in subtables:
            if "melody" in sub["title"].lower():
                _insert_col_after(sub, "4scp", "5scp")
    elif ik == "pinecone":
        for sub in subtables:
            _append_cols(sub, ["12% Pollen / no AR", "12% Pollen / AR", "12% Pollen / 2 AR"])
    elif ik == "elfcap":
        for sub in subtables:
            _append_cols(sub, ["6.6+ crah"])
            _append_rows(sub, ["9 hah"])
    return subtables


def split_beequip_sections(rows, tab_name):
    if not rows:
        return [], [], {}, None, [], []
    max_c = max(len(r) for r in rows)
    grid = [r + [""] * (max_c - len(r)) for r in rows]
    low_tab = tab_name.lower().strip()

    h_split = None
    row0_low = [c.lower().strip() for c in grid[0]]
    for c_idx in range(2, len(row0_low)):
        if "unwaxed" in row0_low[c_idx] or row0_low[c_idx] in ("lip balm", low_tab):
            h_split = c_idx
            break
    if h_split is None:
        for r_i in range(min(5, len(grid))):
            for c_idx in range(4, len(grid[r_i])):
                if "unwaxed" in grid[r_i][c_idx].lower().strip() and c_idx >= 5:
                    h_split = c_idx
                    break
            if h_split is not None:
                break

    waxed_raw, unwaxed_raw, notes = [], [], []
    if low_tab == "bead lizard" and h_split is not None:
        # У Bead Lizard блок Unwaxed только на строках 0..4 справа, а ниже (строки 5..19) таблицы широкие до col 9!
        for r_idx, r in enumerate(grid):
            if r_idx <= 4:
                lp, rp = r[:h_split], r[h_split:]
                if any(c.strip() for c in lp):
                    waxed_raw.append(lp)
                if any(c.strip() for c in rp):
                    unwaxed_raw.append(rp)
            else:
                # Отрезаем только правую боковую подтаблицу/легенду после пустого столбца (col >= 6)
                cut = len(r)
                for ci in range(5, len(r)):
                    if r[ci].strip() == "" and ci + 1 < len(r) and r[ci + 1].strip():
                        if any(kw in " ".join(r[ci + 1:]).lower() for kw in ("legend", "with token link", "0bap", "1bap", "2 bap")):
                            cut = ci
                            break
                lp = r[:cut]
                if any(c.strip() for c in lp):
                    waxed_raw.append(lp)
    elif low_tab == "sweatband":
        # У Sweatband справа на строках 3..5 лежит BGA Values — отделим её, чтобы не мешалась в RGA Values
        for r in grid:
            cut = len(r)
            for ci in range(6, len(r)):
                if r[ci].strip() == "" and ci + 1 < len(r) and r[ci + 1].strip():
                    cut = ci
                    break
            lp = r[:cut]
            if any(c.strip() for c in lp):
                waxed_raw.append(lp)
    elif h_split is not None:
        unw_start = h_split
        if len(grid) > 1 and h_split > 0:
            if grid[1][h_split - 1].lower().strip() in ("value", "unwaxed value", "0-2 pot: 0", "0 rba"):
                unw_start = h_split - 1
        for r in grid:
            lp, rp = r[:unw_start], r[unw_start:]
            if any(c.strip() for c in lp):
                waxed_raw.append(lp)
            if any(c.strip() for c in rp):
                unwaxed_raw.append(rp)
    else:
        v_split = None
        for r_idx in range(1, len(grid)):
            if grid[r_idx][0].lower().strip().startswith("unwaxed"):
                v_split = r_idx
                break
        if v_split is not None:
            waxed_raw, unwaxed_raw = grid[:v_split], grid[v_split:]
        else:
            waxed_raw = grid

    for r in rows:
        for c in r:
            cs = c.strip()
            if len(cs) > 42 and not is_price_cell(cs) and cs not in notes:
                notes.append(cs)

    def clean_sec(sec):
        out = []
        for r in sec:
            ne = [c.strip() for c in r if c.strip()]
            if not ne:
                continue
            lj = " ".join(ne).lower()
            if lj.startswith("legend") and len(ne) <= 2:
                continue
            if len(ne) == 1 and len(ne[0]) > 38:
                continue
            if "scroll right" in lj or "hiiiii" in lj:
                continue
            out.append(r)
        return trim_grid(out)

    waxed_grid = clean_sec(waxed_raw)
    unwaxed_grid = clean_sec(unwaxed_raw)
    unwaxed_by_pot = extract_unwaxed_by_pot(rows, unwaxed_grid)
    unwaxed_matrix = extract_unwaxed_matrix(rows, unwaxed_grid, tab_name)
    subtables = build_waxed_subtables(waxed_grid, tab_name)
    if low_tab == "smiley sticker" and subtables:
        subtables[0]["title"] = "With HM (Honey Mark)"
    elif low_tab == "candy ring" and subtables:
        subtables[0]["title"] = "HAH (Honey At Hive)"
    elif low_tab == "sweatband" and subtables:
        subtables[0]["title"] = "White Gather (WGA Values)"
        for _st in subtables[1:]:
            if _st.get("title", "").lower() == "rga values":
                _st["title"] = "Red Gather (RGA Values)"
    elif low_tab == "autumn sunhat" and subtables:
        if subtables[0].get("title", "").lower() == "main":
            subtables[0]["title"] = "White Field Capacity (WFC)"
        for _st in subtables[1:]:
            if _st.get("title", "").lower() == "wp values":
                _st["title"] = "White Pollen (WP Values)"
    subtables.extend(extract_extra_subtables(rows, tab_name))
    enrich_beequip_subtables(tab_name, subtables)

    all_text = " ".join(" ".join(r) for r in rows).lower()
    tokens = set(re.findall(r"[a-z]{2,5}", all_text))
    legend_lines = [f"{k.upper()} — {ABBR_RU[k]}" for k in ABBR_RU if k in tokens]
    return subtables, unwaxed_grid, unwaxed_by_pot, unwaxed_matrix, notes[:4], legend_lines


# ───────────── Загрузчик Google Sheets через htmlview (текст + иконки <img>) ─────────────
class HtmlTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_tbody = self.in_tr = self.in_cell = False
        self.cur_colspan = 1
        self.rows, self.cur_row, self.cur_cell = [], [], []
        self.img_rows, self.cur_img_row, self.cur_cell_imgs = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self.in_tbody = True
        elif tag == "tr" and self.in_tbody:
            self.in_tr, self.cur_row, self.cur_img_row = True, [], []
        elif tag == "td" and self.in_tr:
            self.in_cell, self.cur_cell, self.cur_cell_imgs = True, [], []
            try:
                self.cur_colspan = max(1, int(dict(attrs).get("colspan", 1)))
            except ValueError:
                self.cur_colspan = 1
        elif tag == "br" and self.in_cell:
            self.cur_cell.append(" ")
        elif tag == "img" and self.in_cell:
            ad = dict(attrs)
            src_url = (ad.get("src") or "").strip()
            if src_url.startswith("//"):
                src_url = "https:" + src_url
            if src_url.startswith("http://") or src_url.startswith("https://"):
                self.cur_cell_imgs.append(src_url)

    def handle_endtag(self, tag):
        if tag == "tbody":
            self.in_tbody = False
        elif tag == "td" and self.in_cell:
            self.in_cell = False
            self.cur_row.append(" ".join("".join(self.cur_cell).split()))
            best_img = ""
            if self.cur_cell_imgs:
                non_emoji = [u for u in self.cur_cell_imgs if "emoji" not in u.lower() and "twemoji" not in u.lower()]
                best_img = (non_emoji or self.cur_cell_imgs)[-1]
            self.cur_img_row.append(best_img)
            if self.cur_colspan > 1:
                self.cur_row.extend([""] * (self.cur_colspan - 1))
                self.cur_img_row.extend([""] * (self.cur_colspan - 1))
        elif tag == "tr" and self.in_tr:
            self.in_tr = False
            while self.cur_row and self.cur_row[-1] == "" and (not self.cur_img_row or self.cur_img_row[-1] == ""):
                self.cur_row.pop()
                if self.cur_img_row:
                    self.cur_img_row.pop()
            if any(self.cur_row) or any(self.cur_img_row):
                self.rows.append(self.cur_row)
                self.img_rows.append(self.cur_img_row)

    def handle_data(self, data):
        if self.in_cell:
            self.cur_cell.append(data)


def fetch_url(url, timeout=20):
    req = urllib.request.Request(url, headers=HTTP_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def extract_icon_urls_from_tab(tab_name, rows, img_rows):
    """Извлекает словарь {item_key: img_url} из строк текста и <img> конкретной вкладки таблицы."""
    out = {}
    low_tab = tab_name.lower().strip()
    if not rows or not img_rows:
        return out

    # 1. Обзорная вкладка биквипов: "Paper angel 🎄" + иконка в той же или следующей ячейке
    if low_tab == "beequip value list":
        bq_aliases = {
            "pinecone": "pinecone", "snowglobe": "snowglobe",
            "camphorlipbalm": "camphorlipbalm", "lipbalm": "camphorlipbalm",
            "thumbtack": "thumbtack", "paperangel": "paperangel",
        }
        for r_idx, row in enumerate(rows):
            irow = img_rows[r_idx] if r_idx < len(img_rows) else []
            for c_idx, cell in enumerate(row):
                cs = cell.strip()
                if not cs or len(cs) > 40 or "and more" in cs.lower() or "last updated" in cs.lower():
                    continue
                k = norm_compact(re.sub(r"\([^)]*\)", "", cs))
                if len(k) < 3 or k in NON_ITEM_WORDS:
                    continue
                k = bq_aliases.get(k, k)
                url = ""
                if c_idx < len(irow) and irow[c_idx]:
                    url = irow[c_idx]
                elif c_idx + 1 < len(irow) and irow[c_idx + 1]:
                    url = irow[c_idx + 1]
                if url and k not in out:
                    out[k] = url
        return out

    # 2. Категорийные вкладки (стикеры, кубы, штампы, ваучеры, сервисы): [Название] [Иконка] [Цена]
    if low_tab in CATEGORY_TABS:
        for r_idx, row in enumerate(rows):
            irow = img_rows[r_idx] if r_idx < len(img_rows) else []
            i, n = 0, len(row)
            while i < n:
                cell = row[i].strip()
                low = cell.lower()
                if not cell or low in NON_ITEM_WORDS or is_price_cell(cell) or len(cell) > 48 or cell.endswith("."):
                    i += 1
                    continue
                url = ""
                step = 1
                if i + 2 < n and row[i + 1].strip() == "" and is_price_cell(row[i + 2]):
                    url = (irow[i + 1] if i + 1 < len(irow) else "") or (irow[i] if i < len(irow) else "")
                    step = 3
                elif i + 1 < n and is_price_cell(row[i + 1]):
                    url = irow[i] if i < len(irow) else ""
                    step = 2
                if url:
                    clean_name = re.sub(r"\s+", " ", cell).strip()
                    key = norm_compact(re.sub(r"\s*\([^)]*\)", "", clean_name))
                    if key and key not in out:
                        out[key] = url
                i += step
    return out


_UPDATE_META_LOCK = threading.Lock()


def load_update_meta():
    with _UPDATE_META_LOCK:
        if os.path.isfile(UPDATE_META_PATH):
            try:
                with open(UPDATE_META_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {}


def save_update_meta(meta):
    """Атомарно сохраняет update_meta.json, сохраняя ключи, записанные лаунчером (например bad_versions)."""
    if not isinstance(meta, dict):
        return
    with _UPDATE_META_LOCK:
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            disk = {}
            if os.path.isfile(UPDATE_META_PATH):
                try:
                    with open(UPDATE_META_PATH, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    if isinstance(d, dict):
                        disk = d
                except Exception:
                    disk = {}
            merged = dict(disk)
            merged.update(meta)
            tmp = UPDATE_META_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False, indent=2)
            os.replace(tmp, UPDATE_META_PATH)
        except Exception:
            pass


def patch_update_meta(updates):
    """Потокобезопасно обновляет только указанные ключи в update_meta.json."""
    if not isinstance(updates, dict) or not updates:
        return {}
    with _UPDATE_META_LOCK:
        cur = {}
        if os.path.isfile(UPDATE_META_PATH):
            try:
                with open(UPDATE_META_PATH, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    cur = d
            except Exception:
                cur = {}
        cur.update(updates)
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            tmp = UPDATE_META_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cur, f, ensure_ascii=False, indent=2)
            os.replace(tmp, UPDATE_META_PATH)
        except Exception:
            pass
        return cur


def extract_sheet_sig_from_tabs(raw_tabs):
    """Извлекает компактную подпись дат обновления ('Last updated') с обзорных вкладок."""
    if not raw_tabs:
        return ""
    norm_tabs = {clean_tab_name(k).lower(): v for k, v in raw_tabs.items()}
    parts = []
    for tn in ("beequip value list", "stickers value list"):
        rows = norm_tabs.get(tn, [])
        found = ""
        for r in rows:
            for c in r:
                if "last updated" in str(c).lower():
                    found = " ".join(str(c).split()).strip()
                    break
            if found:
                break
        if found:
            parts.append(f"{tn}:{found}")
    return " | ".join(parts)


def _fetch_tab_list():
    main_html = fetch_url(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/htmlview", timeout=15).decode("utf-8", "replace")
    matches = re.findall(r'items\.push\(\{name:\s*"((?:\\.|[^"\\])*)"[^}]*?gid:\s*"(\d+)"', main_html)
    if not matches:
        raise RuntimeError("Не удалось получить список вкладок таблицы")
    tabs = []
    for raw_name, gid in matches:
        try:
            name = clean_tab_name(json.loads(f'"{raw_name}"'))
        except Exception:
            name = clean_tab_name(raw_name)
        tabs.append((name, gid))
    return tabs


def _fetch_single_tab(name, gid):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/htmlview/sheet?headers=false&gid={gid}"
    html = fetch_url(url, timeout=15).decode("utf-8", "replace")
    p = HtmlTableParser()
    p.feed(html)
    return name, p.rows, extract_icon_urls_from_tab(name, p.rows, p.img_rows)


def download_all_tabs(progress_cb=None, only_icon_tabs=False):
    all_tabs = _fetch_tab_list()
    icon_tab_set = set(CATEGORY_TABS.keys()) | {"beequip value list"}
    to_fetch = [(n, g) for n, g in all_tabs if (not only_icon_tabs or n.lower() in icon_tab_set)]

    result, icon_urls = {}, {}
    total = len(to_fetch)
    done = 0
    prefix = "Поиск иконок" if only_icon_tabs else "Обновление цен"

    with ThreadPoolExecutor(max_workers=5) as pool:
        futs = {pool.submit(_fetch_single_tab, n, g): n for n, g in to_fetch}
        for fut in as_completed(futs):
            done += 1
            try:
                name, rows, found_urls = fut.result()
                if not only_icon_tabs:
                    result[name] = rows
                for k, u in found_urls.items():
                    if k not in icon_urls:
                        icon_urls[k] = u
                if progress_cb and (done % 3 == 0 or done == total):
                    progress_cb(f"{prefix}: {done}/{total} ({name})…")
            except Exception:
                pass

    if not only_icon_tabs and result:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    if icon_urls:
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(ICON_URLS_PATH, "w", encoding="utf-8") as f:
                json.dump(icon_urls, f, ensure_ascii=False, indent=1)
        except Exception:
            pass
    return result, icon_urls


def smart_sync_tabs(local_sig="", last_full_sync=0.0, force=False, progress_cb=None):
    """
    Умное обновление без лишних повторных скачиваний:
      1) Сначала скачивает только 2 обзорные вкладки и сверяет дату 'Last updated' (~0.5 сек).
      2) Если дата не менялась и с прошлой полной синхронизации прошло <24 ч (и не нажато Shift+↻) —
         возвращает ("up_to_date", ...) и НЕ трогает остальные ~50 вкладок.
      3) Если цены обновились (или force=True) — параллельно докачивает оставшиеся вкладки за 2–3 сек
         (обзорные переиспользуются без повторной загрузки!).
    """
    if progress_cb:
        progress_cb("Проверка обновлений цен…")
    all_tabs = _fetch_tab_list()
    overview_names = {"beequip value list", "stickers value list"}
    overview_tabs = [(n, g) for n, g in all_tabs if n.lower() in overview_names]

    result, icon_urls = {}, {}
    if overview_tabs:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = [pool.submit(_fetch_single_tab, n, g) for n, g in overview_tabs]
            for fut in as_completed(futs):
                try:
                    name, rows, found_urls = fut.result()
                    result[name] = rows
                    for k, u in found_urls.items():
                        if k not in icon_urls:
                            icon_urls[k] = u
                except Exception:
                    pass

    remote_sig = extract_sheet_sig_from_tabs(result)
    now = time.time()
    age = now - float(last_full_sync or 0.0)
    if (not force) and local_sig and remote_sig and (remote_sig == local_sig) and (age < FULL_RESYNC_INTERVAL):
        return "up_to_date", None, icon_urls, remote_sig

    # Цены обновились (или прошло >24 ч / force=True) — качаем остальные вкладки параллельно
    already = {k.lower() for k in result.keys()}
    remaining = [(n, g) for n, g in all_tabs if n.lower() not in already]
    total = len(all_tabs)
    done = len(result)

    with ThreadPoolExecutor(max_workers=5) as pool:
        futs = {pool.submit(_fetch_single_tab, n, g): n for n, g in remaining}
        for fut in as_completed(futs):
            done += 1
            try:
                name, rows, found_urls = fut.result()
                result[name] = rows
                for k, u in found_urls.items():
                    if k not in icon_urls:
                        icon_urls[k] = u
                if progress_cb and (done % 4 == 0 or done == total):
                    progress_cb(f"Обновление цен: {done}/{total} ({name})…")
            except Exception:
                pass

    if result:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
    if icon_urls:
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(ICON_URLS_PATH, "w", encoding="utf-8") as f:
                json.dump(icon_urls, f, ensure_ascii=False, indent=1)
        except Exception:
            pass
    return "updated", result, icon_urls, (remote_sig or local_sig)



# ───────────── Визуальное сравнение иконок (альфа-маска + BFS без фона, 16×16) ─────────────
_W16 = [1.35 if (4 <= (i % 16) < 12 and 4 <= (i // 16) < 12) else 1.0 for i in range(256)]
_SIG_N = 16


def _is_roblox_gray_px(r, g, b):
    """Холодный серый фон Roblox-карточки (#6A737E..#D6DCE2) или светло-голубой фон карточки bsstrades (#D4E6F8)."""
    mx = r if r >= g and r >= b else (g if g >= b else b)
    mn = r if r <= g and r <= b else (g if g <= b else b)
    luma = (r + g + b) // 3
    if (mx - mn) <= 28 and 96 <= luma <= 218 and (b >= r - 12):
        return True
    # Светло-голубой фон карточки bsstrades.com (отличается от чисто-белой бумаги Paper Angel / Smiley Sticker тем, что B ощутимо > R)
    if (b - r) >= 14 and (mx - mn) <= 44 and 195 <= luma <= 246:
        return True
    return False


def _hydrate_sig_v2(rgb_bytes, mask_bytes, ar):
    """Досчитывает быстрые градиенты (gx, gy) и 8-биновую цветовую гистограмму (hh) из 16x16 rgb+mask."""
    n = _SIG_N
    nn = n * n
    if not rgb_bytes or not mask_bytes or len(rgb_bytes) != nn * 3 or len(mask_bytes) != nn:
        return None
    luma = [128.0] * nn
    hue_bins = [0.0] * 8  # 0..5: 60° hue sectors, 6: dark/black outline, 7: neutral gray/white
    fg_n = 0
    for i in range(nn):
        a = mask_bytes[i]
        r, g, b = rgb_bytes[i * 3], rgb_bytes[i * 3 + 1], rgb_bytes[i * 3 + 2]
        if a >= 96:
            luma[i] = 0.299 * r + 0.587 * g + 0.114 * b
        if a >= 110:
            fg_n += 1
            mx = r if r >= g and r >= b else (g if g >= b else b)
            mn = r if r <= g and r <= b else (g if g <= b else b)
            d = mx - mn
            if mx < 65:
                hue_bins[6] += 1.0
            elif d < 24 or (mx > 0 and d / float(mx) < 0.18):
                hue_bins[7] += 1.0
            else:
                if mx == r:
                    h_deg = (60.0 * ((g - b) / float(d))) % 360.0
                elif mx == g:
                    h_deg = 60.0 * ((b - r) / float(d) + 2.0)
                else:
                    h_deg = 60.0 * ((r - g) / float(d) + 4.0)
                hue_bins[int(h_deg // 60.0) % 6] += 1.0
    if fg_n < 8:
        return None
    hh = [x / float(fg_n) for x in hue_bins]
    gx = [0.0] * nn
    gy = [0.0] * nn
    gmag = 0.0
    for y in range(1, n - 1):
        ro = y * n
        for x in range(1, n - 1):
            idx = ro + x
            dx = luma[idx + 1] - luma[idx - 1]
            dy = luma[idx + n] - luma[idx - n]
            gx[idx] = dx
            gy[idx] = dy
            gmag += math.hypot(dx, dy)
    gnorm = max(1.0, gmag / float((n - 2) * (n - 2)))
    gx_b = [max(-127, min(127, int(round(v / gnorm * 32.0)))) for v in gx]
    gy_b = [max(-127, min(127, int(round(v / gnorm * 32.0)))) for v in gy]
    return {
        "rgb": bytes(rgb_bytes),
        "mask": bytes(mask_bytes),
        "gx": gx_b,
        "gy": gy_b,
        "hh": hh,
        "ar": round(float(ar), 3),
    }


def _extract_fg_bbox_v2(mv, w, h, is_template=False):
    """
    Изолирует чистый силуэт иконки от:
      - прозрачного фона (PNG-эталоны)
      - двойного светло-серого/тёмно-серого вертикально-градиентного бокса Roblox-карточек
      - синих градиентов bsstrades.com, жёлтых карточек стикеров и тёмного фона Discord
    Дополнительно отбрасывает тонкие 1-2px рамки скруглённых боксов и обрезки соседних окон/букв.
    """
    step = max(1, (w * h) // 380)
    trans_cnt = tot = 0
    for idx in range(0, w * h, step):
        tot += 1
        if mv[idx * 4 + 3] < 128:
            trans_cnt += 1
    has_alpha = (trans_cnt >= max(4, int(tot * 0.05)))

    if has_alpha:
        fg = bytearray(1 if mv[i * 4 + 3] >= 128 else 0 for i in range(w * h))
    else:
        bg = bytearray(w * h)
        q = deque()

        def grad_at(x, y):
            o = (y * w + x) * 4
            r, g, b = mv[o], mv[o + 1], mv[o + 2]
            gmax = 0
            if x > 0:
                no = o - 4
                d = abs(r - mv[no]) + abs(g - mv[no + 1]) + abs(b - mv[no + 2])
                if d > gmax:
                    gmax = d
            if x + 1 < w:
                no = o + 4
                d = abs(r - mv[no]) + abs(g - mv[no + 1]) + abs(b - mv[no + 2])
                if d > gmax:
                    gmax = d
            if y > 0:
                no = o - w * 4
                d = abs(r - mv[no]) + abs(g - mv[no + 1]) + abs(b - mv[no + 2])
                if d > gmax:
                    gmax = d
            if y + 1 < h:
                no = o + w * 4
                d = abs(r - mv[no]) + abs(g - mv[no + 1]) + abs(b - mv[no + 2])
                if d > gmax:
                    gmax = d
            return gmax

        # Определяем доминирующий цвет фона по периметру (левый/правый/нижний/верхний края),
        # чтобы при обрезанном верхнем крае иконки НЕ сеять заливку внутрь самой иконки!
        br_l, bg_l, bb_l, b_luma = [], [], [], []
        for x in range(0, w, max(1, w // 20)):
            for y in (0, h - 1):
                o = (y * w + x) * 4
                br_l.append(mv[o]); bg_l.append(mv[o + 1]); bb_l.append(mv[o + 2])
                b_luma.append((mv[o] + mv[o + 1] + mv[o + 2]) // 3)
        for y in range(0, h, max(1, h // 20)):
            for x in (0, w - 1):
                o = (y * w + x) * 4
                br_l.append(mv[o]); bg_l.append(mv[o + 1]); bb_l.append(mv[o + 2])
                b_luma.append((mv[o] + mv[o + 1] + mv[o + 2]) // 3)
        br_l.sort(); bg_l.sort(); bb_l.sort(); b_luma.sort()
        bm = len(b_luma) // 2
        dom_r, dom_g, dom_b = (br_l[bm], bg_l[bm], bb_l[bm]) if b_luma else (140, 145, 152)
        dark_bg = (b_luma[bm] < 78) if b_luma else False
        dom_gray = (not dark_bg) and _is_roblox_gray_px(dom_r, dom_g, dom_b)

        def try_seed(x, y):
            p = y * w + x
            if bg[p]:
                return
            o = p * 4
            r, g, b = mv[o], mv[o + 1], mv[o + 2]
            if not dark_bg and max(r, g, b) < 72:
                return
            if grad_at(x, y) > 48:
                return
            # Не сеем заливку в чужой цвет (напр. в обрезанную сверху цветную/белую иконку у y=0!)
            if dom_gray:
                if not _is_roblox_gray_px(r, g, b):
                    return
                if y == 0 and abs(((r + g + b) // 3) - b_luma[bm]) > 35:
                    return
            else:
                if (abs(r - dom_r) + abs(g - dom_g) + abs(b - dom_b)) > 95:
                    return
            bg[p] = 1
            q.append((p, r, g, b))

        for x in range(w):
            try_seed(x, 0)
            try_seed(x, h - 1)
        for y in range(h):
            try_seed(0, y)
            try_seed(w - 1, y)

        # 4 внутренние точки в углах бокса (перепрыгивают внешнюю светло-серую рамку внутрь тёмно-серого бокса Roblox!)
        if not is_template:
            ix = max(3, int(w * 0.12))
            iy = max(3, int(h * 0.12))
            for sx, sy in ((ix, iy), (w - 1 - ix, iy), (ix, h - 1 - iy), (w - 1 - ix, h - 1 - iy)):
                if 0 <= sx < w and 0 <= sy < h:
                    p = sy * w + sx
                    if not bg[p]:
                        o = p * 4
                        r, g, b = mv[o], mv[o + 1], mv[o + 2]
                        if _is_roblox_gray_px(r, g, b) and grad_at(sx, sy) <= 26:
                            bg[p] = 1
                            q.append((p, r, g, b))

        while q:
            p, sr, sg, sb = q.popleft()
            cx, cy = p % w, p // w
            o0 = p * 4
            r, g, b = mv[o0], mv[o0 + 1], mv[o0 + 2]
            s_gray = _is_roblox_gray_px(sr, sg, sb)
            s_luma = (sr + sg + sb) // 3
            for np in (p - 1 if cx > 0 else -1, p + 1 if cx + 1 < w else -1,
                       p - w if cy > 0 else -1, p + w if cy + 1 < h else -1):
                if np < 0 or bg[np]:
                    continue
                no = np * 4
                nr, ng, nb = mv[no], mv[no + 1], mv[no + 2]
                if not dark_bg and max(nr, ng, nb) < 76:
                    continue
                if dark_bg and max(nr, ng, nb) < 42 and (abs(nr - sr) + abs(ng - sg) + abs(nb - sb)) > 32:
                    continue
                step_d = abs(nr - r) + abs(ng - g) + abs(nb - b)
                seed_d = abs(nr - sr) + abs(ng - sg) + abs(nb - sb)
                if s_gray:
                    if _is_roblox_gray_px(nr, ng, nb) and (step_d <= 24 or seed_d <= 38):
                        if s_luma < 175 and ((nr + ng + nb) // 3) > 210:
                            continue
                        bg[np] = 1
                        q.append((np, sr, sg, sb))
                else:
                    if step_d <= 20 and seed_d <= 120:
                        bg[np] = 1
                        q.append((np, sr, sg, sb))

        fg = bytearray(0 if bg[i] else 1 for i in range(w * h))

        # Фильтрация связных компонент: отбрасываем тонкую рамку-ободок бокса и обрезки текста/окон на краю!
        if not is_template:
            comp_id = [-1] * (w * h)
            comps = []
            em = max(3, int(min(w, h) * 0.08))
            for i in range(w * h):
                if fg[i] and comp_id[i] < 0:
                    cid = len(comps)
                    cq = deque([i])
                    comp_id[i] = cid
                    cnt = 0
                    sx = sy = 0
                    mx1, my1, mx2, my2 = w, h, 0, 0
                    while cq:
                        cp = cq.popleft()
                        cx, cy = cp % w, cp // w
                        cnt += 1
                        sx += cx
                        sy += cy
                        if cx < mx1:
                            mx1 = cx
                        if cx > mx2:
                            mx2 = cx
                        if cy < my1:
                            my1 = cy
                        if cy > my2:
                            my2 = cy
                        for np in (cp - 1 if cx > 0 else -1, cp + 1 if cx + 1 < w else -1,
                                   cp - w if cy > 0 else -1, cp + w if cy + 1 < h else -1):
                            if np >= 0 and fg[np] and comp_id[np] < 0:
                                comp_id[np] = cid
                                cq.append(np)
                    bw_c = mx2 - mx1 + 1
                    bh_c = my2 - my1 + 1
                    fill_r = cnt / float(max(1, bw_c * bh_c))
                    edges_touched = int(mx1 <= em) + int(mx2 >= w - 1 - em) + int(my1 <= em) + int(my2 >= h - 1 - em)
                    is_frame_ring = (fill_r < 0.25 and edges_touched >= 2 and (bw_c > w * 0.68 or bh_c > h * 0.68))
                    cx_m = sx / float(cnt)
                    cy_m = sy / float(cnt)
                    is_edge_strip = (
                        (mx2 <= int(w * 0.14)) or (mx1 >= int(w * 0.84))
                        or (my2 <= int(h * 0.12)) or (my1 >= int(h * 0.88))
                        or (edges_touched >= 1 and (bw_c <= max(3, int(w * 0.08)) or bh_c <= max(3, int(h * 0.08))))
                    )
                    dist_c = math.hypot((cx_m - w * 0.5) / max(1.0, w * 0.5), (cy_m - h * 0.5) / max(1.0, h * 0.5))
                    c_score = cnt * max(0.15, 1.35 - 0.65 * dist_c)
                    comps.append((c_score, cnt, cid, is_frame_ring, is_edge_strip, mx1, my1, mx2, my2))

            if comps:
                valid = [c for c in comps if not c[3] and not c[4] and c[1] >= 12]
                if not valid:
                    valid = [c for c in comps if not c[3] and c[1] >= 10]
                if not valid:
                    valid = comps
                valid.sort(reverse=True)
                main = valid[0]
                main_cnt = main[1]
                keep = {main[2]}
                m_x1, m_y1, m_x2, m_y2 = main[5], main[6], main[7], main[8]
                for c in valid[1:]:
                    if c[1] >= max(10, int(main_cnt * 0.08)):
                        if not (c[7] < m_x1 - w * 0.22 or c[5] > m_x2 + w * 0.22 or c[8] < m_y1 - h * 0.22 or c[6] > m_y2 + h * 0.22):
                            keep.add(c[2])
                for i in range(w * h):
                    if fg[i] and comp_id[i] not in keep:
                        fg[i] = 0

    # Плотная рамка объекта
    row_cnt = [0] * h
    col_cnt = [0] * w
    fg_count = 0
    for y in range(h):
        ro = y * w
        rc = 0
        for x in range(w):
            if fg[ro + x]:
                rc += 1
                col_cnt[x] += 1
        row_cnt[y] = rc
        fg_count += rc

    if fg_count < max(10, int(w * h * 0.015)):
        return None
    min_line = max(1, int(min(w, h) * 0.03))
    ys = [y for y in range(h) if row_cnt[y] >= min_line]
    xs = [x for x in range(w) if col_cnt[x] >= min_line]
    if not xs or not ys:
        return None
    x1, x2 = xs[0], xs[-1] + 1
    y1, y2 = ys[0], ys[-1] + 1
    if (x2 - x1) < 5 or (y2 - y1) < 5:
        return None
    return fg, has_alpha, x1, y1, x2, y2


def extract_sig_from_rgba_buffer(raw_rgba, w, h, is_template=False):
    """
    Чистый Python (работает и с Pillow, и без Pillow через Windows System.Drawing!):
    Вырезает фон (с поддержкой градиентного Roblox-бокса и фильтрации рамок), обрезает по силуэту
    и строит 16×16 v2 сигнатуру (RGB + маска + градиенты + 8-биновая цветовая гистограмма + ar).
    """
    if not raw_rgba or w < 6 or h < 6 or len(raw_rgba) < w * h * 4:
        return None
    mv = memoryview(raw_rgba)
    res = _extract_fg_bbox_v2(mv, w, h, is_template=is_template)
    if not res:
        return None
    fg, has_alpha, x1, y1, x2, y2 = res
    bw, bh = x2 - x1, y2 - y1

    n = _SIG_N
    rgb = bytearray(n * n * 3)
    mask = bytearray(n * n)
    for oy in range(n):
        sy_f = y1 + (oy + 0.5) * bh / float(n) - 0.5
        sy0 = max(y1, min(y2 - 1, int(math.floor(sy_f))))
        sy1 = min(y2 - 1, sy0 + 1)
        wy = max(0.0, min(1.0, sy_f - sy0))
        iy = 1.0 - wy
        r0_off, r1_off = sy0 * w, sy1 * w
        for ox in range(n):
            sx_f = x1 + (ox + 0.5) * bw / float(n) - 0.5
            sx0 = max(x1, min(x2 - 1, int(math.floor(sx_f))))
            sx1 = min(x2 - 1, sx0 + 1)
            wx = max(0.0, min(1.0, sx_f - sx0))
            ix = 1.0 - wx

            p00 = r0_off + sx0
            p01 = r0_off + sx1
            p10 = r1_off + sx0
            p11 = r1_off + sx1
            w00, w01, w10, w11 = ix * iy, wx * iy, ix * wy, wx * wy

            a00 = (mv[p00 * 4 + 3] if has_alpha else 255) if fg[p00] else 0
            a01 = (mv[p01 * 4 + 3] if has_alpha else 255) if fg[p01] else 0
            a10 = (mv[p10 * 4 + 3] if has_alpha else 255) if fg[p10] else 0
            a11 = (mv[p11 * 4 + 3] if has_alpha else 255) if fg[p11] else 0

            oi = oy * n + ox
            mask[oi] = int(a00 * w00 + a01 * w01 + a10 * w10 + a11 * w11)
            o00, o01, o10, o11 = p00 * 4, p01 * 4, p10 * 4, p11 * 4
            rgb[oi * 3] = int(mv[o00] * w00 + mv[o01] * w01 + mv[o10] * w10 + mv[o11] * w11)
            rgb[oi * 3 + 1] = int(mv[o00 + 1] * w00 + mv[o01 + 1] * w01 + mv[o10 + 1] * w10 + mv[o11 + 1] * w11)
            rgb[oi * 3 + 2] = int(mv[o00 + 2] * w00 + mv[o01 + 2] * w01 + mv[o10 + 2] * w10 + mv[o11 + 2] * w11)

    return _hydrate_sig_v2(bytes(rgb), bytes(mask), bw / float(bh))


def extract_sig_from_pil(img, is_template=False):
    """Извлекает 16×16 v2 сигнатуру из PIL.Image (с предварительным сжатием до 76px для скорости)."""
    try:
        from PIL import Image
        rgba = img.convert("RGBA")
        w, h = rgba.size
        if w < 6 or h < 6:
            return None
        if max(w, h) > 76:
            sc = 76.0 / max(w, h)
            rgba = rgba.resize((max(8, int(round(w * sc))), max(8, int(round(h * sc)))), Image.Resampling.BILINEAR)
            w, h = rgba.size
        return extract_sig_from_rgba_buffer(rgba.tobytes(), w, h, is_template=is_template)
    except Exception:
        return None


def _build_top_clipped_sig(sig, frac=0.25):
    """Строит 25%-обрезанную сверху версию сигнатуры (для карточек со срезанным верхним краем иконки)."""
    if not sig:
        return None
    n = _SIG_N
    y_start = max(1, int(round(n * frac)))
    bh = n - y_start
    if bh < 6:
        return None
    src_rgb, src_m = sig["rgb"], sig["mask"]
    # Находим плотный bbox в нижней части y_start..n
    xs, ys = [], []
    for y in range(y_start, n):
        for x in range(n):
            if src_m[y * n + x] >= 110:
                xs.append(x)
                ys.append(y)
    if not xs or not ys:
        return None
    x1, x2 = min(xs), max(xs) + 1
    y1, y2 = min(ys), max(ys) + 1
    bw_c, bh_c = x2 - x1, y2 - y1
    if bw_c < 4 or bh_c < 4:
        return None
    rgb = bytearray(n * n * 3)
    mask = bytearray(n * n)
    for oy in range(n):
        sy_f = y1 + (oy + 0.5) * bh_c / float(n) - 0.5
        sy0 = max(y1, min(y2 - 1, int(math.floor(sy_f))))
        sy1 = min(y2 - 1, sy0 + 1)
        wy = max(0.0, min(1.0, sy_f - sy0))
        iy = 1.0 - wy
        for ox in range(n):
            sx_f = x1 + (ox + 0.5) * bw_c / float(n) - 0.5
            sx0 = max(x1, min(x2 - 1, int(math.floor(sx_f))))
            sx1 = min(x2 - 1, sx0 + 1)
            wx = max(0.0, min(1.0, sx_f - sx0))
            ix = 1.0 - wx
            i00, i01, i10, i11 = sy0 * n + sx0, sy0 * n + sx1, sy1 * n + sx0, sy1 * n + sx1
            w00, w01, w10, w11 = ix * iy, wx * iy, ix * wy, wx * wy
            oi = oy * n + ox
            mask[oi] = int(src_m[i00] * w00 + src_m[i01] * w01 + src_m[i10] * w10 + src_m[i11] * w11)
            rgb[oi * 3] = int(src_rgb[i00 * 3] * w00 + src_rgb[i01 * 3] * w01 + src_rgb[i10 * 3] * w10 + src_rgb[i11 * 3] * w11)
            rgb[oi * 3 + 1] = int(src_rgb[i00 * 3 + 1] * w00 + src_rgb[i01 * 3 + 1] * w01 + src_rgb[i10 * 3 + 1] * w10 + src_rgb[i11 * 3 + 1] * w11)
            rgb[oi * 3 + 2] = int(src_rgb[i00 * 3 + 2] * w00 + src_rgb[i01 * 3 + 2] * w01 + src_rgb[i10 * 3 + 2] * w10 + src_rgb[i11 * 3 + 2] * w11)
    new_ar = sig["ar"] * (bw_c / float(n)) / max(0.25, bh_c / float(n))
    return _hydrate_sig_v2(bytes(rgb), bytes(mask), new_ar)


def extract_query_thumbs_pil(img):
    """Извлекает кандидатные области иконки из скриншота (card_tl_0 / card_tl_1 / top_center / sticker_left / full / mid)."""
    w, h = img.size
    thumbs = {}
    if w >= 12 and h >= 12:
        s_full = extract_sig_from_pil(img)
        if s_full:
            thumbs["full"] = s_full
    if w >= 55 and h >= 75:
        tl0 = extract_sig_from_pil(img.crop((int(w * 0.02), 0, int(w * 0.50), int(h * 0.24))))
        if tl0:
            thumbs["card_tl_0"] = tl0
        tl1 = extract_sig_from_pil(img.crop((int(w * 0.02), int(h * 0.08), int(w * 0.50), int(h * 0.32))))
        if tl1:
            thumbs["card_tl_1"] = tl1
        tc = extract_sig_from_pil(img.crop((int(w * 0.16), int(h * 0.02), int(w * 0.84), int(h * 0.33))))
        if tc:
            thumbs["top_center"] = tc
        tci = extract_sig_from_pil(img.crop((int(w * 0.25), int(h * 0.05), int(w * 0.75), int(h * 0.31))))
        if tci:
            thumbs["top_center_in"] = tci
        top_s = extract_sig_from_pil(img.crop((int(w * 0.06), int(h * 0.02), int(w * 0.94), int(h * 0.42))))
        if top_s:
            thumbs["top"] = top_s
        mid_s = extract_sig_from_pil(img.crop((int(w * 0.04), int(h * 0.18), int(w * 0.96), int(h * 0.82))))
        if mid_s:
            thumbs["mid"] = mid_s
    elif w >= 40 and h >= 35:
        sl = extract_sig_from_pil(img.crop((int(w * 0.02), int(h * 0.14), int(w * 0.48), int(h * 0.88))))
        if sl:
            thumbs["sticker_left"] = sl
    return thumbs


def sig_distance(q, ref, dx=0, dy=0):
    """Перцептивное расстояние v2: Masked RGB + градиенты контуров + IoU (с допуском серых дырок колец) + AR + цветовая гистограмма."""
    n = _SIG_N
    q_rgb, q_m, q_gx, q_gy = q["rgb"], q["mask"], q["gx"], q["gy"]
    r_rgb, r_m, r_gx, r_gy = ref["rgb"], ref["mask"], ref["gx"], ref["gy"]
    c_sum = 0.0
    c_w = 0.0
    g_sum = 0.0
    g_cnt = 0
    inter = 0.0
    union = 0.0
    for y in range(n):
        qy = y + dy
        r_row = y * n
        if qy < 0 or qy >= n:
            for x in range(n):
                if r_m[r_row + x] >= 110:
                    union += 1.0
            continue
        q_row = qy * n
        for x in range(n):
            ri = r_row + x
            ra = r_m[ri] >= 110
            qx = x + dx
            if 0 <= qx < n:
                qi = q_row + qx
                qa = q_m[qi] >= 110
            else:
                qi = -1
                qa = False
            if ra and qa:
                inter += 1.0
                union += 1.0
                w = _W16[ri]
                dr = abs(q_rgb[qi * 3] - r_rgb[ri * 3])
                dg = abs(q_rgb[qi * 3 + 1] - r_rgb[ri * 3 + 1])
                db = abs(q_rgb[qi * 3 + 2] - r_rgb[ri * 3 + 2])
                c_sum += ((2 * dr + 4 * dg + 3 * db) / 9.0) * w
                c_w += w
                if 0 < x < n - 1 and 0 < y < n - 1:
                    g_sum += abs(q_gx[qi] - r_gx[ri]) + abs(q_gy[qi] - r_gy[ri])
                    g_cnt += 1
            elif ra:
                union += 1.0
            elif qa:
                # В замкнутых кольцах (Charm Bracelet, Candy Ring, Snow Tiara, Paperclip) внутри виден серый фон Roblox
                qr, qg, qb = q_rgb[qi * 3], q_rgb[qi * 3 + 1], q_rgb[qi * 3 + 2]
                union += 0.30 if _is_roblox_gray_px(qr, qg, qb) else 1.0
    if c_w < 10.0 or union <= 0.0:
        return 999.0
    color_err = c_sum / c_w
    grad_err = (g_sum / max(1, g_cnt)) * 0.40
    iou = inter / union
    sil_pen = (1.0 - iou) * 28.0
    ar_pen = min(24.0, abs(math.log((q["ar"] + 0.05) / (ref["ar"] + 0.05))) * 16.0)
    hh_err = sum(abs(a - b) for a, b in zip(q["hh"], ref["hh"])) * 24.0
    return color_err * 0.85 + grad_err + sil_pen + ar_pen + hh_err


PS_BATCH_ICON_READER = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Drawing
$files = Get-ChildItem -LiteralPath $dir -Filter "*.png"
foreach ($f in $files) {
    try {
        $src = [System.Drawing.Bitmap]::FromFile($f.FullName)
        $sw = $src.Width; $sh = $src.Height
        if ($sw -ge 6 -and $sh -ge 6) {
            $mx = [Math]::Max($sw, $sh)
            $nw = $sw; $nh = $sh
            if ($mx -gt 76) {
                $sc = 76.0 / [double]$mx
                $nw = [Math]::Max(8, [int][Math]::Round($sw * $sc))
                $nh = [Math]::Max(8, [int][Math]::Round($sh * $sc))
            }
            $dst = New-Object System.Drawing.Bitmap($nw, $nh, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $g = [System.Drawing.Graphics]::FromImage($dst)
            $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::Bilinear
            $g.Clear([System.Drawing.Color]::Transparent)
            $g.DrawImage($src, 0, 0, $nw, $nh)
            $g.Dispose()
            $rect = New-Object System.Drawing.Rectangle(0, 0, $nw, $nh)
            $bd = $dst.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            $stride = [Math]::Abs($bd.Stride)
            $raw = New-Object byte[] ($stride * $nh)
            [System.Runtime.InteropServices.Marshal]::Copy($bd.Scan0, $raw, 0, $raw.Length)
            $dst.UnlockBits($bd)
            $rgba = New-Object byte[] ($nw * $nh * 4)
            $oi = 0
            for ($y = 0; $y -lt $nh; $y++) {
                $ro = $y * $stride
                for ($x = 0; $x -lt $nw; $x++) {
                    $ii = $ro + $x * 4
                    $rgba[$oi] = $raw[$ii + 2]
                    $rgba[$oi + 1] = $raw[$ii + 1]
                    $rgba[$oi + 2] = $raw[$ii]
                    $rgba[$oi + 3] = $raw[$ii + 3]
                    $oi += 4
                }
            }
            $b64 = [Convert]::ToBase64String($rgba)
            Write-Output ($f.BaseName + "|" + $nw + "|" + $nh + "|" + $b64)
            $dst.Dispose()
        }
        $src.Dispose()
    } catch {}
}
"""


class IconMatcher:
    def __init__(self):
        self.sigs = {}
        self.sigs_clip = {}
        self.syncing = False
        self._lock = threading.Lock()

    def _load_zlib_bank(self, path):
        raw_d = zlib.decompress(open(path, "rb").read())
        cnt = struct.unpack_from("<H", raw_d, 0)[0]
        off = 2
        loaded = 0
        for _ in range(cnt):
            kl, ar1000 = struct.unpack_from("<BH", raw_d, off)
            off += 3
            k = raw_d[off:off + kl].decode("ascii", "ignore")
            off += kl
            rgb = raw_d[off:off + 768]
            off += 768
            msk = raw_d[off:off + 256]
            off += 256
            if k and len(rgb) == 768 and len(msk) == 256:
                sig = _hydrate_sig_v2(rgb, msk, ar1000 / 1000.0)
                if sig:
                    self.sigs[k] = sig
                    loaded += 1
        return loaded

    def _rebuild_clipped_beequips(self):
        self.sigs_clip.clear()
        for k in BEEQUIP_ICON_KEYS:
            s = self.sigs.get(k)
            if s:
                cs = _build_top_clipped_sig(s, 0.25)
                if cs:
                    self.sigs_clip[k] = cs

    def load(self, cfg=None, allow_network=True):
        with self._lock:
            self.sigs.clear()
            self.sigs_clip.clear()
            # 1. Быстрый компактный банк всех 346 иконок (41 биквип + 305 стикеров/кубов/ульев/ваучеров, ~255 КБ)
            bank_candidates = [
                os.path.join(getattr(sys, "_MEIPASS", ""), "assets", "icon_bank_v2.zlib"),
                os.path.join(APP_DIR, "assets", "icon_bank_v2.zlib"),
                ICON_BANK_V2_PATH,
            ]
            loaded_bank = False
            for bp in bank_candidates:
                if bp and os.path.isfile(bp):
                    try:
                        if self._load_zlib_bank(bp) >= 40:
                            loaded_bank = True
                            break
                    except Exception:
                        pass
            if not loaded_bank and allow_network:
                repo = ((cfg or {}).get("github_repo") or GITHUB_REPO or "").strip()
                br = ((cfg or {}).get("github_branch") or GITHUB_BRANCH or "main").strip()
                if repo:
                    try:
                        u = f"https://raw.githubusercontent.com/{repo}/{br}/assets/icon_bank_v2.zlib"
                        b = _http_get_bytes(u, APP_VERSION, max_bytes=1024 * 1024, timeout=10)
                        if b and len(b) >= 10000:
                            os.makedirs(DATA_DIR, exist_ok=True)
                            tmp = ICON_BANK_V2_PATH + ".tmp"
                            with open(tmp, "wb") as f:
                                f.write(b)
                            os.replace(tmp, ICON_BANK_V2_PATH)
                            if self._load_zlib_bank(ICON_BANK_V2_PATH) >= 40:
                                loaded_bank = True
                    except Exception:
                        pass

            # 2. Доливаем недостающие из legacy icon_signatures.json (если были кастомные/новые из таблицы)
            legacy_path = os.path.join(APP_DIR, "icon_signatures.json")
            src_path = ICON_SIGS_PATH if os.path.isfile(ICON_SIGS_PATH) else (legacy_path if os.path.isfile(legacy_path) else None)
            if src_path:
                try:
                    with open(src_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    for k, v in (data or {}).items():
                        if k in self.sigs:
                            continue
                        try:
                            rgb = base64.b64decode(v["rgb"])
                            mask = base64.b64decode(v["mask"])
                            if len(rgb) == 768 and len(mask) == 256:
                                sig = _hydrate_sig_v2(rgb, mask, float(v.get("ar", 1.0)))
                                if sig:
                                    self.sigs[k] = sig
                        except Exception:
                            pass
                except Exception:
                    pass

            self._rebuild_clipped_beequips()
            return len(self.sigs)

    def _save_unlocked(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            out = {
                k: {
                    "rgb": base64.b64encode(v["rgb"]).decode("ascii"),
                    "mask": base64.b64encode(v["mask"]).decode("ascii"),
                    "ar": v["ar"],
                }
                for k, v in self.sigs.items()
            }
            tmp = ICON_SIGS_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
            os.replace(tmp, ICON_SIGS_PATH)
        except Exception:
            pass

    def save(self):
        with self._lock:
            self._save_unlocked()

    def sync_from_urls(self, icon_urls, progress_cb=None):
        """Докачивает только отсутствующие иконки прямо в память и дописывает их в сигнатуры."""
        if not icon_urls:
            return len(self.sigs)
        missing = []
        for k, url in icon_urls.items():
            safe_k = re.sub(r"[^a-z0-9_]+", "", k.lower())
            if safe_k and url and safe_k not in self.sigs:
                missing.append((safe_k, url))
        if not missing:
            return len(self.sigs)

        raw_map = {}
        done = 0
        total = len(missing)

        def _dl_one(pair):
            sk, u = pair
            try:
                raw = fetch_url(u, timeout=12)
                if raw and len(raw) >= 80:
                    return sk, raw
            except Exception:
                pass
            return sk, None

        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = [pool.submit(_dl_one, m) for m in missing]
            for fut in as_completed(futs):
                sk, raw = fut.result()
                if raw:
                    raw_map[sk] = raw
                done += 1
                if progress_cb and (done % 18 == 0 or done == total):
                    progress_cb(f"Downloading icons: {done}/{total}…")

        if raw_map:
            if progress_cb:
                progress_cb("Indexing icons…")
            self._index_raw_bytes(raw_map)
            self._rebuild_clipped_beequips()
            self.save()
        return len(self.sigs)

    def sync_beequip_icons(self, cfg=None, allow_network=True):
        """Доиндексирует любые недостающие иконки из 41 биквипа (резерв, если нет icon_bank_v2.zlib)."""
        missing = [k for k in sorted(BEEQUIP_ICON_KEYS) if k not in self.sigs]
        if not missing:
            if len(self.sigs_clip) < len(BEEQUIP_ICON_KEYS):
                self._rebuild_clipped_beequips()
            return 0
        search_dirs = [
            os.path.join(getattr(sys, "_MEIPASS", ""), "assets", "icons"),
            os.path.join(APP_DIR, "assets", "icons"),
            ICONS_CACHE_DIR,
        ]
        raw_map = {}
        still_missing = []
        for k in missing:
            found_p = None
            for d in search_dirs:
                if d:
                    p = os.path.join(d, f"{k}.png")
                    if os.path.isfile(p):
                        found_p = p
                        break
            if found_p:
                try:
                    with open(found_p, "rb") as fh:
                        b = fh.read()
                    if len(b) >= 80:
                        raw_map[k] = b
                        continue
                except Exception:
                    pass
            still_missing.append(k)

        if allow_network and still_missing:
            repo = ((cfg or {}).get("github_repo") or GITHUB_REPO or "").strip()
            br = ((cfg or {}).get("github_branch") or GITHUB_BRANCH or "main").strip()
            if repo:
                try:
                    os.makedirs(ICONS_CACHE_DIR, exist_ok=True)
                except Exception:
                    pass

                def _dl_bq(bk):
                    u = f"https://raw.githubusercontent.com/{repo}/{br}/assets/icons/{bk}.png"
                    try:
                        b = _http_get_bytes(u, APP_VERSION, max_bytes=256 * 1024, timeout=10)
                        if b and len(b) >= 80:
                            try:
                                with open(os.path.join(ICONS_CACHE_DIR, f"{bk}.png"), "wb") as f:
                                    f.write(b)
                            except Exception:
                                pass
                            return bk, b
                    except Exception:
                        pass
                    return bk, None

                with ThreadPoolExecutor(max_workers=8) as pool:
                    for bk, b in pool.map(_dl_bq, still_missing):
                        if b:
                            raw_map[bk] = b

        if raw_map:
            self._index_raw_bytes(raw_map)
            self._rebuild_clipped_beequips()
            self.save()
        return len(raw_map)

    def _index_raw_bytes(self, raw_map):
        try:
            from PIL import Image
            for k, raw in raw_map.items():
                try:
                    with Image.open(io.BytesIO(raw)) as im:
                        sig = extract_sig_from_pil(im, is_template=True)
                    if sig:
                        self.sigs[k] = sig
                except Exception:
                    pass
            return
        except Exception:
            pass

        tmp_dir = tempfile.mkdtemp(prefix=f"bss_ic_{os.getpid()}_")
        ps_path = os.path.join(tempfile.gettempdir(), f"bss_icons_{os.getpid()}.ps1")
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        try:
            for k, raw in raw_map.items():
                try:
                    with open(os.path.join(tmp_dir, f"{k}.png"), "wb") as fh:
                        fh.write(raw)
                except OSError:
                    pass
            dir_esc = tmp_dir.replace("'", "''")
            ps_code = f"$dir='{dir_esc}';\n" + PS_BATCH_ICON_READER
            with open(ps_path, "w", encoding="utf-8-sig") as f:
                f.write(ps_code)
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass", "-File", ps_path],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=45, creationflags=0x08000000, startupinfo=startup,
            )
            for ln in proc.stdout.splitlines():
                parts = ln.strip().split("|", 3)
                if len(parts) != 4:
                    continue
                k, nw_s, nh_s, b64 = parts
                if k in self.sigs:
                    continue
                try:
                    raw = base64.b64decode(b64)
                    sig = extract_sig_from_rgba_buffer(raw, int(nw_s), int(nh_s), is_template=True)
                    if sig:
                        self.sigs[k] = sig
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            try:
                os.remove(ps_path)
            except OSError:
                pass

    def match_sig(self, q_sig, allowed_keys=None, top_k=5, use_clipped=False):
        bank = self.sigs_clip if use_clipped else self.sigs
        if not q_sig or not bank:
            return []
        pool_items = [(k, ref) for k, ref in bank.items() if (allowed_keys is None or k in allowed_keys)]
        if not pool_items:
            return []
        # Двухступенчатый отбор для больших баз (346 иконок -> <0.5 мс префильтр до топ-60 -> ~20 мс точный матч!)
        if len(pool_items) > 65:
            qhh, qar = q_sig["hh"], q_sig["ar"]
            pre = []
            for k, ref in pool_items:
                hh_d = sum(abs(a - b) for a, b in zip(qhh, ref["hh"]))
                ar_d = abs(math.log((qar + 0.05) / (ref["ar"] + 0.05)))
                pre.append((hh_d * 2.0 + ar_d * 0.7, k))
            pre.sort()
            cand_keys = [k for _, k in pre[:60]]
        else:
            cand_keys = [k for k, _ in pool_items]

        coarse = [(sig_distance(q_sig, bank[k], 0, 0), k) for k in cand_keys]
        coarse.sort()
        refined = []
        for base_sc, k in coarse[:10]:
            ref = bank[k]
            best = base_sc
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                sc = sig_distance(q_sig, ref, dx, dy)
                if sc < best:
                    best = sc
            refined.append((best, k))
        refined.sort()
        return refined[:top_k]

    def match_thumbs(self, thumbs, allowed_keys=None, region_order=("roblox_box", "roblox_box_clip", "above_pot", "above_pot_in", "card_tl_0", "card_tl_1", "top_center", "top_center_in", "full", "mid"), top_k=5):
        if not thumbs or not self.sigs:
            return []
        # Точные якорные регионы без штрафа, широкие запасные — с лёгким штрафом против шума
        region_pen = {
            "roblox_box": 0.0, "roblox_box_clip": 0.0,
            "above_pot": 0.0, "above_pot_in": 0.0,
            "sticker_left": 0.0, "card_tl_0": 1.5, "card_tl_1": 1.5,
            "top_center": 2.0, "top_center_in": 2.0,
            "full": 4.0 if ("roblox_box" in thumbs or "roblox_box_clip" in thumbs or "above_pot" in thumbs) else 0.0,
            "top": 6.0, "mid": 6.0,
        }
        best_by_key = {}
        for rk in region_order:
            q = thumbs.get(rk)
            if not q:
                continue
            pen = region_pen.get(rk, 3.0)
            res = self.match_sig(q, allowed_keys=allowed_keys, top_k=max(6, top_k), use_clipped=False)
            for sc, k in res:
                adj = sc + pen
                if k not in best_by_key or adj < best_by_key[k]:
                    best_by_key[k] = adj
            # Быстрый выход: если точный якорный регион (roblox_box / above_pot) уже дал уверенный матч с большим отрывом,
            # не тратим CPU на 6 запасных кропов (экономит ~75% времени скана!)
            if rk in ("roblox_box", "above_pot", "above_pot_in") and len(res) >= 2:
                if res[0][0] < 38.0 and (res[1][0] - res[0][0]) >= 14.0:
                    break
            if rk in ("roblox_box_clip", "card_tl_0") and self.sigs_clip:
                for sc, k in self.match_sig(q, allowed_keys=allowed_keys, top_k=max(6, top_k), use_clipped=True):
                    adj = sc + pen + 1.0
                    if k not in best_by_key or adj < best_by_key[k]:
                        best_by_key[k] = adj
        ranked = sorted((sc, k) for k, sc in best_by_key.items())
        return ranked[:top_k]


# ───────────── Умное автообновление: GitHub (manifest.json + Releases + SHA-256) + резерв Google Диск + самообновление .exe ─────────────
def parse_version_tuple(ver_str):
    """Преобразует 'v14.1', '14.1.0', '15' в кортеж чисел для сравнения версий."""
    nums = [int(x) for x in re.findall(r"\d+", str(ver_str or ""))]
    return tuple(nums) if nums else (0,)


def is_newer_version(remote_ver, local_ver):
    rt = parse_version_tuple(remote_ver)
    lt = parse_version_tuple(local_ver)
    n = max(len(rt), len(lt))
    return (rt + (0,) * (n - len(rt))) > (lt + (0,) * (n - len(lt)))


def _app_version_key(ver_str):
    """Новая линейка версий 1.0, 1.1, 1.2... (major < 10) всегда выше legacy v10..v17."""
    t = parse_version_tuple(ver_str)
    if not t or t == (0,):
        return (0, 0, 0)
    epoch = 0 if t[0] >= 10 else 1
    return (epoch,) + t + (0,) * max(0, 3 - len(t))


def is_newer_app_version(remote_ver, local_ver):
    return _app_version_key(remote_ver) > _app_version_key(local_ver)


def extract_const_from_code(code_text, const_name):
    if not code_text:
        return ""
    m = re.search(rf'^{re.escape(const_name)}\s*=\s*["\']([^"\']+)["\']', code_text[:8000], re.M)
    return m.group(1).strip() if m else ""


def extract_app_version_from_code(code_text):
    return extract_const_from_code(code_text, "APP_VERSION")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest().lower()


def normalize_github_repo(val):
    """Принимает 'owner/repo' или 'https://github.com/owner/repo(.git)' и возвращает 'owner/repo'."""
    s = str(val or "").strip()
    if not s:
        return ""
    m = re.search(r"github\.com[:/]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", s, re.I)
    if m:
        s = m.group(1)
    s = s.strip("/")
    if s.lower().endswith(".git"):
        s = s[:-4]
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", s):
        return s
    return ""


def _add_cache_buster(url):
    sep = "&" if "?" in url else "?"
    bucket = int(time.time() // 60)
    return f"{url}{sep}_t={bucket}"


def extract_direct_download_urls(link):
    """
    Принимает ссылку Google Диска (любого формата) или прямую HTTPS-ссылку.
    Из соображений безопасности разрешён ТОЛЬКО защищённый протокол HTTPS.
    """
    s = (link or "").strip()
    if not s:
        return []
    # 1. Google Диск: .../file/d/<ID>/view или ...?id=<ID>
    if "drive.google.com" in s.lower() or "drive.usercontent.google.com" in s.lower():
        m = re.search(r"/d/([A-Za-z0-9_-]{15,})", s) or re.search(r"[?&]id=([A-Za-z0-9_-]{15,})", s)
        if not m:
            return []
        fid = m.group(1)
        return [
            f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t",
            f"https://drive.google.com/uc?export=download&id={fid}",
        ]
    # 2. Чистый ID файла Google Диска
    if re.fullmatch(r"[A-Za-z0-9_-]{25,60}", s):
        return [
            f"https://drive.usercontent.google.com/download?id={s}&export=download&confirm=t",
            f"https://drive.google.com/uc?export=download&id={s}",
        ]
    # 3. Прямая HTTPS-ссылка (например GitHub raw / Release asset) — небезопасный HTTP запрещён
    if s.lower().startswith("https://"):
        return [s]
    return []


def resolve_update_config():
    """Собирает итоговую конфигурацию каналов обновлений (GitHub + резерв Google Диск)."""
    meta = load_update_meta()
    file_cfg = {}
    if not IS_FROZEN:
        cfg_path = os.path.join(APP_DIR, "update_config.json")
        if os.path.isfile(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    file_cfg = d
            except Exception:
                file_cfg = {}

    repo = ""
    for cand in (
        globals().get("BSS_GITHUB_REPO", ""),
        GITHUB_REPO,
        file_cfg.get("github_repo", ""),
        meta.get("github_repo", ""),
    ):
        r = normalize_github_repo(cand)
        if r:
            repo = r
            break

    branch = "main"
    for cand in (
        globals().get("BSS_GITHUB_BRANCH", ""),
        GITHUB_BRANCH,
        file_cfg.get("github_branch", ""),
        meta.get("github_branch", ""),
    ):
        b = str(cand or "").strip()
        if b:
            branch = b
            break

    fallback_link = ""
    for cand in (
        globals().get("BSS_UPDATE_LINK", ""),
        UPDATE_LINK,
        file_cfg.get("fallback_link", ""),
        meta.get("update_link", ""),
    ):
        c = str(cand or "").strip()
        if c and extract_direct_download_urls(c):
            fallback_link = c
            break

    manifest_url = ""
    for cand in (
        globals().get("BSS_MANIFEST_URL", ""),
        MANIFEST_URL,
        file_cfg.get("manifest_url", ""),
        meta.get("manifest_url", ""),
    ):
        c = str(cand or "").strip()
        if c.lower().startswith("https://"):
            manifest_url = c
            break

    return {
        "github_repo": repo,
        "github_branch": branch,
        "fallback_link": fallback_link,
        "manifest_url": manifest_url,
    }


def resolve_effective_update_link():
    return resolve_update_config().get("fallback_link", "")


def _http_get_bytes(url, cur_version, max_bytes, timeout=20, extra_headers=None):
    if not str(url or "").lower().startswith("https://"):
        return None
    headers = {"User-Agent": f"BSSValueInspector/{cur_version}"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(max_bytes + 1)
    if len(data) > max_bytes:
        return None
    return data


def _parse_changelog(val):
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str):
        lines = []
        for raw_ln in val.splitlines():
            s = raw_ln.strip().lstrip("-*• ").strip()
            if s:
                lines.append(s)
        return lines[:12]
    return []


def fetch_remote_manifest(cfg, cur_version):
    """
    Скачивает компактный manifest.json из GitHub (Raw -> Releases -> API).
    Возвращает (manifest_dict, source_label) или (None, "").
    """
    repo = cfg.get("github_repo", "")
    branch = cfg.get("github_branch", "main") or "main"
    explicit = cfg.get("manifest_url", "")

    candidates = []
    if explicit:
        candidates.append((_add_cache_buster(explicit), "Manifest HTTPS"))
    if repo:
        candidates.append((
            _add_cache_buster(f"https://raw.githubusercontent.com/{repo}/{branch}/manifest.json"),
            f"GitHub ({repo})",
        ))
        candidates.append((
            f"https://github.com/{repo}/releases/latest/download/manifest.json",
            f"GitHub Releases ({repo})",
        ))

    for url, label in candidates:
        try:
            raw = _http_get_bytes(url, cur_version, max_bytes=256 * 1024, timeout=15)
            if not raw:
                continue
            txt = raw.decode("utf-8", "strict")
            head = txt.lstrip()[:32].lower()
            if head.startswith("<!doctype") or head.startswith("<html"):
                continue
            d = json.loads(txt)
            if isinstance(d, dict) and (d.get("app_version") or d.get("launcher_version")):
                return d, label
        except Exception:
            continue

    # Запасной путь через GitHub Releases API (работает даже без manifest.json, только по Release + assets)
    if repo:
        try:
            api_url = f"https://api.github.com/repos/{repo}/releases/latest"
            raw = _http_get_bytes(
                api_url, cur_version, max_bytes=512 * 1024, timeout=15,
                extra_headers={"Accept": "application/vnd.github+json"},
            )
            if raw:
                rel = json.loads(raw.decode("utf-8", "strict"))
                if isinstance(rel, dict) and not rel.get("draft") and not rel.get("prerelease"):
                    tag = str(rel.get("tag_name") or "").lstrip("vV").strip()
                    assets = rel.get("assets") or []
                    core_url, exe_url = "", ""
                    for a in assets:
                        aname = str(a.get("name") or "").lower()
                        dl = str(a.get("browser_download_url") or "")
                        if aname == "bss_value_inspector.pyw" and dl.startswith("https://"):
                            core_url = dl
                        elif aname.endswith(".exe") and "bss" in aname and dl.startswith("https://"):
                            exe_url = dl
                    if tag:
                        synth = {
                            "schema_version": 2,
                            "app_version": tag,
                            "launcher_version": "",
                            "min_launcher_version": "",
                            "changelog": _parse_changelog(rel.get("body", "")),
                            "release_url": str(rel.get("html_url") or f"https://github.com/{repo}/releases/latest"),
                            "core": {"file": "bss_value_inspector.pyw", "url": core_url, "sha256": ""},
                            "exe": {"file": "BSS_Value_Inspector.exe", "url": exe_url, "sha256": ""},
                        }
                        return synth, f"GitHub Releases ({repo})"
        except Exception:
            pass

    return None, ""


def _dir_is_writable(dir_path):
    try:
        test_file = os.path.join(dir_path, f".bss_wtest_{os.getpid()}.tmp")
        with open(test_file, "wb") as f:
            f.write(b"ok")
        os.remove(test_file)
        return True
    except Exception:
        return False


def _validate_and_stage_core_text(raw_text, cur_version, cur_launcher_ver, core_path, backup_path,
                                  bad_set, expected_sha256="", expected_ver=""):
    if not raw_text:
        return None
    if expected_sha256:
        actual_sha = sha256_bytes(raw_text.encode("utf-8"))
        if actual_sha != expected_sha256.strip().lower():
            return None
    remote_ver = extract_app_version_from_code(raw_text)
    if not remote_ver or remote_ver in bad_set:
        return None
    if expected_ver and parse_version_tuple(remote_ver) != parse_version_tuple(expected_ver):
        # При несоответствии версии в коде и манифесте доверяем только если код строго новее текущего
        if not is_newer_app_version(remote_ver, cur_version):
            return None
    if not is_newer_app_version(remote_ver, cur_version):
        return None
    min_lver = extract_const_from_code(raw_text, "MIN_LAUNCHER_VERSION")
    if min_lver and is_newer_version(min_lver, cur_launcher_ver):
        return None
    if "class BSSValueInspectorApp" not in raw_text:
        return None
    try:
        ast.parse(raw_text)
    except SyntaxError:
        return None

    # Защита от лишней перезаписи, если эта же версия уже скачана на диск
    if os.path.isfile(core_path):
        try:
            with open(core_path, "r", encoding="utf-8") as f:
                existing_ver = extract_app_version_from_code(f.read(8000))
            if existing_ver and not is_newer_app_version(remote_ver, existing_ver):
                return existing_ver if is_newer_app_version(existing_ver, cur_version) else None
        except Exception:
            pass

    os.makedirs(os.path.dirname(core_path), exist_ok=True)
    if os.path.isfile(core_path):
        try:
            shutil.copy2(core_path, backup_path)
        except Exception:
            pass
    tmp_path = core_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(raw_text)
    os.replace(tmp_path, core_path)
    return remote_ver


def _download_and_stage_exe(exe_urls, cur_version, staging_dir, expected_sha256=""):
    os.makedirs(staging_dir, exist_ok=True)
    for url in exe_urls:
        try:
            data = _http_get_bytes(url, cur_version, max_bytes=120 * 1024 * 1024, timeout=60)
            if not data or len(data) < 2 * 1024 * 1024:
                continue
            if not data.startswith(b"MZ"):
                continue
            sha_ok = False
            if expected_sha256:
                if sha256_bytes(data) != expected_sha256.strip().lower():
                    continue
                sha_ok = True
            staged = os.path.join(staging_dir, "BSS_Value_Inspector_new.exe")
            tmp = staged + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, staged)
            return staged, sha_ok
        except Exception:
            continue
    return None, False


def check_update_available(cfg, cur_version, cur_launcher_ver, bad_versions=None):
    """
    ТОЛЬКО проверяет manifest.json (~1 КБ), НИЧЕГО не скачивает и НЕ меняет на диске!
    Если пользователь не нажал кнопку «Update», при закрытии и повторном запуске останется
    текущая версия и снова покажется плашка о доступном обновлении.
    """
    bad_set = {str(v).strip() for v in (bad_versions or []) if v}
    repo = cfg.get("github_repo", "")
    release_page = f"https://github.com/{repo}/releases/latest" if repo else ""
    if repo or cfg.get("manifest_url"):
        manifest, src_label = fetch_remote_manifest(cfg, cur_version)
        if manifest:
            remote_ver = str(manifest.get("app_version") or "").strip()
            remote_lver = str(manifest.get("launcher_version") or "").strip()
            min_lver = str(manifest.get("min_launcher_version") or "").strip()
            changelog = _parse_changelog(manifest.get("changelog"))
            rel_url = str(manifest.get("release_url") or release_page).strip()
            exe_info = manifest.get("exe") if isinstance(manifest.get("exe"), dict) else {}
            exe_urls = bool(str(exe_info.get("url") or "").startswith("https://") or repo)

            need_exe_mandatory = bool(min_lver and is_newer_version(min_lver, cur_launcher_ver))
            need_exe_optional = bool(remote_lver and is_newer_version(remote_lver, cur_launcher_ver) and exe_urls)
            if IS_FROZEN and (need_exe_mandatory or need_exe_optional):
                target_tag = remote_ver or remote_lver
                if target_tag not in bad_set:
                    writable = _dir_is_writable(os.path.dirname(os.path.abspath(sys.executable)))
                    return {
                        "kind": "available",
                        "update_type": "exe" if writable else "exe_manual",
                        "version": remote_ver or cur_version,
                        "launcher_version": remote_lver or min_lver,
                        "source": src_label,
                        "changelog": changelog,
                        "release_url": rel_url,
                    }

            if remote_ver and is_newer_app_version(remote_ver, cur_version) and (remote_ver not in bad_set):
                return {
                    "kind": "available",
                    "update_type": "core",
                    "version": remote_ver,
                    "launcher_version": cur_launcher_ver,
                    "source": src_label,
                    "changelog": changelog,
                    "release_url": rel_url,
                }

            return {
                "kind": "up_to_date",
                "version": cur_version,
                "remote_version": remote_ver or cur_version,
                "source": src_label,
                "changelog": changelog,
                "release_url": rel_url,
            }
    return {"kind": "error", "source": "GitHub unreachable"}


def check_and_stage_update(cfg, cur_version, cur_launcher_ver, core_path, backup_path,
                           staging_dir, bad_versions=None):
    """
    Умная проверка и подготовка обновлений:
      1) GitHub (manifest.json / Releases API) с проверкой SHA-256 и поддержкой:
         - самообновления самого .exe (если вышла новая версия лаунчера),
         - мгновенного хот-апдейта Python-ядра (app_core.py).
      2) Автоматический резервный канал — Google Диск (или прямая HTTPS-ссылка), если GitHub недоступен.
    Возвращает dict с результатом (kind: 'core' | 'exe' | 'exe_manual' | 'up_to_date' | 'error').
    """
    bad_set = {str(v).strip() for v in (bad_versions or []) if v}
    repo = cfg.get("github_repo", "")
    branch = cfg.get("github_branch", "main") or "main"
    release_page = f"https://github.com/{repo}/releases/latest" if repo else ""

    # ── КАНАЛ 1: GitHub (manifest.json / GitHub Releases) ──
    if repo or cfg.get("manifest_url"):
        manifest, src_label = fetch_remote_manifest(cfg, cur_version)
        if manifest:
            remote_ver = str(manifest.get("app_version") or "").strip()
            remote_lver = str(manifest.get("launcher_version") or "").strip()
            min_lver = str(manifest.get("min_launcher_version") or "").strip()
            changelog = _parse_changelog(manifest.get("changelog"))
            rel_url = str(manifest.get("release_url") or release_page).strip()

            exe_info = manifest.get("exe") if isinstance(manifest.get("exe"), dict) else {}
            core_info = manifest.get("core") if isinstance(manifest.get("core"), dict) else {}
            exe_sha = str(exe_info.get("sha256") or "").strip().lower()
            core_sha = str(core_info.get("sha256") or "").strip().lower()
            exe_file = str(exe_info.get("file") or "BSS_Value_Inspector.exe").strip()
            core_file = str(core_info.get("file") or "bss_value_inspector.pyw").strip()

            # Собираем URL для .exe
            exe_urls = []
            if str(exe_info.get("url") or "").startswith("https://"):
                exe_urls.append(str(exe_info["url"]).strip())
            if repo:
                exe_urls.append(f"https://github.com/{repo}/releases/latest/download/{exe_file}")

            # 1A. Проверяем, нужно ли обновить сам .exe лаунчер (с защитой от зацикливания!)
            need_exe_mandatory = bool(min_lver and is_newer_version(min_lver, cur_launcher_ver))
            need_exe_optional = bool(remote_lver and is_newer_version(remote_lver, cur_launcher_ver) and exe_urls)
            if IS_FROZEN and (need_exe_mandatory or need_exe_optional):
                target_tag = remote_ver or remote_lver
                meta_disk = load_update_meta()
                already_tried = (str(meta_disk.get("attempted_exe_ver", "")).strip() == str(target_tag).strip())
                if target_tag not in bad_set:
                    if already_tried or not _dir_is_writable(os.path.dirname(os.path.abspath(sys.executable))):
                        return {
                            "kind": "exe_manual",
                            "version": remote_ver or cur_version,
                            "launcher_version": remote_lver or min_lver,
                            "source": src_label,
                            "changelog": changelog,
                            "release_url": rel_url,
                            "sha256_verified": False,
                        }
                    staged_exe, sha_ok = _download_and_stage_exe(
                        exe_urls, cur_version, staging_dir, expected_sha256=exe_sha,
                    )
                    if staged_exe:
                        return {
                            "kind": "exe",
                            "version": remote_ver or cur_version,
                            "launcher_version": remote_lver or min_lver,
                            "source": src_label,
                            "changelog": changelog,
                            "staged_path": staged_exe,
                            "release_url": rel_url,
                            "sha256_verified": sha_ok,
                        }
                    if need_exe_mandatory:
                        return {
                            "kind": "exe_manual",
                            "version": remote_ver or cur_version,
                            "launcher_version": remote_lver or min_lver,
                            "source": src_label,
                            "changelog": changelog,
                            "release_url": rel_url,
                            "sha256_verified": False,
                        }

            # 1B. Быстрое хот-обновление Python-ядра
            if remote_ver and is_newer_app_version(remote_ver, cur_version) and (remote_ver not in bad_set):
                core_urls = []
                if str(core_info.get("url") or "").startswith("https://"):
                    core_urls.append(str(core_info["url"]).strip())
                if repo:
                    core_urls.append(_add_cache_buster(f"https://raw.githubusercontent.com/{repo}/{branch}/{core_file}"))
                    core_urls.append(f"https://github.com/{repo}/releases/latest/download/{core_file}")

                for u in core_urls:
                    try:
                        data = _http_get_bytes(u, cur_version, max_bytes=5 * 1024 * 1024, timeout=20)
                        if not data or len(data) < 10_000:
                            continue
                        if core_sha and sha256_bytes(data) != core_sha:
                            continue
                        txt = data.decode("utf-8", "strict")
                        head = txt.lstrip()[:64].lower()
                        if head.startswith("<!doctype") or head.startswith("<html"):
                            continue
                        staged_ver = _validate_and_stage_core_text(
                            txt, cur_version, cur_launcher_ver, core_path, backup_path,
                            bad_set, expected_sha256="", expected_ver=remote_ver,
                        )
                        if staged_ver:
                            return {
                                "kind": "core",
                                "version": staged_ver,
                                "launcher_version": cur_launcher_ver,
                                "source": src_label,
                                "changelog": changelog,
                                "staged_path": core_path,
                                "release_url": rel_url,
                                "sha256_verified": bool(core_sha),
                            }
                    except Exception:
                        continue
            elif remote_ver:
                return {
                    "kind": "up_to_date",
                    "version": cur_version,
                    "remote_version": remote_ver,
                    "source": src_label,
                    "changelog": changelog,
                    "release_url": rel_url,
                }

    # ── КАНАЛ 2 (РЕЗЕРВ): Google Диск / прямая HTTPS-ссылка ──
    fallback_link = cfg.get("fallback_link", "")
    urls = extract_direct_download_urls(fallback_link)
    if urls:
        for url in urls:
            try:
                data = _http_get_bytes(url, cur_version, max_bytes=5 * 1024 * 1024, timeout=20)
                if not data or len(data) < 10_000:
                    continue
                txt = data.decode("utf-8", "strict")
                head = txt.lstrip()[:64].lower()
                if head.startswith("<!doctype") or head.startswith("<html"):
                    continue
                remote_ver = extract_app_version_from_code(txt)
                if not remote_ver:
                    continue
                if not is_newer_app_version(remote_ver, cur_version):
                    return {
                        "kind": "up_to_date",
                        "version": cur_version,
                        "remote_version": remote_ver,
                        "source": "Google Диск (резерв)",
                        "changelog": [],
                        "release_url": release_page,
                    }
                staged_ver = _validate_and_stage_core_text(
                    txt, cur_version, cur_launcher_ver, core_path, backup_path, bad_set,
                )
                if staged_ver:
                    return {
                        "kind": "core",
                        "version": staged_ver,
                        "launcher_version": cur_launcher_ver,
                        "source": "Google Диск (резерв)",
                        "changelog": [],
                        "staged_path": core_path,
                        "release_url": release_page,
                        "sha256_verified": False,
                    }
            except Exception:
                continue

    return {
        "kind": "error",
        "version": cur_version,
        "source": "нет связи с источниками обновлений",
        "release_url": release_page,
    }


def get_backup_version():
    if os.path.isfile(BACKUP_PATH):
        try:
            with open(BACKUP_PATH, "r", encoding="utf-8") as f:
                ver = extract_app_version_from_code(f.read(8000))
            if ver:
                return ver
        except Exception:
            pass
    return ""


def can_rollback_core():
    return bool(LAUNCHER_ACTIVE and (os.path.isfile(BACKUP_PATH) or os.path.isfile(CORE_PATH)))


def perform_core_rollback():
    """Откатывает app_core.py на app_core_backup.py или на встроенную версию в .exe."""
    if os.path.isfile(BACKUP_PATH):
        tmp = CORE_PATH + ".rb"
        shutil.copy2(BACKUP_PATH, tmp)
        os.replace(tmp, CORE_PATH)
        patch_update_meta({"force_use_core": True})
        return True
    if os.path.isfile(CORE_PATH):
        os.remove(CORE_PATH)
        patch_update_meta({"force_use_core": False})
        return True
    return False


def _clean_restart_env():
    return {
        k: v for k, v in os.environ.items()
        if (not k.startswith("_PYI_")) and k != "_MEIPASS2"
    }


def restart_current_process():
    """Чистый перезапуск .exe / .pyw с освобождением Single-Instance Mutex и очисткой переменных PyInstaller."""
    rel = globals().get("BSS_RELEASE_MUTEX")
    if callable(rel):
        try:
            rel()
        except Exception:
            pass
    clean_env = _clean_restart_env()
    if IS_FROZEN:
        cmd = [sys.executable]
    else:
        script_path = os.path.abspath(globals().get("__file__", sys.argv[0]))
        cmd = [sys.executable, script_path]
    subprocess.Popen(cmd, env=clean_env, close_fds=True)


def apply_staged_exe_update_and_restart(staged_exe_path, target_version=""):
    """
    Пуленепробиваемо подменяет текущий .exe после завершения ВСЕХ процессов PyInstaller (--onefile)
    и запускает новую версию. Пишет attempted_exe_ver до рестарта, чтобы исключить бесконечный цикл.
    """
    if not (IS_FROZEN and staged_exe_path and os.path.isfile(staged_exe_path)):
        raise RuntimeError("No staged .exe found for update.")
    if target_version:
        patch_update_meta({"attempted_exe_ver": str(target_version).strip()})
    rel = globals().get("BSS_RELEASE_MUTEX")
    if callable(rel):
        try:
            rel()
        except Exception:
            pass
    target_exe = os.path.abspath(sys.executable)
    proc_name = os.path.splitext(os.path.basename(target_exe))[0]
    old_exe = target_exe + ".old"
    es_src = staged_exe_path.replace("'", "''")
    es_dst = target_exe.replace("'", "''")
    es_bak = old_exe.replace("'", "''")
    es_pn = proc_name.replace("'", "''")
    ps_script = "\n".join([
        f"for ($i = 0; $i -lt 30; $i++) {{ if (-not (Get-Process -Name '{es_pn}' -ErrorAction SilentlyContinue)) {{ break }}; Start-Sleep -Milliseconds 300 }}",
        "Start-Sleep -Milliseconds 350",
        "$ok = $false",
        "for ($t = 0; $t -lt 5; $t++) {",
        "  try {",
        f"    if (Test-Path -LiteralPath '{es_bak}') {{ Remove-Item -LiteralPath '{es_bak}' -Force -ErrorAction SilentlyContinue }}",
        f"    if (Test-Path -LiteralPath '{es_dst}') {{ Move-Item -LiteralPath '{es_dst}' -Destination '{es_bak}' -Force }}",
        f"    Copy-Item -LiteralPath '{es_src}' -Destination '{es_dst}' -Force",
        "    $ok = $true; break",
        "  } catch { Start-Sleep -Milliseconds 500 }",
        "}",
        f"if ($ok) {{ Remove-Item -LiteralPath '{es_src}' -Force -ErrorAction SilentlyContinue }} elseif ((Test-Path -LiteralPath '{es_bak}') -and (-not (Test-Path -LiteralPath '{es_dst}'))) {{ Move-Item -LiteralPath '{es_bak}' -Destination '{es_dst}' -Force -ErrorAction SilentlyContinue }}",
        f"if (Test-Path -LiteralPath '{es_dst}') {{ Start-Process -FilePath '{es_dst}' }}",
    ])
    enc = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
    cno = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", enc],
        cwd=tempfile.gettempdir(),
        env=_clean_restart_env(),
        creationflags=cno | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
        close_fds=True,
    )


# ───────────── База данных цен ─────────────
class ValueDatabase:
    def __init__(self):
        self.items = {}
        self.aliases = {}
        self.compact_map = {}
        self.last_updated = "Не загружено"
        self.sheet_date = ""

    def load_from_dict(self, raw_tabs, updated_str=""):
        self.items.clear()
        self.aliases.clear()
        self.compact_map.clear()
        self.last_updated = updated_str or datetime.now().strftime("%d.%m.%Y %H:%M")

        tabs = {clean_tab_name(k): v for k, v in raw_tabs.items()}
        for tn in ("Beequip Value list", "Stickers Value list"):
            for r in tabs.get(tn, []):
                for c in r:
                    if "last updated" in c.lower():
                        self.sheet_date = c.strip()
                        break

        for tn in ("Cubs", "Hive Skins", "Vouchers & Services", "Stamps", "Beesmas Stickers", "Bears", "Bees", "Puffshrooms", "All"):
            if tn in tabs:
                self._parse_category_tab(tn, tabs[tn])

        for tn, rows in tabs.items():
            low = tn.lower()
            if low not in IGNORE_TABS and low not in CATEGORY_TABS:
                self._parse_beequip_tab(tn, rows)

        for ex in BUILTIN_EXTRA_ITEMS:
            ek = ex["key"]
            if ek not in self.items:
                self.items[ek] = {
                    "key": ek, "name": ex["name"], "type": ex["type"],
                    "category": ex["category"], "price_raw": ex["price_raw"],
                    "price_disp": ex["price_disp"], "price_pretty": ex["price_pretty"],
                    "low": ex["low"], "high": ex["high"], "demand": ex["demand"],
                    "is_per_sign": ex["is_per_sign"],
                    "subtables": [], "unwaxed_grid": [], "unwaxed_by_pot": {}, "unwaxed_matrix": None,
                    "raw_rows": [], "notes": [], "legend": [],
                }
            for al in ex.get("aliases", [ex["name"]]):
                self._register_aliases(ek, al)

    def _register_aliases(self, key, display_name):
        variants = {display_name}
        no_p = re.sub(r"\s*\([^)]*\)", "", display_name).strip()
        if no_p:
            variants.add(no_p)
        for in_p in re.findall(r"\(([^)]+)\)", display_name):
            if len(in_p.strip()) >= 3:
                variants.add(in_p.strip())
        extras = {
            "snow globe": ["Snowglobe"],
            "pinecone": ["Pine Cone"],
            "pufferfish": ["Festive Pufferfish"],
            "brown cub": ["Brown Bear Cub"],
            "camphor lipbalm": ["Lip Balm", "Camphor Lip Balm"],
        }
        for v in extras.get(display_name.lower(), []):
            variants.add(v)
        for v in variants:
            nk, ck = norm_text(v), norm_compact(v)
            if nk and nk not in self.aliases:
                self.aliases[nk] = key
            if ck and ck not in self.compact_map:
                self.compact_map[ck] = key

    def _parse_category_tab(self, tab_name, rows):
        base_cat = CATEGORY_TABS.get(tab_name.lower(), "Стикер")
        sub_cat = base_cat
        for row in rows:
            ne = [c.strip() for c in row if c.strip()]
            if len(ne) == 1:
                if ne[0].lower() == "vouchers":
                    sub_cat = "Ваучер"
                    continue
                if ne[0].lower() == "services":
                    sub_cat = "Сервис"
                    continue
            i, n = 0, len(row)
            while i < n:
                cell = row[i].strip()
                low = cell.lower()
                if not cell or low in NON_ITEM_WORDS or is_price_cell(cell) or len(cell) > 48 or cell.endswith("."):
                    i += 1
                    continue
                price_raw, step = None, 1
                if i + 2 < n and row[i + 1].strip() == "" and is_price_cell(row[i + 2]):
                    price_raw, step = row[i + 2].strip(), 3
                elif i + 1 < n and is_price_cell(row[i + 1]):
                    price_raw, step = row[i + 1].strip(), 2
                if price_raw is not None:
                    p_disp, lo, hi, demand, ips = parse_price_info(price_raw)
                    clean_name = re.sub(r"\s+", " ", cell).strip()
                    key = norm_compact(re.sub(r"\s*\([^)]*\)", "", clean_name))
                    if key not in self.items:
                        pretty = clean_name.title() if clean_name.islower() else clean_name
                        self.items[key] = {
                            "key": key, "name": pretty, "type": "sticker",
                            "category": sub_cat if tab_name.lower() == "vouchers & services" else base_cat,
                            "price_raw": price_raw, "price_disp": p_disp,
                            "price_pretty": pretty_price(p_disp, lo, hi, ips),
                            "low": lo, "high": hi, "demand": demand, "is_per_sign": ips,
                            "subtables": [], "unwaxed_grid": [], "unwaxed_by_pot": {}, "unwaxed_matrix": None,
                            "raw_rows": [], "notes": [], "legend": [],
                        }
                    elif self.items[key]["demand"] == "—" and demand != "—":
                        self.items[key]["demand"] = demand
                    self._register_aliases(key, clean_name)
                i += step

    def _parse_beequip_tab(self, tab_name, rows):
        pretty = tab_name.strip()
        key = norm_compact(pretty)
        subtables, unw_grid, unw_pot, unw_matrix, notes, legend = split_beequip_sections(rows, pretty)
        nums = []
        for r in rows:
            for c in r:
                if is_price_cell(c):
                    _, lo, hi, _, _ = parse_price_info(c)
                    if lo is not None:
                        nums.append(lo)
                    if hi is not None:
                        nums.append(hi)
        lo_v = min(nums) if nums else None
        hi_v = max(nums) if nums else None
        raw_s = (f"{fmt_num(lo_v)}-{fmt_num(hi_v)}" if hi_v > lo_v else fmt_num(lo_v)) if lo_v is not None else "TBD"
        p_pretty = (f"{fmt_num(lo_v)}–{fmt_num(hi_v)} signs" if hi_v > lo_v else pretty_price(raw_s, lo_v, hi_v)) if lo_v is not None else "TBD"
        self.items[key] = {
            "key": key, "name": pretty, "type": "beequip", "category": "Биквип",
            "price_raw": raw_s, "price_disp": raw_s, "price_pretty": p_pretty,
            "low": lo_v, "high": hi_v, "demand": "По статам", "is_per_sign": False,
            "subtables": subtables, "unwaxed_grid": unw_grid, "unwaxed_by_pot": unw_pot,
            "unwaxed_matrix": unw_matrix, "raw_rows": rows, "notes": notes, "legend": legend,
        }
        self._register_aliases(key, pretty)

    def find_exact_or_fuzzy(self, query, min_score=0.72):
        if not query:
            return None
        nq, cq = norm_text(query), norm_compact(query)
        if not nq:
            return None
        if nq in self.aliases:
            return self.items[self.aliases[nq]]
        if cq in self.compact_map:
            return self.items[self.compact_map[cq]]
        if nq in DISCORD_SLANG_ALIASES and DISCORD_SLANG_ALIASES[nq] in self.items:
            return self.items[DISCORD_SLANG_ALIASES[nq]]
        best_key, best_sc = None, 0.0
        for alias, canon in self.aliases.items():
            if len(alias) < 3:
                continue
            sc = difflib.SequenceMatcher(None, nq, alias).ratio()
            if sc > best_sc:
                best_sc, best_key = sc, canon
        return self.items[best_key] if best_sc >= min_score and best_key else None

    def find_in_ocr_lines(self, lines):
        """
        Ищет предмет в распознанном тексте.
        Поддерживает:
          1) Полные названия из Roblox
          2) Discord-сокращения ("4ar mel charm", "2x 72 ca headband", "bbv")
          3) Если названия нет (карточка с иконкой в Discord) — возвращает None, и далее
             включается infer_beequip_candidates_from_stats() по статам!
        """
        if not lines:
            return None
        cleaned = [norm_text(ln[6:] if ln.startswith("__HB__") else ln) for ln in lines if ln.strip()]
        full_text = " " + " ".join(cleaned) + " "
        full_compact = norm_compact(" ".join(cleaned))

        # 1. Точное совпадение официального названия
        cands = []
        for alias, canon in self.aliases.items():
            if len(alias) < 3:
                continue
            if f" {alias} " in full_text:
                bonus = 10 if any(c == alias for c in cleaned[:4]) else (6 if any(c == alias for c in cleaned) else 0)
                cands.append((len(alias) + bonus, canon))
        if cands:
            cands.sort(reverse=True)
            return self.items[cands[0][1]]

        # 2. Discord-сленг (например "4ar mel charm", "head band" -> "headband")
        slang_hits = []
        for slang, target_key in DISCORD_SLANG_ALIASES.items():
            if target_key not in self.items:
                continue
            if f" {slang} " in full_text or (len(slang) >= 5 and slang.replace(" ", "") in full_compact):
                slang_hits.append((len(slang), target_key))
        if slang_hits:
            slang_hits.sort(reverse=True)
            return self.items[slang_hits[0][1]]

        # 3. Нечёткое совпадение по строкам
        best_item, best_sc = None, 0.0
        for line in cleaned:
            if len(line) < 3 or len(line) > 42:
                continue
            stripped = re.sub(
                r"\b(beequip|sticker|hive skin|cub skin|voucher|potential|waxed|unwaxed|level|type|regular|equip|any|waxes|used)\b",
                "", line,
            ).strip()
            for probe in (line, stripped):
                if len(probe) < 3:
                    continue
                for alias, canon in self.aliases.items():
                    if len(alias) < 3 or abs(len(probe) - len(alias)) > max(4, len(alias) // 2):
                        continue
                    sc = difflib.SequenceMatcher(None, probe, alias).ratio()
                    if sc > best_sc:
                        best_sc, best_item = sc, self.items[canon]
        return best_item if best_sc >= 0.82 else None

    def search_list(self, query, limit=14):
        q = norm_text(query)
        out = []
        for item in self.items.values():
            if not q:
                out.append((50 if item["type"] == "beequip" else 40, item["name"], item))
                continue
            n = norm_text(item["name"])
            if q == n:
                sc = 100
            elif n.startswith(q):
                sc = 80
            elif q in n:
                sc = 60
            else:
                r = difflib.SequenceMatcher(None, q, n).ratio()
                sc = int(r * 50) if r >= 0.55 else 0
            if sc > 0:
                out.append((sc, item["name"], item))
        out.sort(key=lambda x: (-x[0], x[1]))
        return [x[2] for x in out[:limit]]


_TRADE_STAT_SYNONYMS = {
    "hm": ["with hm", "honey mark", "hm"],
    "honeymark": ["with hm", "honey mark", "hm"],
    "nohm": ["no hm", "no honey mark"],
    "bb": ["blue bomb"],
    "bluebomb": ["blue bomb"],
    "bap": ["bap", "bee ability pollen", "ability pollen"],
    "md": ["mark duration", "md"],
    "scp": ["super crit power", "scp"],
    "scc": ["super crit chance", "scc"],
    "hah": ["honey at hive", "hah"],
    "hpg": ["honey per goo", "hpg"],
    "crp": ["crit power", "critical power", "crp"],
    "crc": ["crit chance", "critical chance", "crc"],
    "rga": ["red gather", "rga"],
    "wga": ["white gather", "wga"],
    "bga": ["blue gather", "bga"],
    "rp": ["red pollen", "rp"],
    "wp": ["white pollen", "wp"],
    "bp": ["blue pollen", "bp"],
    "ar": ["ability rate", "ar"],
    "cap": ["capacity", "cap"],
    "pol": ["pollen", "pol"],
    "mbe": ["mbe", "mark"],
    "conv": ["convert", "conv"],
    "gbp": ["goo", "gbp"],
    "ppp": ["petal", "ppp"],
    "hfic": ["honey from", "hfic"],
    "ic": ["instant conversion", "ic"],
    "atk": ["attack", "atk"],
    "ms": ["movespeed", "move speed", "ms"],
    "en": ["energy", "en"],
}


def parse_custom_price_input(raw_text):
    """Parses a custom sign price string like '25', '20-25', '1.5–2.25'. Returns (lo, hi) or None."""
    s = str(raw_text or "").strip().lower().replace(",", ".")
    if not s:
        return None
    s = re.sub(r"\b(signs?|s)\b", "", s).strip()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(?:[-–—~to]+\s*(\d+(?:\.\d+)?))?\+?$", s)
    if not m:
        return None
    try:
        lo = float(m.group(1))
        hi = float(m.group(2)) if m.group(2) is not None else lo
        if lo < 0 or hi < 0 or lo > 100000 or hi > 100000:
            return None
        if hi < lo:
            lo, hi = hi, lo
        return (round(lo, 3), round(hi, 3))
    except Exception:
        return None


def _match_beequip_stat_preset(item, hint_text):
    """Builds a preset bq_state dict + short badge from stat tokens like 'honey mark 10', '4 bap', '4* unwax'."""
    if not item or item.get("type") != "beequip":
        return None, ""
    raw = str(hint_text or "").strip().lower()
    if not raw:
        return None, ""
    norm = re.sub(r"[^a-z0-9★*%/+ ]+", " ", raw)
    norm = re.sub(r"\s+", " ", norm).strip()
    if not norm:
        return None, ""

    pot = 5
    m_star = re.search(r"\b([0-5])\s*(?:\*|★|(?:stars?|pot)\b)", norm)
    if m_star:
        pot = int(m_star.group(1))
        norm = (norm[:m_star.start()] + " " + norm[m_star.end():]).strip()

    wax_mode = None
    if re.search(r"\b(unwaxed|unwax|unw|0/5|clean)\b", norm):
        wax_mode = "unwaxed"
        norm = re.sub(r"\b(unwaxed|unwax|unw|0/5|clean)\b", " ", norm).strip()
    elif re.search(r"\b(caustic|1c|1/5)\b", norm):
        wax_mode = "partial"
        norm = re.sub(r"\b(caustic|1c|1/5)\b", " ", norm).strip()
    elif re.search(r"\b(waxed|5/5)\b", norm):
        wax_mode = "waxed"
        norm = re.sub(r"\b(waxed|5/5)\b", " ", norm).strip()

    norm = re.sub(r"\b(with|and|on|for|of|the)\b", " ", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    compact = re.sub(r"\s+", "", norm)

    # Expand search phrases via synonyms
    phrases = []
    if norm:
        phrases.append(norm)
    toks = [t for t in norm.split() if t]
    want_no = bool(re.search(r"\b(no|without|non)\b", raw))
    for tok in toks:
        if tok in _TRADE_STAT_SYNONYMS:
            for syn in _TRADE_STAT_SYNONYMS[tok]:
                if want_no and syn.startswith("with "):
                    continue
                phrases.append(syn)
        phrases.append(tok)
    if compact in _TRADE_STAT_SYNONYMS:
        phrases.extend(_TRADE_STAT_SYNONYMS[compact])
    nums = re.findall(r"\b\d+(?:\.\d+)?\b", norm)

    subs = item.get("subtables") or []
    ik = item.get("key", "")
    sub_idx = 0
    row_idx = 0
    col_idx = 0
    matched_any = bool(m_star or wax_mode)

    # 1. Match subtable title (e.g. 'With HM (Honey Mark)', 'No HM', 'Blue Bomb')
    if subs and (phrases or compact):
        best_si, best_sc = -1, 0
        for si, sub in enumerate(subs):
            tl = str(sub.get("title") or "").lower()
            sc = 0
            if want_no:
                if "no " in tl or "without" in tl:
                    sc += 10
                elif "with " in tl:
                    sc -= 10
            elif ("no " in tl or "without" in tl) and ("hm" in toks or "honey mark" in raw):
                sc -= 8
            for ph in phrases:
                if len(ph) >= 2 and ph in tl:
                    sc += (8 if len(ph) >= 4 else 4)
            # Also check if row/col headers mention the requested stat
            rc_blob = " ".join(
                [expand_stat_readable(r[0], item_key=ik).lower() for r in sub.get("rows", [])[:12]]
                + [expand_stat_readable(c, item_key=ik).lower() for c in sub.get("cols", [])[:12]]
            )
            for ph in phrases:
                if len(ph) >= 3 and ph in rc_blob:
                    sc += 2
            if sc > best_sc:
                best_sc, best_si = sc, si
        if best_si >= 0 and best_sc > 0:
            sub_idx = best_si
            matched_any = True
            if wax_mode is None:
                wax_mode = "waxed"

    # 2. Match row / col inside chosen subtable
    if subs and (wax_mode != "unwaxed") and (phrases or nums):
        sub = subs[min(sub_idx, len(subs) - 1)]
        best_ri, best_rsc = -1, 0
        for ri, r in enumerate(sub.get("rows", [])):
            rl = expand_stat_readable(r[0], item_key=ik).lower() + " " + str(r[0]).lower()
            sc = 0
            for ph in phrases:
                if len(ph) >= 2 and ph in rl:
                    sc += 4
            for n in nums:
                if re.search(rf"(?<![\d.]){re.escape(n)}(?![\d.])", rl):
                    sc += 10
            if sc > best_rsc:
                best_rsc, best_ri = sc, ri
        if best_ri >= 0 and best_rsc >= 4:
            row_idx = best_ri
            matched_any = True
            if wax_mode is None:
                wax_mode = "waxed"

        best_ci, best_csc = -1, 0
        for ci, c in enumerate(sub.get("cols", [])):
            cl = expand_stat_readable(c, item_key=ik).lower() + " " + str(c).lower()
            sc = 0
            for ph in phrases:
                if len(ph) >= 2 and ph in cl:
                    sc += 4
            for n in nums:
                if re.search(rf"(?<![\d.]){re.escape(n)}(?![\d.])", cl):
                    sc += 8
            if sc > best_csc:
                best_csc, best_ci = sc, ci
        if best_ci >= 0 and best_csc >= 4:
            col_idx = best_ci
            matched_any = True
            if wax_mode is None:
                wax_mode = "waxed"

    if not matched_any:
        return None, ""

    if wax_mode == "unwaxed":
        slots = ["", "", "", "", ""]
    elif wax_mode == "partial":
        slots = ["caustic", "", "", "", ""]
    else:
        slots = ["hard", "hard", "hard", "hard", "hard"]

    req_rule = REQUIRED_ABILITY_RULES.get(ik)
    st = {
        "pot": pot,
        "wax_slots": slots,
        "sub": sub_idx,
        "row": row_idx,
        "col": col_idx,
        "unw_stat": 0,
        "hb2": 0,
        "req_ab": bool(req_rule),
    }
    w_num = sum(1 for s in slots if s)
    w_m = "unwaxed" if w_num == 0 else ("waxed" if w_num >= 5 else "partial")
    ev = evaluate_beequip(
        item, w_m, pot, sub_idx, row_idx, col_idx,
        waxes_count=w_num, has_req_ability=bool(req_rule),
        unw_stat_idx=0, wax_slots=slots, extra_hb_idx=0,
    )
    badge = ev.get("label") or (subs[sub_idx]["title"] if subs else f"{pot}★")
    return st, badge


def parse_trade_query_hint(query, db, limit=8):
    """Stat-aware Trade search: returns [(item, preset_state_or_None, hint_badge), ...]."""
    q = str(query or "").strip()
    if not q:
        return []
    results = []
    seen = set()

    # 1. Direct name search first
    for it in db.search_list(q, limit=limit):
        if it["key"] not in seen:
            seen.add(it["key"])
            results.append((it, None, ""))

    # 2. Multi-word Beequip + stat hint matching (e.g. 'smiley honey mark', 'drum 4 bap', 'pinecone 12')
    words = [w for w in re.split(r"\s+", q) if w]
    if len(words) >= 2:
        bq_hits = []
        for split_i in range(min(3, len(words) - 1), 0, -1):
            name_part = " ".join(words[:split_i])
            stat_part = " ".join(words[split_i:])
            np_toks = [norm_text(t) for t in words[:split_i] if norm_text(t)]
            cands = db.search_list(name_part, limit=5)
            for it in cands:
                if it.get("type") != "beequip":
                    continue
                nn = norm_text(it["name"])
                if not all(t in nn for t in np_toks):
                    continue
                st, badge = _match_beequip_stat_preset(it, stat_part)
                if st is not None:
                    bq_hits.append((it, st, badge))
            if bq_hits:
                break
        if bq_hits:
            # Put stat-matched Beequips right at the top!
            merged = []
            used = set()
            for it, st, badge in bq_hits:
                if it["key"] not in used:
                    used.add(it["key"])
                    merged.append((it, st, badge))
            for it, st, badge in results:
                if it["key"] not in used:
                    used.add(it["key"])
                    merged.append((it, st, badge))
            return merged[:limit]

    # 3. Single-token stat shortcut (e.g. 'honey mark' -> Smiley Sticker With HM)
    ql = q.lower()
    if not results and any(k in ql for k in ("honey mark", "hm", "mark duration")):
        sm = db.items.get("smileysticker")
        if sm:
            st, badge = _match_beequip_stat_preset(sm, q)
            if st:
                return [(sm, st, badge)]

    return results[:limit]


# ───────────── Определение безымянной карточки биквипа в Discord по статам ─────────────
def infer_beequip_candidates_from_stats(db, ocr_lines, info, icon_color=None):
    """
    Если на карточке в Discord нет названия (только иконка + статы),
    подбирает список наиболее вероятных биквипов по уникальной комбинации статов.
    """
    hb = info["hb_stats"]
    base = info["base_stats"]
    abs_s = info["abilities"]
    all_keys = set(hb.keys()) | set(base.keys())
    low_all = " ".join(ln[6:] if ln.startswith("__HB__") else ln for ln in ocr_lines).lower()

    scores = {}

    def add(key, pts):
        if key in db.items:
            scores[key] = scores.get(key, 0) + pts

    # 100% уникальные сигнатуры биквипов в Bee Swarm Simulator
    if "hm" in abs_s:
        add("smileysticker", 90)
    if "md" in all_keys:
        add("smileysticker", 45 if "hm" in abs_s else 30)
        add("festivewreath", 40 if "hm" not in abs_s else 10)
    if "pine" in low_all or ("cap" in all_keys and "pol" in all_keys):
        add("pinecone", 85)
    if "gbp" in all_keys or "ppp" in all_keys or "hfic" in all_keys:
        add("camphorlipbalm", 85)
    if "gbc" in all_keys or "gfc" in all_keys:
        add("beadlizard", 85)
    if "reindeer fetch" in low_all or "reindeer" in low_all:
        add("reindeerantlers", 120)
    if "wga" in all_keys or "rga" in all_keys or "bga" in all_keys:
        add("sweatband", 85)
    if "ap" in all_keys:
        add("pinkshades", 115)
    if "ll" in all_keys:
        add("charmbracelet", 115)
    if "irc" in all_keys or "rose" in low_all:
        add("roseheadband", 85)
    elif "ca" in all_keys:
        ca_v = hb.get("ca", base.get("ca", 0.0))
        non_rh = all_keys & {"rp", "bgp", "hah", "hpg", "cap", "bfc", "wfc", "ll", "hft", "crc", "md", "ar", "ap", "crp"}
        if ca_v >= 45.0 or (not non_rh and not (abs_s & {"melody", "tl", "hm", "haste"}) and "reindeer fetch" not in low_all):
            add("roseheadband", 85)
    if "mrt" in all_keys:
        add("icicles", 85)
    if "rba" in all_keys:
        add("thumbtack", 85)
    if "irbc" in all_keys or "inferno" in abs_s:
        add("demontalisman", 85)
    if "hpg" in all_keys:
        add("candyring", 85)
    if "bgp" in all_keys:
        add("poinsettia", 85)
    if "scc" in all_keys or "focus" in abs_s:
        add("pinkshades", 75)
    if "scp" in all_keys:
        if "scc" in all_keys or "focus" in abs_s:
            add("pinkshades", 60)
        elif "bms" in all_keys or "pms" in all_keys:
            add("whistle", 80)
        elif "crp" in all_keys:
            add("kazoo", 80)
        else:
            add("pinkshades", 35)
            add("whistle", 30)
            add("kazoo", 25)
            add("camobandana", 15)
    if "hah" in all_keys:
        if "crah" in all_keys:
            add("elfcap", 85)
        elif "md" in all_keys:
            add("festivewreath", 70)
        elif "melody" in abs_s:
            add("charmbracelet", 70)
        else:
            add("candyring", 55)
            add("elfcap", 45)
    if "crah" in all_keys and "hah" not in all_keys:
        add("beesmastreehat", 55)
        add("thimble", 45)
        add("elfcap", 35)
    if "atl" in all_keys:
        add("paperangel", 55)
        add("paperclip", 55 if "tl" not in abs_s else 80)
    if "tl" in abs_s:
        add("paperclip", 55)
        add("beadlizard", 50)
    if "melody" in abs_s:
        add("charmbracelet", 75)
        add("whistle", 45)
    if "bfc" in all_keys and "wfc" in all_keys:
        add("snowtiara", 125)
    elif "bfc" in all_keys:
        add("snowtiara", 75)
        add("beret", 60)
    elif "wfc" in all_keys or "wp" in all_keys:
        add("autumnsunhat", 60)
        add("warmscarf", 35)
    if "rp" in all_keys and "bgp" not in all_keys:
        if "rfc" in all_keys or "ca" in all_keys or "poinsettia" in low_all:
            add("poinsettia", 95)
            add("singlemitten", 40)
        else:
            add("singlemitten", 55)
            add("poinsettia", 50)
    if "haste" in abs_s:
        if "bap" in all_keys:
            add("toydrum", 95)
        elif "scp" in all_keys or "bms" in all_keys or "pms" in all_keys:
            add("whistle", 95)
        else:
            add("toydrum", 45)
            add("whistle", 45)
    if "melody" in abs_s and "bap" in all_keys:
        add("toyhorn", 95)
    if base.get("bap", 0) >= 10.0:
        add("pinkshades", 110)
    elif "bap" in all_keys and "atl" not in all_keys and "gbc" not in all_keys:
        # Как карточка Toy Drum в видео: только Bee Ability Pollen + Waxes Used + Potential
        add("toydrum", 65)
        add("toyhorn", 55)
        add("paperangel", 45)
        add("paperclip", 40)
    if "bp" in all_keys and "bms" in all_keys:
        add("bubblelight", 80)
    elif "bp" in all_keys:
        add("camphorlipbalm", 55)
        add("beadlizard", 45)
        add("bubblelight", 40)
    if "fp" in all_keys:
        add("electriccandle", 50)
        add("beadlizard", 45)
    if "crp" in all_keys and "scp" not in all_keys:
        crp_v = hb.get("crp", base.get("crp", 0.0))
        if crp_v <= 5.5:
            add("kazoo", 78)
            add("beesmastop", 38)
            add("pinkshades", 15)
        else:
            add("beesmastop", 72)
            add("kazoo", 65)
            add("pinkshades", 15)
    if "crc" in all_keys:
        add("kazoo", 55 if "crp" in all_keys else 45)
        add("toydrum", 30)
        add("pinkshades", 25)
    if "cr" in all_keys and "crah" not in all_keys and "bap" not in all_keys:
        add("thimble", 55)
        add("toyhorn", 45)
    if "bms" in all_keys and "scp" not in all_keys and "bp" not in all_keys:
        add("bubblelight", 55)
        add("whistle", 50)
    if "hft" in all_keys and "hpg" not in all_keys and "melody" not in abs_s:
        add("charmbracelet", 60)
        add("candyring", 45)
    if "bar" in all_keys:
        add("peppermintantennas", 75)
    if "mbe" in all_keys:
        add("smileysticker", 55)
    if "ba" in all_keys and "rba" not in all_keys:
        add("bandage", 55)
        add("thumbtack", 45)
        add("roseheadband", 40)
    if "ar" in all_keys and not scores:
        add("charmbracelet", 45)
        add("peppermintantennas", 45)
        add("festivewreath", 35)
    if "cap" in all_keys and not scores:
        add("reindeerantlers", 50)
        add("beret", 45)
        add("pinecone", 40)
    if abs_s & {"blue_bomb_plus", "red_bomb_plus", "buzz_bomb_plus"}:
        add("bangsnap", 85)
    elif "buzz_bomb" in abs_s:
        add("bottlecap", 75)
    if abs_s & {"blue_boost", "red_boost"}:
        add("lei", 70)
        add("beret", 45)
    if "baby_love" in abs_s:
        add("reindeerantlers", 90)

    # Метаданные Roblox-карточки (Bee must be ..., Color: Any/Red/Blue, Level) — мгновенно отсекают несовместимые биквипы!
    if re.search(r"must\s*be\s*legendary", low_all):
        add("charmbracelet", 75)
    if re.search(r"common\s*or\s*rare", low_all):
        add("beadlizard", 35)
        add("paperclip", 35)
        add("thumbtack", 20)
    if re.search(r"color\s*[:;]?\s*any\b", low_all) and scores:
        for strict_col in ("roseheadband", "poinsettia", "demontalisman", "singlemitten", "thumbtack", "snowtiara", "beret", "bubblelight", "icicles"):
            if strict_col in scores:
                scores[strict_col] -= 35
    elif re.search(r"color\s*[:;]?\s*red\b", low_all) and scores:
        for rk in ("roseheadband", "poinsettia", "demontalisman", "singlemitten", "thumbtack"):
            if rk in scores:
                scores[rk] += 35
    elif re.search(r"color\s*[:;]?\s*blue\b", low_all) and scores:
        for bk in ("snowtiara", "beret", "bubblelight", "icicles"):
            if bk in scores:
                scores[bk] += 35

    # Уточнение по цвету иконки на карточках без названия (BSSTRADES / Discord)
    if icon_color and scores:
        color_hints = {
            "yellow": ["whistle", "toyhorn", "smileysticker", "autumnsunhat", "electriccandle"],
            "green": ["kazoo", "pinecone", "festivewreath", "camobandana", "elfcap", "beadlizard"],
            "brown": ["toydrum", "reindeerantlers", "pinecone", "beesmastreehat"],
            "orange": ["autumnsunhat", "candyring", "electriccandle", "toydrum"],
            "pink": ["pinkshades", "pinkeraser", "candyring", "roseheadband"],
            "red": ["toydrum", "roseheadband", "poinsettia", "singlemitten", "demontalisman", "bandage", "toyhorn", "beesmastop"],
            "blue": ["beret", "snowtiara", "bubblelight", "icicles", "thimble", "snowglobe"],
            "silver": ["charmbracelet", "paperclip", "thimble", "bottlecap", "paperangel", "thumbtack"],
        }
        for k in color_hints.get(icon_color, []):
            if k in scores:
                scores[k] += 36
        # Особый развод: жёлтая иконка + Melody = почти всегда Whistle, а не серый Charm Bracelet!
        if icon_color == "yellow" and "melody" in abs_s and "whistle" in scores:
            scores["whistle"] += 25

    ranked = sorted(scores.items(), key=lambda x: -x[1])
    return [db.items[k] for k, _ in ranked[:5]]


# ───────────── Проверка открытой карточки + анализ статов (Roblox + Discord) ─────────────
def is_beequip_card_open(ocr_lines):
    low = "\n".join(ln[6:] if ln.startswith("__HB__") else ln for ln in ocr_lines).lower()
    markers = (
        "potential", "waxes used", "hive bonus", "unequip",
        "put in storage", "discard", "only for", "limit:",
        "ability:", "full wax", "unwaxed", "pot ",
    )
    if any(m in low for m in markers):
        return True
    if re.search(r"(?:[+-]\d+(?:\.\d+)?%|\d+(?:\.\d+)?\s*\+\s*%)", low):
        return True
    # Короткая запись из Discord вроде "4ar mel charm", "72 ca headband", "10MD / Honey Mark", "16/10 pinecone"
    if re.search(r"\b\d+(?:\.\d+)?\s*\+?\s*(?:ar|ca|scp|bap|hah|hft|hpg|crah|crp|bp|gbp|gbc|wfc|bfc|wp|rp|bgp|wga|rga|bga|md|atl|bms|mrt|rba|irc|irbc|pot)\b", low):
        return True
    if re.search(r"\b1[3-9]/[89]|1[3-9]/1[01]\b", low):
        return True
    return False


def check_required_ability(req_key, abilities):
    if req_key == "any_bomb_plus":
        return bool(abilities & {"blue_bomb_plus", "red_bomb_plus", "buzz_bomb_plus"})
    if req_key == "any_boost":
        return bool(abilities & {"blue_boost", "red_boost"})
    return req_key in abilities


# Физические потолки статов биквипов BSS (для защиты от OCR-искажения '%' -> '00'/'06'/'30'/'90'/'96'/'0')
STAT_MAX_SANE = {
    "bap": 15.0, "ap": 40.0, "hah": 20.0, "hft": 20.0, "hpg": 20.0, "ar": 15.0, "bar": 10.0,
    "scp": 25.0, "scc": 25.0, "crp": 120.0, "crc": 35.0, "crah": 15.0, "cr": 25.0,
    "ca": 120.0, "bp": 25.0, "gbp": 10.0, "gbc": 30.0, "gfc": 30.0, "fp": 15.0,
    "wfc": 18.0, "bfc": 18.0, "rfc": 18.0, "wp": 25.0, "rp": 25.0, "blp": 25.0, "bgp": 25.0,
    "wga": 50.0, "rga": 50.0, "bga": 50.0, "md": 20.0, "atl": 15.0, "bms": 15.0,
    "pms": 15.0, "mrt": 10.0, "rba": 10.0, "ba": 10.0, "irbc": 25.0, "irc": 25.0, "ic": 25.0,
    "ppp": 1.5, "pfp": 1.5, "pfb": 25.0, "pft": 25.0, "hfic": 20.0, "mbe": 15.0,
    "bft": 25.0, "tc": 10.0, "ll": 20.0, "rfp": 30.0, "gp": 25.0,
    "rbp": 25.0, "bbp": 25.0, "bzbp": 25.0, "bmp": 25.0, "gpol": 25.0,
    "en": 60.0, "ms": 30.0, "atk": 30.0, "ga": 80.0,
    "cap": 35.0, "cap_flat": 250000.0, "pol": 25.0,
}

_PCT_TAIL2 = ("00", "06", "04", "96", "90", "30", "80", "60", "98", "36", "08", "86", "50", "20", "40")
_PCT_TAIL1 = ("0", "6", "9", "8")


def _sanitize_ocr_stat_val(skey, val, raw_num_s="", has_pct=False):
    """Убирает типичные OCR-склейки знака '%' в цифры ('15%' -> '1500', '10%' -> '1030'/'1006', '3%' -> '300'/'30', '77%' -> '770')."""
    if val is None:
        return None
    if val < 0:
        if skey == "mrt":
            val = abs(val)
        else:
            return None
    mx = STAT_MAX_SANE.get(skey, 100.0)
    # Особый случай множителей Pepper Patch Pollen / Pollen From Planters (x1.04 / x1.05 / x1.06): OCR иногда читает '11.04' или '104'
    if skey in ("ppp", "pfp"):
        if 1.0 <= val <= 1.25:
            return round(val, 2)
        if 10.0 <= val <= 12.5:
            return round(val - 10.0, 2)
        if 100.0 <= val <= 125.0:
            return round(val / 100.0, 2)
        return None
    # Авто-исправление потерянной точки на мелких карточках (напр. "49% Blue Field Capacity" -> 4.9%, "67% BFC" -> 6.7%),
    # но НЕ ломаем реальные 10–18% White Field Capacity на Autumn Sunhat!
    if skey in ("bfc", "wfc", "rfc", "hft") and ("." not in raw_num_s and "," not in raw_num_s) and mx < val <= 99.0:
        return round(val / 10.0, 2)
    if val <= mx:
        return round(val, 2)
    # Если число выше физического потолка стата — пробуем отрезать склеенный хвост от '%'
    if abs(val - round(val)) < 1e-6:
        s_int = str(int(round(val)))
        if len(s_int) >= 3 and s_int[-2:] in _PCT_TAIL2:
            cand = float(s_int[:-2])
            if 0.0 <= cand <= mx:
                return cand
        if len(s_int) >= 2 and s_int[-1] in _PCT_TAIL1:
            cand = float(s_int[:-1])
            if 0.0 <= cand <= mx:
                return cand
    return None


def analyze_beequip_ocr(ocr_lines, detected_stars=None, detected_waxes=None):
    # Support __HB__ prefix from yellow font detector (BSSTRADES / Roblox Hive Bonus)
    clean_lines = [ln[6:].strip() if ln.startswith("__HB__") else ln.strip() for ln in ocr_lines]
    full_low = "\n".join(clean_lines).lower()

    # Unpack visual wax detection: supports int OR {"count": n, "types": [...]} OR list
    vis_wax_count = None
    vis_wax_types = []
    if isinstance(detected_waxes, dict):
        vis_wax_count = detected_waxes.get("count")
        vis_wax_types = [str(x).lower() for x in (detected_waxes.get("types") or []) if x][:5]
    elif isinstance(detected_waxes, (list, tuple)):
        vis_wax_types = [str(x).lower() for x in detected_waxes if x][:5]
        vis_wax_count = len(vis_wax_types)
    elif isinstance(detected_waxes, int):
        vis_wax_count = detected_waxes

    waxes = None
    wm = re.search(r"waxes?\s*(?:used|usd|oset|use[a-z]?|[a-z]{2,5})\s*[:\-]?\s*([0-5il|])", full_low)
    has_wax_parens = bool(re.search(r"\(\s*\d+(?:\.\d+)?\s*[+•.\-]\s*\d+", full_low))
    is_lf_or_offering = bool(
        re.search(r"\d+(?:\.\d+)?\s*\+\s*%|\b\d+\s*md\b", full_low)
    )
    is_roblox_ui = any(
        m in full_low for m in (
            "level:", "color:", "limit:", "only for", "unequip", "put in storage",
            "discard", "waxes used", "case is full", "add to case", "not equipped", "hive bonus",
        )
    )
    if wm:
        wch = wm.group(1)
        waxes = 1 if wch in ("i", "l", "|") else int(wch)
    elif "unwaxed" in full_low or re.search(r"\bunw\b", full_low):
        waxes = 0
    elif "full wax" in full_low or "5/5" in full_low or is_lf_or_offering:
        waxes = 5

    # Parse explicit wax types from text (e.g., "1 caustic", "1/5 caustic", "2c 3h", "caustic waxed")
    text_wax_types = []
    m_c_only = re.search(r"\b([1-5])\s*(?:/\s*5\s*)?caustic(?:s|\s*wax(?:es|ed)?)?\b", full_low)
    m_h_only = re.search(r"\b([1-5])\s*(?:/\s*5\s*)?hard(?:\s*wax(?:es|ed)?)?\b", full_low)
    m_s_only = re.search(r"\b([1-5])\s*(?:/\s*5\s*)?soft(?:\s*wax(?:es|ed)?)?\b", full_low)
    m_sw_only = re.search(r"\b([1-5])\s*(?:/\s*5\s*)?swirl(?:ed)?(?:\s*wax(?:es|ed)?)?\b", full_low)
    if m_c_only:
        text_wax_types.extend(["caustic"] * int(m_c_only.group(1)))
    if m_h_only:
        text_wax_types.extend(["hard"] * int(m_h_only.group(1)))
    if m_s_only:
        text_wax_types.extend(["soft"] * int(m_s_only.group(1)))
    if m_sw_only:
        text_wax_types.extend(["swirled"] * int(m_sw_only.group(1)))
    if not text_wax_types:
        # Short shorthand like "1c 2h", "2c", "1c4h"
        for m_sh in re.finditer(r"\b([1-5])c(?:\s*([1-5])h)?(?:\s*([1-5])s)?\b", full_low):
            text_wax_types.extend(["caustic"] * int(m_sh.group(1)))
            if m_sh.group(2):
                text_wax_types.extend(["hard"] * int(m_sh.group(2)))
            if m_sh.group(3):
                text_wax_types.extend(["soft"] * int(m_sh.group(3)))
            break
    text_wax_types = text_wax_types[:5]

    wax_types = vis_wax_types if vis_wax_types else text_wax_types
    if vis_wax_count is not None and 0 <= vis_wax_count <= 5:
        if waxes is None:
            waxes = vis_wax_count
        elif vis_wax_count == 5 and waxes < 5:
            waxes = 5
        elif vis_wax_count == 0 and not has_wax_parens and not text_wax_types:
            waxes = 0
    if waxes is None and text_wax_types:
        waxes = len(text_wax_types)
    if waxes is not None and len(wax_types) > waxes:
        wax_types = wax_types[:waxes]
    elif waxes is not None and 0 < len(wax_types) < waxes:
        wax_types = wax_types + ["hard"] * (waxes - len(wax_types))

    pot = detected_stars
    if pot is None:
        pm = re.search(r"potential\s*[:\-]?\s*(\d)", full_low)
        if not pm:
            pm = re.search(r"\b([0-5])\s*pot\b", full_low)
        if pm:
            pot = int(pm.group(1))

    hb_stats, base_stats, abilities, tags = {}, {}, set(), []
    hb_conf, base_conf = {}, {}
    prewax_hb, prewax_base, wax_deltas, rounded_prewax = {}, {}, {}, {}
    exact_prewax_keys = set()
    has_parens_breakdown = False
    if waxes is not None:
        if waxes == 0:
            tags.append("0/5 unwaxed")
        else:
            c_cnt = sum(1 for x in wax_types if x == "caustic")
            if c_cnt > 0:
                tags.append(f"{waxes}/5 ({c_cnt} Caustic)")
            else:
                tags.append(f"Waxes {waxes}/5")
    if pot is not None:
        tags.append(f"{pot}★")

    # Проверяем формат Pinecone "16/10/1" или "15/9"
    pm_pine = re.search(r"\b(1[3-9]|2[01])\s*/\s*(8|9|10|11)(?:\s*/\s*([12]))?\b", full_low)
    if pm_pine:
        base_stats["cap"] = float(pm_pine.group(1))
        base_conf["cap"] = 3
        base_stats["pol"] = float(pm_pine.group(2))
        base_conf["pol"] = 3
        if pm_pine.group(3):
            base_stats["ar"] = float(pm_pine.group(3))
            base_conf["ar"] = 3
        tags.append(f"Pine {pm_pine.group(0)}")

    # Объединяем перенесённые строки вида "[Hive Bonus] +1% Mark" + "Duration" и "(0+3)" с сохранением флага жёлтого цвета.
    # ВАЖНО: никогда не приклеиваем следующую строку стата, если текущая строка УЖЕ содержит законченный стат!
    def _has_complete_stat(txt):
        tl = txt.lower()
        return any(re.search(sp, tl) for sp, _ in STAT_PATTERNS)

    merged_lines = []
    i = 0
    while i < len(ocr_lines):
        raw_cur = ocr_lines[i].strip()
        cur_yellow = raw_cur.startswith("__HB__")
        cur = raw_cur[6:].strip() if cur_yellow else raw_cur
        i += 1
        # Поглощаем до 2 перенесённых строк (напр. "[Hive Bonus] +18% Pine Tree Forest" + "Capacity" + "(14+4)")
        for _ in range(2):
            if i >= len(ocr_lines):
                break
            raw_nxt = ocr_lines[i].strip()
            nxt_yellow = raw_nxt.startswith("__HB__")
            nxt = raw_nxt[6:].strip() if nxt_yellow else raw_nxt
            is_parens_nxt = bool(nxt and re.match(r"^[\(\{\[]\s*\d+(?:\.\d+)?\s*[+•.\-]\s*\d+(?:\.\d+)?\s*[\)\}\]]$", nxt))
            nxt_clean_lead = re.sub(r"^[\(\[\'\"\\`.,:;]+", "", nxt).strip() if nxt else ""
            nxt_words = re.sub(r"\([^)]*\)", "", nxt_clean_lead).split() if nxt_clean_lead else []
            cur_is_cr_prefix = bool(re.search(r"convert\s*rate(?:\s*at)?\s*$", cur, re.I))
            is_at_hive_tail = bool(cur_is_cr_prefix and re.match(r"^(?:at\s+)?hive\b", nxt_clean_lead, re.I))
            is_wrap_tail = bool(
                nxt_clean_lead
                and (cur_yellow == nxt_yellow)
                and (is_at_hive_tail or not _has_complete_stat(cur))
                and not (len(nxt_words) >= 2 and _has_complete_stat(nxt_clean_lead) and not is_at_hive_tail)
                and not re.match(r"^[+\-×x\d]", nxt_clean_lead)
                and len(nxt_clean_lead) <= 26
                and re.search(r"(duration|pollen|power|chance|rate|capacity|amount|energy|lifespan|conversion|attack|mark|link|band|hive|tokens|time|wax)", nxt_clean_lead, re.I)
            )
            if is_parens_nxt or is_wrap_tail:
                cur = cur + " " + nxt_clean_lead if is_wrap_tail else cur + " " + nxt
                cur_yellow = cur_yellow or nxt_yellow
                i += 1
            else:
                break
        merged_lines.append((cur, cur_yellow))

    def _put_stat(target_dict, conf_dict, skey, val, conf):
        if val is None:
            if skey not in target_dict:
                target_dict[skey] = 1.0
                conf_dict[skey] = 0
            return
        old_c = conf_dict.get(skey, -1)
        if conf >= old_c:
            target_dict[skey] = val
            conf_dict[skey] = conf

    pending_hb = False
    flat_hb_keys = set()
    flat_base_keys = set()
    for line, is_yellow_hb in merged_lines:
        ll = line.lower().strip()
        if not ll:
            continue
        line_has_hb = (
            ("hive bonus" in ll)
            or ("[hive" in ll)
            or ("hive]" in ll)
            or bool(re.search(r"\bhb\b|h[il1]ve\s*b[o0]n", ll))
        )
        # Если на предыдущей строке был обрывок '[Hive Bonus] Pepper Patch', а текущая строка —
        # самостоятельный зелёный Bee Stat ('+30 Gather Amount'), сбрасываем pending_hb!
        if pending_hb and not is_yellow_hb and not line_has_hb and re.match(r"^[+\-×x]?\s*\d", ll):
            pending_hb = False
        is_hb = line_has_hb or pending_hb or is_yellow_hb

        # Способности
        if not re.search(r"\d+\s*%", ll) or "ability" in ll or "mel" in ll or "ticket" in ll or "baby" in ll:
            for apat, akey in ABILITY_PATTERNS:
                if re.search(apat, ll):
                    abilities.add(akey)
                    lbl = "+" + akey.replace("_plus", "+").replace("_", " ").title()
                    if lbl not in tags:
                        tags.append(lbl)

        # Полные названия статов (как в Roblox и на карточках BSSTRADES, включая +14,000 Capacity, 6+%, 4,9%, x1.01)
        ll = re.sub(r"(\d+(?:\.\d+)?)\s*(?:0/0|0/6|0/o|0/ö|o/o|9/0|0<0|0/0\b)", r"\1%", ll)
        ll = re.sub(r"(\d{1,3})\.(\d{3})(?=\s*(?:capacity|cap\b))", r"\1,\2", ll)
        no_p = re.sub(r"[\(\{\[]\s*\d+(?:\.\d+)?\s*[+•.\-]\s*\d+(?:\.\d+)?\s*[\)\}\]]", "", ll)
        no_p = re.sub(r"\([^)]*\)", "", no_p)
        # Типичные OCR-замены цифр в начале чисел: "IO" -> "10", "i6%" -> "16%", "l5%" -> "15%"
        no_p = re.sub(r"^\s*[il1][o0](?=\s*[\.+%,'`\u2022]|\s+[a-z])", "10", no_p)
        no_p = re.sub(r"(?:^|(?<=[\s+\-\]]))[il|](\d)(?=\s*(?:%|x|[.,]\d|\s+[a-z]))", r"1\1", no_p)
        num_m = re.search(r"(?:^|[\s\[:'\"•*.,])(x)?\s*([+-]?\d{1,3}(?:,\d{3})+|[+-]?\d+(?:[.,]\d+)?)\s*\+?\s*(%|x)?", no_p)
        raw_num_s = num_m.group(2) if num_m else ""
        has_pct = bool(num_m and (num_m.group(1) or num_m.group(3)))
        is_thousands_flat = bool(re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+", raw_num_s)) and not has_pct
        if is_thousands_flat:
            raw_val = float(raw_num_s.replace(",", ""))
        else:
            raw_val = float(raw_num_s.replace(",", ".")) if raw_num_s else None

        # Скобочная сумма строго внутри скобок (8+2) / {18+6) / (0•3) / (0-5) / (14+4) — не путаем с "12+06" ("12+%")!
        parens_sum = None
        parens_ab = None
        pm_sum = re.search(r"[\(\{\[]\s*(\d+(?:\.\d+)?)\s*([+•.\-])\s*(\d+(?:\.\d+)?)\s*[\)\}\]]", ll)
        if pm_sum:
            try:
                a_v, sep_ch, b_v = float(pm_sum.group(1)), pm_sum.group(2), float(pm_sum.group(3))
                if 0.0 <= a_v <= 100.0 and 0.0 <= b_v <= 50.0:
                    parens_sum = round(a_v + b_v, 2)
                    parens_ab = (a_v, sep_ch, b_v)
                    has_parens_breakdown = True
            except Exception:
                parens_sum = None
                parens_ab = None

        matched_full = False
        for spat, skey in STAT_PATTERNS:
            if re.search(spat, ll):
                matched_full = True
                # Плоская ёмкость (+14,000 / +25,000 / +2,500 / +500 Capacity без '%') НЕ должна путаться с '% Capacity'
                if skey == "cap" and raw_val is not None and (is_thousands_flat or (not has_pct and abs(raw_val) >= 100.0)):
                    skey = "cap_flat"
                is_flat_stat = (skey == "cap_flat") or (not has_pct and skey in ("ga", "ca", "atk", "en"))
                san_val = _sanitize_ocr_stat_val(skey, raw_val, raw_num_s=raw_num_s, has_pct=has_pct)
                was_corrupted = (raw_val is not None and san_val != raw_val)
                # Приоритет доверия:
                # - Чистое число с '%' в пределах стата (напр. '+6.7% BFC (5+2)', '+5% BAP', '+15% BP') — conf=3 (не перезаписываем округлённым/размытым '(5+2)' или '(0+3)'!)
                # - Если число потеряно, не имеет '%' или было искажено ('+1006 MD (8+2)', '+30. GBP (0•3)'), а скобки '(A+B)' дают адекватную сумму — берём сумму (conf=3)!
                if san_val is not None and has_pct and not was_corrupted:
                    val = san_val
                    conf = 3
                elif parens_sum is not None and parens_sum <= STAT_MAX_SANE.get(skey, 100.0):
                    if san_val is None or was_corrupted or not has_pct:
                        val = parens_sum
                        conf = 3
                    else:
                        val = san_val
                        conf = 2
                else:
                    val = san_val
                    conf = 2 if (san_val is not None and has_pct) else (1 if san_val is not None else 0)
                # Mark Duration >= 3% (напр. 10% MD) — всегда базовый стат, а не MD Hive Bonus (0–2%)
                treat_as_hb = is_hb and not (skey == "md" and val is not None and val >= 3.0 and not line_has_hb)
                # Никогда не повышаем точный дубль из 2-го OCR-прохода (напр. +28% CRC или +13% SCC) в Hive Bonus!
                _is_distinct_second_hb = (
                    val is not None
                    and skey in base_stats
                    and skey not in hb_stats
                    and abs(val - base_stats[skey]) > 0.25
                    and val < base_stats[skey]
                    and skey not in ("ap", "crc", "en", "ms", "atk", "ga", "ca", "wga", "rga", "bga", "gbc", "gfc")
                    and (skey != "md" or val < 3.0)
                    and (skey != "scc" or val <= 4.0)
                )
                dst_is_hb = treat_as_hb or _is_distinct_second_hb
                if treat_as_hb:
                    if val is not None or skey in ("ar", "bar", "bft", "tc", "ba", "scc", "rp", "wp", "blp"):
                        _put_stat(hb_stats, hb_conf, skey, val, conf)
                        if is_flat_stat:
                            flat_hb_keys.add(skey)
                elif _is_distinct_second_hb:
                    # Страховка для BSSTRADES.COM: если стат встретился дважды с РАЗНЫМ меньшим значением (напр. +10% MD и +1% MD),
                    # второй — это жёлтый [Hive Bonus]!
                    _put_stat(hb_stats, hb_conf, skey, val, conf)
                    if is_flat_stat:
                        flat_hb_keys.add(skey)
                elif val is not None:
                    _put_stat(base_stats, base_conf, skey, val, conf)
                    if is_flat_stat:
                        flat_base_keys.add(skey)
                elif skey in ("ar", "bar"):
                    # Напр. "+1% Ability Rate" на Festive Wreath / Pinecone когда OCR потерял "+1%"
                    _put_stat(base_stats, base_conf, skey, None, 0)
                # Извлекаем исходную базу (до вощения) и прирост воска из скобок (base+wax)
                if val is not None:
                    pw_dst = prewax_hb if dst_is_hb else prewax_base
                    if parens_ab is not None:
                        a_v, sep_ch, b_v = parens_ab
                        if abs((a_v + b_v) - val) <= 0.15:
                            pw_dst[skey] = a_v
                            wax_deltas[skey] = b_v
                            exact_prewax_keys.add(skey)
                        elif sep_ch == "-" and abs((a_v - b_v) - val) <= 0.15:
                            pw_dst[skey] = a_v
                            wax_deltas[skey] = -b_v
                            exact_prewax_keys.add(skey)
                        elif abs((a_v + b_v) - val) <= 0.65:
                            # Округлённые десятичные в Roblox вроде '+6.7% BFC (5+2)': фиксируем дельту и округлённую базу
                            wax_deltas[skey] = b_v
                            rounded_prewax[skey] = a_v
                    elif conf >= 2 and skey not in exact_prewax_keys and skey not in pw_dst:
                        pw_dst[skey] = val
                pending_hb = False
                break
        if not matched_full and line_has_hb:
            pending_hb = True

        # Короткая запись из чата / Offering ("4ar", "72 ca", "10MD", "6+rp", "2 bap", "10 hah")
        if not matched_full:
            for sm in re.finditer(r"\b(\d+(?:\.\d+)?)\s*\+?\s*(bap|hah|hft|hpg|bar|ar|scp|scc|crp|crah|cr|ca|gbp|bp|gbc|gfc|fp|wfc|bfc|rfc|wp|rp|blp|bgp|wga|rga|bga|md|atl|bms|pms|mrt|rba|ba|irbc|irc|ic|ppp|pfp|mbe|bft|tc|rfp)\b", ll):
                sv_raw, sk = float(sm.group(1)), sm.group(2)
                sv = _sanitize_ocr_stat_val(sk, sv_raw, raw_num_s=sm.group(1), has_pct=True)
                if sv is None:
                    continue
                treat_as_hb = (sk in HB_ONLY_KEYS) or (is_hb and not (sk == "md" and sv >= 3.0 and not line_has_hb))
                if treat_as_hb:
                    _put_stat(hb_stats, hb_conf, sk, sv, 2)
                else:
                    _put_stat(base_stats, base_conf, sk, sv, 2)

    # Убираем шумный дубль 'pol' (когда OCR на 1-м проходе смазал 'Ability Pollen' / 'Bubble Pollen' в просто 'Pollen')
    _spec_pol_keys = ("ap", "bap", "bp", "gbp", "fp", "wp", "rp", "blp", "bgp", "rbp", "bbp", "bzbp", "bmp", "rfp", "ppp", "pfp", "pfb", "pft", "gp")
    for _st_d, _cf_d in ((base_stats, base_conf), (hb_stats, hb_conf)):
        if "pol" in _st_d:
            _pv = _st_d["pol"]
            if any((_sk in _st_d and abs(_st_d[_sk] - _pv) < 0.05) for _sk in _spec_pol_keys):
                if _cf_d.get("pol", 0) <= 2 or any(_cf_d.get(_sk, 0) >= _cf_d.get("pol", 0) for _sk in _spec_pol_keys if _sk in _st_d and abs(_st_d[_sk] - _pv) < 0.05):
                    _st_d.pop("pol", None)
                    _cf_d.pop("pol", None)

    # Формируем чистые теги статов из итоговых очищенных словарей (без дублей и ложных '%' на плоских статах!)
    for sk, sv in hb_stats.items():
        if sk == "cap_flat":
            tags.append(f"HB +{int(round(sv)):,} CAP")
        elif sk in ("ppp", "pfp"):
            tags.append(f"HB x{sv:.2f} {sk.upper()}")
        elif sk in flat_hb_keys:
            tags.append(f"HB +{fmt_num(sv)} {sk.upper()}")
        else:
            tags.append(f"HB +{fmt_num(sv)}% {sk.upper()}")
    for sk, sv in base_stats.items():
        if sk not in hb_stats:
            if sk == "cap_flat":
                tags.append(f"+{int(round(sv)):,} CAP")
            elif sk in flat_base_keys:
                tags.append(f"+{fmt_num(sv)} {sk.upper()}")
            else:
                tags.append(f"+{fmt_num(sv)}% {sk.upper()}")

    if (
        waxes is None
        and not text_wax_types
        and ("potential" in full_low or detected_stars is not None)
        and not any(w in full_low for w in ("wax", "caustic", "swirl"))
        and not has_wax_parens
        and not is_roblox_ui
    ):
        # Clean trade-maker cards (bsstrades.com): no rolled stats -> 0/5 Unwaxed; rolled stats shown -> 5/5 Waxed
        waxes = 0 if (not hb_stats and not base_stats and not abilities) else 5
        if waxes == 0:
            tags.insert(0, "0/5 unwaxed")
        else:
            tags.insert(0, "Waxes 5/5")

    seen, uniq = set(), []
    for t in tags:
        if t not in seen:
            seen.add(t)
            uniq.append(t)

    has_from_wax_ability = bool(re.search(r"ability\s*:[^\n]{0,42}\(\s*from\s*wax\s*\)", full_low))
    return {
        "waxes": waxes, "wax_types": wax_types, "pot": pot,
        "hb_stats": hb_stats, "base_stats": base_stats,
        "prewax_hb": prewax_hb, "prewax_base": prewax_base,
        "wax_deltas": wax_deltas, "rounded_prewax": rounded_prewax,
        "exact_prewax_keys": exact_prewax_keys,
        "has_parens_breakdown": has_parens_breakdown,
        "has_from_wax_ability": has_from_wax_ability,
        "abilities": abilities, "tags": uniq[:6],
        "is_roblox_ui": is_roblox_ui,
    }


def _match_num_cond(cond_text, actual_val):
    s = cond_text.lower().replace("%", "").strip()
    if actual_val is None:
        return False
    m_lt = re.search(r"<\s*(\d+(?:\.\d+)?)", s)
    if m_lt:
        return actual_val < float(m_lt.group(1))
    m_gt = re.search(r">\s*(\d+(?:\.\d+)?)", s)
    if m_gt:
        return actual_val > float(m_gt.group(1))
    m_rng = re.search(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)", s)
    if m_rng:
        return (float(m_rng.group(1)) - 0.05) <= actual_val <= (float(m_rng.group(2)) + 0.05)
    m_plus = re.search(r"(\d+(?:\.\d+)?)\s*\+", s)
    if m_plus:
        return actual_val >= float(m_plus.group(1)) - 0.05
    m_num = re.search(r"(\d+(?:\.\d+)?)", s)
    if m_num:
        ns = m_num.group(1)
        target = float(ns)
        if "." in ns:
            dec_len = len(ns.split(".", 1)[1])
            tol = 0.004 if dec_len >= 2 else 0.04
        else:
            tol = 0.15
        return abs(actual_val - target) <= tol
    return False


def _num_cond_miss_penalty(cond_text, actual_val):
    """Плавный штраф расстояния при несовпадении тира (всегда в [-20, -2], строго ниже точного +14/+26).
    Гарантирует, что стат ВЫШЕ максимума таблицы выберет максимальный тир (а не строку 0),
    а стат НИЖЕ минимума выберет минимальный тир (чтобы сработал below_min)."""
    if actual_val is None:
        return -10.0
    s = cond_text.lower().replace("%", "").strip()
    m_rng = re.search(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)", s)
    if m_rng:
        lo_t, hi_t = float(m_rng.group(1)), float(m_rng.group(2))
        d = (lo_t - actual_val) if actual_val < lo_t else max(0.0, actual_val - hi_t)
        return -2.0 - min(18.0, d)
    m_num = re.search(r"(\d+(?:\.\d+)?)", s)
    if m_num:
        target = float(m_num.group(1))
        d = abs(actual_val - target)
        return -2.0 - min(18.0, d)
    return -10.0


def _score_axis(label, info, item_key=""):
    s = label.lower().strip()
    if not s or s in ("value", "value:", "цена", "любые статы", "базовая цена", "rose headband"):
        return 1
    hb, base, abs_s = info["hb_stats"], info["base_stats"], info["abilities"]
    is_rbx = bool(info.get("is_roblox_ui"))
    hb_non_flat = {k: v for k, v in hb.items() if k != "cap_flat"}

    def gval(k, force_hb=False):
        if force_hb:
            return hb.get(k, 0.0)
        if k in BASE_FIRST_KEYS:
            return base.get(k, hb.get(k, 0.0))
        if k in HB_ONLY_KEYS:
            if k in hb:
                return hb[k]
            # На реальных Roblox-карточках КАЖДЫЙ Hive Bonus помечен [Hive Bonus] / жёлтым цветом:
            # зелёный BeeStat (напр. Pink Shades +2% SCC, Kazoo +30% CRP, Elf Cap +10% CRAH,
            # Bubble Light +8% BP, Electric Candle +8% FP, Camo Bandana +12% SCP, Thimble +5% CR и т.д.)
            # НИКОГДА не должен засчитываться как Hive Bonus!
            if is_rbx:
                return 0.0
            # Для коротких текстовых записей / карточек без [Hive Bonus] оставляем мягкий fallback с защитой
            if k in base:
                bv = base[k]
                if k == "scc" and (item_key == "pinkshades" or bv > 5):
                    return 0.0
                if k in ("crp", "bap") and item_key == "pinkshades":
                    return 0.0
                return bv
            return 0.0
        return hb.get(k, base.get(k, 0.0))

    # Специальные строки
    if "no scc or focus" in s:
        return 30 if (gval("scc") == 0 and "focus" not in abs_s) else -20
    if s == "scc+focus":
        return 35 if (gval("scc") > 0 and "focus" in abs_s) else -20
    if s == "scc":
        return 30 if (gval("scc") > 0 and "focus" not in abs_s) else -20
    if s == "focus":
        return 30 if ("focus" in abs_s and gval("scc") == 0) else -20
    if s in ("no hb", "no other hb"):
        return 14 if len(hb_non_flat) == 0 else 2
    if s == "no ar no hb":
        return 25 if (base.get("ar", 0) == 0 and hb.get("ar", 0) == 0 and len(hb_non_flat) == 0) else -10
    if s == "ar no hb":
        return 25 if ((base.get("ar", 0) > 0 or hb.get("ar", 0) > 0) and len(hb_non_flat) == 0) else -10
    if "bar hb" in s:
        return 25 if (hb.get("bar", 0) > 0 or hb.get("ar", 0) > 0) else -15
    if s == "bms+pms":
        return 30 if (hb.get("bms", 0) > 0 and hb.get("pms", 0) > 0) else -15
    if s == "bms":
        return 25 if (hb.get("bms", 0) > 0 and hb.get("pms", 0) == 0) else -15
    if s == "hah+hft":
        return 30 if (hb.get("hah", 0) > 0 and hb.get("hft", 0) > 0) else -15
    if s == "hft":
        return 25 if (hb.get("hft", 0) > 0 and hb.get("hah", 0) == 0) else -15
    if s == "hah":
        return 25 if (hb.get("hah", 0) > 0 and hb.get("hft", 0) == 0) else -15
    if s == "with cr":
        return 20 if (hb.get("cr", 0) > 0 or base.get("cr", 0) > 0) else -10
    if s == "0 cr":
        return 20 if (hb.get("cr", 0) == 0 and base.get("cr", 0) == 0) else -10

    score = 0
    # Способности: НЕ делаем ранний return, чтобы учесть и числовые статы в той же ячейке (например "1 MD HB With HM")!
    for akey, word in [
        ("tl", "token link"), ("hm", "with hm"), ("melody", "melody"),
        ("blue_bomb_plus", "blue bomb+"), ("red_bomb_plus", "red bomb+"),
        ("buzz_bomb_plus", "buzz bomb+"), ("blue_boost", "blue boost"),
        ("red_boost", "red boost"), ("ticket_chance", "ticket chance"),
        ("inferno", "inferno"), ("baby_love", "baby love"),
    ]:
        if word in s:
            score += 22 if akey in abs_s else -18
    if "bond from treats" in s:
        return 30 if (hb.get("bft", 0) > 0 or base.get("bft", 0) > 0) else -18
    # Обычные бомбы (без '+') для Bang Snap и Smiley Sticker (Blue Bomb)
    for akey, word in [("blue_bomb", "blue bomb"), ("red_bomb", "red bomb"), ("buzz_bomb", "buzz bomb")]:
        if word in s and (word + "+") not in s:
            score += 22 if akey in abs_s else -18

    if "pollen" in s and "/" in s:
        p_part, ar_part = s.split("/", 1)
        pol_val = hb.get("pol", base.get("pol", 0))
        score += 20 if _match_num_cond(p_part, pol_val) else -12
        ar_val = hb.get("ar", base.get("ar", 0))
        if "no ar" in ar_part:
            score += 15 if ar_val == 0 else -10
        elif "2 ar" in ar_part:
            score += 15 if ar_val >= 2 else -10
        elif "ar" in ar_part:
            score += 15 if 0.5 <= ar_val < 2 else -10
        return score

    if "cap" in s and "pol" in s and "/" in s:
        parts = [p.strip() for p in s.split("/")]
        cap_val = hb.get("cap", base.get("cap", 0))
        pol_val = hb.get("pol", base.get("pol", 0))
        ar_val = hb.get("ar", base.get("ar", 0))
        if len(parts) >= 2:
            score += 25 if _match_num_cond(parts[0], cap_val) else -45
            score += 20 if _match_num_cond(parts[1], pol_val) else -15
        if len(parts) >= 3:
            if "no ar" in parts[2]:
                score += 15 if ar_val == 0 else -12
            elif "ar" in parts[2]:
                score += 15 if ar_val >= 0.5 else -12
        return score

    # Camphor Lipbalm: опечатка в листе '>12 bp' означает '≤12 bp' (до 12 включительно, перед 13bp/14bp/15bp!)
    if item_key == "camphorlipbalm" and s == ">12 bp":
        act = gval("bp")
        return 26 if (0.0 < act <= 12.15) else -10

    if "bp" in s and "bap" in s and "+" in s:
        p1, p2 = s.split("+", 1)
        score += 22 if _match_num_cond(p1, gval("bp")) else -14
        score += 22 if _match_num_cond(p2, gval("bap")) else -14
        return score

    force_hb = bool(re.search(r"\bhb\b", s))
    matched_stat = False
    for abbr in sorted(ABBR_RU.keys(), key=len, reverse=True):
        if abbr == "hb" or abbr == "hm":
            continue
        if re.search(rf"(?:^|[\d\s\-<>+]){re.escape(abbr)}(?:$|[\s%.,+])", s):
            matched_stat = True
            # На Sweatband '0bp HB' / '1bp HB' означает Blue Pollen ('blp'), а не Bubble Pollen ('bp')!
            eff_abbr = "blp" if (abbr == "bp" and item_key == "sweatband") else abbr
            act = gval(eff_abbr, force_hb=force_hb)
            score += (26 if act > 0 else 14) if _match_num_cond(s, act) else _num_cond_miss_penalty(s, act)
            if "(no ar)" in s:
                ar_v = hb.get("ar", base.get("ar", 0))
                score += 12 if ar_v == 0 else -12
            elif "(with ar)" in s:
                ar_v = hb.get("ar", base.get("ar", 0))
                score += 12 if ar_v >= 0.5 else -12
            break

    if not matched_stat:
        for pat, skey in [(r"mark\s*duration", "md"), (r"crit\s*power", "crp"), (r"bee\s*attack", "ba"), (r"capacity", "cap")]:
            if re.search(pat, s):
                matched_stat = True
                act = gval(skey, force_hb=force_hb)
                score += (26 if act > 0 else 14) if _match_num_cond(s, act) else _num_cond_miss_penalty(s, act)
                break
    # Elf Cap и Beesmas Tree Hat: колонки '3.1-4', '4.1-5.5', '5.6-6.5', '4.5-5' в таблице не имеют суффикса 'crah'
    if not matched_stat and item_key in ("elfcap", "beesmastreehat") and re.match(r"^[<>]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?$", s):
        act = gval("crah", force_hb=False)
        score += (26 if act > 0 else 14) if _match_num_cond(s, act) else _num_cond_miss_penalty(s, act)
    return score


def find_best_cell_for_ocr(item, info):
    subtables = item.get("subtables", [])
    if not subtables:
        return 0, 0, 0
    ik = item["key"]
    abs_s = info["abilities"]
    hb = info["hb_stats"]
    base = info["base_stats"]

    # Особая логика для Candy Ring: "hpg does NOT mix with hah. It is usually what is worth more."
    if ik == "candyring":
        best_val = (-1.0, -999, 0, 0, 0)
        for si, sub in enumerate(subtables):
            tl = sub["title"].lower()
            if "with hft" in tl and not (hb.get("hft", 0) > 0 and hb.get("hpg", 0) > 0):
                continue
            if tl.startswith("hpg") and hb.get("hpg", 0) <= 0:
                continue
            if "hah" in tl and hb.get("hah", 0) <= 0 and hb.get("hpg", 0) > 0:
                continue
            for ri, (r_lbl, vals) in enumerate(sub["rows"]):
                for ci, c_lbl in enumerate(sub["cols"]):
                    if ci >= len(vals) or not vals[ci].strip():
                        continue
                    sc = _score_axis(r_lbl, info, ik) + _score_axis(c_lbl, info, ik)
                    _, lo, hi, _, _ = parse_price_info(vals[ci])
                    mid = ((lo + hi) / 2.0) if lo is not None else -0.5
                    # Среди совпавших (sc >= 10) выбираем более дорогую ветку
                    cand = (mid if sc >= 10 else -2.0, sc, si, ri, ci)
                    if cand > best_val:
                        best_val = cand
        if best_val[1] > -999:
            return best_val[2], best_val[3], best_val[4]

    best = (-999, 0, 0, 0)
    for si, sub in enumerate(subtables):
        tl = sub["title"].lower()
        sb = 0
        if "token link" in tl:
            sb = 25 if "tl" in abs_s else -35
            if "flame pollen" in tl and hb.get("fp", 0) > 0 and base.get("gfc", 0) == 0:
                sb += 10
        elif "melody" in tl:
            sb = 45 if "melody" in abs_s else -45
        elif "with hm" in tl:
            sb = 35 if "hm" in abs_s else -40
        elif "no hm" in tl:
            sb = 30 if ("hm" not in abs_s and "blue_bomb" not in abs_s) else -35
        elif tl == "blue bomb":
            sb = 35 if ("blue_bomb" in abs_s and "hm" not in abs_s) else -35
        elif tl == "blue boost":
            sb = 45 if "blue_boost" in abs_s else -45
        elif "with hft" in tl:
            sb = 28 if hb.get("hft", 0) > 0 else -35
        elif "ppp" in tl:
            # Camphor Lipbalm PPP / PPP x HFIC: только если реально выбит >= 1.05x PPP (не 1.04x!)
            has_hfic = hb.get("hfic", 0) > 0
            if "hfic" in tl:
                sb = 35 if (hb.get("ppp", 0) >= 1.05 and has_hfic) else -45
            else:
                sb = 30 if hb.get("ppp", 0) >= 1.06 else -40
        elif "convert amount" in tl:
            sb = 30 if ("ca" in base or "ca" in hb) else -10
        elif "instant red conversion" in tl:
            sb = 25 if "irc" in hb else -10
        elif "rga values" in tl:
            sb = 25 if ("rga" in base or "rp" in hb) else -12
        elif "bga values" in tl:
            sb = 25 if ("bga" in base or "blp" in hb) else -12
        elif "wga values" in tl:
            sb = 20 if ("wga" in base or "wp" in hb) else 0
        elif "rare wax rolls" in tl:
            sb = 55 if ("baby_love" in abs_s or hb.get("bft", 0) > 0) else -50
        elif ik == "warmscarf" and "capacity" in tl:
            sb = 35 if hb.get("cap", 0) > 0 else -20

        for ri, (r_lbl, vals) in enumerate(sub["rows"]):
            rs = _score_axis(r_lbl, info, ik)
            for ci, c_lbl in enumerate(sub["cols"]):
                if ci >= len(vals) or not vals[ci].strip():
                    continue
                tot = sb + rs + _score_axis(c_lbl, info, ik)
                if tot > best[0]:
                    best = (tot, si, ri, ci)
    return best[1], best[2], best[3]


def _short_range(lo, hi):
    if lo is None:
        return "—"
    hi = lo if hi is None else hi
    if abs(lo - hi) < 1e-6:
        return fmt_num(lo)
    return f"{fmt_num(lo)}–{fmt_num(hi)}"


def _get_item_top_waxed_target(item):
    """Находит реалистичную верхнюю цель (top-tier rolled value) из таблиц биквипа с учётом живого рынка для расчёта EV."""
    mids = []
    ik = item.get("key", "")
    for sub in item.get("subtables", []):
        stitle = sub.get("title", "")
        cols = sub.get("cols", [])
        for r_lbl, vals in sub.get("rows", []):
            for ci, cell in enumerate(vals):
                _, lo, hi, _, is_ps = parse_price_info(cell)
                if lo is not None and not is_ps:
                    c_lbl = cols[ci] if ci < len(cols) else ""
                    adj = get_waxed_adjustment(ik, stitle, r_lbl, c_lbl, lo, hi)
                    if adj:
                        lo, hi = adj["low"], adj["high"]
                    hi = lo if hi is None else hi
                    mid = (lo + hi) / 2.0
                    if mid > 0.25:
                        mids.append((mid, lo, hi))
    if not mids:
        return None, None
    mids.sort(key=lambda x: x[0])
    # Берём 85-й перцентиль (реалистичный сильный ролл вроде Honey Mark / хорошего HB, без единичных сверхредких выбросов 100+)
    idx = min(len(mids) - 1, int(len(mids) * 0.85))
    _, lo, hi = mids[idx]
    return lo, hi


# Реальные шансы безопасного апгрейда ключевого стата за 1 очко воска (Hard/Soft) на 5★ из данных BSS:
# item_key -> (p_safe_per_pt_at_5star, avg_table_col_jump)
WAX_SAFE_UPGRADE_ODDS = {
    "poinsettia": (0.045, 2),
    "festivewreath": (0.045, 1),
    "pinecone": (0.214, 1),
    "elfcap": (0.130, 1),
    "pinkshades": (0.091, 2),
    "toydrum": (0.054, 1),
    "toyhorn": (0.065, 1),
    "camphorlipbalm": (0.180, 1),
    "candyring": (0.120, 1),
    "beadlizard": (0.168, 1),
    "sweatband": (0.180, 1),
    "kazoo": (0.048, 1),
    "reindeerantlers": (0.048, 1),
    "singlemitten": (0.075, 2),
    "snowtiara": (0.120, 1),
    "beesmastreehat": (0.055, 1),
    "paperclip": (0.060, 1),
    "paperangel": (0.050, 1),
    "smileysticker": (0.058, 1),
    "roseheadband": (0.110, 1),
    "autumnsunhat": (0.090, 1),
    "whistle": (0.0, 1),
    "charmbracelet": (0.025, 1),
}


def _get_next_tier_mid(item, sub_idx, row_idx, col_idx, stat_mid, col_step=1, step_mult=1):
    """Ищет ближайшую более дорогую соседнюю ячейку в таблице биквипа (+1/+2 шага стата) для расчёта EV открытых слотов."""
    if not item or stat_mid is None or stat_mid <= 0:
        return None
    subs = item.get("subtables", [])
    if not (subs and 0 <= sub_idx < len(subs)):
        return None
    sub = subs[sub_idx]
    rows = sub.get("rows", [])
    cols = sub.get("cols", [])
    if not (rows and 0 <= row_idx < len(rows)):
        return None
    n_r, n_c = len(rows), len(cols)
    sub_title = sub.get("title", "")

    def _cell_mid(ri, ci):
        if not (0 <= ri < n_r and 0 <= ci < n_c):
            return None
        r_lbl, vals = rows[ri]
        if ci >= len(vals):
            return None
        _, lo, hi, _, _ = parse_price_info(vals[ci])
        c_lbl = cols[ci]
        w_adj = get_waxed_adjustment(item["key"], sub_title, r_lbl, c_lbl, lo, hi)
        if w_adj:
            lo, hi = w_adj["low"], w_adj["high"]
        elif lo is None:
            est = estimate_tbd_cell(item, sub_idx, ri, ci)
            if est:
                lo, hi = est
        if lo is None:
            return None
        return (lo + (hi if hi is not None else lo)) / 2.0

    # Проверяем шаги вверх по колонкам и строкам (учитывая и восходящие, и нисходящие таблицы)
    sm = max(1, int(step_mult))
    cands = []
    for d_c in (col_step * sm, sm, -sm):
        m = _cell_mid(row_idx, col_idx + d_c)
        if m is not None and m > stat_mid * 1.06:
            cands.append(m)
            break
    for d_r in (sm, -sm):
        m = _cell_mid(row_idx + d_r, col_idx)
        if m is not None and m > stat_mid * 1.06:
            cands.append(m)
            break
    if not cands:
        return None
    cap_mult = 3.2 if sm == 1 else 6.0
    return min(stat_mid * cap_mult, max(cands))


def estimate_wax_ev(
    item, pot, wax_slots, unw_lo, unw_hi, stat_lo, stat_hi, turp_lo, turp_hi,
    missing_req=False, sub_idx=0, row_idx=0, col_idx=0,
):
    """
    Реалистичная рыночная оценка частично провощенных биквипов (1–4 воска):
      1. Сильный стат УЖЕ выпал + 1–3 воска (осталось 2–4 свободных слота, ЛЮБЫЕ воски: Hard/Soft/Swirled/Caustic):
         считает вероятностную вилку апсайда по реальным шансам BSS на текущих звёздах (0–5★),
         числу оставшихся слотов и следующей ступеньке в таблице цен этого биквипа.
      2. Слабый/пустой стат после Caustic (Replacement Cost):
         привязан к себестоимости крафта (4× Unwaxed + 4× Caustic для 1 Caustic, 16× для 2 Caustic)
         с учётом звёзд (0–5★) и оставшихся слотов под Swirled Wax.
    """
    slots = [str(s or "").lower() for s in (wax_slots or [])[:5]]
    used = sum(1 for s in slots if s)
    rem = max(0, 5 - used)
    if used <= 0 or rem <= 0:
        return None

    caustics = sum(1 for s in slots if s == "caustic")
    hards = sum(1 for s in slots if s == "hard")
    softs = sum(1 for s in slots if s == "soft")
    upgrade_pts = caustics * 4 + hards * 2 + softs * 1

    cfg = get_wax_ev_config()
    caustic_cost = float(cfg.get("caustic_cost_signs", 0.30))

    target_lo, target_hi = _get_item_top_waxed_target(item)
    target_mid = ((target_lo + target_hi) / 2.0) if target_lo is not None else 0.0
    unw_mid = ((unw_lo + unw_hi) / 2.0) if unw_lo is not None else 0.0
    stat_mid = ((stat_lo + stat_hi) / 2.0) if stat_lo is not None else 0.0
    turp_mid = ((turp_lo + turp_hi) / 2.0) if (turp_lo is not None and turp_hi and turp_hi > 0) else 0.0

    # Проверяем ручной рыночный оверрайд из prices_live.json (только если не выпал ещё более дорогой стат)
    if caustics == 1 and used == 1:
        co = get_caustic_override(item["key"], pot)
        if co and co.get("low") is not None:
            clo = float(co["low"])
            chi = float(co.get("high", clo))
            if missing_req or stat_lo is None or stat_mid < chi * 0.90:
                note = str(co.get("note") or "")
                return {
                    "is_caustic": True,
                    "caustics": caustics,
                    "used": used,
                    "rem": rem,
                    "upgrade_pts": upgrade_pts,
                    "hit_pct": int(round((rem / 4.0) * 100)),
                    "ev_lo": clo,
                    "ev_hi": chi,
                    "ev_str": fmt_signs(clo, chi),
                    "badge": f"🟣 1/5 Caustic ({rem} slots left)" if CURRENT_LANG == "en" else f"🟣 1/5 Caustic (осталось {rem} сл.)",
                    "detail": note or (
                        f"Live 1-Caustic market override • {pot}★ • {rem} open slots for Swirl"
                        if CURRENT_LANG == "en"
                        else f"Живой рынок 1 Caustic • {pot}★ • осталось {rem} слот. под Swirl"
                    ),
                }

    # Сценарий Б (приоритетный): сильный стат УЖЕ выпал + 1–3 воска (осталось 2–4 открытых слота!)
    # Ветка Б1: текущий 5/5-стат уже дороже Unwaxed × 1.15 (и >= 2 signs).
    # Ветка Б2: сильный ранний ролл на дорогой 4–5★ базе (напр. Toy Drum 5★ 1/5 Hard +3% BAP = 13–14s при Unwaxed 19–21s,
    #   когда следующий шаг 4% BAP = 35–40s и 5% BAP = 130–140s, а пол цены защищён Turpentine = 17.5–19.5s!).
    p_safe_5, col_step = WAX_SAFE_UPGRADE_ODDS.get(item["key"], (0.055, 1))
    next_mid_pre = (
        _get_next_tier_mid(item, sub_idx, row_idx, col_idx, stat_mid, col_step=col_step)
        if (not missing_req and stat_lo is not None and stat_mid >= 2.0 and used <= 3)
        else None
    )
    has_strong_roll = (
        (not missing_req)
        and (stat_lo is not None)
        and (stat_mid >= 2.0)
        and (stat_mid >= max(2.0, unw_mid * 1.15))
    )
    has_early_headstart = (
        (not has_strong_roll)
        and (not missing_req)
        and (stat_lo is not None)
        and (used <= 3)
        and (stat_mid >= 2.0)
        and (unw_mid >= 2.5)
        and (stat_mid >= unw_mid * 0.45)
        and (next_mid_pre is not None)
        and (next_mid_pre >= max(unw_mid * 1.15, stat_mid * 1.25))
    )
    if (has_strong_roll or has_early_headstart) and used <= 3:
        pot_scale = {0: 0.35, 1: 0.45, 2: 0.58, 3: 0.72, 4: 0.86, 5: 1.00}.get(pot, 0.72)
        # Ожидаемое число успешных очков апгрейда от безопасного докрута Hard Wax в оставшихся слотах (60% × 2 = 1.2 очк./слот)
        exp_pts = rem * 1.20
        p_safe_eff = p_safe_5 * (0.25 + 0.75 * pot_scale)
        p_safe_hit = (1.0 - (1.0 - p_safe_eff) ** exp_pts) if p_safe_eff > 0 else 0.0

        next_mid = next_mid_pre
        s_lo = float(stat_lo)
        s_hi = float(stat_hi if stat_hi is not None else stat_lo)
        rem_cap = rem / 4.0

        if has_strong_roll:
            jump = min(2.2, max(0.25, (next_mid / stat_mid) - 1.0)) if next_mid else 0.45
            # Рыночно дисконтированный EV-прирост от безопасного докрута + аукционная наценка за свободные слоты
            safe_upside = p_safe_hit * jump * 0.68
            slot_base = 0.032 * rem * (0.55 + 0.45 * pot_scale)
            lo_gain = min(0.32 * rem_cap, max(0.024 * rem, slot_base * 0.78 + safe_upside * 0.52))
            hi_gain = min(0.60 * rem_cap, max(lo_gain + 0.05 * rem_cap + 0.03, slot_base * 1.38 + safe_upside * 1.05))
            raw_lo = s_lo * (1.0 + lo_gain)
            raw_hi = max(raw_lo * 1.08, s_hi * (1.0 + hi_gain))
        else:
            # Ранний сильный ролл на дорогой базе: пол = max(стат, Unwaxed/Turp), плюс EV от шага на +1/+2 тира в оставшихся слотах
            floor_lo = max(s_lo, float(unw_lo) if unw_lo else float(turp_lo or s_lo))
            floor_hi = max(s_hi, float(unw_hi) if unw_hi else float(turp_hi or s_hi))
            floor_mid = max(1.0, (floor_lo + floor_hi) / 2.0)
            jump1 = min(3.2, max(0.25, (next_mid / floor_mid) - 1.0))
            next2_mid = _get_next_tier_mid(item, sub_idx, row_idx, col_idx, next_mid, col_step=col_step, step_mult=2)
            ev_upside = p_safe_hit * jump1 * 0.95
            if next2_mid and next2_mid > next_mid * 1.30:
                jump2 = min(5.5, (next2_mid / floor_mid) - 1.0)
                ev_upside += (p_safe_hit ** 2) * jump2 * 0.55
            hs_ratio = min(1.0, stat_mid / floor_mid)
            headstart_prem = (0.14 + 0.16 * hs_ratio) * rem_cap * (0.55 + 0.45 * pot_scale)
            lo_gain = min(0.65 * rem_cap, max(0.08 * rem_cap, headstart_prem * 0.95 + ev_upside * 0.65))
            hi_gain = min(1.15 * rem_cap, max(lo_gain + 0.14 * rem_cap + 0.04, headstart_prem * 1.65 + ev_upside * 1.24))
            raw_lo = floor_lo * (1.0 + lo_gain)
            raw_hi = max(raw_lo * 1.15, floor_hi * (1.0 + hi_gain))
        if raw_lo >= 15.0:
            ev_lo = float(round(raw_lo))
            ev_hi = float(max(ev_lo + 1.0, round(raw_hi)))
        elif raw_lo >= 5.0:
            ev_lo = round(raw_lo * 2.0) / 2.0
            ev_hi = max(ev_lo + 0.5, round(raw_hi * 2.0) / 2.0)
        else:
            ev_lo = round(raw_lo * 4.0) / 4.0
            ev_hi = max(ev_lo + 0.25, round(raw_hi * 4.0) / 4.0)

        hit_pct = int(round(max(5, min(95, p_safe_hit * 100)))) if p_safe_5 > 0 else min(92, 48 + rem * 10)
        if caustics > 0:
            badge = (
                f"🟣 {caustics}/{used} Caustic + {rem} open slots ↑"
                if CURRENT_LANG == "en"
                else f"🟣 {caustics}/{used} Caustic + {rem} своб. сл. ↑"
            )
        else:
            badge = (
                f"🟣 {used}/5 Wax + {rem} open slots ↑"
                if CURRENT_LANG == "en"
                else f"🟣 {used}/5 воск + {rem} своб. сл. ↑"
            )
        if p_safe_5 > 0:
            detail = (
                f"~{hit_pct}% safe Hard-wax upgrade chance across {rem} open slots ({pot}★)"
                if CURRENT_LANG == "en"
                else f"~{hit_pct}% шанс докрутить стат за {rem} своб. сл. Hard Wax ({pot}★)"
            )
        else:
            detail = (
                f"Strong roll already landed • {rem} open slots left to stack stats ({pot}★)"
                if CURRENT_LANG == "en"
                else f"Сильный стат уже выпал • осталось {rem} своб. сл. для усиления ({pot}★)"
            )
        return {
            "is_caustic": caustics > 0,
            "is_open_slots": True,
            "caustics": caustics,
            "used": used,
            "rem": rem,
            "upgrade_pts": upgrade_pts,
            "hit_pct": hit_pct,
            "ev_lo": ev_lo,
            "ev_hi": ev_hi,
            "ev_str": f"~{fmt_signs(ev_lo, ev_hi)}",
            "badge": badge,
            "detail": detail,
        }

    # Если стат слабый/не выпал и нет Caustic — никакой фейковой переплаты не рисуем
    if caustics == 0:
        return None

    # Пол цены — предмет не стоит дешевле текущих статов или Turpentine
    floor_val = max(stat_mid, turp_mid, 0.0)
    # Если предмет мусорный/копеечный (и Unwaxed < 1, и лучший ролл в таблице < 5 знаков) — не рисуем фейковый Caustic EV
    if target_mid < 5.0 and unw_mid < 1.0:
        return None
    pot_frac = {0: 0.28, 1: 0.32, 2: 0.40, 3: 0.52, 4: 0.62, 5: 0.72}.get(pot, 0.52)

    # Консервативный fallback для Unwaxed, если в таблице нет отдельной цены Unwaxed (но есть сильный waxed-потолок)
    eff_unw = unw_mid
    unw_estimated = False
    if eff_unw <= 0.0 and target_mid >= 15.0:
        eff_unw = min(1.5, target_mid * 0.012) * ({0: 0.3, 1: 0.35, 2: 0.45, 3: 0.6, 4: 0.8, 5: 1.0}.get(pot, 0.6))
        unw_estimated = True

    # Себестоимость крафта с нуля (Replacement Cost)
    if caustics == 1:
        craft_cost = 4.0 * eff_unw + 4.0 * caustic_cost
        slot_frac = {4: 1.00, 3: 0.74, 2: 0.48, 1: 0.25}.get(rem, 0.25)
        surv_odds_txt = "25%"
    elif caustics == 2:
        craft_cost = 16.0 * eff_unw + 20.0 * caustic_cost
        slot_frac = {3: 0.52, 2: 0.34, 1: 0.18}.get(rem, 0.18)
        surv_odds_txt = "6.25%"
    else:
        craft_cost = 64.0 * eff_unw + 84.0 * caustic_cost
        slot_frac = {2: 0.24, 1: 0.12}.get(rem, 0.12)
        surv_odds_txt = "1.56%"

    # Фактор спроса: есть ли смысл крутить Swirled на этом предмете
    if target_mid >= 100.0:
        upside = 1.00
    elif target_mid >= 25.0 or (unw_mid >= 2.0 and target_mid < unw_mid * 2.0):
        upside = 0.85
    elif target_mid >= 8.0:
        upside = 0.62
    else:
        upside = 0.22

    # Сценарий А: целевой стат/способность ЕЩЁ НЕ выпали (как Smiley 1/5 Caustic без Honey Mark!)
    if missing_req or (target_mid > 0 and stat_mid < target_mid * 0.35) or stat_mid < 0.5:
        est_mid = craft_cost * pot_frac * slot_frac * upside
        # Жёсткие рыночные потолки: никогда не дороже крафта с нуля и не выше 45% от лучшего waxed-ролла
        if craft_cost > 0:
            est_mid = min(est_mid, craft_cost * 0.92)
        if target_hi is not None and target_hi >= max(8.0, unw_mid * 3.0):
            est_mid = min(est_mid, target_hi * 0.45)
        est_mid = max(est_mid, floor_val)
        if est_mid < 0.35 or (stat_mid >= 0.5 and est_mid <= stat_mid * 1.05):
            return None

        dec = 1 if est_mid >= 3.0 else 2
        ev_lo = round(max(floor_val, est_mid * 0.76), dec)
        cap_hi = craft_cost * 0.95 if craft_cost > floor_val else est_mid * 1.21
        if target_hi is not None and target_hi >= max(8.0, unw_mid * 3.0):
            cap_hi = min(cap_hi, target_hi * 0.55)
        ev_hi = round(max(ev_lo, min(cap_hi, est_mid * 1.21)), dec)
        # Красиво округляем крупные вилки (напр. 5.0-8.0 -> 5-8)
        if ev_lo >= 4.5 and abs(ev_lo - round(ev_lo)) <= 0.15:
            ev_lo = float(round(ev_lo))
        if ev_hi >= 4.5 and abs(ev_hi - round(ev_hi)) <= 0.15:
            ev_hi = float(round(ev_hi))

        bar_pct = int(round(max(12, min(95, (rem / 4.0) * pot_frac * 125))))
        cc_txt = f"~{fmt_num(round(craft_cost, 1))}s" if craft_cost > 0 else "—"
        base_note = (
            f"4× Unwaxed {fmt_num(unw_mid)}s" if (caustics == 1 and not unw_estimated and unw_mid > 0)
            else (f"16× Unwaxed {fmt_num(unw_mid)}s" if (caustics == 2 and not unw_estimated and unw_mid > 0) else "est. base")
        )
        if CURRENT_LANG == "en":
            badge = f"🟣 {caustics}/{used} Caustic Gamble • {rem} slots left"
            detail = (
                f"Survived {surv_odds_txt} Caustic ({upgrade_pts} upg pts) • "
                f"Craft cost {cc_txt} ({base_note}) • {rem} open slots for Swirl"
            )
        else:
            badge = f"🟣 {caustics}/{used} Caustic (шанс) • осталось {rem} сл."
            detail = (
                f"Выжил {surv_odds_txt} Caustic ({upgrade_pts} очк.) • "
                f"Себестоимость {cc_txt} ({base_note}) • {rem} сл. под Swirl"
            )
        return {
            "is_caustic": True,
            "caustics": caustics,
            "used": used,
            "rem": rem,
            "upgrade_pts": upgrade_pts,
            "hit_pct": bar_pct,
            "craft_cost": round(craft_cost, 2),
            "ev_lo": ev_lo,
            "ev_hi": ev_hi,
            "ev_str": fmt_signs(ev_lo, ev_hi),
            "badge": badge,
            "detail": detail,
        }
    return None


def _extract_axis_min_req(label, item_key=""):
    """Извлекает (skey, min_val, force_hb) из заголовка оси таблицы, если минимальный порог > 0 (напр. '14 bp' -> ('bp', 14.0, False))."""
    s = str(label or "").lower().strip()
    if not s or "<" in s or "no " in s or "any " in s or "value" in s or "цена" in s or "базов" in s:
        return None
    force_hb = bool(re.search(r"\bhb\b", s))
    skey = None
    for abbr in sorted(ABBR_RU.keys(), key=len, reverse=True):
        if abbr in ("hb", "hm"):
            continue
        if re.search(rf"(?:^|[\d\s\-<>+x]){re.escape(abbr)}(?:$|[\s%.,+])", s):
            skey = abbr
            break
    if not skey:
        for pat, sk in [(r"mark\s*duration", "md"), (r"crit\s*power", "crp"), (r"bee\s*attack", "ba"), (r"capacity", "cap")]:
            if re.search(pat, s):
                skey = sk
                break
    if not skey and item_key == "elfcap" and re.match(r"^\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?$", s):
        skey = "crah"
    if not skey:
        return None
    m_num = re.search(r"(\d+(?:\.\d+)?)", s)
    if not m_num:
        return None
    min_v = float(m_num.group(1))
    if min_v <= 0.0:
        return None
    return skey, min_v, force_hb


def check_below_min_tier_for_ocr(item, sub_idx, row_idx, col_idx, bq_info):
    """
    Универсальная проверка для ВСЕХ 41 биквипов: если OCR реально увидел стат на карточке
    (напр. 10% BP или 13% BP на Camphor Lip Balm, или 2% AR на Charm Bracelet), а таблица
    цен начинается с более высокого порога (14% BP / 3% AR), возвращает dict с описанием,
    чтобы не завышать цену до минимальной колонки таблицы!
    """
    if not item or not bq_info:
        return None
    subs = item.get("subtables", [])
    if not (subs and 0 <= sub_idx < len(subs)):
        return None
    sub = subs[sub_idx]
    if not (0 <= row_idx < len(sub["rows"]) and 0 <= col_idx < len(sub["cols"])):
        return None
    hb = bq_info.get("hb_stats") or {}
    base = bq_info.get("base_stats") or {}
    ik = item.get("key", "")
    r_lbl = sub["rows"][row_idx][0]
    c_lbl = sub["cols"][col_idx]
    checks = []
    if col_idx == 0:
        checks.append(("col", c_lbl))
    if row_idx == 0:
        checks.append(("row", r_lbl))
    for axis_kind, lbl in checks:
        req = _extract_axis_min_req(lbl, item_key=ik)
        if not req:
            continue
        skey, min_v, force_hb = req
        # Проверяем ТОЛЬКО если OCR реально обнаружил этот стат (чтобы не срабатывало при нераспознанном стате!)
        act = None
        if force_hb:
            act = hb.get(skey)
        elif skey in BASE_FIRST_KEYS:
            act = base.get(skey) if skey in base else hb.get(skey)
        elif skey in HB_ONLY_KEYS:
            act = hb.get(skey)
        else:
            act = hb.get(skey) if skey in hb else base.get(skey)
        if act is not None and act < (min_v - 0.05):
            return {
                "skey": skey,
                "actual": act,
                "min_req": min_v,
                "axis": axis_kind,
                "axis_label": expand_stat_readable(lbl, item_key=ik),
            }
    return None


def _wax_roll_rarity_note(item_key, wax_deltas):
    """Возвращает короткую пометку о редкости воскового ролла и ориентировочных затратах Turpentine/восков."""
    if not wax_deltas:
        return ""
    is_en = (CURRENT_LANG == "en")
    if item_key == "pinecone":
        d = float(wax_deltas.get("cap") or 0.0)
        if d >= 5.0:
            return f"Wax roll: +{fmt_num(d)}% Cap (80+ Turps avg • ultra rare)" if is_en else f"Ролл восков: +{fmt_num(d)}% Cap (80+ Turp в среднем • ультра-редкий)"
        if d >= 4.0:
            return f"Wax roll: +{fmt_num(d)}% Cap (~25–45 Turps avg • rare)" if is_en else f"Ролл восков: +{fmt_num(d)}% Cap (~25–45 Turp в среднем • редкий)"
        if d >= 3.0:
            return f"Wax roll: +{fmt_num(d)}% Cap (~8–15 Turps avg)" if is_en else f"Ролл восков: +{fmt_num(d)}% Cap (~8–15 Turp в среднем)"
    elif item_key == "toydrum":
        d = float(wax_deltas.get("bap") or 0.0)
        if d >= 6.0:
            return f"Wax roll: +{fmt_num(d)}% BAP (ultra rare Caustic/Hard roll)" if is_en else f"Ролл восков: +{fmt_num(d)}% BAP (ультра-редкий ролл)"
        if d >= 5.0:
            return f"Wax roll: +{fmt_num(d)}% BAP (very rare • high Turp/Caustic cost)" if is_en else f"Ролл восков: +{fmt_num(d)}% BAP (очень редкий • много Turp/Caustic)"
        if d >= 4.0:
            return f"Wax roll: +{fmt_num(d)}% BAP (rare wax roll)" if is_en else f"Ролл восков: +{fmt_num(d)}% BAP (редкий ролл восков)"
    elif item_key == "snowtiara":
        d = float(wax_deltas.get("bfc") or 0.0)
        if d >= 2.0:
            return f"Wax roll: ~+{fmt_num(d)}% BFC (~20–40 Turps avg • rare)" if is_en else f"Ролл восков: ~+{fmt_num(d)}% BFC (~20–40 Turp в среднем • редкий)"
        if d >= 1.5:
            return f"Wax roll: ~+{fmt_num(d)}% BFC (~8–15 Turps avg)" if is_en else f"Ролл восков: ~+{fmt_num(d)}% BFC (~8–15 Turp в среднем)"
    elif item_key == "reindeerantlers":
        d = float(wax_deltas.get("cap") or 0.0)
        if d >= 4.0:
            return f"Wax roll: +{fmt_num(d)}% Cap (~25–40 Turps avg • rare)" if is_en else f"Ролл восков: +{fmt_num(d)}% Cap (~25–40 Turp в среднем • редкий)"
        if d >= 3.0:
            return f"Wax roll: +{fmt_num(d)}% Cap (~8–15 Turps avg)" if is_en else f"Ролл восков: +{fmt_num(d)}% Cap (~8–15 Turp в среднем)"
    elif item_key == "elfcap":
        d = float(wax_deltas.get("hah") or 0.0)
        if d >= 6.0:
            return f"Wax roll: +{fmt_num(d)}% HaH (very rare Caustic/Hard roll)" if is_en else f"Ролл восков: +{fmt_num(d)}% HaH (очень редкий ролл)"
        if d >= 5.0:
            return f"Wax roll: +{fmt_num(d)}% HaH (rare wax roll)" if is_en else f"Ролл восков: +{fmt_num(d)}% HaH (редкий ролл восков)"
    elif item_key == "camphorlipbalm":
        d = float(wax_deltas.get("bp") or 0.0)
        if d >= 4.0:
            return f"Wax roll: +{fmt_num(d)}% BP (~20–35 Turps avg • rare)" if is_en else f"Ролл восков: +{fmt_num(d)}% BP (~20–35 Turp в среднем • редкий)"
        if d >= 3.0:
            return f"Wax roll: +{fmt_num(d)}% BP (~8–15 Turps avg)" if is_en else f"Ролл восков: +{fmt_num(d)}% BP (~8–15 Turp в среднем)"
    elif item_key == "smileysticker":
        d = float(wax_deltas.get("md") or 0.0)
        if d >= 4.0:
            return f"Wax roll: +{fmt_num(d)}% MD (~20–35 Turps avg • rare)" if is_en else f"Ролл восков: +{fmt_num(d)}% MD (~20–35 Turp в среднем • редкий)"
        if d >= 3.0:
            return f"Wax roll: +{fmt_num(d)}% MD (~8–15 Turps avg)" if is_en else f"Ролл восков: +{fmt_num(d)}% MD (~8–15 Turp в среднем)"
    return ""


# Ориентировочные оценки Unwaxed (0/5) для биквипов/звёзд, где в базовой таблице стоит пропуск или TBD
UNWAXED_FALLBACK_ESTIMATES = {
    "sweatband":          {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.1, 0.25), 5: (0.25, 0.5)},
    "autumnsunhat":       {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.1, 0.25), 5: (0.25, 0.5)},
    "bandage":            {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.0, 0.0),  5: (0.1, 0.25)},
    "peppermintantennas": {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.75, 1.0), 5: (1.5, 2.5)},
    "roseheadband":       {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.15, 0.33), 5: (0.33, 0.75)},
    "warmscarf":          {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.0, 0.0),  5: (0.0, 0.0)},
    "beadlizard":         {5: (8.0, 12.0)},
    "charmbracelet":      {4: (2.0, 3.0), 5: (4.0, 6.0)},
    "reindeerantlers":    {4: (5.0, 8.0)},
    "snowtiara":          {0: (1.0, 1.5), 1: (1.0, 1.5), 2: (1.0, 1.5), 3: (1.0, 1.5)},
    "kazoo":              {0: (0.25, 0.5), 1: (0.25, 0.5), 2: (0.25, 0.5)},
    "pinecone":           {0: (0.25, 0.5), 1: (0.25, 0.5), 2: (0.25, 0.5), 3: (0.25, 0.5), 4: (1.0, 3.0)},
    "lei":                {0: (0.0, 0.0), 1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0), 4: (0.2, 0.33)},
}


def _summarize_top_wax_rolls(item, max_items=3):
    """Формирует краткую сводку лучших восковых статов и Hive Bonus биквипа для подсказки в 0/5 Unwaxed."""
    ik = item.get("key", "")
    _ck = (id(item), ik, max_items, CURRENT_LANG)
    _hit = _TOP_WAX_CACHE.get(_ck)
    if _hit is not None:
        return _hit
    subs = item.get("subtables") or []
    best_per_sub = []
    for si, sub in enumerate(subs):
        stitle = sub.get("title", "")
        cols = sub.get("cols", [])
        top_listed = None
        top_est = None
        short_st = ""
        if len(subs) > 1 and stitle and stitle not in ("Main", "Основная", "Capacity", "CRAH"):
            short_st = re.sub(r"\s*\([^)]*\)", "", stitle).strip()
        for ri, (r_lbl, vals) in enumerate(sub.get("rows", [])):
            for ci, cell in enumerate(vals):
                _, lo, hi, _, is_ps = parse_price_info(cell)
                is_est_cell = False
                if (lo is None or is_ps) and "tbd" in str(cell).lower():
                    est = estimate_tbd_cell(item, si, ri, ci)
                    if est:
                        lo, hi = est
                        is_est_cell = True
                        is_ps = False
                if lo is None or is_ps:
                    continue
                c_lbl = cols[ci] if ci < len(cols) else ""
                adj = get_waxed_adjustment(ik, stitle, r_lbl, c_lbl, lo, hi)
                if adj:
                    lo, hi = adj["low"], adj["high"]
                hi = lo if hi is None else hi
                mid = (lo + hi) / 2.0
                if mid <= 0.01:
                    continue
                parts = []
                for raw_p in (c_lbl, r_lbl):
                    ex = expand_stat_readable(raw_p, item_key=ik)
                    if ex and ex not in ("Base value", "Базовая цена", "Value", "Цена", "Any stats", "Любые статы", "Base", "Базовый", "Rose Headband"):
                        parts.append(ex)
                desc = " + ".join(dict.fromkeys(parts)) or stitle or "Top roll"
                if short_st and short_st.lower() not in desc.lower() and not any(w in short_st.lower() for w in ("values", "gather", "pollen", "capacity")):
                    desc = f"{short_st}: {desc}"
                rng_txt = ("~" if is_est_cell else "") + _short_range(lo, hi)
                cand = (mid, desc, rng_txt)
                if is_est_cell:
                    if top_est is None or mid > top_est[0]:
                        top_est = cand
                else:
                    if top_listed is None or mid > top_listed[0]:
                        top_listed = cand
        if top_listed or top_est:
            best_per_sub.append(top_listed or top_est)
    if not best_per_sub:
        return ""
    best_per_sub.sort(key=lambda x: -x[0])
    chosen = best_per_sub[:max_items]
    lbl = "Top wax rolls: " if CURRENT_LANG == "en" else "Лучшие восковые роллы: "
    res_s = lbl + "  •  ".join(f"{d} ({pr}s)" for _, d, pr in chosen)
    _TOP_WAX_CACHE[_ck] = res_s
    return res_s



# Точечные ориентиры для TBD-ячеек в плоских/отдельных ветках, где нет соседних числовых тиров
_TBD_SPECIAL_CELLS = {
    ("bangsnap", "main", "redbomb+", "bluebomb"): (2.0, 4.0),
    ("bangsnap", "main", "redbomb+", "buzzbomb"): (2.0, 4.0),
    ("bangsnap", "main", "bluebomb+", "redbomb"): (2.0, 4.0),
    ("bangsnap", "main", "buzzbomb+", "redbomb"): (2.0, 4.0),
    ("bangsnap", "main", "buzzbomb+", "bluebomb"): (2.0, 4.0),
    ("demontalisman", "main", "inferno", "0scp"): (3.0, 5.0),
    ("demontalisman", "main", "inferno", "1scp"): (12.0, 18.0),
    ("demontalisman", "main", "inferno", "2scp"): (45.0, 60.0),
    ("demontalisman", "irbcvalues", "value", "16+irbc"): (2.0, 3.5),
    ("electriccandle", "main", "value", "2fp"): (0.5, 1.0),
    ("warmscarf", "capacityhb", "2+capacityhb", "value"): (1.0, 2.0),
    ("bubblelight", "main", "2bms", "0bp"): (2.0, 3.0),
    ("bubblelight", "main", "2bms", "1bp"): (5.0, 8.0),
    ("bubblelight", "main", "2bms", "2bp"): (14.0, 20.0),
    ("bubblelight", "main", "2bms", "3bp"): (35.0, 50.0),
    ("sweatband", "bluegatherbgavalues", "0bphb", "27bga"): (5.0, 7.0),
    ("sweatband", "bluegatherbgavalues", "0bphb", "28bga"): (14.0, 18.0),
    ("sweatband", "bluegatherbgavalues", "0bphb", "29bga"): (28.0, 36.0),
    ("sweatband", "bluegatherbgavalues", "1bphb", "27bga"): (14.0, 18.0),
    ("sweatband", "redgatherrgavalues", "2rphb", "22rga"): (3.0, 4.5),
    ("sweatband", "redgatherrgavalues", "3rphb", "22rga"): (9.0, 13.0),
    ("sweatband", "whitegatherwgavalues", "2wphb", "22wga"): (0.75, 1.0),
    ("sweatband", "whitegatherwgavalues", "3wphb", "22wga"): (2.0, 3.0),
    ("sweatband", "bluegatherbgavalues", "2bphb", "27bga"): (28.0, 36.0),
    ("sweatband", "bluegatherbgavalues", "3bphb", "27bga"): (55.0, 75.0),
    ("roseheadband", "beeattackhb", "roseheadband", "1bahb"): (2.5, 4.0),
    ("roseheadband", "instantredconversionhb", "roseheadband", "1irc"): (0.0, 0.1),
    ("electriccandle", "main", "value", "3fp"): (2.0, 3.5),
    ("electriccandle", "main", "value", "4fp"): (8.0, 12.0),
    ("bandage", "main", "102xbeeattack", "value"): (18.0, 25.0),
    ("bandage", "main", "103xbeeattack", "value"): (60.0, 85.0),
    ("thimble", "main", "0crah", "3cr"): (0.0, 0.0),
    ("thimble", "main", "101xcrah", "3cr"): (0.25, 0.4),
}


def estimate_tbd_cell(item, sub_idx, row_idx, col_idx):
    """
    Вычисляет реалистичную ориентировочную вилку (lo, hi) для любой TBD/пустой ячейки
    воскованной таблицы, опираясь на актуальные (уже с учётом LIVE_MARKET scales/overrides)
    соседние строки и столбцы той же подтаблицы.
    """
    subs = item.get("subtables") or []
    if not (0 <= sub_idx < len(subs)):
        return None
    sub = subs[sub_idx]
    rows = sub.get("rows") or []
    cols = sub.get("cols") or []
    n_r, n_c = len(rows), len(cols)
    if not (0 <= row_idx < n_r and 0 <= col_idx < n_c):
        return None

    ik = norm_compact(item.get("key", ""))
    st = norm_compact(sub.get("title", ""))
    rl_t = norm_compact(rows[row_idx][0])
    cl_t = norm_compact(cols[col_idx])

    # 1) Особые ячейки без числовых соседей
    spec_hit = _TBD_SPECIAL_CELLS.get((ik, st, rl_t, cl_t))
    if spec_hit:
        return spec_hit
    if ik == "beadlizard" and rl_t == "0fp":
        return (3.0, 5.0)

    # 2) Строим 2D-матрицу актуальных цен подтаблицы (уже с учётом LIVE_MARKET!)
    stitle = sub.get("title", "")
    mat = [[None for _ in range(n_c)] for _ in range(n_r)]
    for ri, (r_lbl, vals) in enumerate(rows):
        for ci in range(n_c):
            raw_v = vals[ci] if ci < len(vals) else ""
            _, lo, hi, _, ips = parse_price_info(raw_v)
            if ips:
                continue
            adj = get_waxed_adjustment(item.get("key", ""), stitle, r_lbl, cols[ci], lo, hi)
            if adj:
                lo, hi = adj["low"], adj["high"]
            if lo is not None:
                hi = lo if hi is None else hi
                mid = (lo + hi) / 2.0
                if mid > 0.0:
                    mat[ri][ci] = mid

    # Особые межстрочные зависимости (Charm Bracelet HAH+HFT; Festive Wreath 4 HAH)
    if ik == "charmbracelet" and rl_t == "hah+hft":
        for ri, (r_lbl, _) in enumerate(rows):
            if norm_compact(r_lbl) == "hft" and mat[ri][col_idx]:
                base_m = mat[ri][col_idx] * 1.32
                lo = _round_market_val(base_m * 0.92)
                hi = _round_market_val(base_m * 1.08)
                return (lo, max(lo, hi))
    if ik == "festivewreath" and rl_t.startswith("4hah"):
        for ri, (r_lbl, _) in enumerate(rows):
            if norm_compact(r_lbl) == "3hahnoar" and mat[ri][col_idx]:
                base_m = mat[ri][col_idx] * 2.35
                if "withar" in rl_t:
                    base_m += 22.5
                lo = _round_market_val(base_m * 0.90)
                hi = _round_market_val(base_m * 1.10)
                return (lo, max(lo, hi))
    if ik == "thumbtack" and cl_t == "2beeattack":
        for ci, c_lbl in enumerate(cols):
            if norm_compact(c_lbl) == "1beeattack" and mat[row_idx][ci]:
                base_m = mat[row_idx][ci] * (2.2 if mat[row_idx][ci] < 100.0 else 1.85)
                lo = _round_market_val(base_m * 0.90)
                hi = _round_market_val(base_m * 1.10)
                return (lo, max(lo, hi))

    def _med(vals_l, default_v, lo_b, hi_b):
        if not vals_l:
            return default_v
        s = sorted(vals_l)
        m_v = s[len(s) // 2]
        return max(lo_b, min(hi_b, m_v))

    # Собираем медианные шаги роста по столбцам и по строкам
    all_c_rats, all_r_rats = [], []
    row_c_rats = {}
    col_r_rats = {}
    for ri in range(n_r):
        rr = []
        for ci in range(n_c - 1):
            a, b = mat[ri][ci], mat[ri][ci + 1]
            if a and b and a >= 0.25 and b >= a:
                ratio = b / a
                if 1.02 <= ratio <= 3.5:
                    rr.append(ratio)
                    all_c_rats.append(ratio)
        if rr:
            row_c_rats[ri] = _med(rr, 1.45, 1.10, 2.20)
    for ci in range(n_c):
        cr = []
        for ri in range(n_r - 1):
            a, b = mat[ri][ci], mat[ri + 1][ci]
            if a and b and a >= 0.25 and b >= a:
                ratio = b / a
                if 1.02 <= ratio <= 3.5:
                    cr.append(ratio)
                    all_r_rats.append(ratio)
        if cr:
            col_r_rats[ci] = _med(cr, 1.55, 1.12, 2.30)

    g_c_rat = _med(all_c_rats, 1.45, 1.15, 2.10)
    g_r_rat = _med(all_r_rats, 1.55, 1.15, 2.25)

    # Итеративно заполняем пропуски волной от известных соседей:
    # сначала интерполяция и 2D-пропорции, и не перепрыгиваем через пустой L если слева в строке есть известные цены!
    work = [r[:] for r in mat]
    row_has_any = [any(work[ri][c] is not None for c in range(n_c)) for ri in range(n_r)]
    col_has_any = [any(work[r][ci] is not None for r in range(n_r)) for ci in range(n_c)]
    max_passes = (n_r + n_c) * 2 + 6
    for _ in range(max_passes):
        if work[row_idx][col_idx] is not None:
            break
        changed = False
        nxt = [r[:] for r in work]
        for phase in (0, 1):
            for ri in range(n_r):
                for ci in range(n_c):
                    if work[ri][ci] is not None or nxt[ri][ci] is not None:
                        continue
                    L = work[ri][ci - 1] if ci > 0 else None
                    R = work[ri][ci + 1] if ci + 1 < n_c else None
                    U = work[ri - 1][ci] if ri > 0 else None
                    D = work[ri + 1][ci] if ri + 1 < n_r else None
                    UL = work[ri - 1][ci - 1] if (ri > 0 and ci > 0) else None
                    c_step = row_c_rats.get(ri, g_c_rat)
                    r_step = col_r_rats.get(ci, g_r_rat)
                    est = None

                    # Фаза 0: точная интерполяция и 2D-пропорция (с защитой монотонности от боковых спец-столбцов вроде BMS!)
                    if L and R and R >= L * 0.95:
                        est = (L * R) ** 0.5
                        if U and est < U * 1.04:
                            est = U * 1.06
                    elif U and D and D >= U * 0.95:
                        est = (U * D) ** 0.5
                        if L and est < L * 1.04:
                            est = L * 1.06
                    elif L and U and UL and UL >= 0.25:
                        raw_2d = L * (U / UL)
                        base_m = max(L, U)
                        hi_cap = 1.85 if base_m >= 200.0 else 2.25
                        est = max(base_m * 1.08, min(base_m * hi_cap, raw_2d))
                    elif phase == 1:
                        # Не даём слабому U перебить сильную строку, в которой L ещё идёт волной слева!
                        has_left_in_row = any(work[ri][c] is not None for c in range(ci))
                        has_up_in_col = any(work[r][ci] is not None for r in range(ri))
                        if L and U:
                            cs_eff = min(c_step, 1.75) if L >= 200.0 else c_step
                            rs_eff = min(r_step, 1.75) if U >= 200.0 else r_step
                            v_l = L * cs_eff
                            v_u = U * rs_eff
                            base_m = max(L, U)
                            if max(L, U) / max(0.01, min(L, U)) >= 2.5:
                                est = max(v_l, v_u)
                            else:
                                est = max(base_m * 1.08, (v_l * v_u) ** 0.5)
                        elif L:
                            cs_eff = min(c_step, 1.75) if L >= 200.0 else c_step
                            est = L * cs_eff
                        elif U and not has_left_in_row:
                            rs_eff = min(r_step, 1.75) if U >= 200.0 else r_step
                            est = U * rs_eff
                        elif R and not has_left_in_row:
                            est = R / c_step
                        elif D and not has_up_in_col:
                            est = D / r_step

                    if est is not None and est > 0.0:
                        nxt[ri][ci] = min(4500.0, est)
                        changed = True
            if changed:
                break
        work = nxt
        if not changed:
            break

    val = work[row_idx][col_idx]
    if val is None or val <= 0.0:
        return None
    # Мягкая рыночная вилка ±10% и аккуратное округление
    if val < 2.0:
        lo = _round_market_val(max(0.25, val * 0.85))
        hi = _round_market_val(max(lo + 0.25, val * 1.15))
    elif val < 20.0:
        lo = _round_market_val(val * 0.90)
        hi = _round_market_val(max(lo + 1.0, val * 1.12))
    else:
        lo = _round_market_val(val * 0.90)
        hi = _round_market_val(val * 1.10)
        if hi <= lo:
            hi = _round_market_val(lo * 1.12)
    return (lo, max(lo, hi))


# ───────────── Физический движок лимитов восков BSS (все 41 биквип) ─────────────
# В Bee Swarm Simulator каждый воск даёт строгий максимум очков апгрейда:
#   Soft = 1 очко, Hard = 2 очка, Caustic = 4 очка, Swirled = 0 новых очков (реролл).
# Формат записи: stat_key -> (max_unwaxed_base_at_5star, max_gain_per_1_upgrade_pt)
# Значения откалиброваны по реальным потолкам базы 0/5 в BSS (с запасом, чтобы никогда не
# ложноположительно не блокировать реальные игровые роллы, но 100% отсекать невозможные).
WAX_STAT_PHYSICS = {
    "pinecone": {"cap": (15.0, 1.0), "pol": (10.0, 1.0), "ar": (1.0, 1.0)},
    "toydrum": {"bap": (0.0, 2.0)},
    "toyhorn": {"bap": (0.0, 1.0), "cr": (0.0, 1.0)},
    "pinkshades": {"scp": (0.0, 3.0), "scc": (0.0, 1.0)},
    "poinsettia": {"rp": (0.0, 5.0), "bgp": (1.0, 3.0)},
    "elfcap": {"hah": (0.0, 2.0), "crah": (3.0, 2.0)},
    "snowtiara": {"bfc": (5.0, 1.0), "wfc": (5.0, 1.0), "hft": (5.0, 1.0)},
    "camphorlipbalm": {"bp": (15.0, 1.0), "gbp": (0.0, 3.0), "ppp": (1.03, 0.01), "hfic": (0.0, 1.0)},
    "sweatband": {"wga": (20.0, 2.0), "rga": (20.0, 2.0), "bga": (20.0, 2.0), "wp": (1.0, 1.0), "rp": (1.0, 1.0), "blp": (1.0, 1.0), "pol": (0.0, 1.0)},
    "whistle": {"scp": (0.0, 2.0), "bms": (0.0, 1.0), "pms": (0.0, 1.0)},
    "smileysticker": {"md": (10.0, 1.0), "md_hb": (1.0, 1.0), "mbe": (0.0, 1.0)},
    "reindeerantlers": {"cap": (0.0, 2.0), "bft": (0.0, 1.0)},
    "beadlizard": {"gbc": (12.0, 2.0), "gfc": (12.0, 2.0), "bp": (0.0, 1.0), "fp": (0.0, 1.0), "bap": (0.0, 1.0)},
    "paperangel": {"bap": (0.0, 1.0), "atl": (0.0, 1.0), "ic": (0.0, 1.0), "bar": (0.0, 1.0)},
    "paperclip": {"atl": (3.0, 2.0), "bap": (0.0, 1.0)},
    "kazoo": {"crp": (5.0, 1.0), "scp": (0.0, 1.0)},
    "candyring": {"hah": (5.0, 2.0), "hpg": (1.0, 1.0), "hft": (0.0, 1.0)},
    "charmbracelet": {"ar": (2.0, 1.0), "hah": (1.0, 1.0), "hft": (1.0, 1.0)},
    "festivewreath": {"md": (5.0, 1.0), "hah": (0.0, 1.0), "ar": (0.0, 2.0), "tc": (0.0, 1.0)},
    "roseheadband": {"ca": (60.0, 4.0), "ba": (0.0, 1.0), "irc": (0.0, 1.0)},
    "autumnsunhat": {"wfc": (10.0, 1.0), "wp": (0.0, 1.0)},
    "beesmastreehat": {"crah": (5.0, 1.0), "cap": (0.0, 1.0)},
    "beesmastop": {"crp": (5.0, 1.0)},
    "beret": {"bfc": (0.0, 1.0), "cap": (0.0, 1.0)},
    "bubblelight": {"bp": (1.0, 1.0), "bms": (0.0, 1.0)},
    "camobandana": {"scp": (0.0, 1.0)},
    "demontalisman": {"scp": (0.0, 1.0), "irbc": (12.0, 1.0)},
    "electriccandle": {"fp": (1.0, 1.0)},
    "icicles": {"mrt": (0.0, 1.0)},
    "peppermintantennas": {"ar": (1.0, 1.0), "bar": (0.0, 1.0)},
    "singlemitten": {"rp": (3.0, 3.0), "wp": (0.0, 1.0), "blp": (0.0, 1.0)},
    "thimble": {"cr": (2.0, 1.0), "crah": (1.0, 0.01)},
    "thumbtack": {"rba": (3.0, 1.0), "ba": (0.0, 1.0)},
    "warmscarf": {"cap": (0.0, 1.0)},
    "bandage": {"ba": (1.0, 0.01)},
    "bangsnap": {},
    "bottlecap": {"crp": (0.0, 3.0)},
    "lei": {},
    "lumpofcoal": {},
    "pinkeraser": {},
    "snowglobe": {},
}

# Caustic-only способности / супер-редкие роллы (недостижимы одними Soft/Hard без Caustic)
_CAUSTIC_ONLY_KEYS = {
    ("smileysticker", "hm"),
    ("smileysticker", "blue_bomb"),
    ("whistle", "melody"),
    ("charmbracelet", "melody"),
    ("beadlizard", "tl"),
    ("paperclip", "tl"),
    ("pinkshades", "scc"),
    ("pinkshades", "focus"),
    ("reindeerantlers", "baby_love"),
    ("reindeerantlers", "bft"),
    ("demontalisman", "inferno"),
    ("festivewreath", "tc"),
    ("beret", "blue_boost"),
    ("bottlecap", "buzz_bomb"),
    ("bangsnap", "bomb_plus"),
    ("lei", "boost"),
}


def _extract_low_bound(txt):
    """Извлекает минимально необходимое числовое значение из подписи ячейки (напр. '5.6-6.5' -> 5.6, '21% Capacity' -> 21.0)."""
    s = str(txt or "").lower().strip()
    if "<" in s:
        return None
    m_rng = re.search(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)", s)
    if m_rng:
        return float(m_rng.group(1))
    m_num = re.search(r"(\d+(?:\.\d+)?)", s)
    return float(m_num.group(1)) if m_num else None


def _pts_for_stat(item_key, skey, target_val):
    """Сколько минимум очков апгрейда нужно для достижения target_val стата skey на биквипе item_key."""
    if target_val is None:
        return 0
    phys = WAX_STAT_PHYSICS.get(item_key, {})
    spec = phys.get(skey)
    if not spec:
        return 0
    base_max, step = spec
    diff = float(target_val) - float(base_max)
    if diff <= 1e-6:
        return 0
    return int(math.ceil((diff - 1e-6) / max(0.001, float(step))))


def _calc_cell_upgrade_requirements(item_key, sub_title, row_lbl, col_lbl, extra_hb_id="none", has_req_ability=True):
    """
    Возвращает (min_upgrade_pts_needed, needs_caustic_bool) для конкретной комбинации
    (sub_title, row_lbl, col_lbl, extra_hb_id, has_req_ability).
    """
    import math as _m
    req_pts = 0
    needs_caustic = False
    st = (sub_title or "").lower().strip()
    rl = (row_lbl or "").lower().strip()
    cl = (col_lbl or "").lower().strip()
    parts = [st, rl, cl]

    # 1. Проверка обязательных Caustic-способностей (по чекбоксу или заголовку)
    if has_req_ability:
        if item_key == "charmbracelet" and (item_key, "melody") in _CAUSTIC_ONLY_KEYS:
            req_pts += 1
            needs_caustic = True
        elif item_key == "smileysticker" and "with hm" in st:
            req_pts += 1
            needs_caustic = True
        elif item_key == "whistle" and "melody" in st:
            req_pts += 1
            needs_caustic = True
        elif item_key in ("beadlizard", "paperclip") and "token link" in st:
            req_pts += 1
            needs_caustic = True
        elif item_key == "demontalisman" and "inferno" in rl:
            req_pts += 1
            needs_caustic = True
        elif item_key == "beret" and "blue boost" in st:
            req_pts += 1
            needs_caustic = True
        elif item_key == "bottlecap" and "buzz bomb" in rl:
            req_pts += 1
            needs_caustic = True
        elif item_key == "bangsnap" and "bomb+" in rl:
            req_pts += 1
            needs_caustic = True
        elif item_key == "lei" and ("boost" in cl or "boost" in rl):
            req_pts += 1
            needs_caustic = True
        elif item_key == "smileysticker" and "blue bomb" in st:
            req_pts += 1
            needs_caustic = True

    # 2. Специальные строковые правила по биквипам
    if item_key == "pinecone":
        # row: "21% Capacity", col: "11% Pollen / 2 AR"
        cap_v = _extract_low_bound(rl)
        req_pts += _pts_for_stat(item_key, "cap", cap_v)
        if "/" in cl:
            p_p, a_p = cl.split("/", 1)
            req_pts += _pts_for_stat(item_key, "pol", _extract_low_bound(p_p))
            if "2 ar" in a_p:
                req_pts += _pts_for_stat(item_key, "ar", 2.0)
        return req_pts, needs_caustic

    if item_key == "pinkshades":
        req_pts += _pts_for_stat(item_key, "scp", _extract_low_bound(cl))
        if rl == "scc+focus":
            req_pts += 2
            needs_caustic = True
        elif rl in ("scc", "focus"):
            req_pts += 1
            needs_caustic = True
        return req_pts, needs_caustic

    if item_key == "whistle":
        for p in (rl, cl):
            if "scp" in p:
                scp_pts = _pts_for_stat(item_key, "scp", _extract_low_bound(p))
                if scp_pts > 0:
                    req_pts += scp_pts
                    needs_caustic = True
            elif p == "bms+pms":
                req_pts += 2
                needs_caustic = True
            elif p == "bms":
                req_pts += 1
                needs_caustic = True
        return req_pts, needs_caustic

    if item_key == "smileysticker":
        if "with hm" in st:
            req_pts += _pts_for_stat(item_key, "md", _extract_low_bound(rl))
            if "1 md hb" in cl:
                req_pts += 1
        elif "no hm" in st:
            req_pts += _pts_for_stat(item_key, "md_hb", _extract_low_bound(cl))
            req_pts += _pts_for_stat(item_key, "mbe", _extract_low_bound(rl))
        return req_pts, needs_caustic

    if item_key == "reindeerantlers":
        if "rare" in st:
            if "baby love" in rl:
                req_pts += 1
                needs_caustic = True
            elif "bond" in rl:
                req_pts += 1
                needs_caustic = True
        else:
            req_pts += _pts_for_stat(item_key, "cap", _extract_low_bound(cl))
        return req_pts, needs_caustic

    if item_key == "festivewreath":
        req_pts += _pts_for_stat(item_key, "md", _extract_low_bound(cl))
        if "ticket" in rl:
            req_pts += 1
        elif "hah" in rl:
            hah_pts = _pts_for_stat(item_key, "hah", _extract_low_bound(rl))
            if hah_pts > 0:
                req_pts += hah_pts
                needs_caustic = True
            if "(with ar)" in rl:
                req_pts += 1
                needs_caustic = True
        elif rl == "ar no hb":
            req_pts += 1
            needs_caustic = True
        if extra_hb_id == "tc":
            req_pts += 1
        return req_pts, needs_caustic

    if item_key == "charmbracelet":
        req_pts += _pts_for_stat(item_key, "ar", _extract_low_bound(cl))
        if rl == "hah+hft":
            req_pts += 2
        elif rl in ("hah", "hft"):
            req_pts += 1
        return req_pts, needs_caustic

    if item_key == "candyring":
        if "with hft" in st:
            req_pts += 1
            needs_caustic = True
            req_pts += _pts_for_stat(item_key, "hpg", _extract_low_bound(cl))
        elif "hpg" in st:
            req_pts += _pts_for_stat(item_key, "hpg", _extract_low_bound(cl))
        else:
            req_pts += _pts_for_stat(item_key, "hah", _extract_low_bound(cl))
        if extra_hb_id in ("hft2", "hft4"):
            req_pts += 1
            needs_caustic = True
        return req_pts, needs_caustic

    if item_key == "camphorlipbalm":
        if "ppp" in st:
            req_pts += _pts_for_stat(item_key, "ppp", _extract_low_bound(cl))
            if "hfic" in st or "hfic" in cl:
                req_pts += 1
                needs_caustic = True
        else:
            req_pts += _pts_for_stat(item_key, "bp", _extract_low_bound(cl))
            gbp_pts = _pts_for_stat(item_key, "gbp", _extract_low_bound(rl))
            if gbp_pts > 0:
                req_pts += gbp_pts
                needs_caustic = True
        if extra_hb_id == "ppp6":
            req_pts += 3
        elif extra_hb_id == "ppp7":
            req_pts += 4
        elif extra_hb_id == "hfic":
            req_pts += 1
            needs_caustic = True
        return req_pts, needs_caustic

    if item_key == "elfcap":
        req_pts += _pts_for_stat(item_key, "hah", _extract_low_bound(rl))
        req_pts += _pts_for_stat(item_key, "crah", _extract_low_bound(cl))
        return req_pts, needs_caustic

    if item_key == "toyhorn":
        req_pts += _pts_for_stat(item_key, "bap", _extract_low_bound(rl))
        if "with cr" in cl:
            req_pts += 1
        return req_pts, needs_caustic

    if item_key == "peppermintantennas":
        req_pts += _pts_for_stat(item_key, "ar", _extract_low_bound(cl))
        if "bar hb" in rl:
            req_pts += 1
        return req_pts, needs_caustic

    if item_key == "thimble":
        req_pts += _pts_for_stat(item_key, "cr", _extract_low_bound(cl))
        if "1.0" in rl:
            req_pts += _pts_for_stat(item_key, "crah", _extract_low_bound(rl))
        return req_pts, needs_caustic

    if item_key == "beadlizard":
        if "bp" in rl and "bap" in rl and "+" in rl:
            p1, p2 = rl.split("+", 1)
            req_pts += _pts_for_stat(item_key, "bp", _extract_low_bound(p1))
            req_pts += _pts_for_stat(item_key, "bap", _extract_low_bound(p2))
        else:
            for p in (rl, cl):
                for sk in ("gbc", "gfc", "bap", "bp", "fp"):
                    if sk in p:
                        req_pts += _pts_for_stat(item_key, sk, _extract_low_bound(p))
                        break
        if extra_hb_id == "fp1":
            req_pts += 1
        elif extra_hb_id == "fp2":
            req_pts += 2
        return req_pts, needs_caustic

    if item_key == "sweatband":
        for p in (rl, cl):
            if "wga" in p:
                req_pts += _pts_for_stat(item_key, "wga", _extract_low_bound(p))
            elif "rga" in p:
                req_pts += _pts_for_stat(item_key, "rga", _extract_low_bound(p))
            elif "bga" in p:
                req_pts += _pts_for_stat(item_key, "bga", _extract_low_bound(p))
            elif "wp" in p:
                req_pts += _pts_for_stat(item_key, "wp", _extract_low_bound(p))
            elif "rp" in p:
                req_pts += _pts_for_stat(item_key, "rp", _extract_low_bound(p))
            elif "bp" in p:
                req_pts += _pts_for_stat(item_key, "blp", _extract_low_bound(p))
        if extra_hb_id in ("wp1", "rp1", "blp1", "pol1"):
            req_pts += 1
        elif extra_hb_id in ("wp_blp", "rp_blp", "rp_wp"):
            req_pts += 2
        return req_pts, needs_caustic

    # 3. Универсальный разбор для всех остальных биквипов по таблице WAX_STAT_PHYSICS
    phys = WAX_STAT_PHYSICS.get(item_key, {})
    for p in (rl, cl):
        if not p or p in ("value", "value:", "any stats", "rose headband", "base value", "any wfc", "any rfc"):
            continue
        matched_any = False
        for sk in sorted(phys.keys(), key=len, reverse=True):
            if re.search(rf"(?:^|[\d\s\-<>+x]){re.escape(sk)}(?:$|[\s%.,+])", p):
                req_pts += _pts_for_stat(item_key, sk, _extract_low_bound(p))
                matched_any = True
                break
        if not matched_any:
            for full_pat, sk in [
                (r"crit\s*power", "crp"), (r"bee\s*attack", "ba"),
                (r"capacity", "cap"), (r"bap", "bap"), (r"crah", "crah"),
            ]:
                if sk in phys and re.search(full_pat, p):
                    req_pts += _pts_for_stat(item_key, sk, _extract_low_bound(p))
                    break

    # 4. Учитываем 2-й Hive Bonus (extra_hb_id) для оставшихся биквипов
    _ehb_extra_pts = {
        "wp1": 1, "wp2": 2, "wp3": 3, "wfc11": 1, "wfc13": 3,
        "hft3": 0, "hft5": 1,
        "ba2": 2, "ba3": 3, "irc2": 2, "irc3": 3, "ba_irc": 4,
        "cap1": 1, "cap2": 2, "blp1": 1, "ic1": 1, "bar1": 1,
        "irbc15": 3, "irbc16": 4,
    }
    if extra_hb_id and extra_hb_id != "none":
        req_pts += _ehb_extra_pts.get(extra_hb_id, 0)

    return req_pts, needs_caustic


def check_wax_stat_feasibility(item, wax_slots, sub_idx, row_idx, col_idx, extra_hb_idx=0, has_req_ability=True):
    """
    Проверяет физическую достижимость выбранного стата с текущими восками.
    Возвращает:
      - None — стат полностью достижим;
      - {"level": "impossible", ...} — при 1–4 восках физически НЕВОЗМОЖНО получить такой стат;
      - {"level": "note", ...} — при 5/5 Waxed (где по умолчанию стоят 5× Hard = 10 очк.)
        не блокирует цену, но подсказывает, что для этого ролла нужны Caustic-воски.
    """
    if not item or item.get("type") != "beequip":
        return None
    slots = [str(s or "").lower() for s in (wax_slots or [])[:5]]
    used = sum(1 for s in slots if s)
    if used <= 0:
        return None

    caustics = sum(1 for s in slots if s == "caustic")
    hards = sum(1 for s in slots if s == "hard")
    softs = sum(1 for s in slots if s == "soft")
    avail_pts = caustics * 4 + hards * 2 + softs * 1

    subs = item.get("subtables", [])
    if not subs or not (0 <= sub_idx < len(subs)):
        return None
    sub = subs[sub_idx]
    if not sub.get("rows") or not (0 <= row_idx < len(sub["rows"])):
        return None
    r_lbl = sub["rows"][row_idx][0]
    c_lbl = sub["cols"][col_idx] if (sub.get("cols") and 0 <= col_idx < len(sub["cols"])) else ""
    ehb_opts = get_extra_hb_options(item["key"], sub.get("title", ""))
    ehb_id = ehb_opts[extra_hb_idx]["id"] if (ehb_opts and 0 <= extra_hb_idx < len(ehb_opts)) else "none"

    req_pts, needs_caustic = _calc_cell_upgrade_requirements(
        item["key"], sub.get("title", ""), r_lbl, c_lbl, extra_hb_id=ehb_id, has_req_ability=has_req_ability
    )
    missing_caustic = bool(needs_caustic and caustics == 0)
    short_pts = req_pts > avail_pts

    if not short_pts and not missing_caustic:
        return None

    min_c = max(1 if needs_caustic else 0, int(math.ceil(req_pts / 4.0)))
    min_h = int(math.ceil(req_pts / 2.0)) if not needs_caustic else None

    if used >= 5:
        # На 5/5 Waxed не блокируем ручной просмотр (по умолчанию 5× Hard = 10 pts),
        # просто показываем аккуратную заметку о необходимости Caustic-восков.
        if min_c > 5:
            return None
        note_en = f"Requires ≥{min_c} Caustic wax{'es' if min_c > 1 else ''} (≥{req_pts} upg pts)"
        note_ru = f"Требуется ≥{min_c} Caustic-воск{'а' if 2 <= min_c <= 4 else ('ов' if min_c >= 5 else '')} (≥{req_pts} очк.)"
        return {
            "level": "note", "req_pts": req_pts, "avail_pts": avail_pts,
            "min_caustics": min_c, "note_en": note_en, "note_ru": note_ru,
        }

    # При 1–4 восках: жёсткий физический блок фейковой цены!
    if missing_caustic and not short_pts:
        short_en = f"Needs Caustic wax (not possible with {used}/5 non-Caustic)"
        short_ru = f"Нужен Caustic-воск (невозможно с {used}/5 без Caustic)"
        detail_en = f"This roll requires at least 1 Caustic Wax (current slots have 0 Caustic)."
        detail_ru = f"Этот ролл требует минимум 1 Caustic Wax (в текущих слотах нет Caustic)."
    else:
        req_hint_en = f"min {min_c} Caustic" + (f" or {min_h} Hard" if (min_h and min_h <= 5) else "")
        req_hint_ru = f"мин. {min_c} Caustic" + (f" или {min_h} Hard" if (min_h and min_h <= 5) else "")
        short_en = f"Needs ≥{req_pts} upg pts ({req_hint_en}); current = max {avail_pts}"
        short_ru = f"Нужно ≥{req_pts} очк. ({req_hint_ru}); сейчас макс. {avail_pts}"
        detail_en = f"Physically impossible with {used}/5 waxes ({avail_pts} max upg pts). Needs ≥{req_pts} upg pts ({req_hint_en})."
        detail_ru = f"Физически невозможно с {used}/5 восков (макс. {avail_pts} очк.). Нужно ≥{req_pts} очк. ({req_hint_ru})."

    return {
        "level": "impossible", "used": used, "req_pts": req_pts, "avail_pts": avail_pts,
        "needs_caustic": missing_caustic, "min_caustics": min_c,
        "short_en": short_en, "short_ru": short_ru,
        "detail_en": detail_en, "detail_ru": detail_ru,
    }


# ───────────── Универсальная система 2-го / дополнительного Hive Bonus (все мульти-HB биквипы BSS) ─────────────
def _ehb_opt(oid, en, ru, m_lo=1.0, m_hi=1.0, a_lo=0.0, a_hi=0.0, note_en="", note_ru="", match_fn=None):
    return {
        "id": oid, "label_en": en, "label_ru": ru,
        "mult_lo": float(m_lo), "mult_hi": float(m_hi),
        "add_lo": float(a_lo), "add_hi": float(a_hi),
        "note_en": note_en, "note_ru": note_ru,
        "match_fn": match_fn,
    }


def get_extra_hb_options(item_key, sub_title=""):
    """Возвращает список возможных 2-х / дополнительных Hive Bonus для данного биквипа и ветки."""
    st = (sub_title or "").lower()
    none_opt = _ehb_opt("none", "None (single / standard)", "Нет (один / стандарт)")

    if item_key == "sweatband":
        if "white gather" in st or "wga" in st:
            return [
                none_opt,
                _ehb_opt("rp1", "+1% Red Pollen [HB]", "+1% Red Pollen [HB]", 1.0, 1.05, 0.0, 0.5,
                         "2nd HB: +1% Red Pollen (mixed color — small flex add)",
                         "2-й HB: +1% Red Pollen (другой цвет — малая доплата)",
                         lambda hb, bs, ab: hb.get("rp", 0) >= 1 and hb.get("blp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("blp1", "+1% Blue Pollen [HB]", "+1% Blue Pollen [HB]", 1.0, 1.05, 0.0, 0.5,
                         "2nd HB: +1% Blue Pollen (mixed color — small flex add)",
                         "2-й HB: +1% Blue Pollen (другой цвет — малая доплата)",
                         lambda hb, bs, ab: hb.get("blp", 0) >= 1 and hb.get("rp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("rp_blp", "+1% Red + 1% Blue Pollen [HB]", "+1% Red + 1% Blue Pollen [HB]", 1.05, 1.15, 0.5, 1.0,
                         "Triple Pollen HB (+1% Red & +1% Blue — rare collector bonus)",
                         "Тройной Pollen HB (+1% Red и +1% Blue — редкий бонус)",
                         lambda hb, bs, ab: hb.get("rp", 0) >= 1 and hb.get("blp", 0) >= 1),
                _ehb_opt("pol1", "+1% Pollen [HB] (universal)", "+1% Pollen [HB] (общая пыльца)", 1.25, 1.35, 1.5, 3.0,
                         "Rare universal +1% Pollen [HB] — boosts all colors!",
                         "Редкий общий +1% Pollen [HB] — бустит все цвета!",
                         lambda hb, bs, ab: hb.get("pol", 0) >= 1),
            ]
        if "red gather" in st or "rga" in st:
            return [
                none_opt,
                _ehb_opt("wp1", "+1% White Pollen [HB]", "+1% White Pollen [HB]", 1.05, 1.12, 0.25, 1.0,
                         "2nd HB: +1% White Pollen (Red/White flex bonus)",
                         "2-й HB: +1% White Pollen (бонус для Red/White)",
                         lambda hb, bs, ab: hb.get("wp", 0) >= 1 and hb.get("blp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("blp1", "+1% Blue Pollen [HB]", "+1% Blue Pollen [HB]", 1.0, 1.05, 0.0, 0.5,
                         "2nd HB: +1% Blue Pollen (off-color for Red — minimal add)",
                         "2-й HB: +1% Blue Pollen (не в цвет Red — минимальная доплата)",
                         lambda hb, bs, ab: hb.get("blp", 0) >= 1 and hb.get("wp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("wp_blp", "+1% White + 1% Blue Pollen [HB]", "+1% White + 1% Blue Pollen [HB]", 1.08, 1.15, 0.5, 1.5,
                         "Triple Pollen HB (+1% White & +1% Blue — rare collector bonus)",
                         "Тройной Pollen HB (+1% White и +1% Blue — редкий бонус)",
                         lambda hb, bs, ab: hb.get("wp", 0) >= 1 and hb.get("blp", 0) >= 1),
                _ehb_opt("pol1", "+1% Pollen [HB] (universal)", "+1% Pollen [HB] (общая пыльца)", 1.25, 1.35, 1.5, 3.0,
                         "Rare universal +1% Pollen [HB] — boosts all colors!",
                         "Редкий общий +1% Pollen [HB] — бустит все цвета!",
                         lambda hb, bs, ab: hb.get("pol", 0) >= 1),
            ]
        if "blue gather" in st or "bga" in st:
            return [
                none_opt,
                _ehb_opt("wp1", "+1% White Pollen [HB]", "+1% White Pollen [HB]", 1.05, 1.10, 0.25, 1.0,
                         "2nd HB: +1% White Pollen (Blue/White flex bonus)",
                         "2-й HB: +1% White Pollen (бонус для Blue/White)",
                         lambda hb, bs, ab: hb.get("wp", 0) >= 1 and hb.get("rp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("rp1", "+1% Red Pollen [HB]", "+1% Red Pollen [HB]", 1.0, 1.05, 0.0, 0.5,
                         "2nd HB: +1% Red Pollen (off-color for Blue — minimal add)",
                         "2-й HB: +1% Red Pollen (не в цвет Blue — минимальная доплата)",
                         lambda hb, bs, ab: hb.get("rp", 0) >= 1 and hb.get("wp", 0) < 1 and hb.get("pol", 0) < 1),
                _ehb_opt("rp_wp", "+1% Red + 1% White Pollen [HB]", "+1% Red + 1% White Pollen [HB]", 1.08, 1.15, 0.5, 1.5,
                         "Triple Pollen HB (+1% Red & +1% White — rare collector bonus)",
                         "Тройной Pollen HB (+1% Red и +1% White — редкий бонус)",
                         lambda hb, bs, ab: hb.get("rp", 0) >= 1 and hb.get("wp", 0) >= 1),
                _ehb_opt("pol1", "+1% Pollen [HB] (universal)", "+1% Pollen [HB] (общая пыльца)", 1.25, 1.35, 1.5, 3.0,
                         "Rare universal +1% Pollen [HB] — boosts all colors!",
                         "Редкий общий +1% Pollen [HB] — бустит все цвета!",
                         lambda hb, bs, ab: hb.get("pol", 0) >= 1),
            ]

    if item_key == "autumnsunhat":
        if "capacity" in st or "wfc" in st:
            return [
                none_opt,
                _ehb_opt("wp1", "+1% White Pollen [HB]", "+1% White Pollen [HB]", 1.10, 1.15, 0.5, 1.0,
                         "2nd HB: +1% White Pollen (White hive synergy)",
                         "2-й HB: +1% White Pollen (синергия для White-улья)",
                         lambda hb, bs, ab: 0.8 <= hb.get("wp", 0) < 1.8),
                _ehb_opt("wp2", "+2% White Pollen [HB]", "+2% White Pollen [HB]", 1.20, 1.30, 1.5, 3.0,
                         "2nd HB: +2% White Pollen (strong White synergy)",
                         "2-й HB: +2% White Pollen (сильная синергия для White)",
                         lambda hb, bs, ab: 1.8 <= hb.get("wp", 0) < 2.8),
                _ehb_opt("wp3", "+3%+ White Pollen [HB]", "+3%+ White Pollen [HB]", 1.35, 1.50, 4.0, 8.0,
                         "2nd HB: +3%+ White Pollen (top dual-HB White Sunhat)",
                         "2-й HB: +3%+ White Pollen (топ двойной HB для White)",
                         lambda hb, bs, ab: hb.get("wp", 0) >= 2.8),
            ]
        return [
            none_opt,
            _ehb_opt("wfc11", "+11–12% White Field Capacity [HB]", "+11–12% White Field Capacity [HB]", 1.12, 1.20, 1.0, 2.0,
                     "2nd HB: +11–12% WFC (White hive synergy)",
                     "2-й HB: +11–12% WFC (синергия для White-улья)",
                     lambda hb, bs, ab: 10.5 <= hb.get("wfc", 0) < 12.8),
            _ehb_opt("wfc13", "+13%+ White Field Capacity [HB]", "+13%+ White Field Capacity [HB]", 1.30, 1.45, 5.0, 10.0,
                     "2nd HB: +13%+ WFC (high dual-HB Sunhat)",
                     "2-й HB: +13%+ WFC (дорогой двойной HB)",
                     lambda hb, bs, ab: hb.get("wfc", 0) >= 12.8),
        ]

    if item_key == "snowtiara":
        return [
            none_opt,
            _ehb_opt("hft3", "+3–4.4% Honey From Tokens [HB]", "+3–4.4% Honey From Tokens [HB]", 1.04, 1.08, 0.5, 1.5,
                     "3rd HB: +3–4.4% HFT (nice Blue/White extra)",
                     "3-й HB: +3–4.4% HFT (приятный доп. бонус)",
                     lambda hb, bs, ab: 2.8 <= hb.get("hft", 0) < 4.5),
            _ehb_opt("hft5", "+4.5%+ Honey From Tokens [HB]", "+4.5%+ Honey From Tokens [HB]", 1.10, 1.18, 2.0, 5.0,
                     "3rd HB: +4.5%+ HFT (strong triple-HB Snow Tiara)",
                     "3-й HB: +4.5%+ HFT (сильная тройная Snow Tiara)",
                     lambda hb, bs, ab: hb.get("hft", 0) >= 4.5),
        ]

    if item_key == "roseheadband":
        if "convert" in st or "(ca)" in st:
            return [
                none_opt,
                _ehb_opt("ba2", "+2% Bee Attack [HB]", "+2% Bee Attack [HB]", 1.08, 1.15, 1.0, 2.0,
                         "2nd HB: +2% Bee Attack", "2-й HB: +2% Bee Attack",
                         lambda hb, bs, ab: 1.5 <= hb.get("ba", 0) < 2.8 and hb.get("irc", 0) < 1.5),
                _ehb_opt("ba3", "+3%+ Bee Attack [HB]", "+3%+ Bee Attack [HB]", 1.20, 1.35, 3.0, 6.0,
                         "2nd HB: +3%+ Bee Attack (high Red attack add)", "2-й HB: +3%+ Bee Attack (сильная доплата)",
                         lambda hb, bs, ab: hb.get("ba", 0) >= 2.8 and hb.get("irc", 0) < 1.5),
                _ehb_opt("irc2", "+2% Instant Red Conversion [HB]", "+2% Instant Red Conversion [HB]", 1.08, 1.15, 1.0, 2.0,
                         "2nd HB: +2% IRC", "2-й HB: +2% IRC",
                         lambda hb, bs, ab: 1.5 <= hb.get("irc", 0) < 2.8 and hb.get("ba", 0) < 1.5),
                _ehb_opt("irc3", "+3%+ Instant Red Conversion [HB]", "+3%+ Instant Red Conversion [HB]", 1.20, 1.35, 3.0, 6.0,
                         "2nd HB: +3%+ IRC (high Red conversion add)", "2-й HB: +3%+ IRC (сильная доплата)",
                         lambda hb, bs, ab: hb.get("irc", 0) >= 2.8 and hb.get("ba", 0) < 1.5),
                _ehb_opt("ba_irc", "Bee Attack + IRC [HB]", "Bee Attack + IRC [HB]", 1.25, 1.45, 4.0, 8.0,
                         "Dual Red HB (Bee Attack + IRC) + high CA!", "Двойной Red HB (Bee Attack + IRC) + высокий CA!",
                         lambda hb, bs, ab: hb.get("ba", 0) >= 1.5 and hb.get("irc", 0) >= 1.5),
            ]
        if "attack" in st:
            return [
                none_opt,
                _ehb_opt("irc2", "+2% Instant Red Conversion [HB]", "+2% Instant Red Conversion [HB]", 1.12, 1.20, 1.0, 2.0,
                         "2nd HB: +2% IRC (dual Red HB)", "2-й HB: +2% IRC (двойной Red HB)",
                         lambda hb, bs, ab: 1.5 <= hb.get("irc", 0) < 2.8),
                _ehb_opt("irc3", "+3%+ Instant Red Conversion [HB]", "+3%+ Instant Red Conversion [HB]", 1.25, 1.40, 3.0, 6.0,
                         "2nd HB: +3%+ IRC (strong dual Red HB)", "2-й HB: +3%+ IRC (сильный двойной Red HB)",
                         lambda hb, bs, ab: hb.get("irc", 0) >= 2.8),
            ]
        return [
            none_opt,
            _ehb_opt("ba2", "+2% Bee Attack [HB]", "+2% Bee Attack [HB]", 1.12, 1.20, 1.0, 2.0,
                     "2nd HB: +2% Bee Attack (dual Red HB)", "2-й HB: +2% Bee Attack (двойной Red HB)",
                     lambda hb, bs, ab: 1.5 <= hb.get("ba", 0) < 2.8),
            _ehb_opt("ba3", "+3%+ Bee Attack [HB]", "+3%+ Bee Attack [HB]", 1.25, 1.40, 3.0, 6.0,
                     "2nd HB: +3%+ Bee Attack (strong dual Red HB)", "2-й HB: +3%+ Bee Attack (сильный двойной Red HB)",
                     lambda hb, bs, ab: hb.get("ba", 0) >= 2.8),
        ]

    if item_key == "candyring" and ("hah" in st or "honey at hive" in st):
        return [
            none_opt,
            _ehb_opt("hft2", "+2–3% Honey From Tokens [HB]", "+2–3% Honey From Tokens [HB]", 1.08, 1.15, 0.5, 1.5,
                     "2nd HB: +2–3% HFT (Blue/White synergy)", "2-й HB: +2–3% HFT (синергия для Blue/White)",
                     lambda hb, bs, ab: 1.8 <= hb.get("hft", 0) < 3.8),
            _ehb_opt("hft4", "+4%+ Honey From Tokens [HB]", "+4%+ Honey From Tokens [HB]", 1.15, 1.25, 1.5, 3.5,
                     "2nd HB: +4%+ HFT (strong dual-HB Candy Ring)", "2-й HB: +4%+ HFT (сильный двойной HB)",
                     lambda hb, bs, ab: hb.get("hft", 0) >= 3.8),
        ]

    if item_key == "beesmastreehat":
        return [
            none_opt,
            _ehb_opt("cap1", "+1% Capacity [HB]", "+1% Capacity [HB]", 1.15, 1.25, 1.0, 2.5,
                     "2nd HB: +1% Capacity (wax roll bonus)", "2-й HB: +1% Capacity (восковой бонус)",
                     lambda hb, bs, ab: 0.8 <= hb.get("cap", 0) < 1.8),
            _ehb_opt("cap2", "+2%+ Capacity [HB]", "+2%+ Capacity [HB]", 1.30, 1.45, 3.0, 7.0,
                     "2nd HB: +2%+ Capacity (rare high dual-HB)", "2-й HB: +2%+ Capacity (редкий двойной HB)",
                     lambda hb, bs, ab: hb.get("cap", 0) >= 1.8),
        ]

    if item_key == "camphorlipbalm" and "main" in st:
        return [
            none_opt,
            _ehb_opt("ppp6", "1.06x Pepper Patch Pollen [HB]", "1.06x Pepper Patch Pollen [HB]", 1.05, 1.12, 1.0, 2.0,
                     "2nd HB: 1.06x PPP", "2-й HB: 1.06x PPP",
                     lambda hb, bs, ab: 1.055 <= hb.get("ppp", 0) < 1.065),
            _ehb_opt("ppp7", "1.07x+ Pepper Patch Pollen [HB]", "1.07x+ Pepper Patch Pollen [HB]", 1.15, 1.25, 5.0, 12.0,
                     "2nd HB: 1.07x+ PPP (dual Blue/Red rare roll)", "2-й HB: 1.07x+ PPP (редкий двойной ролл)",
                     lambda hb, bs, ab: hb.get("ppp", 0) >= 1.065),
            _ehb_opt("hfic", "+Honey From Instant Conv. [HB]", "+Honey From Instant Conv. [HB]", 1.05, 1.12, 0.5, 1.5,
                     "2nd HB: +HFIC", "2-й HB: +HFIC",
                     lambda hb, bs, ab: hb.get("hfic", 0) > 0),
        ]

    if item_key == "singlemitten":
        return [
            none_opt,
            _ehb_opt("wp1", "+1% White Pollen [HB]", "+1% White Pollen [HB]", 1.05, 1.10, 0.25, 0.5,
                     "2nd HB: +1% White Pollen (Red/White flex)", "2-й HB: +1% White Pollen (бонус Red/White)",
                     lambda hb, bs, ab: hb.get("wp", 0) >= 1),
            _ehb_opt("blp1", "+1% Blue Pollen [HB]", "+1% Blue Pollen [HB]", 1.0, 1.05, 0.0, 0.25,
                     "2nd HB: +1% Blue Pollen (off-color — minimal add)", "2-й HB: +1% Blue Pollen (не в цвет — мин. доплата)",
                     lambda hb, bs, ab: hb.get("blp", 0) >= 1),
        ]

    if item_key == "festivewreath":
        return [
            none_opt,
            _ehb_opt("tc", "+Ticket Chance [HB]", "+Ticket Chance [HB]", 1.15, 1.25, 2.0, 5.0,
                     "2nd HB: +Ticket Chance (rare wax roll)", "2-й HB: +Ticket Chance (редкий восковой ролл)",
                     lambda hb, bs, ab: hb.get("tc", 0) > 0 or "ticket_chance" in ab),
        ]

    if item_key == "paperangel":
        return [
            none_opt,
            _ehb_opt("ic1", "+Instant Conversion [HB]", "+Instant Conversion [HB]", 1.08, 1.15, 1.0, 2.5,
                     "2nd HB: +Instant Conversion", "2-й HB: +Instant Conversion",
                     lambda hb, bs, ab: hb.get("ic", 0) > 0),
            _ehb_opt("bar1", "+Bee Ability Rate [HB]", "+Bee Ability Rate [HB]", 1.15, 1.25, 3.0, 6.0,
                     "2nd HB: +Bee Ability Rate (rare wax roll)", "2-й HB: +Bee Ability Rate (редкий восковой ролл)",
                     lambda hb, bs, ab: hb.get("bar", 0) > 0),
        ]

    if item_key == "demontalisman" and "main" in st:
        return [
            none_opt,
            _ehb_opt("irbc15", "15% Instant Red Bomb Conv.", "15% Instant Red Bomb Conv.", 1.08, 1.15, 0.5, 1.5,
                     "Extra: 15% IRBC + Inferno", "Доп.: 15% IRBC + Inferno",
                     lambda hb, bs, ab: 14.5 <= bs.get("irbc", hb.get("irbc", 0)) < 15.8),
            _ehb_opt("irbc16", "16%+ Instant Red Bomb Conv.", "16%+ Instant Red Bomb Conv.", 1.15, 1.25, 1.5, 3.5,
                     "Extra: 16%+ IRBC + Inferno", "Доп.: 16%+ IRBC + Inferno",
                     lambda hb, bs, ab: bs.get("irbc", hb.get("irbc", 0)) >= 15.8),
        ]

    if item_key == "beadlizard" and "with token link" in st:
        return [
            none_opt,
            _ehb_opt("fp1", "+1% Flame Pollen [HB]", "+1% Flame Pollen [HB]", 1.0, 1.05, 0.0, 0.5,
                     "2nd HB: +1% Flame Pollen (mixed color — small flex add)",
                     "2-й HB: +1% Flame Pollen (другой цвет — малая доплата)",
                     lambda hb, bs, ab: 0.8 <= hb.get("fp", 0) < 1.8),
            _ehb_opt("fp2", "+2%+ Flame Pollen [HB]", "+2%+ Flame Pollen [HB]", 1.05, 1.12, 0.5, 2.0,
                     "2nd HB: +2%+ Flame Pollen (mixed Red/Blue roll)",
                     "2-й HB: +2%+ Flame Pollen (смешанный Red/Blue ролл)",
                     lambda hb, bs, ab: hb.get("fp", 0) >= 1.8),
        ]

    return []


def find_best_extra_hb_for_ocr(item, sub_idx, info):
    """Автоматически выбирает индекс 2-го Hive Bonus из get_extra_hb_options по данным OCR."""
    if not item or not info:
        return 0
    subs = item.get("subtables", [])
    sub_title = subs[sub_idx].get("title", "") if (subs and 0 <= sub_idx < len(subs)) else ""
    opts = get_extra_hb_options(item["key"], sub_title)
    if len(opts) <= 1:
        return 0
    hb = info.get("hb_stats") or {}
    bs = info.get("base_stats") or {}
    ab = info.get("abilities") or set()
    # Проверяем специфичные варианты с конца (более редкие/составные сначала)
    for idx in range(len(opts) - 1, 0, -1):
        fn = opts[idx].get("match_fn")
        if fn:
            try:
                if fn(hb, bs, ab):
                    return idx
            except Exception:
                pass
    return 0



def _round_est_val(v):
    if v < 0.25:
        return round(v, 2)
    if v < 2.0:
        return round(v * 4.0) / 4.0
    if v < 10.0:
        return round(v * 2.0) / 2.0
    return float(round(v))


def _estimate_below_min_value(item, sub_idx, row_idx, col_idx, below_min):
    """
    Универсальная оценка со скидкой для ВСЕХ 41 биквипов, когда один из статов чуть ниже
    минимального столбца/строки таблицы (напр. Camphor Lip Balm 12% BP + 2-6% GBP,
    Elf Cap 1% CRAH + 5% HAH, Bead Lizard 10% GBC + Token Link + 2% BAP, Smiley 4% MD + HM),
    но второй стат / ветка имеет реальную ценность.
    Если граничная ячейка == 0 или таблица одномерная без второго ценного стата -> возвращает None (остаётся 'Below table').
    """
    if not item or not below_min:
        return None
    subs = item.get("subtables") or []
    if not (0 <= sub_idx < len(subs)):
        return None
    sub = subs[sub_idx]
    rows = sub.get("rows") or []
    cols = sub.get("cols") or []
    if not (0 <= row_idx < len(rows) and 0 <= col_idx < len(cols)):
        return None

    ik = item.get("key", "")
    stitle = sub.get("title", "")
    st_low = stitle.lower()
    is_special_branch = any(k in st_low for k in ("token link", "with hm", "honey mark", "with hft", "with ar", "with melody"))
    axis = below_min.get("axis") or ("col" if col_idx == 0 else "row")
    is_col = (axis == "col")

    # Одноосевые таблицы (без второго ценного стата и не спец-ветка способности) не дисконтируем — они реально ниже минимума
    other_len = len(rows) if is_col else len(cols)
    if other_len <= 1 and not is_special_branch:
        return None

    def _cell_range(ri, ci):
        if not (0 <= ri < len(rows) and 0 <= ci < len(cols)):
            return None, None
        vals = rows[ri][1]
        if not (0 <= ci < len(vals)):
            return None, None
        cell = vals[ci]
        _, lo, hi, _, is_ps = parse_price_info(cell)
        if (lo is None or is_ps) and "tbd" in str(cell).lower():
            est = estimate_tbd_cell(item, sub_idx, ri, ci)
            if est:
                lo, hi = est
                is_ps = False
        if lo is None or is_ps:
            return None, None
        hi = lo if hi is None else hi
        adj = get_waxed_adjustment(ik, stitle, rows[ri][0], cols[ci], lo, hi)
        if adj:
            lo, hi = adj["low"], adj["high"]
        return float(lo), float(hi)

    b_lo, b_hi = _cell_range(row_idx, col_idx)
    if b_lo is None or b_hi is None or b_hi < 1.0:
        return None

    skey = below_min["skey"]
    deficit = max(0.0, float(below_min["min_req"]) - float(below_min["actual"]))
    if deficit <= 0.0:
        return None

    # Жёсткий порог Charm Bracelet: 3% AR — главный восковый брейкпоинт (<3% AR падает в ~20-50 раз)
    if ik == "charmbracelet" and skey == "ar":
        r_low = rows[row_idx][0].lower()
        if "no hb" in r_low or row_idx == 0:
            return None
        discount = 0.05 if deficit <= 1.05 else 0.02
    else:
        # Измеряем эмпирический шаг цены вдоль оси, которая ниже минимума (между tier 0 и tier 1)
        b_mid = (b_lo + b_hi) / 2.0
        n_lo, n_hi = _cell_range(row_idx, col_idx + 1) if is_col else _cell_range(row_idx + 1, col_idx)
        n_mid = ((n_lo + n_hi) / 2.0) if (n_lo is not None and n_hi is not None) else None
        step_units = 1.0
        if is_col and col_idx + 1 < len(cols):
            nxt_req = _extract_axis_min_req(cols[col_idx + 1], item_key=ik)
            if nxt_req and nxt_req[0] == skey and nxt_req[1] > below_min["min_req"]:
                step_units = max(1.0, float(nxt_req[1]) - float(below_min["min_req"]))
        elif (not is_col) and row_idx + 1 < len(rows):
            nxt_req = _extract_axis_min_req(rows[row_idx + 1][0], item_key=ik)
            if nxt_req and nxt_req[0] == skey and nxt_req[1] > below_min["min_req"]:
                step_units = max(1.0, float(nxt_req[1]) - float(below_min["min_req"]))
        if n_mid is not None and n_mid > b_mid > 0.0:
            per_unit = (n_mid / b_mid) ** (1.0 / step_units)
            per_unit = max(1.20, min(2.25, per_unit))
        else:
            per_unit = 1.35
        discount = (1.0 / per_unit) ** deficit
        discount = max(0.06, min(0.80, discount))

    est_lo = _round_est_val(b_lo * discount)
    est_hi = _round_est_val(b_hi * discount)
    if est_hi < 0.25:
        return None
    if est_lo < 0.25 and est_hi >= 0.5:
        est_lo = 0.25
    if est_lo > est_hi:
        est_lo = est_hi
    if est_lo == est_hi and est_hi >= 0.5:
        if est_hi < 2.0:
            est_hi = _round_est_val(est_lo + 0.25)
        elif est_hi < 10.0:
            est_hi = _round_est_val(est_lo + 0.5)
        else:
            est_hi = float(round(est_lo * 1.12))

    other_raw = rows[row_idx][0] if is_col else cols[col_idx]
    other_ex = expand_stat_readable(other_raw, item_key=ik)
    if other_ex in ("Базовая цена", "Base value", "Цена", "Value", "Любые статы", "Any stats", "Базовый", "Rose Headband"):
        other_ex = ""
    return {
        "lo": est_lo,
        "hi": est_hi,
        "bound_str": _short_range(b_lo, b_hi),
        "other_label": other_ex,
        "sub_title": stitle if (stitle not in ("Main", "Основная", "Capacity", "CRAH") and not stitle.startswith("Pinecone")) else "",
    }




def compute_wax_odds_and_verdict(
    item, ev, pot, wax_slots, sub_idx=0, row_idx=0, col_idx=0, lang=None
):
    """
    Считает реальные шансы докрута (Hard / Soft / Caustic / Swirled) по физике BSS
    и выдаёт практический вердикт: Sell as-is / Turp & resell / Keep waxing / Caustic gamble.
    """
    if not item or item.get("type") != "beequip" or not ev:
        return None
    en = ((lang or CURRENT_LANG) == "en")
    slots = [str(s or "").lower() for s in (wax_slots or [])[:5]]
    used = sum(1 for s in slots if s)
    rem = max(0, 5 - used)
    caustics = sum(1 for s in slots if s == "caustic")
    pot = max(0, min(5, int(pot)))
    turp_cost = get_turp_cost()

    # Текущие значения из evaluate_beequip
    lo = float(ev["lo"]) if ev.get("lo") is not None else 0.0
    hi = float(ev["hi"]) if ev.get("hi") is not None else lo
    eff_mid = (lo + hi) / 2.0
    stat_lo = ev.get("stat_lo")
    stat_hi = ev.get("stat_hi")
    stat_mid = ((float(stat_lo) + float(stat_hi if stat_hi is not None else stat_lo)) / 2.0) if stat_lo is not None else 0.0
    unw_lo = ev.get("unw_lo")
    unw_hi = ev.get("unw_hi")
    unw_mid = ((float(unw_lo) + float(unw_hi if unw_hi is not None else unw_lo)) / 2.0) if unw_lo is not None else 0.0
    turp_lo = ev.get("turp_lo")
    turp_hi = ev.get("turp_hi")
    turp_mid = ((float(turp_lo) + float(turp_hi if turp_hi is not None else turp_lo)) / 2.0) if turp_lo is not None else 0.0
    turp_better = bool(ev.get("turp_better"))
    wev = ev.get("wax_ev")
    is_imp = bool(ev.get("is_impossible"))

    target_lo, target_hi = _get_item_top_waxed_target(item)
    target_mid = ((target_lo + target_hi) / 2.0) if target_lo is not None else 0.0

    # Шансы апгрейда на 1 очко апгрейда и на оставшиеся слоты (по той же шкале, что estimate_wax_ev)
    p_safe_5, col_step = WAX_SAFE_UPGRADE_ODDS.get(item["key"], (0.055, 1))
    pot_scale = {0: 0.35, 1: 0.45, 2: 0.58, 3: 0.72, 4: 0.86, 5: 1.00}.get(pot, 0.72)
    p_pt = p_safe_5 * (0.25 + 0.75 * pot_scale)

    # Hard Wax: 60% успех (+2 upg pt) -> 1.2 очк./слот, 0% риск уничтожения
    p_hard_1 = (1.0 - (1.0 - p_pt) ** 1.20) if (p_pt > 0 and rem > 0) else 0.0
    p_hard_rem = (1.0 - (1.0 - p_pt) ** (rem * 1.20)) if (p_pt > 0 and rem > 0) else 0.0
    # Soft Wax: 100% успех (+1 upg pt) -> 1.0 очк./слот
    p_soft_rem = (1.0 - (1.0 - p_pt) ** (rem * 1.00)) if (p_pt > 0 and rem > 0) else 0.0
    # Caustic Wax: 25% успех (+4 upg pt), 75% уничтожение
    p_caustic_survive_hit = (1.0 - (1.0 - p_pt) ** 4.0) if p_pt > 0 else 0.0
    p_caustic_net_hit = 0.25 * p_caustic_survive_hit if rem > 0 else 0.0

    # Следующий тир в таблице
    next_mid = None
    if used > 0 and stat_mid > 0:
        next_mid = _get_next_tier_mid(item, sub_idx, row_idx, col_idx, stat_mid, col_step=col_step)
    elif used == 0 and target_mid > 0:
        next_mid = target_mid

    hard_pct = int(round(max(0, min(98, p_hard_rem * 100))))
    hard1_pct = int(round(max(0, min(95, p_hard_1 * 100))))
    soft_pct = int(round(max(0, min(98, p_soft_rem * 100))))
    caustic_pct = int(round(max(1, min(25, p_caustic_net_hit * 100)))) if (rem > 0 and p_pt > 0) else 0

    turp_gain = max(0.0, turp_mid - stat_mid) if (turp_mid > 0 and used > 0) else 0.0
    # Короткий, максимально понятный вердикт (без воды и стен текста)
    if is_imp:
        action, color = "impossible", "RED"
        badge = "⛔ Impossible roll — check wax slots" if en else "⛔ Невозможный ролл — проверьте воски"
        advice = "Stat is higher than selected waxes allow." if en else "Этот стат нельзя получить такими восками."
    elif used == 0:
        if unw_mid >= 8.0:
            action, color = "unwaxed_hold", "GOLD"
            badge = f"💡 Tip: Clean {pot}★ — sell as-is or Hard wax" if en else f"💡 Совет: Чистая {pot}★ — продать или Hard Wax"
            advice = f"Valuable base (~{fmt_num(unw_mid)}s). Don't risk Caustic." if en else f"Дорогая база (~{fmt_num(unw_mid)}s) — лучше не рисковать Caustic."
        elif target_mid >= 12.0 and unw_mid <= 2.5:
            action, color = "wax_caustic", "PURPLE"
            badge = "💡 Tip: Cheap base — try Caustic (25%)" if en else "💡 Совет: Дешёвая база — можно рискнуть Caustic (25%)"
            advice = f"Low cost (~{fmt_num(unw_mid)}s) with high upside (~{fmt_num(target_mid)}s)." if en else f"Дешёвый вход (~{fmt_num(unw_mid)}s), высокий потолок (~{fmt_num(target_mid)}s)."
        else:
            action, color = "wax_safe", "GREEN"
            badge = (
                f"💡 Tip: Ready to wax (Hard ~{hard_pct}%)" if (en and p_pt > 0)
                else (f"💡 Совет: Можно вощить (Hard ~{hard_pct}%)" if p_pt > 0 else ("💡 Tip: Ready to wax" if en else "💡 Совет: Готов к воску"))
            )
            advice = "Use Hard Wax (60% safe) or Soft Wax (100%)." if en else "Начинайте с Hard Wax (60%, не ломает) или Soft Wax (100%)."
    elif wev and wev.get("is_open_slots"):
        if p_pt > 0 and hard_pct >= 25 and next_mid and next_mid >= max(stat_mid * 1.25, unw_mid * 1.15):
            action, color = "wax_safe", "PURPLE"
            badge = f"💡 Tip: Finish w/ Hard (~{hard_pct}%) or sell" if en else f"💡 Совет: Докрутить Hard (~{hard_pct}%) или продать"
            advice = f"{rem} open slots left • target ~{fmt_num(next_mid)}s (avoid Caustic)." if en else f"Осталось {rem} своб. сл. • цель ~{fmt_num(next_mid)}s (без Caustic)."
        else:
            action, color = "sell", "PURPLE"
            badge = f"💡 Tip: Strong roll — sell as-is ({rem} open)" if en else f"💡 Совет: Сильный ролл — продавайте как есть ({rem} своб.)"
            advice = f"Buyers overpay for {rem} free slots left." if en else f"За {rem} свободных слота дают хорошую переплату."
    elif turp_better and (not wev or turp_mid >= eff_mid * 0.95):
        action, color = "turp", "GREEN"
        badge = f"💡 Tip: Turp & resell (+{fmt_num(turp_gain)}s)" if en else f"💡 Совет: Смыть Turpentine (+{fmt_num(turp_gain)}s)"
        advice = f"Turp ({fmt_num(turp_cost)}s) returns a ~{fmt_num(unw_mid)}s clean base." if en else f"Смывка ({fmt_num(turp_cost)}s) вернёт чистую базу ~{fmt_num(unw_mid)}s."
    elif rem > 0 and caustics >= 1:
        action, color = "wax_caustic", "PURPLE"
        badge = f"💡 Tip: Swirl-wax or sell base ({rem} open)" if en else f"💡 Совет: Крутить Swirled или продать ({rem} своб.)"
        advice = "Caustic survived — use Swirled Wax or sell as base." if en else "Caustic выжил — ловите стат через Swirled или продайте базу."
    elif rem > 0:
        if stat_mid >= 5.0:
            action, color = "wax_safe", "GREEN"
            badge = f"💡 Tip: Finish safely w/ Hard ({rem} open)" if en else f"💡 Совет: Добить Hard/Soft ({rem} своб.)"
            advice = "Too valuable for Caustic — finish safely." if en else "Слишком ценно для Caustic — добивайте безопасно."
        elif unw_mid <= 2.5 and target_mid >= 12.0:
            action, color = "wax_caustic", "GOLD"
            badge = f"💡 Tip: Low roll — Hard or Caustic ({rem} open)" if en else f"💡 Совет: Слабый ролл — Hard или риск Caustic ({rem} своб.)"
            advice = "Cheap roll: safe Hard finish or 25% Caustic gamble." if en else "Ролл дешёвый: можно добить Hard или рискнуть Caustic (25%)."
        else:
            action, color = "sell", "GOLD"
            badge = f"💡 Tip: {rem} open slot(s) — finish Hard/Soft" if en else f"💡 Совет: Осталось {rem} сл. — добить Hard/Soft"
            advice = f"Hard Wax gives ~{hard_pct}% chance to upgrade." if en else f"Hard Wax даёт ~{hard_pct}% шанс усилить стат."
    else:
        if stat_mid >= 5.0:
            action, color = "sell", "GOLD"
            badge = "💡 Tip: Sell as-is (5/5 full)" if en else "💡 Совет: Продавать как есть (5/5)"
            advice = f"Current roll (~{fmt_num(stat_mid)}s) beats Turpentine." if en else f"Текущий ролл (~{fmt_num(stat_mid)}s) выгоднее смывки."
        else:
            action, color = "sell", "MUTED"
            badge = "💡 Tip: Keep or use as trade add (5/5)" if en else "💡 Совет: Себе или в доплату (5/5)"
            advice = "Turpentine reset isn't profitable at this star tier." if en else "Смывка Turpentine на этих звёздах не окупится."

    # 3 чистые, понятные строки для блока Wax Odds внутри Table ▾
    if rem > 0:
        hard_line = (
            f"🟠 Hard Wax: ~{hard_pct}% upgrade in {rem} slot(s) (safe)  •  Soft: ~{soft_pct}%"
            if (en and p_pt > 0) else
            (f"🟠 Hard Wax: ~{hard_pct}% шанс апа за {rem} сл. (не ломает)  •  Soft: ~{soft_pct}%" if p_pt > 0 else
             ("🟠 Hard Wax: 60% safe (+2)  •  Soft Wax: 100% safe (+1)" if en else "🟠 Hard Wax: 60% безоп. (+2)  •  Soft Wax: 100% (+1)"))
        )
        caustic_warn = (
            "⚠ Avoid — item too valuable (75% destroy!)" if (eff_mid >= 8.0 or unw_mid >= 8.0) else f"25% survive / 75% break (~{caustic_pct}% hit)"
        ) if en else (
            "⚠ Не рискуй — дорогой предмет (75% сломать!)" if (eff_mid >= 8.0 or unw_mid >= 8.0) else f"25% выжить / 75% сломать (~{caustic_pct}% ап)"
        )
        caustic_line = f"🟢 Caustic: {caustic_warn}"
    else:
        hard_line = "🟠 Slots 5/5 full — only Swirled Wax or Turpentine reset." if en else "🟠 Слоты 5/5 — только реролл Swirled или сброс Turpentine."
        caustic_line = (
            f"🧪 Turpentine ({fmt_num(turp_cost)}s): " + (f"+{fmt_num(turp_gain)}s profit" if turp_better else "Not worth")
            if en else
            f"🧪 Turpentine ({fmt_num(turp_cost)}s): " + (f"+{fmt_num(turp_gain)}s выгоды" if turp_better else "Невыгодно")
        )

    if next_mid and next_mid > stat_mid * 1.05:
        next_line = f"🎯 Next tier: ~{fmt_num(next_mid)} signs" if en else f"🎯 Следующий тир: ~{fmt_num(next_mid)} signs"
    else:
        next_line = f"🎯 Top table value: ~{fmt_num(target_mid)} signs" if en else f"🎯 Топ таблицы: ~{fmt_num(target_mid)} signs"

    return {
        "action": action,
        "color": color,
        "badge": badge,
        "advice": advice,
        "hard_pct": hard_pct,
        "soft_pct": soft_pct,
        "caustic_pct": caustic_pct,
        "rem": rem,
        "hard_line": hard_line,
        "caustic_line": caustic_line,
        "next_line": next_line,
    }


def evaluate_beequip(item, wax_mode, pot, sub_idx, row_idx, col_idx, waxes_count=None,
                     has_req_ability=True, unw_stat_idx=0, wax_slots=None, below_min=None,
                     prewax_unw_idx=None, wax_deltas=None, extra_hb_idx=0, extra_hb_detected=None, skip_top_rolls=False):
    turp_cost = get_turp_cost()
    unw_map = item.get("unwaxed_by_pot", {})
    unw_matrix = item.get("unwaxed_matrix")
    unw_entry = None
    unw_stat_lbl = ""
    unw_stat_raw = ""
    turp_reason = ""
    unw_is_est = False

    if unw_matrix and unw_matrix.get("stats"):
        if wax_mode == "unwaxed":
            s_idx = max(0, min(unw_stat_idx, len(unw_matrix["stats"]) - 1))
            unw_stat_raw = unw_matrix["stats"][s_idx]
            unw_stat_lbl = expand_stat_readable(unw_stat_raw, item_key=item["key"])
            unw_entry = unw_matrix["prices"].get((pot, s_idx))
        else:
            # Для waxed/partial используем реальную исходную (до вощения) базу из (base+wax), если OCR её определил!
            if prewax_unw_idx == "below":
                turp_reason = "low_base"
            elif prewax_unw_idx == "snowtiara_hi_base":
                turp_reason = "snowtiara_hi_base"
            elif isinstance(prewax_unw_idx, int) and 0 <= prewax_unw_idx < len(unw_matrix["stats"]):
                unw_stat_raw = unw_matrix["stats"][prewax_unw_idx]
                unw_stat_lbl = expand_stat_readable(unw_stat_raw, item_key=item["key"])
                unw_entry = unw_matrix["prices"].get((pot, prewax_unw_idx))
                if unw_entry is None and item["key"] == "pinecone":
                    turp_reason = "base_dep"
            elif item["key"] == "pinecone":
                # У Pinecone col 0 — сверхредкий год-ролл 15% Cap / 10% Pol / AR (100–105s).
                # Если исходная база неизвестна (нет скобок (A+B) или ручной ввод), НИКОГДА не подставляем 100–105s!
                turp_reason = "base_dep"
            else:
                # У остальных матриц (Snow Tiara, Camphor, Kazoo, Candy Ring...) col 0 — минимальная/обычная база.
                base_e = unw_matrix["prices"].get((pot, 0))
                if base_e and base_e[1] is not None:
                    unw_entry = base_e
    if unw_entry is None and turp_reason not in ("low_base", "base_dep", "snowtiara_hi_base"):
        unw_entry = unw_map.get(pot)

    unw_lo = unw_hi = turp_lo = turp_hi = None
    unw_live_note = ""
    sheet_unw_str = ""
    if unw_entry and unw_entry[1] is not None:
        unw_lo, unw_hi = unw_entry[1], unw_entry[2]
        sheet_unw_str = pretty_price(unw_entry[0], unw_lo, unw_hi)

    # Проверяем живой рыночный оверрайд для Unwaxed биквипа (автоматически обновляет Unwaxed + Turpentine + Caustic EV!)
    u_ov = get_unwaxed_override(item["key"], pot, stat_raw=unw_stat_raw)
    if u_ov and u_ov.get("low") is not None:
        unw_lo = float(u_ov["low"])
        unw_hi = float(u_ov.get("high", unw_lo))
        unw_entry = (fmt_signs(unw_lo, unw_hi), unw_lo, unw_hi)
        u_note = str(u_ov.get("note") or "")
        unw_live_note = (
            f"Live market" + (f" ({u_note})" if u_note else "") + (f" • was {sheet_unw_str}" if sheet_unw_str else "")
            if CURRENT_LANG == "en"
            else f"Живой рынок" + (f" ({u_note})" if u_note else "") + (f" • было {sheet_unw_str}" if sheet_unw_str else "")
        )

    # Ориентировочная оценка (~), если в таблице нет Unwaxed-цены или стоит TBD (Sweatband, Autumn Sunhat, Bead Lizard 5★ и т.д.)
    if unw_lo is None and turp_reason not in ("low_base", "base_dep", "snowtiara_hi_base"):
        est_pair = UNWAXED_FALLBACK_ESTIMATES.get(item["key"], {}).get(pot)
        if est_pair is not None:
            unw_lo, unw_hi = float(est_pair[0]), float(est_pair[1])
            unw_is_est = True
            unw_entry = (fmt_signs(unw_lo, unw_hi), unw_lo, unw_hi)

    if unw_lo is not None:
        turp_lo = max(0.0, round(unw_lo - turp_cost, 2))
        turp_hi = max(0.0, round(unw_hi - turp_cost, 2))

    # ── Unwaxed (0/5) ──
    if wax_mode == "unwaxed":
        stat_suffix = f" • {unw_stat_lbl}" if unw_stat_lbl else ""
        top_rolls_hint = '' if skip_top_rolls else _summarize_top_wax_rolls(item)
        if unw_entry and unw_entry[1] is not None:
            if unw_is_est:
                if unw_lo == 0.0 and unw_hi == 0.0:
                    p_str = "~0 signs (wax it)" if CURRENT_LANG == "en" else "~0 signs (под воски)"
                else:
                    p_str = f"~{fmt_signs(unw_lo, unw_hi)}"
                ck = price_color_key(unw_lo, unw_hi)
                est_sub = (
                    "Estimated • switch to 5/5 Waxed to check Hive Bonuses"
                    if CURRENT_LANG == "en"
                    else "Ориентир • переключите на 5/5 Waxed для просмотра Hive Bonus"
                )
                why_s = (
                    f"{tr('unwaxed_title')} • {pot}★{stat_suffix} (est. — wax it for best value)"
                    if CURRENT_LANG == "en"
                    else f"Без воска (0/5) • {pot}★{stat_suffix} (ориентир — лучше вощить)"
                )
                extra_s = top_rolls_hint or ("Switch to 5/5 Waxed below to explore all rolled stats & Hive Bonuses." if CURRENT_LANG == "en" else "Переключите на 5/5 Waxed ниже, чтобы посмотреть все восковые статы и Hive Bonus.")
                return {
                    "stat_title": (tr("unwaxed_title") + (" • EST." if CURRENT_LANG == "en" else " • ОРИЕНТИР")),
                    "stat_sub": est_sub,
                    "stat_price_str": p_str, "stat_lo": unw_lo, "stat_hi": unw_hi, "stat_color_key": ck,
                    "show_turp": False, "turp_title": "", "turp_price_str": "",
                    "turp_lo": None, "turp_hi": None, "turp_color_key": "MUTED", "turp_better": False,
                    "wax_ev": None,
                    "unw_lo": unw_lo, "unw_hi": unw_hi, "is_impossible": False,
                    "price_str": p_str, "lo": unw_lo, "hi": unw_hi, "color_key": ck,
                    "mini_price": p_str, "trade_disp": p_str,
                    "why": why_s,
                    "extra": extra_s,
                    "label": f"Unwaxed {pot}★{stat_suffix}"[:34],
                }
            p_str = fmt_signs(unw_lo, unw_hi) if unw_live_note else pretty_price(unw_entry[0], unw_lo, unw_hi)
            ck = price_color_key(unw_lo, unw_hi)
            unw_sub = (
                (f"was {sheet_unw_str}" if CURRENT_LANG == "en" else f"было {sheet_unw_str}")
                if (unw_live_note and sheet_unw_str and sheet_unw_str != p_str) else ""
            )
            unw_extra_parts = []
            if unw_live_note:
                unw_extra_parts.append(unw_live_note)
            if top_rolls_hint:
                unw_extra_parts.append(top_rolls_hint)
            return {
                "stat_title": (tr("unwaxed_title") + (" • LIVE" if unw_live_note else "")),
                "stat_sub": unw_sub,
                "stat_price_str": p_str, "stat_lo": unw_lo, "stat_hi": unw_hi, "stat_color_key": ck,
                "show_turp": False, "turp_title": "", "turp_price_str": "",
                "turp_lo": None, "turp_hi": None, "turp_color_key": "MUTED", "turp_better": False,
                "wax_ev": None,
                "unw_lo": unw_lo, "unw_hi": unw_hi, "is_impossible": False,
                "price_str": p_str, "lo": unw_lo, "hi": unw_hi, "color_key": ck,
                "mini_price": p_str, "trade_disp": p_str,
                "why": f"{tr('unwaxed_title')} • {pot}★{stat_suffix}",
                "extra": "  •  ".join(unw_extra_parts) if unw_extra_parts else ("Clean unwaxed beequip ready for waxing." if CURRENT_LANG == "en" else "Чистый предмет под вощение."),
                "label": f"Unwaxed {pot}★{stat_suffix}"[:34],
            }
        return {
            "stat_title": tr("unwaxed_title"),
            "stat_sub": "",
            "stat_price_str": tr("tbd"), "stat_lo": None, "stat_hi": None, "stat_color_key": "MUTED",
            "show_turp": False, "turp_title": "", "turp_price_str": "",
            "turp_lo": None, "turp_hi": None, "turp_color_key": "MUTED", "turp_better": False,
            "wax_ev": None,
            "price_str": tr("tbd"), "lo": None, "hi": None, "color_key": "MUTED",
            "mini_price": "TBD", "trade_disp": "TBD",
            "why": f"{tr('unwaxed_title')} • {pot}★{stat_suffix} — no listed unwaxed price." if CURRENT_LANG == "en" else f"Без воска (0/5) • {pot}★{stat_suffix} — нет отдельной цены.",
            "extra": top_rolls_hint or ("Try another base stat or switch to 5/5 Waxed below." if CURRENT_LANG == "en" else "Попробуйте выбрать другой базовый стат или переключить на 5/5 Waxed."),
            "label": f"Unwaxed {pot}★",
        }

    # ── Waxed (5/5) & Partial (1–4 waxes) ──
    if CURRENT_LANG == "en":
        wax_txt = f"{waxes_count}/5 waxes" if (wax_mode == "partial" and waxes_count) else ("1–4 waxes" if wax_mode == "partial" else "5/5 waxes")
    else:
        wax_txt = f"{waxes_count}/5 восков" if (wax_mode == "partial" and waxes_count) else ("1–4 воска" if wax_mode == "partial" else "5/5 восков")
    req_rule = REQUIRED_ABILITY_RULES.get(item["key"])

    turp_sub = f"Turp: {fmt_num(turp_cost)}s"
    if unw_lo is not None:
        if unw_stat_lbl:
            turp_formula = f"Unwaxed {pot}★ ({unw_stat_lbl}: {fmt_signs(unw_lo, unw_hi)}) − {fmt_num(turp_cost)} Turp"
            turp_sub = f"{unw_stat_lbl} • Turp: {fmt_num(turp_cost)}s"
        else:
            turp_formula = f"Unwaxed {pot}★ ({fmt_signs(unw_lo, unw_hi)}) − {fmt_num(turp_cost)} Turp"
        turp_price_str = fmt_signs(turp_lo, turp_hi) if turp_hi > 0 else tr("turp_unprof")
    elif turp_reason == "low_base":
        turp_formula = ""
        turp_price_str = tr("turp_unprof")
        turp_sub = "Base <13% Cap" if CURRENT_LANG == "en" else "База <13% Cap"
    elif turp_reason == "snowtiara_hi_base":
        turp_formula = ""
        turp_price_str = "Depends on base" if CURRENT_LANG == "en" else "Зависит от базы"
        turp_sub = "Base ~4.5–5% BFC (check 0/5)" if CURRENT_LANG == "en" else "База ~4.5–5% BFC (см. 0/5)"
    elif turp_reason == "base_dep":
        turp_formula = ""
        turp_price_str = "Depends on base" if CURRENT_LANG == "en" else "Зависит от базы"
        turp_sub = "Check 0/5 Unwaxed" if CURRENT_LANG == "en" else "Проверьте базу в 0/5"
    else:
        turp_formula = ""
        turp_price_str = "—"

    stat_raw, stat_lo, stat_hi = "TBD", None, None
    readable_parts = []
    missing_req = bool(req_rule and not has_req_ability)
    waxed_live = False
    waxed_est = False
    waxed_live_sub = ""
    waxed_live_note = ""

    wax_feas = check_wax_stat_feasibility(
        item, wax_slots, sub_idx, row_idx, col_idx,
        extra_hb_idx=extra_hb_idx, has_req_ability=has_req_ability,
    ) if (wax_mode != "unwaxed" and not below_min and not missing_req) else None
    wax_impossible = bool(wax_feas and wax_feas.get("level") == "impossible")

    if missing_req:
        req_short = req_rule[2]
        stat_lo, stat_hi = 0.0, 0.0
        stat_price_str = tr("zero_common")
        stat_color_key = "MUTED"
        combo_str = f"No {req_short}" if CURRENT_LANG == "en" else f"Нет {req_short}"
        why_txt = (
            f"Missing required ability {req_short}  •  {wax_txt}, {pot}★"
            if CURRENT_LANG == "en"
            else f"Нет обязательной способности {req_short}  •  {wax_txt}, {pot}★"
        )
    elif wax_impossible:
        stat_lo, stat_hi = None, None
        stat_price_str = (
            f"Impossible ({wax_feas['used']}/5)" if CURRENT_LANG == "en"
            else f"Невозможно ({wax_feas['used']}/5)"
        )
        stat_color_key = "RED"
        waxed_live_sub = wax_feas["short_en"] if CURRENT_LANG == "en" else wax_feas["short_ru"]
        combo_str = "Impossible roll" if CURRENT_LANG == "en" else "Невозможный ролл"
        why_txt = wax_feas["detail_en"] if CURRENT_LANG == "en" else wax_feas["detail_ru"]
    elif below_min:
        bm_sk = below_min["skey"].upper()
        bm_act = fmt_num(below_min["actual"])
        bm_min = fmt_num(below_min["min_req"])
        unit = "x" if below_min["skey"] in ("ppp", "ba") else ("" if below_min["skey"] in ("ca", "ga", "cap_flat") else "%")
        bm_est = _estimate_below_min_value(item, sub_idx, row_idx, col_idx, below_min)
        if bm_est:
            stat_lo, stat_hi = bm_est["lo"], bm_est["hi"]
            waxed_est = True
            stat_price_str = f"~{fmt_signs(stat_lo, stat_hi)}"
            stat_color_key = "GOLD" if stat_hi >= 10 else ("TEXT" if stat_hi >= 1 else "MUTED")
            waxed_live_sub = (
                f"Below {bm_min}{unit} {bm_sk} min ({bm_act}{unit}) • est. from {bm_min}{unit} ({bm_est['bound_str']}s)"
                if CURRENT_LANG == "en"
                else f"Ниже {bm_min}{unit} {bm_sk} ({bm_act}{unit}) • скидка от {bm_min}{unit} ({bm_est['bound_str']}s)"
            )
            c_parts = []
            if bm_est.get("sub_title"):
                c_parts.append(bm_est["sub_title"])
            c_parts.append(f"{bm_act}{unit} {bm_sk} (<{bm_min}{unit})")
            if bm_est.get("other_label"):
                c_parts.append(bm_est["other_label"])
            combo_str = " + ".join(dict.fromkeys(c_parts))
            why_txt = f"{combo_str}  •  {wax_txt}, {pot}★"
        else:
            stat_lo, stat_hi = 0.0, 0.0
            stat_price_str = f"Below table (<{bm_min}{unit})" if CURRENT_LANG == "en" else f"Ниже таблицы (<{bm_min}{unit})"
            stat_color_key = "MUTED"
            combo_str = f"{bm_act}{unit} {bm_sk} (<{bm_min}{unit})"
            why_txt = (
                f"Rolled {bm_act}{unit} {bm_sk} (table starts at {bm_min}{unit})  •  {wax_txt}, {pot}★"
                if CURRENT_LANG == "en"
                else f"Выпало {bm_act}{unit} {bm_sk} (таблица от {bm_min}{unit})  •  {wax_txt}, {pot}★"
            )
    else:
        if req_rule and has_req_ability:
            readable_parts.append(req_rule[2])
        subtables = item.get("subtables", [])
        sub_title_cur = r_lbl_cur = c_lbl_cur = ""
        if subtables and 0 <= sub_idx < len(subtables):
            sub = subtables[sub_idx]
            sub_title_cur = sub.get("title", "")
            if sub["title"] not in ("Main", "Основная", "Capacity", "CRAH") and not sub["title"].startswith("Pinecone"):
                readable_parts.append(sub["title"])
            if 0 <= row_idx < len(sub["rows"]):
                r_lbl, vals = sub["rows"][row_idx]
                c_lbl = sub["cols"][col_idx] if 0 <= col_idx < len(sub["cols"]) else ""
                r_lbl_cur, c_lbl_cur = r_lbl, c_lbl
                raw_cell = vals[col_idx] if 0 <= col_idx < len(vals) else "TBD"
                for part in (expand_stat_readable(c_lbl, item_key=item["key"]), expand_stat_readable(r_lbl, item_key=item["key"])):
                    if part and part not in ("Базовая цена", "Base value", "Цена", "Value", "Любые статы", "Any stats", "Базовый", "Rose Headband"):
                        readable_parts.append(part)
                stat_raw, stat_lo, stat_hi, _, _ = parse_price_info(raw_cell)

        combo_str = " + ".join(dict.fromkeys(readable_parts)) or ("Base stats" if CURRENT_LANG == "en" else "Базовые статы")
        why_txt = f"{combo_str}  •  {wax_txt}, {pot}★"

        if "pot-dependant" in str(stat_raw).lower():
            stat_lo, stat_hi = None, None
            stat_price_str = tr("pot_dep")
            stat_color_key = "MUTED"
        else:
            sheet_stat_str = pretty_price(stat_raw, stat_lo, stat_hi) if stat_lo is not None else ""
            w_adj = get_waxed_adjustment(item["key"], sub_title_cur, r_lbl_cur, c_lbl_cur, stat_lo, stat_hi)
            if w_adj:
                stat_lo = w_adj["low"]
                stat_hi = w_adj["high"]
                stat_price_str = fmt_signs(stat_lo, stat_hi)
                waxed_live = True
                if sheet_stat_str and sheet_stat_str != stat_price_str:
                    waxed_live_sub = f"was {sheet_stat_str}" if CURRENT_LANG == "en" else f"было {sheet_stat_str}"
                w_nt = w_adj.get("note") or ""
                waxed_live_note = (
                    f"Live market" + (f" ({w_nt})" if w_nt else "") + (f" • was {sheet_stat_str}" if (sheet_stat_str and sheet_stat_str != stat_price_str) else "")
                    if CURRENT_LANG == "en"
                    else f"Живой рынок" + (f" ({w_nt})" if w_nt else "") + (f" • было {sheet_stat_str}" if (sheet_stat_str and sheet_stat_str != stat_price_str) else "")
                )
            elif stat_lo is None:
                tbd_est = estimate_tbd_cell(item, sub_idx, row_idx, col_idx)
                if tbd_est:
                    stat_lo, stat_hi = tbd_est
                    stat_price_str = f"~{fmt_signs(stat_lo, stat_hi)}"
                    waxed_est = True
                    waxed_live_sub = (
                        "Estimated (rare / low trade volume)"
                        if CURRENT_LANG == "en"
                        else "Ориентир (редкий ролл)"
                    )
                else:
                    stat_price_str = pretty_price(stat_raw, stat_lo, stat_hi)
            else:
                stat_price_str = pretty_price(stat_raw, stat_lo, stat_hi)
            # Применяем 2-й / дополнительный Hive Bonus (если выбран вручную или распознан OCR)
            extra_hb_note = ""
            ehb_opts = get_extra_hb_options(item["key"], sub_title_cur)
            if ehb_opts and 0 < extra_hb_idx < len(ehb_opts):
                ehb = ehb_opts[extra_hb_idx]
                ehb_lbl = ehb["label_en"] if CURRENT_LANG == "en" else ehb["label_ru"]
                ehb_nt = ehb["note_en"] if CURRENT_LANG == "en" else ehb["note_ru"]
                combo_str = f"{combo_str} + {ehb_lbl}"
                why_txt = f"{combo_str}  •  {wax_txt}, {pot}★"
                if stat_lo is not None and (ehb["mult_lo"] > 1.0 or ehb["mult_hi"] > 1.0 or ehb["add_hi"] > 0.0):
                    new_lo = max(stat_lo * ehb["mult_lo"], stat_lo + ehb["add_lo"])
                    new_hi = max(stat_hi * ehb["mult_hi"], stat_hi + ehb["add_hi"])
                    # Мягкое округление для аккуратного отображения диапазона
                    if new_hi >= 10:
                        new_lo, new_hi = round(new_lo), round(new_hi)
                    else:
                        new_lo, new_hi = round(new_lo * 4) / 4.0, round(new_hi * 4) / 4.0
                    if new_hi > stat_hi or new_lo > stat_lo:
                        base_before_ehb = stat_price_str
                        stat_lo, stat_hi = new_lo, max(new_lo, new_hi)
                        stat_price_str = (f"~{fmt_signs(stat_lo, stat_hi)}" if waxed_est else fmt_signs(stat_lo, stat_hi))
                        extra_hb_note = ehb_nt or (f"2nd HB adjusted ({base_before_ehb} → {stat_price_str})" if CURRENT_LANG == "en" else f"С учётом 2-го HB ({base_before_ehb} → {stat_price_str})")
                    else:
                        extra_hb_note = ehb_nt
                elif ehb_nt:
                    extra_hb_note = ehb_nt
            elif extra_hb_detected:
                extra_hb_note = (
                    f"Extra HB: {', '.join(extra_hb_detected)}" if CURRENT_LANG == "en"
                    else f"Доп. HB: {', '.join(extra_hb_detected)}"
                )
            if wax_mode == "partial" and stat_lo is not None and stat_lo >= 3.0:
                stat_price_str = f"{stat_price_str} ↑"
            stat_color_key = price_color_key(stat_lo, stat_hi)

    # Расчёт вероятностного EV для Caustic / частичного вощения (НИКОГДА не рисуем EV для невозможного ролла!)
    wax_ev = estimate_wax_ev(
        item, pot, wax_slots, unw_lo, unw_hi, stat_lo, stat_hi, turp_lo, turp_hi,
        missing_req=missing_req, sub_idx=sub_idx, row_idx=row_idx, col_idx=col_idx,
    ) if (wax_mode == "partial" and not wax_impossible) else None

    stat_mid = ((stat_lo + stat_hi) / 2.0) if stat_lo is not None else -1.0
    turp_mid = ((turp_lo + turp_hi) / 2.0) if (turp_lo is not None and turp_hi > 0) else -1.0
    ev_mid = ((wax_ev["ev_lo"] + wax_ev["ev_hi"]) / 2.0) if wax_ev else -1.0
    turp_better = (not wax_impossible) and (turp_mid > 0.0) and (stat_lo is None or turp_mid > stat_mid + 0.05) and (turp_mid > ev_mid)

    turp_title = tr("turp_better", pot=pot) if turp_better else tr("turp_sub", pot=pot)
    turp_color_key = "GREEN" if turp_better else "MUTED"

    extra_parts = []
    if locals().get("extra_hb_note"):
        extra_parts.append(extra_hb_note)
    if waxed_live_note:
        extra_parts.append(waxed_live_note)
    if turp_formula:
        extra_parts.append(turp_formula)
    if wax_impossible:
        extra_parts.append(
            "Add more waxes or pick an achievable stat below (marked without ⛔)."
            if CURRENT_LANG == "en"
            else "Добавьте больше восков или выберите достижимый стат ниже (без значка ⛔)."
        )
    elif wax_feas and wax_feas.get("level") == "note":
        extra_parts.append(wax_feas["note_en"] if CURRENT_LANG == "en" else wax_feas["note_ru"])
    if wax_mode == "partial" and not wax_impossible:
        rem = (5 - waxes_count) if waxes_count else "1–4"
        extra_parts.append(
            f"Open wax slots: {rem} (overpay upside ↑)" if CURRENT_LANG == "en"
            else f"Осталось восков: {rem} (аукцион ↑)"
        )
    if wax_deltas and not below_min and not missing_req:
        wr_note = _wax_roll_rarity_note(item["key"], wax_deltas)
        if wr_note:
            extra_parts.append(wr_note)
    if missing_req:
        extra_parts.append(
            f"Enable the checkbox below if it has {req_rule[2]}." if CURRENT_LANG == "en"
            else f"Включите галочку ниже, если есть {req_rule[2]}."
        )
    if below_min:
        extra_parts.append(
            "Below listed stat tier — change dropdowns below to inspect higher tiers." if CURRENT_LANG == "en"
            else "Ниже минимального порога в таблице — выберите стат ниже для просмотра."
        )
    extra_txt = "  •  ".join(extra_parts) if extra_parts else ("Rolled stat valuation." if CURRENT_LANG == "en" else "Оценка по статам.")

    if wax_ev and ev_mid >= max(stat_mid, turp_mid):
        best_lo, best_hi = wax_ev["ev_lo"], wax_ev["ev_hi"]
        trade_disp = wax_ev["ev_str"]
        best_color = "PURPLE"
        if wax_ev.get("caustics", 0) > 0:
            label = f"{pot}★ ({wax_ev['caustics']}/{wax_ev['used']} Caustic)"
            recent_price = f"{trade_disp} (Caustic)"
            mini_price = f"{_short_range(best_lo, best_hi)} (Caustic)"
        else:
            label = f"{pot}★ ({wax_ev['used']}/5 Wax)"
            recent_price = f"{trade_disp} ({wax_ev['used']}/5)"
            mini_price = f"{_short_range(best_lo, best_hi)} ({wax_ev['used']}/5)"
    elif turp_better:
        best_lo, best_hi = turp_lo, turp_hi
        trade_disp = fmt_signs(turp_lo, turp_hi)
        best_color = "GREEN"
        label = f"{pot}★ (Turp)"
        recent_price = f"{trade_disp} (Turp)"
        s_short = _short_range(stat_lo, stat_hi) if stat_lo is not None else "—"
        t_short = _short_range(turp_lo, turp_hi)
        mini_price = f"{s_short} | Turp {t_short}"
    else:
        best_lo, best_hi = stat_lo, stat_hi
        trade_disp = stat_price_str
        best_color = stat_color_key
        label = f"{combo_str[:22]} ({pot}★)"
        recent_price = stat_price_str
        mini_price = stat_price_str

    return {
        "stat_title": (("IF 5/5 WAXED" if CURRENT_LANG == "en" else "ЕСЛИ 5/5 ВОСКОВ") if (wax_ev and wax_ev.get("is_open_slots")) else tr("stats_title")) + (" • LIVE" if waxed_live else (" • EST." if (waxed_est and CURRENT_LANG == "en") else (" • ОРИЕНТИР" if waxed_est else ""))),
        "stat_sub": waxed_live_sub,
        "stat_price_str": stat_price_str, "stat_lo": stat_lo, "stat_hi": stat_hi, "stat_color_key": stat_color_key,
        "show_turp": True, "turp_title": turp_title, "turp_price_str": turp_price_str, "turp_sub": turp_sub,
        "turp_lo": turp_lo, "turp_hi": turp_hi, "turp_color_key": turp_color_key, "turp_better": turp_better,
        "wax_ev": wax_ev,
        "unw_lo": unw_lo, "unw_hi": unw_hi, "is_impossible": wax_impossible,
        "price_str": recent_price, "lo": best_lo, "hi": best_hi, "color_key": best_color,
        "mini_price": mini_price, "trade_disp": trade_disp,
        "why": why_txt, "extra": extra_txt, "label": label,
    }


# ───────────── Улучшенный подсчёт звёзд Potential (0..5★) — Roblox + Discord (светлый и тёмный фон!) ─────────────
def _count_stars_in_crop(crop_rgb):
    """
    Надёжный детектор 5 звёзд Potential:
      - работает на светлых карточках Roblox, синих BSSTRADES и тёмном Discord;
      - комбинирует абсолютный контраст яркости + золотой цвет звёзд;
      - отсекает рамки карточки и правый скроллбар по разрывам и высоте кластеров (не превращает 5★ в 3★!).
    """
    crop = crop_rgb.convert("RGB")
    cw, ch = crop.size
    if cw < 16 or ch < 5:
        return None
    px = crop.load()

    # Определяем медианный цвет фона по верхней и нижней кромкам
    br_l, bg_l, bb_l, blum_l = [], [], [], []
    for x in range(cw):
        for y in (0, ch - 1):
            r, g, b = px[x, y]
            br_l.append(r); bg_l.append(g); bb_l.append(b)
            blum_l.append(0.299 * r + 0.587 * g + 0.114 * b)
    br_l.sort(); bg_l.sort(); bb_l.sort(); blum_l.sort()
    mid_i = len(blum_l) // 2
    bg_r, bg_g, bg_b = br_l[mid_i], bg_l[mid_i], bb_l[mid_i]
    bg_lum = blum_l[mid_i]

    def _pix_fg_score(r, g, b):
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        gold = max(0.0, min(r - b, g - b) * 0.9) if (r > 130 and g > 105 and r >= g - 25) else 0.0
        # На светлых карточках Roblox звёзды всегда ТЕМНЕЕ фона — игнорируем белые рамки справа (lum > bg_lum + 15)
        if bg_lum >= 120.0:
            dark_diff = max(0.0, bg_lum - lum)
            return max(dark_diff, gold)
        # На тёмных карточках (Discord / bsstrades) звёзды СВЕТЛЕЕ / золотистее фона
        bright_diff = max(0.0, lum - bg_lum)
        col_diff = (abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b)) / 3.0
        return max(bright_diff, col_diff, gold)

    # Строим 1D-профиль активности по колонкам X (отсекая сплошные вертикальные рамки на всю высоту кропа)
    fg_thr = 22.0
    wall_thr = max(ch - 2, int(ch * 0.85))
    col_hits = []
    col_ymin = []
    col_ymax = []
    for x in range(cw):
        hits = 0
        y0, y1 = ch, -1
        for y in range(ch):
            r, g, b = px[x, y]
            if _pix_fg_score(r, g, b) >= fg_thr:
                hits += 1
                if y < y0:
                    y0 = y
                if y > y1:
                    y1 = y
        if hits >= wall_thr:
            hits = 0
            y0, y1 = ch, -1
        col_hits.append(hits)
        col_ymin.append(y0)
        col_ymax.append(y1)

    # Находим горизонтальные кластеры (отдельные звёзды)
    blobs = []
    in_b = False
    b_start = 0
    for x, h in enumerate(col_hits):
        active = h >= 2
        if active and not in_b:
            in_b = True
            b_start = x
        elif not active and in_b:
            in_b = False
            blobs.append((b_start, x))
    if in_b:
        blobs.append((b_start, cw))

    # Фильтруем явный мусор (двоеточие ':' в начале перед пробелом — независимо от масштаба!)
    clean_blobs = []
    for bi, (x0, x1) in enumerate(blobs):
        bw = x1 - x0
        if bw < 2:
            continue
        # Двоеточие ':' перед первой звездой: узкий кластер слева перед заметным зазором
        if not clean_blobs and bi + 1 < len(blobs):
            nxt_x0 = blobs[bi + 1][0]
            if x0 <= max(6, int(ch * 0.45)) and bw <= max(4, int(ch * 0.40)) and (nxt_x0 - x1) >= max(2, int(ch * 0.16)):
                continue
        if not clean_blobs and x0 <= 4 and bw <= max(3, int(ch * 0.25)):
            continue
        # Останавливаемся, если до следующего кластера большой пустой разрыв (> 0.95 высоты строки — дальше граница карточки!)
        if clean_blobs:
            prev_x0, prev_x1 = clean_blobs[-1]
            if (prev_x1 - prev_x0) >= int(ch * 3.0):
                break
            gap = x0 - prev_x1
            if gap > max(8, int(ch * 0.95)):
                break
        clean_blobs.append((x0, x1))
        if (x1 - x0) >= int(ch * 3.0) or len(clean_blobs) >= 5:
            break

    if not clean_blobs:
        return None

    # Определяем 5 слотов звёзд:
    # 1) Если нашлось ровно 5 отдельных кластеров с разумной шириной — используем точные границы каждого!
    slots = None
    if len(clean_blobs) == 5:
        widths = [x1 - x0 for x0, x1 in clean_blobs]
        if min(widths) >= max(3, int(max(widths) * 0.45)):
            slots = clean_blobs

    if slots is None:
        lx = clean_blobs[0][0]
        rx = clean_blobs[-1][1]
        span = rx - lx
        # Ограничиваем span сверху, если вдруг правая граница зацепила лишний хвост (> 7.2 высоты строки)
        max_sane_span = int(ch * 7.2)
        if span > max_sane_span:
            rx = lx + max_sane_span
            span = rx - lx
        if span < 12:
            return None
        slots = [
            (lx + int(i * span / 5.0), lx + int((i + 1) * span / 5.0))
            for i in range(5)
        ]

    # Вертикальные границы ряда звёзд
    all_y0 = [col_ymin[x] for ax, bx in slots for x in range(ax, min(cw, bx)) if col_ymax[x] >= col_ymin[x]]
    all_y1 = [col_ymax[x] for ax, bx in slots for x in range(ax, min(cw, bx)) if col_ymax[x] >= col_ymin[x]]
    ty = min(all_y0) if all_y0 else 0
    by = (max(all_y1) + 1) if all_y1 else ch
    sh = max(3, by - ty)
    # Строго центральное ядро звезды (34%..66% X, 36%..66% Y):
    # у пустой звезды с толстой чёрной обводкой (bsstrades) в самом центре светлая дырка (~10-45),
    # у заполненной звезды центр сплошной тёмный/золотой (~120-185)!
    cy1 = ty + int(sh * 0.36)
    cy2 = max(cy1 + 1, by - int(sh * 0.34))

    scores = []
    for ax, bx in slots:
        sw = max(2, bx - ax)
        cx1 = ax + int(sw * 0.34)
        cx2 = max(cx1 + 1, bx - int(sw * 0.34))
        vals = []
        for x in range(max(0, cx1), min(cw, cx2)):
            for y in range(max(0, cy1), min(ch, cy2)):
                r, g, b = px[x, y]
                vals.append(_pix_fg_score(r, g, b))
        if not vals:
            scores.append(0.0)
        else:
            scores.append(sum(vals) / len(vals))

    max_s = max(scores)
    if max_s < 32.0:
        return 0
    # Порог по среднему центра: полая звезда ~5-50, заполненная ~105-185
    thr = max(36.0, max_s * 0.56)
    filled = 0
    for sc in scores:
        if sc >= thr:
            filled += 1
        elif filled > 0:
            break
    return filled


def _line_has_yellow_pil(img, bbox):
    """Проверяет, написана ли строка OCR жёлтым/золотым цветом (Hive Bonus на BSSTRADES / Roblox)."""
    try:
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        x1 = max(0, int(min(xs)))
        x2 = min(img.width, int(max(xs)))
        y1 = max(0, int(min(ys)))
        y2 = min(img.height, int(max(ys)))
        if x2 - x1 < 6 or y2 - y1 < 4:
            return False
        px = img.load()
        step_x = max(1, (x2 - x1) // 45)
        step_y = max(1, (y2 - y1) // 14)
        tot = ycnt = 0
        for x in range(x1, x2, step_x):
            for y in range(y1, y2, step_y):
                r, g, b = px[x, y][:3]
                tot += 1
                if r > 165 and g > 135 and (r - b) > 48 and (g - b) > 30:
                    ycnt += 1
        return ycnt >= max(4, int(tot * 0.035))
    except Exception:
        return False


def _prep_pil_for_ocr(img):
    """Проход 1: чистое 2× увеличение без порчи жёлтых букв с чёрной обводкой."""
    from PIL import Image
    scale = 2 if (img.width <= 950 and img.height <= 950) else 1
    out = img.resize((img.width * scale, img.height * scale), Image.Resampling.BICUBIC) if scale > 1 else img.copy()
    return out, scale


def _crop_for_color_mask_pil(img):
    """Для полноэкранных скринов (PrintScreen / Ctrl+V) берём левую панель Roblox, где открыта карточка."""
    w, h = img.size
    if w < 30 or h < 20:
        return None
    if w * h > 650_000 and w >= 850:
        cw = min(w, max(520, int(w * 0.36)))
        return img.crop((0, 0, cw, h))
    return img


def _make_yellow_mask_pil(img):
    """
    Проход 2: строит высококонтрастную маску ТОЛЬКО жёлтого/золотого текста
    (чёрные сглаженные буквы на чисто белом фоне). Возвращает PIL.Image или None.
    """
    from PIL import Image
    sub = _crop_for_color_mask_pil(img)
    if sub is None:
        return None
    w, h = sub.size
    src_px = sub.convert("RGB").load()
    mask = Image.new("L", (w, h), 255)
    m_px = mask.load()
    ycnt = 0
    for y in range(h):
        for x in range(w):
            r, g, b = src_px[x, y]
            if r > 142 and g > 112 and r >= (g - 26):
                ys = min(r - b, g - b)
                if ys >= 30:
                    v = max(0, 255 - int((ys - 22) * 3.8))
                    m_px[x, y] = v
                    if ys >= 42:
                        ycnt += 1
    if ycnt < 22:
        return None
    scale = 2 if (w <= 950 and h <= 1150) else 1
    if scale > 1:
        mask = mask.resize((w * scale, h * scale), Image.Resampling.BICUBIC)
    return mask.convert("RGB")


def _make_green_mask_pil(img):
    """
    Проход 3: строит высококонтрастную маску ТОЛЬКО зелёного текста Roblox
    (базовые статы и способности вроде +Ability: Focus, +15% Super-Crit Chance, +10% MD),
    которые на сером фоне карточки имеют почти одинаковую яркость с фоном.
    """
    from PIL import Image
    sub = _crop_for_color_mask_pil(img)
    if sub is None:
        return None
    w, h = sub.size
    src_px = sub.convert("RGB").load()
    mask = Image.new("L", (w, h), 255)
    m_px = mask.load()
    gcnt = 0
    for y in range(h):
        for x in range(w):
            r, g, b = src_px[x, y]
            if g > 110:
                gs = min(g - r, g - b)
                if gs >= 14:
                    v = max(0, 255 - int((gs - 10) * 6.5))
                    m_px[x, y] = v
                    if gs >= 20:
                        gcnt += 1
    if gcnt < 28:
        return None
    scale = 2 if (w <= 950 and h <= 1150) else 1
    if scale > 1:
        mask = mask.resize((w * scale, h * scale), Image.Resampling.BICUBIC)
    return mask.convert("RGB")


def _merge_ocr_pass_lines(pass1_lines, pass2_yellow_lines, pass3_green_lines=None):
    """Объединяет строки Прохода 1, Прохода 2 (жёлтые [HB]) и Прохода 3 (зелёные статы/способности) без дублей."""
    out = list(pass1_lines)
    p1_compacts = [norm_compact(ln[6:] if ln.startswith("__HB__") else ln) for ln in out]

    def _has_digit(s):
        return bool(re.search(r"\d", s))

    def _better_line(new_raw, old_raw):
        old_clean = old_raw[6:] if old_raw.startswith("__HB__") else old_raw
        # Если в цветной маске нашлась цифра (напр. "6+% Bee Ability Pollen"), а в pass1 её нет — всегда берём её!
        if _has_digit(new_raw) and not _has_digit(old_clean):
            return True
        if len(norm_compact(new_raw)) > len(norm_compact(old_clean)) + 2:
            return True
        return False

    for yln in (pass2_yellow_lines or []):
        raw = yln[6:].strip() if yln.startswith("__HB__") else yln.strip()
        if len(raw) < 2:
            continue
        yc = norm_compact(raw)
        if not yc:
            continue
        matched_idx = None
        for idx, pc in enumerate(p1_compacts):
            if not pc:
                continue
            if yc == pc or (len(yc) >= 5 and yc in pc) or (len(pc) >= 5 and pc in yc):
                matched_idx = idx
                break
        if matched_idx is not None:
            if _better_line(raw, out[matched_idx]):
                out[matched_idx] = "__HB__" + raw
                p1_compacts[matched_idx] = yc
            elif not out[matched_idx].startswith("__HB__"):
                out[matched_idx] = "__HB__" + out[matched_idx]
        else:
            out.append("__HB__" + raw)
            p1_compacts.append(yc)

    for gln in (pass3_green_lines or []):
        raw = gln.strip()
        if len(raw) < 3:
            continue
        gc = norm_compact(raw)
        if not gc:
            continue
        matched_idx = None
        for idx, pc in enumerate(p1_compacts):
            if not pc:
                continue
            if gc == pc or (len(gc) >= 5 and gc in pc) or (len(pc) >= 5 and pc in gc):
                matched_idx = idx
                break
        if matched_idx is not None:
            if (not out[matched_idx].startswith("__HB__")) and _better_line(raw, out[matched_idx]):
                out[matched_idx] = raw
                p1_compacts[matched_idx] = gc
        else:
            out.append(raw)
            p1_compacts.append(gc)

    return out


def detect_icon_color_pil(img):
    """Определяет доминирующий цвет иконки биквипа в верхней части карточки (для BSSTRADES без названия)."""
    try:
        w, h = img.size
        if w < 50 or h < 50:
            return None
        crop = img.crop((int(w * 0.06), int(h * 0.03), int(w * 0.94), int(h * 0.36))).convert("RGB")
        cw, ch = crop.size
        px = crop.load()
        sx, sy = max(1, cw // 90), max(1, ch // 45)
        buckets = {"yellow": 0, "green": 0, "brown": 0, "orange": 0, "red": 0, "pink": 0, "blue": 0}
        sat_total = 0
        for x in range(0, cw, sx):
            for y in range(0, ch, sy):
                r, g, b = px[x, y]
                mx, mn = max(r, g, b), min(r, g, b)
                d = mx - mn
                if mx < 48 or d < 28:
                    continue
                sat = d / float(mx)
                if sat < 0.22:
                    continue
                # Игнорируем стандартный светло-синий фон карточек BSSTRADES (r~85..155, g~145..205, b~200..250)
                if b > g > r and 75 <= r <= 165 and 135 <= g <= 215 and b >= 190 and sat < 0.52:
                    continue
                if d == 0:
                    hue = 0.0
                elif mx == r:
                    hue = (60.0 * ((g - b) / d)) % 360.0
                elif mx == g:
                    hue = 60.0 * ((b - r) / d + 2.0)
                else:
                    hue = 60.0 * ((r - g) / d + 4.0)

                sat_total += 1
                if 38 <= hue < 72:
                    buckets["yellow"] += 1
                elif 72 <= hue < 168:
                    buckets["green"] += 1
                elif 14 <= hue < 38:
                    if mx < 185:
                        buckets["brown"] += 1
                    else:
                        buckets["orange"] += 1
                elif hue < 14 or hue >= 342:
                    buckets["red"] += 1
                elif 285 <= hue < 342:
                    buckets["pink"] += 1
                elif 175 <= hue < 255 and sat >= 0.45:
                    buckets["blue"] += 1

        if sat_total < 14:
            return "silver"
        best_c, best_n = max(buckets.items(), key=lambda kv: kv[1])
        return best_c if best_n >= max(10, int(sat_total * 0.28)) else "silver"
    except Exception:
        return None


def _classify_wax_pixel(r, g, b):
    """Классифицирует пиксель воска по реальным цветам спрайтов BSS:
    Hard = красно-оранжевый (hue < 34 или >= 340),
    Caustic = кислотно-зелёный (hue 80..165),
    Yellow (Soft / Swirled) = жёлтый / бледно-кремовый (hue 34..80) — различаются по среднему hue & saturation.
    """
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if mx <= 68:
        return None, 0.0, 0.0
    sat = (d / float(mx)) if mx > 0 else 0.0
    # Мягкий допуск для бледно-жёлтого Soft Wax после сжатия в Discord
    soft_pale = (r >= 130 and g >= 122 and (r - b) >= 16 and (g - b) >= 14 and sat >= 0.13)
    if (d <= 26 or sat <= 0.20) and not soft_pale:
        return None, 0.0, 0.0
    if d <= 0:
        return None, 0.0, 0.0
    if mx == r:
        hue = (60.0 * ((g - b) / float(d))) % 360.0
    elif mx == g:
        hue = 60.0 * ((b - r) / float(d) + 2.0)
    else:
        hue = 60.0 * ((r - g) / float(d) + 4.0)
    if hue < 34.0 or hue >= 340.0:
        return "hard", hue, sat
    if 80.0 <= hue <= 165.0:
        return "caustic", hue, sat
    if 34.0 <= hue < 80.0:
        return "yellow", hue, sat
    return None, hue, sat


def count_waxes_from_pil(img, wax_bbox):
    """
    Определяет количество и точные типы восков (Hard / Soft / Swirled / Caustic)
    в полосе под надписью 'Waxes Used'.
    Использует только верхние 62% и левые 78% каждого слота, чтобы зелёная галочка ✓
    и красный крестик ✗ в правом нижнем углу никогда не искажали тип воска.
    """
    try:
        xs = [p[0] for p in wax_bbox]
        ys = [p[1] for p in wax_bbox]
        x1, x2, y1, y2 = int(min(xs)), int(max(xs)), int(min(ys)), int(max(ys))
        h_word = max(8, y2 - y1)
        w_word = max(50, x2 - x1)
        if img.width <= 560:
            bx1 = 0
            bx2 = img.width
        else:
            bx1 = max(0, x1 - int(h_word * 1.2))
            bx2 = min(img.width, max(x1 + int(w_word * 4.2), x1 + int(h_word * 26)))
        by1 = min(img.height, y2 + 2)
        by2 = min(img.height, y2 + int(h_word * 4.5))
        if bx2 - bx1 < 40 or by2 - by1 < 10:
            return None
        crop = img.crop((bx1, by1, bx2, by2)).convert("RGB")
        cw, ch = crop.size
        px = crop.load()

        # 1. Находим вертикальный диапазон первого ряда иконок восков (отсекаем кнопки Unequip/Discard ниже)
        wy_top, wy_bot, gap_y = None, None, 0
        for y in range(0, ch, 2):
            row_hits = 0
            for x in range(0, cw, 2):
                wt, _, _ = _classify_wax_pixel(*px[x, y])
                if wt:
                    row_hits += 1
            if row_hits >= 4:
                if wy_top is None:
                    wy_top = y
                wy_bot = y + 1
                gap_y = 0
            elif wy_top is not None:
                gap_y += 1
                if gap_y >= 3:
                    break
        if wy_top is None or wy_bot is None or (wy_bot - wy_top) < 8:
            return {"count": 0, "types": []}

        # 2. В верхних 56% полосы иконок нет ни галочек ✓, ни крестиков ✗ — чистая сегментация по X!
        sh = wy_bot - wy_top
        cy1 = wy_top
        cy2 = min(ch, max(wy_top + 4, wy_top + int(sh * 0.56)))

        spans = []
        in_span, sx1, gap_x = False, 0, 0
        for x in range(0, cw, 2):
            hits = 0
            for y in range(cy1, cy2, 2):
                wt, _, _ = _classify_wax_pixel(*px[x, y])
                if wt:
                    hits += 1
            if hits >= 2:
                if not in_span:
                    in_span = True
                    sx1 = x
                gap_x = 0
            elif in_span:
                gap_x += 1
                if gap_x >= 2:
                    sx2 = max(sx1 + 2, x - gap_x * 2 + 2)
                    if (sx2 - sx1) >= max(6, int(sh * 0.35)):
                        spans.append((sx1, sx2))
                    in_span = False
                    gap_x = 0
        if in_span:
            sx2 = cw
            if (sx2 - sx1) >= max(6, int(sh * 0.35)):
                spans.append((sx1, sx2))

        # Разбиваем слипшиеся слоты (если два воска соприкоснулись)
        slots = []
        for s1, s2 in spans:
            sw = s2 - s1
            if sw > sh * 1.48:
                n_sub = max(2, min(5 - len(slots), int(round(sw / float(sh)))))
                step = sw / float(n_sub)
                for k in range(n_sub):
                    slots.append((int(s1 + k * step), int(s1 + (k + 1) * step)))
            else:
                slots.append((s1, s2))
        slots = slots[:5]

        # 3. Классифицируем каждый слот по его центральной-верхней области (исключая правый нижний угол ✓/✗ и хвостик галочки соседа)
        wax_types = []
        for s1, s2 in slots:
            sw = max(4, s2 - s1)
            lx1 = max(0, s1 + int(sw * 0.14))
            lx2 = min(cw, max(lx1 + 3, s1 + int(sw * 0.74)))
            hard = caustic = yellow = 0
            h_sum = s_sum = 0.0
            for y in range(cy1, cy2):
                for x in range(lx1, lx2):
                    wt, hue, sat = _classify_wax_pixel(*px[x, y])
                    if wt == "hard":
                        hard += 1
                    elif wt == "caustic":
                        caustic += 1
                    elif wt == "yellow":
                        yellow += 1
                        h_sum += hue
                        s_sum += sat
            if hard + caustic + yellow < 4:
                continue
            if hard >= caustic and hard >= yellow:
                wax_types.append("hard")
            elif caustic >= hard and caustic >= yellow:
                wax_types.append("caustic")
            else:
                avg_h = h_sum / float(max(1, yellow))
                avg_s = s_sum / float(max(1, yellow))
                is_swirled = (avg_h >= 54.5) or (avg_s >= 0.40 and avg_h >= 51.5)
                wax_types.append("swirled" if is_swirled else "soft")
        return {"count": len(wax_types), "types": wax_types}
    except Exception:
        return None


def count_stars_from_pil(img, pot_bbox):
    try:
        xs = [p[0] for p in pot_bbox]
        ys = [p[1] for p in pot_bbox]
        x1, x2, y1, y2 = int(min(xs)), int(max(xs)), int(min(ys)), int(max(ys))
        w_word = max(20, x2 - x1)
        h_word = max(8, y2 - y1)

        # 1. Широкая полоса справа от "Potential:" (2.15× ширины слова — гарантированно вмещает все 5 звёзд!)
        rx1 = x2 + 1
        rx2 = min(img.width, x2 + 2 + int(w_word * 2.15))
        ry1 = max(0, y1 - max(3, int(h_word * 0.25)))
        ry2 = min(img.height, y2 + max(3, int(h_word * 0.25)))
        if rx2 - rx1 >= 18 and ry2 - ry1 >= 5:
            res = _count_stars_in_crop(img.crop((rx1, ry1, rx2, ry2)))
            if res is not None:
                return res

        # 1b. Тёмные/веб-карточки с выравниванием звёзд по правому краю (Potential: слева, ★★★★ справа)
        if rx2 < img.width and img.width <= 680:
            fx1 = max(rx1, rx2 - 14)
            fx2 = img.width
            if fx2 - fx1 >= 18 and ry2 - ry1 >= 5:
                res = _count_stars_in_crop(img.crop((fx1, ry1, fx2, ry2)))
                if res is not None:
                    return res

        # 2. Если справа пусто — пробуем СНИЗУ под "Potential:" (карточки Discord!)
        bx1 = max(0, x1 - 4)
        bx2 = min(img.width, x1 + int(w_word * 2.05))
        by1 = min(img.height, y2 + 1)
        by2 = min(img.height, y2 + int(h_word * 1.9) + 5)
        if bx2 - bx1 >= 18 and by2 - by1 >= 5:
            return _count_stars_in_crop(img.crop((bx1, by1, bx2, by2)))
    except Exception:
        pass
    return None


# ───────────── Win32 хелперы и глобальные горячие клавиши ─────────────
class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint),
        ("wParam", ctypes.c_size_t), ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint), ("pt", POINT),
    ]


def get_cursor_pos():
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def get_active_window_title():
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value
    except Exception:
        return ""


def find_roblox_rect():
    found = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    u32 = ctypes.windll.user32

    def cb(hwnd, _lp):
        if not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd):
            return True
        ln = u32.GetWindowTextLengthW(hwnd)
        if ln <= 0:
            return True
        buf = ctypes.create_unicode_buffer(ln + 1)
        u32.GetWindowTextW(hwnd, buf, ln + 1)
        if "roblox" in buf.value.lower():
            rc = RECT()
            if u32.GetWindowRect(hwnd, ctypes.byref(rc)):
                w, h = rc.right - rc.left, rc.bottom - rc.top
                if w > 300 and h > 300:
                    found.append((rc.left, rc.top, w, h))
                    return False
        return True

    u32.EnumWindows(EnumWindowsProc(cb), 0)
    return found[0] if found else None


def get_virtual_screen_rect():
    u32 = ctypes.windll.user32
    return (
        u32.GetSystemMetrics(76), u32.GetSystemMetrics(77),
        u32.GetSystemMetrics(78), u32.GetSystemMetrics(79),
    )


def calc_mask_in_region(rx, ry, rw, rh, app_rect):
    if not app_rect:
        return (0, 0, 0, 0)
    ax, ay, aw, ah = app_rect
    x1, y1, x2, y2 = max(rx, ax), max(ry, ay), min(rx + rw, ax + aw), min(ry + rh, ay + ah)
    return (x1 - rx, y1 - ry, x2 - x1, y2 - y1) if (x2 > x1 and y2 > y1) else (0, 0, 0, 0)


# ───────────── Встроенный Windows OCR (справа и снизу от Potential для Roblox + Discord) ─────────────
PS_OCR_COMMON = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
Function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
Function CountStarsBox($bmp, $x1, $y1, $x2, $y2) {
    $cw = $x2 - $x1; $ch = $y2 - $y1
    if ($cw -lt 16 -or $ch -lt 5) { return -1 }
    $brL = New-Object System.Collections.Generic.List[double]
    $bgL = New-Object System.Collections.Generic.List[double]
    $bbL = New-Object System.Collections.Generic.List[double]
    $blL = New-Object System.Collections.Generic.List[double]
    $ey2 = $y2 - 1
    for ($px = $x1; $px -lt $x2; $px++) {
        foreach ($ey in @($y1, $ey2)) {
            $c = $bmp.GetPixel($px, $ey)
            $brL.Add([double]$c.R); $bgL.Add([double]$c.G); $bbL.Add([double]$c.B)
            $blL.Add(0.299 * $c.R + 0.587 * $c.G + 0.114 * $c.B)
        }
    }
    $brL.Sort(); $bgL.Sort(); $bbL.Sort(); $blL.Sort()
    $mi = [int]($blL.Count / 2)
    $bgR = $brL[$mi]; $bgG = $bgL[$mi]; $bgB = $bbL[$mi]; $bgLum = $blL[$mi]

    $colHits = New-Object int[] $cw
    $colY0 = New-Object int[] $cw
    $colY1 = New-Object int[] $cw
    $wallThr = [Math]::Max($ch - 2, [int]($ch * 0.85))
    for ($ix = 0; $ix -lt $cw; $ix++) {
        $px = $x1 + $ix
        $hits = 0; $ym0 = $ch; $ym1 = -1
        for ($iy = 0; $iy -lt $ch; $iy++) {
            $c = $bmp.GetPixel($px, $y1 + $iy)
            $r = [double]$c.R; $g = [double]$c.G; $b = [double]$c.B
            $lum = 0.299 * $r + 0.587 * $g + 0.114 * $b
            if ($bgLum -ge 120.0) {
                $sc = [Math]::Max(0.0, $bgLum - $lum)
            } else {
                $sc = [Math]::Max([Math]::Max(0.0, $lum - $bgLum), ([Math]::Abs($r - $bgR) + [Math]::Abs($g - $bgG) + [Math]::Abs($b - $bgB)) / 3.0)
            }
            if ($r -gt 130 -and $g -gt 105 -and $r -ge ($g - 25)) {
                $gd = [Math]::Min($r - $b, $g - $b) * 0.9
                if ($gd -gt $sc) { $sc = $gd }
            }
            if ($sc -ge 22.0) {
                $hits++
                if ($iy -lt $ym0) { $ym0 = $iy }
                if ($iy -gt $ym1) { $ym1 = $iy }
            }
        }
        if ($hits -ge $wallThr) { $hits = 0; $ym0 = $ch; $ym1 = -1 }
        $colHits[$ix] = $hits; $colY0[$ix] = $ym0; $colY1[$ix] = $ym1
    }

    $blobs = New-Object System.Collections.Generic.List[object]
    $inB = $false; $bSt = 0
    for ($ix = 0; $ix -lt $cw; $ix++) {
        if ($colHits[$ix] -ge 2 -and -not $inB) { $inB = $true; $bSt = $ix }
        elseif ($colHits[$ix] -lt 2 -and $inB) { $inB = $false; $blobs.Add(@($bSt, $ix)) }
    }
    if ($inB) { $blobs.Add(@($bSt, $cw)) }

    $clean = New-Object System.Collections.Generic.List[object]
    for ($bi = 0; $bi -lt $blobs.Count; $bi++) {
        $bl = $blobs[$bi]
        $bw = $bl[1] - $bl[0]
        if ($bw -lt 2) { continue }
        # Фильтруем двоеточие ':' перед первой звездой (масштабно-независимо: и на 1x, и на 4x апскейле!)
        if ($clean.Count -eq 0 -and ($bi + 1) -lt $blobs.Count) {
            $nxt = $blobs[$bi + 1]
            if ($bl[0] -le [Math]::Max(6, [int]($ch * 0.45)) -and $bw -le [Math]::Max(4, [int]($ch * 0.40)) -and ($nxt[0] - $bl[1]) -ge [Math]::Max(2, [int]($ch * 0.16))) { continue }
        }
        if ($clean.Count -eq 0 -and $bl[0] -le 4 -and $bw -le [Math]::Max(3, [int]($ch * 0.25))) { continue }
        if ($clean.Count -gt 0) {
            $prev = $clean[$clean.Count - 1]
            if (($prev[1] - $prev[0]) -ge [int]($ch * 3.0)) { break }
            if (($bl[0] - $prev[1]) -gt [Math]::Max(8, [int]($ch * 0.95))) { break }
        }
        $clean.Add($bl)
        if (($bl[1] - $bl[0]) -ge [int]($ch * 3.0) -or $clean.Count -ge 5) { break }
    }
    if ($clean.Count -eq 0) { return -1 }

    # On dark-mode web/bot cards (gold stars on black, no hollow outline for empty stars),
    # a fractional 4.4★ shows 4 full stars + 1 narrow clipped partial star at the end -> count only full stars!
    if ($bgLum -lt 120.0 -and $clean.Count -ge 2 -and $clean.Count -le 5) {
        $maxW = 0
        foreach ($bl in $clean) { $w = $bl[1] - $bl[0]; if ($w -gt $maxW) { $maxW = $w } }
        $lastW = $clean[$clean.Count - 1][1] - $clean[$clean.Count - 1][0]
        if ($maxW -ge 6 -and $lastW -lt [int]($maxW * 0.72)) {
            $fullCnt = 0
            foreach ($bl in $clean) {
                if (($bl[1] - $bl[0]) -ge [int]($maxW * 0.72)) { $fullCnt++ }
            }
            if ($fullCnt -ge 1 -and $fullCnt -le 4) { return $fullCnt }
        }
    }
    $slots = $null
    if ($clean.Count -eq 5) {
        $minW = 9999; $maxW = 0
        foreach ($bl in $clean) {
            $w = $bl[1] - $bl[0]
            if ($w -lt $minW) { $minW = $w }
            if ($w -gt $maxW) { $maxW = $w }
        }
        if ($minW -ge [Math]::Max(3, [int]($maxW * 0.45))) { $slots = $clean }
    }
    if ($null -eq $slots) {
        $lx = $clean[0][0]; $rx = $clean[$clean.Count - 1][1]
        $span = $rx - $lx
        $maxSane = [int]($ch * 7.2)
        if ($span -gt $maxSane) { $rx = $lx + $maxSane; $span = $rx - $lx }
        if ($span -lt 12) { return -1 }
        $slots = New-Object System.Collections.Generic.List[object]
        for ($si = 0; $si -lt 5; $si++) {
            $s0 = $lx + [int]($si * $span / 5.0)
            $s1 = $lx + [int](($si + 1) * $span / 5.0)
            $slots.Add(@($s0, $s1))
        }
    }

    $ty = $ch; $by = 0
    foreach ($sl in $slots) {
        for ($ix = $sl[0]; $ix -lt [Math]::Min($cw, $sl[1]); $ix++) {
            if ($colY1[$ix] -ge $colY0[$ix]) {
                if ($colY0[$ix] -lt $ty) { $ty = $colY0[$ix] }
                if (($colY1[$ix] + 1) -gt $by) { $by = $colY1[$ix] + 1 }
            }
        }
    }
    if ($by -le $ty) { $ty = 0; $by = $ch }
    $sh = [Math]::Max(3, $by - $ty)
    # Строго центральное ядро звезды (34%..66% X, 36%..66% Y), среднее ВСЕХ пикселей ядра:
    # пустая звезда с толстой обводкой имеет светлую дырку в самом центре (~5-50), заполненная ~105-185!
    $cy1 = $ty + [int]($sh * 0.36)
    $cy2 = [Math]::Max($cy1 + 1, $by - [int]($sh * 0.34))

    $scores = New-Object double[] 5
    $maxS = 0.0
    for ($si = 0; $si -lt 5; $si++) {
        $ax = $slots[$si][0]; $bx = $slots[$si][1]
        $sw = [Math]::Max(2, $bx - $ax)
        $cx1 = $ax + [int]($sw * 0.34)
        $cx2 = [Math]::Max($cx1 + 1, $bx - [int]($sw * 0.34))
        $sum = 0.0; $cnt = 0
        for ($ix = [Math]::Max(0, $cx1); $ix -lt [Math]::Min($cw, $cx2); $ix++) {
            for ($iy = [Math]::Max(0, $cy1); $iy -lt [Math]::Min($ch, $cy2); $iy++) {
                $c = $bmp.GetPixel($x1 + $ix, $y1 + $iy)
                $r = [double]$c.R; $g = [double]$c.G; $b = [double]$c.B
                $lum = 0.299 * $r + 0.587 * $g + 0.114 * $b
                if ($bgLum -ge 120.0) {
                    $sc = [Math]::Max(0.0, $bgLum - $lum)
                } else {
                    $sc = [Math]::Max([Math]::Max(0.0, $lum - $bgLum), ([Math]::Abs($r - $bgR) + [Math]::Abs($g - $bgG) + [Math]::Abs($b - $bgB)) / 3.0)
                }
                if ($r -gt 130 -and $g -gt 105 -and $r -ge ($g - 25)) {
                    $gd = [Math]::Min($r - $b, $g - $b) * 0.9
                    if ($gd -gt $sc) { $sc = $gd }
                }
                $sum += $sc; $cnt++
            }
        }
        if ($cnt -gt 0) {
            $avg = $sum / [double]$cnt
            $scores[$si] = $avg
            if ($avg -gt $maxS) { $maxS = $avg }
        }
    }
    if ($maxS -lt 32.0) { return 0 }
    $thr = [Math]::Max(36.0, $maxS * 0.56)
    $filled = 0
    for ($si = 0; $si -lt 5; $si++) {
        if ($scores[$si] -ge $thr) { $filled++ }
        elseif ($filled -gt 0) { break }
    }
    return $filled
}
Function LineHasYellow($bmp, $x1, $y1, $x2, $y2) {
    $x1 = [Math]::Max(0, $x1); $y1 = [Math]::Max(0, $y1)
    $x2 = [Math]::Min($bmp.Width, $x2); $y2 = [Math]::Min($bmp.Height, $y2)
    if (($x2 - $x1) -lt 6 -or ($y2 - $y1) -lt 4) { return $false }
    $sx = [Math]::Max(1, [int](($x2 - $x1) / 40))
    $sy = [Math]::Max(1, [int](($y2 - $y1) / 12))
    $tot = 0; $yc = 0
    for ($px = $x1; $px -lt $x2; $px += $sx) {
        for ($py = $y1; $py -lt $y2; $py += $sy) {
            $c = $bmp.GetPixel($px, $py); $tot++
            if ($c.R -gt 165 -and $c.G -gt 135 -and ($c.R - $c.B) -gt 48 -and ($c.G - $c.B) -gt 30) { $yc++ }
        }
    }
    return ($yc -ge [Math]::Max(4, [int]($tot * 0.035)))
}
Function MakeOcrBitmap($srcBmp) {
    $sw = $srcBmp.Width; $sh = $srcBmp.Height
    $scale = 1
    if ($sw -le 260 -and $sh -le 420) { $scale = 4 }
    elseif ($sw -le 460 -and $sh -le 760) { $scale = 3 }
    elseif ($sw -le 950 -and $sh -le 1150) { $scale = 2 }
    $nw = $sw * $scale; $nh = $sh * $scale
    $dst = New-Object System.Drawing.Bitmap($nw, $nh, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $g = [System.Drawing.Graphics]::FromImage($dst)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawImage($srcBmp, 0, 0, $nw, $nh)
    $g.Dispose()
    return @($dst, $scale)
}
Function MakeColorMaskBitmap($srcBmp, $mode, $yTop = 0, $yBot = 0) {
    $sw = $srcBmp.Width; $sh = $srcBmp.Height
    if ($sw -lt 30 -or $sh -lt 20) { return $null }
    $cw = $sw
    $sy0 = 0
    $ch = $sh
    $baseMode = if ($mode.EndsWith("_hi")) { $mode.Substring(0, $mode.Length - 3) } else { $mode }
    $isHi = $mode.EndsWith("_hi")
    if ($baseMode -eq "header") {
        $ch = [Math]::Min($sh, [Math]::Max(24, [int]($sh * 0.24)))
    } else {
        if (($sw * $sh) -gt 650000 -and $sw -ge 850) {
            $cw = [Math]::Min($sw, [Math]::Max(520, [int]($sw * 0.36)))
        }
        if ($yBot -gt ($yTop + 14) -and $yTop -ge 0 -and $yBot -le $sh) {
            $sy0 = $yTop
            $ch = $yBot - $yTop
        }
    }
    $scale = 1
    $preScale = 1
    $postScale = 1
    if ($baseMode -eq "header") {
        if ($cw -le 280 -and $sh -le 450) { $postScale = 4 }
        elseif ($cw -le 480 -and $sh -le 780) { $postScale = 3 }
        elseif ($cw -le 950 -and $sh -le 1150) { $postScale = 2 }
    } elseif (($cw * $ch) -le 42000) {
        # Крошечная полоса статов (bsstrades / мелкий коллаж): апскейлим ДО маски для 1:1 чёткости яркости!
        $preScale = 3
    } else {
        # Крупная карточка Roblox/Discord: маска на 1x (мгновенно!), затем апскейл 2x если нужно
        if ($cw -le 480 -and $sh -le 780) { $postScale = 2 }
    }
    $pad = if ($baseMode -eq "header") { 8 } elseif ($preScale -gt 1) { 24 } else { 12 }
    $nw = $cw * $preScale
    $nh = $ch * $preScale
    $fw = $nw + $pad * 2
    $fh = $nh + $pad * 2
    $cropBmp = New-Object System.Drawing.Bitmap($cw, $ch, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $gc = [System.Drawing.Graphics]::FromImage($cropBmp)
    $gc.DrawImage($srcBmp, (New-Object System.Drawing.Rectangle(0, 0, $cw, $ch)), (New-Object System.Drawing.Rectangle(0, $sy0, $cw, $ch)), [System.Drawing.GraphicsUnit]::Pixel)
    $gc.Dispose()

    $work = New-Object System.Drawing.Bitmap($fw, $fh, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $gw = [System.Drawing.Graphics]::FromImage($work)
    $gw.Clear([System.Drawing.Color]::FromArgb(128, 128, 128))
    $gw.InterpolationMode = if ($isHi -and $baseMode -eq "green") { [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBilinear } else { [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic }
    if ($isHi) {
        $gw.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $ia = New-Object System.Drawing.Imaging.ImageAttributes
        $ia.SetWrapMode([System.Drawing.Drawing2D.WrapMode]::TileFlipXY)
        $gw.DrawImage($cropBmp, (New-Object System.Drawing.Rectangle($pad, $pad, $nw, $nh)), 0, 0, $cw, $ch, [System.Drawing.GraphicsUnit]::Pixel, $ia)
        $ia.Dispose()
    } else {
        $gw.DrawImage($cropBmp, $pad, $pad, $nw, $nh)
    }
    $gw.Dispose(); $cropBmp.Dispose()

    $fullRect = New-Object System.Drawing.Rectangle(0, 0, $fw, $fh)
    $bd = $work.LockBits($fullRect, [System.Drawing.Imaging.ImageLockMode]::ReadWrite, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $bytes = [Math]::Abs($bd.Stride) * $fh
    $buf = New-Object byte[] $bytes
    [System.Runtime.InteropServices.Marshal]::Copy($bd.Scan0, $buf, 0, $bytes)
    $stride = [Math]::Abs($bd.Stride)
    $hits = 0
    if ($baseMode -eq "header") {
        for ($ry = 0; $ry -lt $fh; $ry++) {
            $off = $ry * $stride
            for ($rx = 0; $rx -lt $fw; $rx++) {
                $i = $off + $rx * 3
                $b = [int]$buf[$i]; $gv = [int]$buf[$i + 1]; $r = [int]$buf[$i + 2]
                $mx = [Math]::Max($r, [Math]::Max($gv, $b))
                $mn = [Math]::Min($r, [Math]::Min($gv, $b))
                $v = 255
                if ($mn -ge 214 -and ($mx - $mn) -le 30) {
                    $v = [Math]::Max(0, 255 - [int](($mn - 208) * 6.0))
                    if ($mn -ge 228) { $hits++ }
                }
                $buf[$i] = [byte]$v; $buf[$i + 1] = [byte]$v; $buf[$i + 2] = [byte]$v
            }
        }
        $minHits = 18 * $preScale * $preScale
    } elseif ($baseMode -eq "yellow") {
        $lLo = if ($isHi) { 172.0 } else { 156.0 }
        $lHi = if ($isHi) { 208.0 } else { 198.0 }
        $lSpan = $lHi - $lLo
        for ($ry = 0; $ry -lt $fh; $ry++) {
            $off = $ry * $stride
            for ($rx = 0; $rx -lt $fw; $rx++) {
                $i = $off + $rx * 3
                $b = [int]$buf[$i]; $gv = [int]$buf[$i + 1]; $r = [int]$buf[$i + 2]
                $v = 255
                if (($r - $b) -ge 22 -and ($gv - $b) -ge 16 -and $r -ge ($gv - 25)) {
                    $lum = 0.299 * $r + 0.587 * $gv + 0.114 * $b
                    if ($lum -ge $lLo) {
                        if ($lum -ge $lHi) { $v = 0; $hits++ }
                        else { $v = [int](255.0 * (1.0 - ($lum - $lLo) / $lSpan)); if ($v -lt 160) { $hits++ } }
                    }
                }
                $buf[$i] = [byte]$v; $buf[$i + 1] = [byte]$v; $buf[$i + 2] = [byte]$v
            }
        }
        $minHits = 14 * $preScale * $preScale
    } else {
        $lLo = if ($isHi) { 164.0 } else { 156.0 }
        $lHi = if ($isHi) { 202.0 } else { 198.0 }
        $lSpan = $lHi - $lLo
        for ($ry = 0; $ry -lt $fh; $ry++) {
            $off = $ry * $stride
            for ($rx = 0; $rx -lt $fw; $rx++) {
                $i = $off + $rx * 3
                $b = [int]$buf[$i]; $gv = [int]$buf[$i + 1]; $r = [int]$buf[$i + 2]
                $v = 255
                if (($gv - $r) -ge 10 -and ($gv - $b) -ge 10) {
                    $lum = 0.299 * $r + 0.587 * $gv + 0.114 * $b
                    if ($lum -ge $lLo) {
                        if ($lum -ge $lHi) { $v = 0; $hits++ }
                        else { $v = [int](255.0 * (1.0 - ($lum - $lLo) / $lSpan)); if ($v -lt 160) { $hits++ } }
                    }
                }
                $buf[$i] = [byte]$v; $buf[$i + 1] = [byte]$v; $buf[$i + 2] = [byte]$v
            }
        }
        $minHits = 16 * $preScale * $preScale
    }
    [System.Runtime.InteropServices.Marshal]::Copy($buf, 0, $bd.Scan0, $bytes)
    $work.UnlockBits($bd)
    if ($hits -lt $minHits) { $work.Dispose(); return $null }
    if ($postScale -le 1) { return $work }
    $pw2 = $fw * $postScale; $ph2 = $fh * $postScale
    $dst = New-Object System.Drawing.Bitmap($pw2, $ph2, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
    $gd = [System.Drawing.Graphics]::FromImage($dst)
    $gd.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $gd.DrawImage($work, 0, 0, $pw2, $ph2)
    $gd.Dispose(); $work.Dispose()
    return $dst
}
Function DetectIconColor($bmp) {
    $w = $bmp.Width; $h = $bmp.Height
    if ($w -lt 50 -or $h -lt 50) { return "" }
    $x1 = [int]($w * 0.06); $x2 = [int]($w * 0.94)
    $y1 = [int]($h * 0.03); $y2 = [int]($h * 0.36)
    $sx = [Math]::Max(1, [int](($x2 - $x1) / 80))
    $sy = [Math]::Max(1, [int](($y2 - $y1) / 40))
    $b = @{ yellow=0; green=0; brown=0; orange=0; red=0; pink=0; blue=0 }
    $tot = 0
    for ($px = $x1; $px -lt $x2; $px += $sx) {
        for ($py = $y1; $py -lt $y2; $py += $sy) {
            $c = $bmp.GetPixel($px, $py)
            $r = [int]$c.R; $g = [int]$c.G; $bl = [int]$c.B
            $mx = [Math]::Max($r, [Math]::Max($g, $bl))
            $mn = [Math]::Min($r, [Math]::Min($g, $bl))
            $d = $mx - $mn
            if ($mx -lt 48 -or $d -lt 28) { continue }
            $sat = $d / [double]$mx
            if ($sat -lt 0.22) { continue }
            if ($bl -gt $g -and $g -gt $r -and $r -ge 75 -and $r -le 165 -and $g -ge 135 -and $g -le 215 -and $bl -ge 190 -and $sat -lt 0.52) { continue }
            if ($mx -eq $r) { $hue = (60.0 * (($g - $bl) / [double]$d)) % 360.0; if ($hue -lt 0) { $hue += 360.0 } }
            elseif ($mx -eq $g) { $hue = 60.0 * (($bl - $r) / [double]$d + 2.0) }
            else { $hue = 60.0 * (($r - $g) / [double]$d + 4.0) }
            $tot++
            if ($hue -ge 38 -and $hue -lt 72) { $b["yellow"]++ }
            elseif ($hue -ge 72 -and $hue -lt 168) { $b["green"]++ }
            elseif ($hue -ge 14 -and $hue -lt 38) { if ($mx -lt 185) { $b["brown"]++ } else { $b["orange"]++ } }
            elseif ($hue -lt 14 -or $hue -ge 342) { $b["red"]++ }
            elseif ($hue -ge 285 -and $hue -lt 342) { $b["pink"]++ }
            elseif ($hue -ge 175 -and $hue -lt 255 -and $sat -ge 0.45) { $b["blue"]++ }
        }
    }
    if ($tot -lt 14) { return "silver" }
    $bestK = "silver"; $bestV = 0
    foreach ($k in $b.Keys) { if ($b[$k] -gt $bestV) { $bestV = $b[$k]; $bestK = $k } }
    if ($bestV -ge [Math]::Max(10, [int]($tot * 0.28))) { return $bestK }
    return "silver"
}
Function CountWaxesBox($bmp, $wx1, $wy1, $wx2, $wy2, $maxY = 0) {
    $hw = [Math]::Max(8, $wy2 - $wy1)
    $ww = [Math]::Max(50, $wx2 - $wx1)
    if ($bmp.Width -le 560) {
        $bx1 = 0
        $bx2 = $bmp.Width
    } else {
        $bx1 = [Math]::Max(0, $wx1 - [int]($hw * 1.2))
        $bx2 = [Math]::Min($bmp.Width, [Math]::Max($wx1 + [int]($ww * 4.2), $wx1 + [int]($hw * 26)))
    }
    $by1 = [Math]::Min($bmp.Height, $wy2 + 2)
    $by2 = [Math]::Min($bmp.Height, $wy2 + [int]($hw * 4.5))
    if ($maxY -gt 0 -and $by2 -gt $maxY) { $by2 = $maxY }
    $cw = $bx2 - $bx1; $ch = $by2 - $by1
    if ($cw -lt 40 -or $ch -lt 10) { return "" }

    # 1. Находим вертикальную полосу первого ряда восков (не цепляем кнопки Unequip/Discard ниже)
    $wyTop = -1; $wyBot = -1; $gapY = 0
    for ($py = $by1; $py -lt $by2; $py += 2) {
        $rh = 0
        for ($px = $bx1; $px -lt $bx2; $px += 2) {
            $c = $bmp.GetPixel($px, $py)
            $r = [int]$c.R; $g = [int]$c.G; $bl = [int]$c.B
            $mx = [Math]::Max($r, [Math]::Max($g, $bl))
            $mn = [Math]::Min($r, [Math]::Min($g, $bl))
            $d = $mx - $mn
            $sat = if ($mx -gt 0) { $d / [double]$mx } else { 0.0 }
            $softPale = ($r -ge 130 -and $g -ge 122 -and ($r - $bl) -ge 16 -and ($g - $bl) -ge 14 -and $sat -ge 0.13)
            if ($mx -gt 68 -and $d -gt 0 -and (($d -gt 26 -and $sat -gt 0.20) -or $softPale)) {
                if ($mx -eq $r) { $hue = (60.0 * (($g - $bl) / [double]$d)) % 360.0; if ($hue -lt 0) { $hue += 360.0 } }
                elseif ($mx -eq $g) { $hue = 60.0 * (($bl - $r) / [double]$d + 2.0) }
                else { $hue = 60.0 * (($r - $g) / [double]$d + 4.0) }
                if ($hue -lt 166.0 -or $hue -ge 340.0) { $rh++ }
            }
        }
        if ($rh -ge 4) {
            if ($wyTop -lt 0) { $wyTop = $py }
            $wyBot = $py + 1
            $gapY = 0
        } elseif ($wyTop -ge 0) {
            $gapY++
            if ($gapY -ge 3) { break }
        }
    }
    if ($wyTop -lt 0 -or ($wyBot - $wyTop) -lt 8) { return "" }

    # 2. В верхних 56% полосы иконок нет ни галочек, ни крестиков — чистая сегментация по X
    $sh = $wyBot - $wyTop
    $cy1 = $wyTop
    $cy2 = [Math]::Min($bmp.Height, [Math]::Max($wyTop + 4, $wyTop + [int]($sh * 0.56)))
    $minSpanW = [Math]::Max(6, [int]($sh * 0.35))

    $spans = New-Object System.Collections.Generic.List[object]
    $inSpan = $false; $sx1 = $bx1; $gapX = 0
    for ($px = $bx1; $px -lt $bx2; $px += 2) {
        $hits = 0
        for ($py = $cy1; $py -lt $cy2; $py += 2) {
            $c = $bmp.GetPixel($px, $py)
            $r = [int]$c.R; $g = [int]$c.G; $bl = [int]$c.B
            $mx = [Math]::Max($r, [Math]::Max($g, $bl))
            $mn = [Math]::Min($r, [Math]::Min($g, $bl))
            $d = $mx - $mn
            $sat = if ($mx -gt 0) { $d / [double]$mx } else { 0.0 }
            $softPale = ($r -ge 130 -and $g -ge 122 -and ($r - $bl) -ge 16 -and ($g - $bl) -ge 14 -and $sat -ge 0.13)
            if ($mx -gt 68 -and $d -gt 0 -and (($d -gt 26 -and $sat -gt 0.20) -or $softPale)) {
                if ($mx -eq $r) { $hue = (60.0 * (($g - $bl) / [double]$d)) % 360.0; if ($hue -lt 0) { $hue += 360.0 } }
                elseif ($mx -eq $g) { $hue = 60.0 * (($bl - $r) / [double]$d + 2.0) }
                else { $hue = 60.0 * (($r - $g) / [double]$d + 4.0) }
                if ($hue -lt 166.0 -or $hue -ge 340.0) { $hits++ }
            }
        }
        if ($hits -ge 2) {
            if (-not $inSpan) { $inSpan = $true; $sx1 = $px }
            $gapX = 0
        } elseif ($inSpan) {
            $gapX++
            if ($gapX -ge 2) {
                $sx2 = [Math]::Max($sx1 + 2, $px - $gapX * 2 + 2)
                if (($sx2 - $sx1) -ge $minSpanW) { $spans.Add(@($sx1, $sx2)) }
                $inSpan = $false; $gapX = 0
            }
        }
    }
    if ($inSpan -and (($bx2 - $sx1) -ge $minSpanW)) { $spans.Add(@($sx1, $bx2)) }

    # Отбрасываем плоские бежевые/красные кнопки Roblox (Put In Storage / Discard), не имеющие тёмной обводки восков
    $slots = New-Object System.Collections.Generic.List[object]
    foreach ($sp in $spans) {
        $s1 = [int]$sp[0]; $s2 = [int]$sp[1]; $sw = $s2 - $s1
        if ($sw -gt [int]($bmp.Width * 0.36)) {
            $darkOutline = 0; $vividWax = 0; $totPx = 0
            for ($py = $wyTop; $py -lt $wyBot; $py += 2) {
                for ($px = $s1; $px -lt $s2; $px += 2) {
                    $c = $bmp.GetPixel($px, $py)
                    $r = [int]$c.R; $g = [int]$c.G; $bl = [int]$c.B
                    $totPx++
                    $mx = [Math]::Max($r, [Math]::Max($g, $bl))
                    $mn = [Math]::Min($r, [Math]::Min($g, $bl))
                    if ($mx -lt 98) { $darkOutline++ }
                    if (($mx - $mn) -gt 65) { $vividWax++ }
                }
            }
            if ($totPx -gt 20 -and ($darkOutline / [double]$totPx) -lt 0.04 -and ($vividWax / [double]$totPx) -lt 0.12) { continue }
        }
        if ($sw -gt ($sh * 1.48)) {
            $nSub = [Math]::Max(2, [Math]::Min(5 - $slots.Count, [int][Math]::Round($sw / [double]$sh)))
            $step = $sw / [double]$nSub
            for ($k = 0; $k -lt $nSub; $k++) {
                $slots.Add(@([int]($s1 + $k * $step), [int]($s1 + ($k + 1) * $step)))
            }
        } else {
            $slots.Add(@($s1, $s2))
        }
        if ($slots.Count -ge 5) { break }
    }

    # 3. Классифицируем каждый слот по его центральной-верхней области (Hard / Caustic / Swirled / Soft)
    $types = New-Object System.Collections.Generic.List[string]
    foreach ($sl in $slots) {
        if ($types.Count -ge 5) { break }
        $s1 = [int]$sl[0]; $s2 = [int]$sl[1]; $sw = [Math]::Max(4, $s2 - $s1)
        $lx1 = [Math]::Max(0, $s1 + [int]($sw * 0.14))
        $lx2 = [Math]::Min($bmp.Width, [Math]::Max($lx1 + 3, $s1 + [int]($sw * 0.74)))
        $vHard = 0; $vCaustic = 0; $vYellow = 0
        $hSum = 0.0; $sSum = 0.0
        for ($py = $cy1; $py -lt $cy2; $py++) {
            for ($px = $lx1; $px -lt $lx2; $px++) {
                $c = $bmp.GetPixel($px, $py)
                $r = [int]$c.R; $g = [int]$c.G; $bl = [int]$c.B
                $mx = [Math]::Max($r, [Math]::Max($g, $bl))
                $mn = [Math]::Min($r, [Math]::Min($g, $bl))
                $d = $mx - $mn
                $sat = if ($mx -gt 0) { $d / [double]$mx } else { 0.0 }
                $softPale = ($r -ge 130 -and $g -ge 122 -and ($r - $bl) -ge 16 -and ($g - $bl) -ge 14 -and $sat -ge 0.13)
                if ($mx -gt 68 -and $d -gt 0 -and (($d -gt 26 -and $sat -gt 0.20) -or $softPale)) {
                    if ($mx -eq $r) { $hue = (60.0 * (($g - $bl) / [double]$d)) % 360.0; if ($hue -lt 0) { $hue += 360.0 } }
                    elseif ($mx -eq $g) { $hue = 60.0 * (($bl - $r) / [double]$d + 2.0) }
                    else { $hue = 60.0 * (($r - $g) / [double]$d + 4.0) }
                    if ($hue -lt 34.0 -or $hue -ge 340.0) { $vHard++ }
                    elseif ($hue -ge 80.0 -and $hue -le 165.0) { $vCaustic++ }
                    elseif ($hue -ge 34.0 -and $hue -lt 80.0) { $vYellow++; $hSum += $hue; $sSum += $sat }
                }
            }
        }
        if (($vHard + $vCaustic + $vYellow) -lt 4) { continue }
        if ($vHard -ge $vCaustic -and $vHard -ge $vYellow) {
            $types.Add("hard")
        } elseif ($vCaustic -ge $vHard -and $vCaustic -ge $vYellow) {
            $types.Add("caustic")
        } else {
            $avgH = $hSum / [double][Math]::Max(1, $vYellow)
            $avgS = $sSum / [double][Math]::Max(1, $vYellow)
            if (($avgH -ge 58.0) -or ($avgS -ge 0.44 -and $avgH -ge 55.5)) {
                $types.Add("swirled")
            } else {
                $types.Add("soft")
            }
        }
    }
    return ($types -join ",")
}
Function EmitThumb($bmp, $tag, $x1, $y1, $x2, $y2) {
    $cw = $x2 - $x1; $ch = $y2 - $y1
    if ($cw -lt 12 -or $ch -lt 12) { return }
    $mx = [Math]::Max($cw, $ch)
    $nw = $cw; $nh = $ch
    if ($mx -gt 72) {
        $sc = 72.0 / [double]$mx
        $nw = [Math]::Max(8, [int][Math]::Round($cw * $sc))
        $nh = [Math]::Max(8, [int][Math]::Round($ch * $sc))
    }
    $dst = New-Object System.Drawing.Bitmap($nw, $nh, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($dst)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::Bilinear
    $srcRect = New-Object System.Drawing.Rectangle($x1, $y1, $cw, $ch)
    $dstRect = New-Object System.Drawing.Rectangle(0, 0, $nw, $nh)
    $g.DrawImage($bmp, $dstRect, $srcRect, [System.Drawing.GraphicsUnit]::Pixel)
    $g.Dispose()
    $bd = $dst.LockBits($dstRect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $stride = [Math]::Abs($bd.Stride)
    $raw = New-Object byte[] ($stride * $nh)
    [System.Runtime.InteropServices.Marshal]::Copy($bd.Scan0, $raw, 0, $raw.Length)
    $dst.UnlockBits($bd)
    Write-Output ("__THUMBB__:" + $tag + "|" + $nw + "|" + $nh + "|" + $stride + "|" + [Convert]::ToBase64String($raw))
    $dst.Dispose()
}
[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime] | Out-Null
[Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine,Windows.Media.Ocr,ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrResult,Windows.Media.Ocr,ContentType=WindowsRuntime] | Out-Null
"""

PS_OCR_RECOGNIZE = r"""
if ($bmp.Width -ge 180 -and $bmp.Height -ge 180 -and $bmp.Width -le 680 -and $bmp.Height -le 560) {
    $asp = $bmp.Width / [double]$bmp.Height
    if ($asp -ge 0.82 -and $asp -le 1.45) {
        $slateHits = 0; $sampTot = 0
        for ($sy = 1; $sy -le 15; $sy++) {
            $py = [int]($bmp.Height * $sy / 16.0)
            for ($sx = 1; $sx -le 15; $sx++) {
                $px = [int]($bmp.Width * $sx / 16.0)
                $c = $bmp.GetPixel($px, $py)
                $sampTot++
                if ($c.R -ge 165 -and $c.G -ge 175 -and $c.B -ge 185 -and $c.B -ge ($c.R - 6) -and ($c.B - $c.R) -le 36) {
                    $slateHits++
                }
            }
        }
        if ($sampTot -gt 0 -and ($slateHits / [double]$sampTot) -ge 0.18) {
            $unw = $bmp.Width
            $unh = [int][Math]::Round($bmp.Width / 0.56)
            if ($unh -gt $bmp.Height + 40 -and $unh -le 1400) {
                $unBmp = New-Object System.Drawing.Bitmap($unw, $unh, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
                $ug = [System.Drawing.Graphics]::FromImage($unBmp)
                $ug.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                $ug.DrawImage($bmp, 0, 0, $unw, $unh)
                $ug.Dispose()
                $bmp.Dispose()
                $bmp = $unBmp
            }
        }
    }
}
$pair = MakeOcrBitmap $bmp
$ocrBmp = $pair[0]; $sc = [double]$pair[1]
$ocrBmp.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmp)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$sbmp = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = $null
try { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new("en-US")) } catch {}
if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if ($null -ne $engine) {
    $res = Await ($engine.RecognizeAsync($sbmp)) ([Windows.Media.Ocr.OcrResult])
    $potRect = $null
    $limitRect = $null
    $colorRect = $null
    $levelRect = $null
    $waxBox = $null
    $btnTopY = 0
    $lastStatY = 0
    $isCardHint = $false
    foreach ($line in $res.Lines) {
        $lx1 = 99999; $ly1 = 99999; $lx2 = 0; $ly2 = 0
        foreach ($wd in $line.Words) {
            $r = $wd.BoundingRect
            if ($r.X -lt $lx1) { $lx1 = $r.X }
            if ($r.Y -lt $ly1) { $ly1 = $r.Y }
            if (($r.X + $r.Width) -gt $lx2) { $lx2 = $r.X + $r.Width }
            if (($r.Y + $r.Height) -gt $ly2) { $ly2 = $r.Y + $r.Height }
            if ($wd.Text -match "Potent|Pote[nr]|P[do]t[ae][nr]|Pdnt") { $potRect = $r }
            if ($wd.Text -match "^Lim[il1ug]t") { $limitRect = $r }
            if ($wd.Text -match "^Colo[rc]") { $colorRect = $r }
            if ($wd.Text -match "^Leve[l1i]") { $levelRect = $r }
            if ($wd.Text -match "^[xX]([1-9][0-9]?)$") {
                $qx = [int](($r.X + $r.Width * 0.5) / $sc)
                $qy = [int](($r.Y + $r.Height * 0.5) / $sc)
                Write-Output ("__QTY__:" + $qx + "," + $qy + "," + $Matches[1])
            }
        }
        if ($line.Text -match "(?:Waxes?|Boxes?)\s*(?:Used|[A-Za-z]{3,5})") { $waxBox = @([int]($lx1 / $sc), [int]($ly1 / $sc), [int]($lx2 / $sc), [int]($ly2 / $sc)) }
        if ($line.Text -match "Put\s*In\s*Storage|Not\s*Equipped|Unequip|Add\s*To\s*Case|Discard") {
            $byOrig = [int]($ly1 / $sc)
            if ($byOrig -gt [int]($bmp.Height * 0.55) -and ($btnTopY -eq 0 -or $byOrig -lt $btnTopY)) { $btnTopY = $byOrig }
        }
        if ($line.Text -match "Hive\s*Bonus|Pollen|Capacity|Convert|Gather|Ability|Crit|Energy|Attack|Mark|Speed|Honey|Duration") {
            $syOrig = [int]($ly2 / $sc)
            if ($syOrig -gt $lastStatY) { $lastStatY = $syOrig }
        }
        if ($line.Text -match "Level|Color|Limit|Hive\s*Bonus|Only\s*For|Ability") { $isCardHint = $true }
        $isY = LineHasYellow $bmp ([int]($lx1 / $sc)) ([int]($ly1 / $sc)) ([int]($lx2 / $sc)) ([int]($ly2 / $sc))
        if ($isY) { Write-Output ("__HB__" + $line.Text) } else { Write-Output $line.Text }
    }
    $ic = DetectIconColor $bmp
    if ($ic -ne "") { Write-Output ("__ICON__:" + $ic) }
    EmitThumb $bmp "full" 0 0 $bmp.Width $bmp.Height
    if ($bmp.Width -ge 55 -and $bmp.Height -ge 75) {
        # Точный поиск квадрата иконки на Roblox-карточке (строго слева от блока Level/Color/Limit/Potential!)
        $metaX = 99999
        foreach ($mr in @($levelRect, $colorRect, $limitRect, $potRect)) {
            if ($null -ne $mr) {
                $mxo = [int]($mr.X / $sc)
                if ($mxo -ge [int]($bmp.Width * 0.36) -and $mxo -lt $metaX) { $metaX = $mxo }
            }
        }
        if ($metaX -lt 99999) {
            $rx1 = [int]($bmp.Width * 0.02)
            $rx2 = [Math]::Max($rx1 + 20, $metaX - 4)
            $ry2 = [int]($bmp.Height * 0.28)
            if ($null -ne $potRect) { $ry2 = [Math]::Min($bmp.Height, [int](($potRect.Y + $potRect.Height) / $sc) + 5) }
            elseif ($null -ne $limitRect) { $ry2 = [Math]::Min($bmp.Height, [int](($limitRect.Y + $limitRect.Height * 2.8) / $sc) + 4) }
            elseif ($null -ne $colorRect) { $ry2 = [Math]::Min($bmp.Height, [int](($colorRect.Y + $colorRect.Height * 4.0) / $sc) + 4) }
            $ry1 = [Math]::Max(0, $ry2 - ($rx2 - $rx1))
            if ($null -ne $levelRect) { $ry1 = [Math]::Max(0, [int]($levelRect.Y / $sc) - 6) }
            elseif ($null -ne $colorRect) { $ry1 = [Math]::Max(0, [int]($colorRect.Y / $sc) - [int](($colorRect.Height / $sc) * 2.0)) }
            if (($ry2 - $ry1) -ge 18) {
                $rTag = if ($ry1 -le 4) { "roblox_box_clip" } else { "roblox_box" }
                EmitThumb $bmp $rTag $rx1 $ry1 $rx2 $ry2
            }
        }
        # Для карточек bsstrades.com (Potential слева/по центру -> иконка строго НАД Potential)
        if ($null -ne $potRect -and ([int]($potRect.X / $sc) -lt [int]($bmp.Width * 0.42))) {
            $potYOrig = [int]($potRect.Y / $sc)
            if ($potYOrig -ge 24) {
                $apY1 = [int]($bmp.Height * 0.02)
                $apY2 = [Math]::Min($bmp.Height, [Math]::Max($apY1 + 16, $potYOrig - 2))
                EmitThumb $bmp "above_pot" ([int]($bmp.Width * 0.12)) $apY1 ([int]($bmp.Width * 0.88)) $apY2
                EmitThumb $bmp "above_pot_in" ([int]($bmp.Width * 0.24)) ([Math]::Min($apY2 - 12, [int]($bmp.Height * 0.05))) ([int]($bmp.Width * 0.76)) ([Math]::Max($apY1 + 14, $apY2 - 5))
            }
        }
        $hasExactRbx = ($metaX -lt 99999 -and ($ry2 - $ry1) -ge 18 -and $ry1 -gt 4)
        if ($hasExactRbx) {
            EmitThumb $bmp "card_tl_1" ([int]($bmp.Width * 0.02)) ([int]($bmp.Height * 0.08)) ([int]($bmp.Width * 0.50)) ([int]($bmp.Height * 0.32))
        } else {
            EmitThumb $bmp "card_tl_0" ([int]($bmp.Width * 0.02)) 0 ([int]($bmp.Width * 0.50)) ([int]($bmp.Height * 0.24))
            EmitThumb $bmp "card_tl_1" ([int]($bmp.Width * 0.02)) ([int]($bmp.Height * 0.08)) ([int]($bmp.Width * 0.50)) ([int]($bmp.Height * 0.32))
            EmitThumb $bmp "top_center" ([int]($bmp.Width * 0.16)) ([int]($bmp.Height * 0.02)) ([int]($bmp.Width * 0.84)) ([int]($bmp.Height * 0.33))
            EmitThumb $bmp "top_center_in" ([int]($bmp.Width * 0.25)) ([int]($bmp.Height * 0.05)) ([int]($bmp.Width * 0.75)) ([int]($bmp.Height * 0.31))
            EmitThumb $bmp "top" ([int]($bmp.Width * 0.06)) ([int]($bmp.Height * 0.02)) ([int]($bmp.Width * 0.94)) ([int]($bmp.Height * 0.42))
            EmitThumb $bmp "mid" ([int]($bmp.Width * 0.04)) ([int]($bmp.Height * 0.18)) ([int]($bmp.Width * 0.96)) ([int]($bmp.Height * 0.82))
        }
    } elseif ($bmp.Width -ge 40 -and $bmp.Height -ge 35) {
        EmitThumb $bmp "sticker_left" ([int]($bmp.Width * 0.02)) ([int]($bmp.Height * 0.14)) ([int]($bmp.Width * 0.48)) ([int]($bmp.Height * 0.88))
    }
    $waxMaxY = if ($btnTopY -gt 0) { [Math]::Max(20, $btnTopY - 6) } else { 0 }
    if ($null -eq $waxBox -and $isCardHint -and $bmp.Width -le 560 -and $bmp.Height -ge 240) {
        # Резервный поиск лотка восков строго ВЫШЕ кнопок Put In Storage / Discard (если "Waxes Used:" перекрыт надписью вроде "ia 21 pure"!)
        if ($btnTopY -gt 0) {
            $fbY = [Math]::Max([int]($bmp.Height * 0.52), $btnTopY - [int]($bmp.Height * 0.17))
            $fbH = [Math]::Max(10, [int]($bmp.Height * 0.04))
            $wtStr = CountWaxesBox $bmp 0 ($fbY - $fbH) ([int]($bmp.Width * 0.5)) $fbY $waxMaxY
        } elseif ($lastStatY -lt [int]($bmp.Height * 0.76)) {
            $fbY = [int]($bmp.Height * 0.78)
            $wtStr = CountWaxesBox $bmp 0 $fbY ([int]($bmp.Width * 0.5)) ($fbY + [int]($bmp.Height * 0.05)) 0
        } else {
            $wtStr = ""
        }
        if ($wtStr -ne "") {
            $wtArr = $wtStr.Split(",")
            Write-Output ("__WAXES__:" + $wtArr.Count)
            Write-Output ("__WAX_TYPES__:" + $wtStr)
        } elseif ($btnTopY -gt 0) {
            # Кнопки снизу есть, а цветных восков в лотке над ними нет -> точно 0/5 Unwaxed!
            Write-Output "__WAXES__:0"
        }
    } elseif ($null -ne $waxBox) {
        $wtStr = CountWaxesBox $bmp $waxBox[0] $waxBox[1] $waxBox[2] $waxBox[3] $waxMaxY
        if ($wtStr -ne "") {
            $wtArr = $wtStr.Split(",")
            Write-Output ("__WAXES__:" + $wtArr.Count)
            Write-Output ("__WAX_TYPES__:" + $wtStr)
        } else {
            Write-Output "__WAXES__:0"
        }
    }
    if ($null -eq $potRect -and ($null -ne $limitRect -or $null -ne $colorRect)) {
        # Резерв: если слово "Potential:" размылось, звёзды всегда на 1 строку ниже "Limit:" (или на 2 строки ниже "Color:")
        $refR = if ($null -ne $limitRect) { $limitRect } else { $colorRect }
        $isColRef = ($null -eq $limitRect)
        $sBmp = $bmp
        $divS = $sc
        $lx = [int]($refR.X / $divS); $ly = [int]($refR.Y / $divS)
        $lh = [int]([Math]::Max(8, $refR.Height / $divS))
        $rx1 = [Math]::Min($sBmp.Width - 20, $lx + [int]($lh * 4.4))
        $rx2 = [Math]::Min($sBmp.Width - 2, $rx1 + [int]($lh * 7.5))
        $yMul1 = if ($isColRef) { 3.5 } else { 1.4 }
        $yMul2 = if ($isColRef) { 6.2 } else { 3.6 }
        $ry1 = [Math]::Min($sBmp.Height - 4, $ly + [int]($lh * $yMul1))
        $ry2 = [Math]::Min($sBmp.Height, $ly + [int]($lh * $yMul2))
        $st = CountStarsBox $sBmp $rx1 $ry1 $rx2 $ry2
        if ($st -ge 0) { Write-Output ("__STARS__:" + $st) }
    } elseif ($null -ne $potRect) {
        # Для крошечных карточек (коллажи Discord < 230px) считаем звёзды на увеличенном $ocrBmp
        $useHi = ($bmp.Width -lt 230 -and $sc -ge 2.0)
        $sBmp = if ($useHi) { $ocrBmp } else { $bmp }
        $divS = if ($useHi) { 1.0 } else { $sc }
        $px1 = [int]($potRect.X / $divS); $py1 = [int]($potRect.Y / $divS)
        $pw = [int]([Math]::Max(20, $potRect.Width / $divS)); $ph = [int]([Math]::Max(8, $potRect.Height / $divS))
        $rx1 = $px1 + $pw + 1
        $rx2 = [Math]::Min($sBmp.Width, $rx1 + [int]($pw * 2.15))
        $ry1 = [Math]::Max(0, $py1 - [Math]::Max(3, [int]($ph * 0.25)))
        $ry2 = [Math]::Min($sBmp.Height, $py1 + $ph + [Math]::Max(3, [int]($ph * 0.25)))
        $st = CountStarsBox $sBmp $rx1 $ry1 $rx2 $ry2
        if ($st -lt 0 -and $rx2 -lt $sBmp.Width -and $sBmp.Width -le 680) {
            $fx1 = [Math]::Max($rx1, $rx2 - 14)
            $st = CountStarsBox $sBmp $fx1 $ry1 $sBmp.Width $ry2
        }
        if ($st -lt 0) {
            $bx1 = [Math]::Max(0, $px1 - 4)
            $bx2 = [Math]::Min($sBmp.Width, $px1 + [int]($pw * 2.05))
            $by1 = [Math]::Min($sBmp.Height, $py1 + $ph + 1)
            $by2 = [Math]::Min($sBmp.Height, $py1 + [int]($ph * 2.9) + 5)
            $st = CountStarsBox $sBmp $bx1 $by1 $bx2 $by2
        }
        if ($st -ge 0) { Write-Output ("__STARS__:" + $st) }
    }
    # Вычисляем вертикальную полосу статов (строго ниже Potential и строго выше Waxes Used!),
    # чтобы цветная иконка сверху и воски снизу не создавали чёрных клякс в жёлтой/зелёной масках!
    $statY1 = 0; $statY2 = 0
    if ($bmp.Width -le 560 -and $bmp.Height -ge 100) {
        $statY1 = if ($null -ne $potRect) { [Math]::Min($bmp.Height - 16, [int](($potRect.Y + $potRect.Height) / $sc) + 1) } else { [int]($bmp.Height * 0.34) }
        $statY2 = if ($null -ne $waxBox) { [Math]::Max($statY1 + 16, $waxBox[1] - 1) } else { [int]($bmp.Height * 0.84) }
    }
    # Умный выбор доп. проходов: жёлтая/зелёная маски статов нужны ТОЛЬКО для карточек биквипов!
    # На стикерах, кубах, ваучерах и окнах трейдов пропускаем 4 лишних прохода -> до -70% CPU и быстрее скан.
    $imgAsp = $bmp.Width / [double][Math]::Max(1, $bmp.Height)
    $isBqCardLike = (
        $isCardHint -or ($null -ne $potRect) -or ($null -ne $waxBox) -or
        ($null -ne $limitRect) -or ($null -ne $colorRect) -or ($lastStatY -gt 0) -or
        ($bmp.Width -ge 140 -and $bmp.Width -le 520 -and $bmp.Height -ge 180 -and $imgAsp -le 1.35)
    )
    $passList = @()
    if ($bmp.Width -le 560 -and $imgAsp -lt 1.35) { $passList += ,@("header", "__HPASS__:") }
    if ($isBqCardLike) {
        $passList += ,@("yellow", "__YPASS__:")
        $passList += ,@("green", "__GPASS__:")
    }
    foreach ($cm in $passList) {
        $mBmp = MakeColorMaskBitmap $bmp $cm[0] $statY1 $statY2
        $needHi = $false
        if ($null -ne $mBmp) {
            $tmpM = $tmp + "." + $cm[0] + ".png"
            $mBmp.Save($tmpM, [System.Drawing.Imaging.ImageFormat]::Png)
            $mBmp.Dispose()
            $mFile = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmpM)) ([Windows.Storage.StorageFile])
            $mStream = Await ($mFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
            $mDec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($mStream)) ([Windows.Graphics.Imaging.BitmapDecoder])
            $mSbmp = Await ($mDec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
            $mRes = Await ($engine.RecognizeAsync($mSbmp)) ([Windows.Media.Ocr.OcrResult])
            if ($cm[0] -ne "header" -and $bmp.Width -le 480) {
                if ($mRes.Lines.Count -eq 0) { $needHi = $true }
                foreach ($ml in $mRes.Lines) {
                    if ($ml.Text -notmatch "\d" -and $ml.Text -notmatch "Ability:") { $needHi = $true }
                }
            }
            foreach ($ml in $mRes.Lines) {
                Write-Output ($cm[1] + $ml.Text)
            }
            $mStream.Dispose()
            Remove-Item -LiteralPath $tmpM -Force -ErrorAction SilentlyContinue
        }
        if ($needHi) {
            $hiBmp = MakeColorMaskBitmap $bmp ($cm[0] + "_hi") $statY1 $statY2
            if ($null -ne $hiBmp) {
                $tmpH = $tmp + "." + $cm[0] + "hi.png"
                $hiBmp.Save($tmpH, [System.Drawing.Imaging.ImageFormat]::Png)
                $hiBmp.Dispose()
                $hFile = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($tmpH)) ([Windows.Storage.StorageFile])
                $hStream = Await ($hFile.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
                $hDec = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($hStream)) ([Windows.Graphics.Imaging.BitmapDecoder])
                $hSbmp = Await ($hDec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
                $hRes = Await ($engine.RecognizeAsync($hSbmp)) ([Windows.Media.Ocr.OcrResult])
                foreach ($hl in $hRes.Lines) {
                    Write-Output ($cm[1] + $hl.Text)
                }
                $hStream.Dispose()
                Remove-Item -LiteralPath $tmpH -Force -ErrorAction SilentlyContinue
            }
        }
    }
}
$ocrBmp.Dispose()
$stream.Dispose()
$bmp.Dispose()
Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
"""


def _exec_ps_ocr(ps_code):
    ps_path = os.path.join(tempfile.gettempdir(), f"bss_ocr_{os.getpid()}_{threading.get_ident()}.ps1")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    try:
        with open(ps_path, "w", encoding="utf-8-sig") as f:
            f.write(ps_code)
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-ExecutionPolicy", "Bypass", "-File", ps_path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=18, creationflags=0x08004000, startupinfo=startup,
        )
    finally:
        try:
            os.remove(ps_path)
        except OSError:
            pass
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(proc.stderr.strip()[:120] or "Windows OCR не ответил")
    lines, hpass_lines, ypass_lines, gpass_lines, stars, icon_color, waxes_vis, wax_types_vis, thumbs = [], [], [], [], None, None, None, [], {}
    for raw in proc.stdout.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("__STARS__:"):
            try:
                stars = int(s.split(":", 1)[1])
            except ValueError:
                pass
        elif s.startswith("__ICON__:"):
            icon_color = s.split(":", 1)[1].strip() or None
        elif s.startswith("__WAXES__:"):
            try:
                waxes_vis = int(s.split(":", 1)[1])
            except ValueError:
                pass
        elif s.startswith("__WAX_TYPES__:"):
            raw_wt = s.split(":", 1)[1].strip()
            wax_types_vis = [x.strip().lower() for x in raw_wt.split(",") if x.strip()][:5]
        elif s.startswith("__HPASS__:"):
            hl = s.split(":", 1)[1].strip()
            if hl:
                hpass_lines.append(hl)
        elif s.startswith("__YPASS__:"):
            yl = s.split(":", 1)[1].strip()
            if yl:
                ypass_lines.append(yl)
        elif s.startswith("__GPASS__:"):
            gl = s.split(":", 1)[1].strip()
            if gl:
                gpass_lines.append(gl)
        elif s.startswith("__QTY__:"):
            try:
                parts = s.split(":", 1)[1].split(",")
                if len(parts) == 3:
                    thumbs.setdefault("__qty_badges__", []).append((int(parts[0]), int(parts[1]), int(parts[2])))
            except Exception:
                pass
        elif s.startswith("__THUMBB__:"):
            parts = s.split(":", 1)[1].split("|", 4)
            if len(parts) == 5:
                try:
                    tg, tw, th, st_b, b64 = parts
                    tw_i, th_i, st_i = int(tw), int(th), int(st_b)
                    raw_b = base64.b64decode(b64)
                    from PIL import Image as _PILImg
                    rgba_b = _PILImg.frombytes("RGB", (tw_i, th_i), raw_b, "raw", "BGRX", st_i, 1).convert("RGBA").tobytes()
                    sig = extract_sig_from_rgba_buffer(rgba_b, tw_i, th_i)
                    if sig:
                        thumbs[tg] = sig
                except Exception:
                    pass
        elif s.startswith("__THUMB__:"):
            parts = s.split(":", 1)[1].split("|", 3)
            if len(parts) == 4:
                try:
                    tg, tw, th, b64 = parts
                    sig = extract_sig_from_rgba_buffer(base64.b64decode(b64), int(tw), int(th))
                    if sig:
                        thumbs[tg] = sig
                except Exception:
                    pass
        elif s == "__NO_IMAGE__":
            return None, None, None, None, {}
        else:
            lines.append(s)
    if hpass_lines:
        existing_c = {norm_compact(ln[6:] if ln.startswith("__HB__") else ln) for ln in lines}
        prepend = [hl for hl in hpass_lines if norm_compact(hl) and norm_compact(hl) not in existing_c]
        if prepend:
            lines = prepend + lines
    lines = _merge_ocr_pass_lines(lines, ypass_lines, gpass_lines)
    waxes_out = {"count": waxes_vis, "types": wax_types_vis} if (waxes_vis is not None or wax_types_vis) else None
    return lines, stars, icon_color, waxes_out, thumbs


def run_windows_ocr_file(image_path):
    tmp_png = os.path.join(tempfile.gettempdir(), f"bss_ocrf_{os.getpid()}_{threading.get_ident()}.png")
    tmp_esc = tmp_png.replace("'", "''")
    src_esc = str(image_path).replace("'", "''")
    ps = (
        f"$src='{src_esc}';$tmp='{tmp_esc}';\n" + PS_OCR_COMMON +
        "$imgTmp = [System.Drawing.Image]::FromFile($src)\n"
        "$bmp = New-Object System.Drawing.Bitmap($imgTmp)\n"
        "$imgTmp.Dispose()\n"
        + PS_OCR_RECOGNIZE
    )
    return _exec_ps_ocr(ps)


def run_windows_ocr_screen(x, y, w, h, app_rect=None):
    mx, my, mw, mh = calc_mask_in_region(x, y, w, h, app_rect)
    tmp_png = os.path.join(tempfile.gettempdir(), f"bss_ocr_{os.getpid()}_{threading.get_ident()}.png")
    tmp_esc = tmp_png.replace("'", "''")
    ps = (
        f"$x={int(x)};$y={int(y)};$w={int(w)};$h={int(h)};"
        f"$mx={int(mx)};$my={int(my)};$mw={int(mw)};$mh={int(mh)};"
        f"$tmp='{tmp_esc}';\n" + PS_OCR_COMMON +
        "$bmp = New-Object System.Drawing.Bitmap($w, $h)\n"
        "$g = [System.Drawing.Graphics]::FromImage($bmp)\n"
        "$g.CopyFromScreen($x, $y, 0, 0, $bmp.Size)\n"
        "if ($mw -gt 0 -and $mh -gt 0) { $g.FillRectangle([System.Drawing.Brushes]::Black, $mx, $my, $mw, $mh) }\n"
        "$g.Dispose()\n"
        + PS_OCR_RECOGNIZE
    )
    return _exec_ps_ocr(ps)


def run_windows_ocr_clipboard():
    tmp_png = os.path.join(tempfile.gettempdir(), f"bss_clip_{os.getpid()}_{threading.get_ident()}.png")
    tmp_esc = tmp_png.replace("'", "''")
    ps = (
        f"$tmp='{tmp_esc}';\n"
        "Add-Type -AssemblyName System.Windows.Forms\n"
        + PS_OCR_COMMON +
        "if (-not [System.Windows.Forms.Clipboard]::ContainsImage()) { Write-Output '__NO_IMAGE__'; exit 0 }\n"
        "$img = [System.Windows.Forms.Clipboard]::GetImage()\n"
        "$bmp = New-Object System.Drawing.Bitmap($img)\n"
        "$img.Dispose()\n"
        + PS_OCR_RECOGNIZE
    )
    return _exec_ps_ocr(ps)




# ═════════════ v1.31: MULTI-ICON SCANNER & SHARE CARD PNG ═════════════
def _find_bool_runs(flags, min_len=20, max_gap=3):
    runs = []
    n = len(flags)
    i = 0
    while i < n:
        if flags[i]:
            start = end = i
            gap = 0
            j = i + 1
            while j < n:
                if flags[j]:
                    end = j
                    gap = 0
                else:
                    gap += 1
                    if gap > max_gap:
                        break
                j += 1
            if (end - start + 1) >= min_len:
                runs.append((start, end + 1))
            i = end + 1
        else:
            i += 1
    return runs


def segment_multi_tiles_pil(img):
    """Fast pure-Pillow detector for BSS Trade/Offering windows & Sticker Book grids."""
    if img is None:
        return []
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return []
    rgb = img.convert("RGB")
    W, H = rgb.size
    if W < 90 or H < 90:
        return []

    scale = min(1.0, 360.0 / max(W, H))
    sw, sh = max(24, int(W * scale)), max(24, int(H * scale))
    small = rgb.resize((sw, sh), Image.BILINEAR)
    px = small.load()

    navy_cnt = sky_cnt = lblue_cnt = olive_cnt = 0
    tot = sw * sh
    sky_mask = bytearray(tot)
    lb_mask = bytearray(tot)
    olive_mask = bytearray(tot)
    yline_mask = bytearray(tot)

    for y in range(sh):
        row_off = y * sw
        for x in range(sw):
            r, g, b = px[x, y]
            if b > 105 and b > r + 45 and b > g + 25 and r < 70 and g < 115:
                navy_cnt += 1
            if b > 195 and 95 < g < 165 and r < 90 and (b - r) > 125:
                sky_cnt += 1
                sky_mask[row_off + x] = 1
            if b > 210 and g > 195 and r > 175 and 10 <= (b - r) <= 55:
                lblue_cnt += 1
                lb_mask[row_off + x] = 1
            if r > 125 and g > 120 and b < 115 and abs(r - g) < 28 and (r - b) > 40:
                olive_cnt += 1
                olive_mask[row_off + x] = 1
            if r > 190 and g > 180 and b < 120 and abs(r - g) < 30 and (r - b) > 85:
                yline_mask[row_off + x] = 1

    tiles = []
    # Mode 1: Offering / Trade Window (navy container + sky-blue item boxes / light-blue beequip cards)
    if navy_cnt > tot * 0.14 and (sky_cnt > tot * 0.025 or lblue_cnt > tot * 0.08):
        def _find_boxes(mask, min_area_frac, max_area_frac, kind):
            vis = bytearray(tot)
            out = []
            for y in range(sh):
                for x in range(sw):
                    idx = y * sw + x
                    if mask[idx] and not vis[idx]:
                        stack = [(x, y)]
                        vis[idx] = 1
                        minx = maxx = x
                        miny = maxy = y
                        area = 0
                        while stack:
                            cx, cy = stack.pop()
                            area += 1
                            if cx < minx: minx = cx
                            if cx > maxx: maxx = cx
                            if cy < miny: miny = cy
                            if cy > maxy: maxy = cy
                            for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                                if 0 <= nx < sw and 0 <= ny < sh:
                                    ni = ny * sw + nx
                                    if mask[ni] and not vis[ni]:
                                        vis[ni] = 1
                                        stack.append((nx, ny))
                        bw = maxx - minx + 1
                        bh = maxy - miny + 1
                        if area < tot * min_area_frac or area > tot * max_area_frac:
                            continue
                        if bw < 14 or bh < 14:
                            continue
                        ar = bw / float(bh)
                        if kind == "trade_icon" and not (0.72 <= ar <= 1.38):
                            continue
                        if kind == "trade_bq" and not (0.48 <= ar <= 1.18):
                            continue
                        ox1 = max(0, int(minx / scale))
                        oy1 = max(0, int(miny / scale))
                        ox2 = min(W, int((maxx + 1) / scale))
                        oy2 = min(H, int((maxy + 1) / scale))
                        out.append((oy1, ox1, ox2, oy2, kind))
            return out

        boxes = _find_boxes(sky_mask, 0.004, 0.18, "trade_icon") + _find_boxes(lb_mask, 0.014, 0.28, "trade_bq")
        boxes.sort(key=lambda b: (b[0] // max(20, H // 10), b[1]))
        for oy1, ox1, ox2, oy2, kind in boxes:
            bw, bh = ox2 - ox1, oy2 - oy1
            if kind == "trade_icon":
                pad = max(2, int(bw * 0.04))
                crop = rgb.crop((ox1 + pad, oy1 + pad, ox2 - pad, oy2 - pad)).copy()
                cw, ch = crop.size
                bg_col = crop.getpixel((max(1, cw // 10), max(1, ch // 10)))
                dr = ImageDraw.Draw(crop)
                dr.rectangle((int(cw * 0.58), int(ch * 0.72), cw, ch), fill=bg_col)
                tiles.append({"bbox": (ox1, oy1, ox2, oy2), "kind": kind, "clean_img": crop, "pot": None})
            else:
                # Icon sits in top 37-42% strictly above "Potential:" text
                ic_h = min(int(bh * 0.41), int(bw * 0.58))
                crop = rgb.crop((ox1 + int(bw * 0.08), oy1 + int(bh * 0.02), ox2 - int(bw * 0.08), oy1 + max(24, ic_h))).copy()
                # Also try reading stars in middle band of the light-blue offering card
                pot_est = None
                try:
                    scrop = rgb.crop((ox1 + int(bw * 0.04), oy1 + int(bh * 0.44), ox2 - int(bw * 0.22), oy1 + int(bh * 0.72)))
                    # Find tight horizontal band containing stars below "Potential:"
                    pot_est = _count_stars_in_crop(scrop)
                except Exception:
                    pot_est = None
                tiles.append({"bbox": (ox1, oy1, ox2, oy2), "kind": kind, "clean_img": crop, "pot": pot_est})
        if len(tiles) >= 2:
            return tiles

    # Mode 2: In-game Sticker Book Yellow Grid
    if olive_cnt > tot * 0.20:
        row_olive = [sum(olive_mask[y * sw + x] for x in range(sw)) / float(sw) for y in range(sh)]
        col_olive = [sum(olive_mask[y * sw + x] for y in range(sh)) / float(sh) for x in range(sw)]
        gy_rows = [y for y, v in enumerate(row_olive) if v >= 0.20]
        gx_cols = [x for x, v in enumerate(col_olive) if v >= 0.18]
        if len(gy_rows) >= 24 and len(gx_cols) >= 24:
            gy1, gy2 = gy_rows[0], gy_rows[-1] + 1
            gx1, gx2 = gx_cols[0], gx_cols[-1] + 1
            gh, gw = max(1, gy2 - gy1), max(1, gx2 - gx1)
            col_yline = [sum(yline_mask[y * sw + x] for y in range(gy1, gy2)) / float(gh) for x in range(gx1, gx2)]
            row_yline = [sum(yline_mask[y * sw + x] for x in range(gx1, gx2)) / float(gw) for y in range(gy1, gy2)]
            x_runs = [(a + gx1, b + gx1) for a, b in _find_bool_runs([v < 0.42 for v in col_yline], min_len=max(16, gw // 10), max_gap=2)]
            y_runs = [(a + gy1, b + gy1) for a, b in _find_bool_runs([v < 0.42 for v in row_yline], min_len=max(16, gh // 16), max_gap=2)]
            if len(x_runs) >= 2 and len(y_runs) >= 1:
                med_w = sorted([b - a for a, b in x_runs])[len(x_runs) // 2]
                x_runs = [(a, b) for a, b in x_runs if 0.65 * med_w <= (b - a) <= 1.35 * med_w]
                y_runs = [(a, b) for a, b in y_runs if 0.58 * med_w <= (b - a) <= 1.45 * med_w]
                for ry1, ry2 in y_runs:
                    for rx1, rx2 in x_runs:
                        ox1, oy1 = max(0, int(rx1 / scale)), max(0, int(ry1 / scale))
                        ox2, oy2 = min(W, int(rx2 / scale)), min(H, int(ry2 / scale))
                        bw, bh = ox2 - ox1, oy2 - oy1
                        if bw < 28 or bh < 28:
                            continue
                        pad = max(2, int(min(bw, bh) * 0.04))
                        crop = rgb.crop((ox1 + pad, oy1 + pad, ox2 - pad, oy2 - pad)).copy()
                        cw, ch = crop.size
                        bg_col = crop.getpixel((cw - max(2, cw // 10), max(2, ch // 10)))
                        sm_c = crop.resize((20, 20), Image.BILINEAR)
                        cpx = sm_c.load()
                        diff_cnt = 0
                        for cy in range(20):
                            for cx in range(20):
                                r, g, b = cpx[cx, cy]
                                if abs(r - bg_col[0]) + abs(g - bg_col[1]) + abs(b - bg_col[2]) > 45:
                                    diff_cnt += 1
                        if diff_cnt < 25:
                            continue
                        dr = ImageDraw.Draw(crop)
                        dr.rectangle((0, int(ch * 0.64), int(cw * 0.36), ch), fill=bg_col)
                        tl_r, tl_g, tl_b = crop.getpixel((max(2, cw // 8), max(2, ch // 8)))
                        if tl_r > 150 and tl_g < 75 and tl_b < 75:
                            dr.rectangle((0, 0, int(cw * 0.36), int(ch * 0.36)), fill=bg_col)
                        tiles.append({"bbox": (ox1, oy1, ox2, oy2), "kind": "sticker_cell", "clean_img": crop, "pot": None})
    return tiles


def detect_multi_icons_in_pil(img, icon_matcher, db, qty_badges=None):
    """
    Detects 2+ BSS items in a Trade/Offering window or Sticker Book grid screenshot.
    Returns list of grouped dicts: [{item, qty, lo, hi, disp, pot}] or [] if <2 items found.
    """
    if img is None or not icon_matcher or not icon_matcher.sigs or not db or not db.items:
        return []
    tiles = segment_multi_tiles_pil(img)
    if len(tiles) < 2:
        return []

    bq_keys = {k for k, v in db.items.items() if v.get("type") == "beequip"}
    non_bq_keys = {k for k, v in db.items.items() if v.get("type") != "beequip"}
    badges = list(qty_badges or [])

    raw_hits = []
    for tl in tiles[:24]:
        sig = extract_sig_from_pil(tl["clean_img"], is_template=False)
        if not sig:
            continue
        allowed = bq_keys if tl["kind"] == "trade_bq" else (non_bq_keys if tl["kind"] == "sticker_cell" else None)
        res = icon_matcher.match_sig(sig, allowed_keys=allowed, top_k=2)
        if not res:
            continue
        dist, key = res[0]
        margin = (res[1][0] - dist) if len(res) > 1 else 99.0
        if not (dist <= 48.0 or (dist <= 64.0 and margin >= 6.5)):
            continue

        # Match optional xN badge near bottom-right corner of trade_icon tiles
        qty = 1
        if tl["kind"] == "trade_icon" and badges:
            ox1, oy1, ox2, oy2 = tl["bbox"]
            bw, bh = ox2 - ox1, oy2 - oy1
            best_b = None
            for bx, by, bn in badges:
                if (ox1 + bw * 0.35 <= bx <= ox2 + bw * 0.45) and (oy1 + bh * 0.50 <= by <= oy2 + bh * 0.45):
                    d_br = abs(bx - ox2) + abs(by - oy2)
                    if best_b is None or d_br < best_b[0]:
                        best_b = (d_br, bn)
            if best_b and 1 <= best_b[1] <= 99:
                qty = best_b[1]

        it = db.items.get(key)
        if not it:
            continue
        raw_hits.append((it, qty, tl.get("pot")))

    if len(raw_hits) < 2:
        return []

    # Group identical non-beequip items (and same-pot beequips)
    grouped = []
    idx_map = {}
    for it, qty, pot in raw_hits:
        gkey = (it["key"], pot if it.get("type") == "beequip" else None)
        if gkey in idx_map:
            grouped[idx_map[gkey]]["qty"] += qty
        else:
            # Compute live unit range
            if it.get("type") == "beequip":
                p = pot if (pot is not None and 0 <= pot <= 5) else 4
                ev = evaluate_beequip(it, "unwaxed", p, 0, 0, 0, waxes_count=0)
                ulo, uhi = float(ev.get("lo") or 0.0), float(ev.get("hi") or 0.0)
            else:
                ov = get_live_override(it["key"])
                if ov and ov.get("low") is not None:
                    ulo, uhi = float(ov["low"]), float(ov.get("high", ov["low"]))
                else:
                    ulo, uhi = float(it.get("low") or 0.0), float(it.get("high") or 0.0)
            idx_map[gkey] = len(grouped)
            grouped.append({"item": it, "qty": qty, "ulo": ulo, "uhi": uhi, "pot": pot})

    for g in grouped:
        g["lo"] = g["ulo"] * g["qty"]
        g["hi"] = g["uhi"] * g["qty"]
        g["disp"] = fmt_signs(g["lo"], g["hi"])
    return grouped


def _group_tile_hits_for_split(raw_hits):
    grouped = []
    idx_map = {}
    for it, qty, pot in raw_hits:
        gkey = (it["key"], pot if it.get("type") == "beequip" else None)
        if gkey in idx_map:
            grouped[idx_map[gkey]]["qty"] += qty
        else:
            if it.get("type") == "beequip":
                p = pot if (pot is not None and 0 <= pot <= 5) else 4
                ev = evaluate_beequip(it, "unwaxed", p, 0, 0, 0, waxes_count=0)
                ulo, uhi = float(ev.get("lo") or 0.0), float(ev.get("hi") or 0.0)
            else:
                ov = get_live_override(it["key"])
                if ov and ov.get("low") is not None:
                    ulo, uhi = float(ov["low"]), float(ov.get("high", ov["low"]))
                else:
                    ulo, uhi = float(it.get("low") or 0.0), float(it.get("high") or 0.0)
            idx_map[gkey] = len(grouped)
            grouped.append({"item": it, "qty": qty, "ulo": ulo, "uhi": uhi, "pot": pot})
    for g in grouped:
        g["lo"] = g["ulo"] * g["qty"]
        g["hi"] = g["uhi"] * g["qty"]
        g["disp"] = fmt_signs(g["lo"], g["hi"])
    return grouped


def _match_split_tile_list(tiles, icon_matcher, db, qty_badges=None):
    bq_keys = {k for k, v in db.items.items() if v.get("type") == "beequip"}
    non_bq_keys = {k for k, v in db.items.items() if v.get("type") != "beequip"}
    badges = list(qty_badges or [])
    raw_hits = []
    for tl in tiles[:18]:
        sig = extract_sig_from_pil(tl["clean_img"], is_template=False)
        if not sig:
            continue
        knd = tl.get("kind", "")
        if knd == "trade_bq":
            allowed = bq_keys
        elif knd in ("sticker_cell", "web_slot"):
            allowed = non_bq_keys
        else:
            allowed = None
        res = icon_matcher.match_sig(sig, allowed_keys=allowed, top_k=2)
        if not res:
            continue
        dist, key = res[0]
        margin = (res[1][0] - dist) if len(res) > 1 else 99.0
        max_d = 56.0 if knd == "web_slot" else 48.0
        if not (dist <= max_d or (dist <= 72.0 and margin >= 5.5)):
            continue
        qty = 1
        if badges and knd in ("trade_icon", "web_slot"):
            ox1, oy1, ox2, oy2 = tl["bbox"]
            bw, bh = ox2 - ox1, oy2 - oy1
            best_b = None
            for bx, by, bn in badges:
                if (ox1 + bw * 0.35 <= bx <= ox2 + bw * 0.45) and (oy1 + bh * 0.50 <= by <= oy2 + bh * 0.45):
                    d_br = abs(bx - ox2) + abs(by - oy2)
                    if best_b is None or d_br < best_b[0]:
                        best_b = (d_br, bn)
            if best_b and 1 <= best_b[1] <= 99:
                qty = best_b[1]
        it = db.items.get(key)
        if it:
            raw_hits.append((it, qty, tl.get("pot")))
    return _group_tile_hits_for_split(raw_hits)


def segment_split_web_trade_pil(img):
    """Detects red-left / green-right Offering vs Looking For trade cards and extracts occupied slots."""
    if img is None:
        return None
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None
    rgb = img.convert("RGB")
    W, H = rgb.size
    if W < 220 or H < 90 or (W / float(H)) < 1.30:
        return None
    scale = min(1.0, 480.0 / float(W))
    sw, sh = max(40, int(W * scale)), max(30, int(H * scale))
    sm = rgb.resize((sw, sh), Image.BILINEAR)
    px = sm.load()

    top_h = max(12, int(sh * 0.34))
    red_pts, grn_pts = [], []
    for y in range(top_h):
        for x in range(sw):
            r, g, b = px[x, y]
            if x < sw * 0.52 and r > 165 and g < 75 and b < 75 and (r - g) > 105:
                red_pts.append((x, y))
            elif x > sw * 0.48 and g > 125 and r < 75 and b < 85 and (g - r) > 65:
                grn_pts.append((x, y))
    if len(red_pts) < 40 or len(grn_pts) < 40:
        return None

    def _banner_box(pts):
        xs = sorted(p[0] for p in pts)
        ys = sorted(p[1] for p in pts)
        n = len(xs)
        return (xs[int(n * 0.01)], ys[int(n * 0.04)], xs[int(n * 0.99)], ys[int(n * 0.96)])

    rx1, ry1, rx2, ry2 = _banner_box(red_pts)
    gx1, gy1, gx2, gy2 = _banner_box(grn_pts)
    if (rx2 - rx1) < sw * 0.22 or (gx2 - gx1) < sw * 0.22 or rx2 >= gx1:
        return None

    def _extract_panel_slots(bx1, by1, bx2, by2):
        ox1, oy1, ox2, oy2 = int(bx1 / scale), int(by1 / scale), int(bx2 / scale), int(by2 / scale)
        pw = ox2 - ox1
        bh = max(8, oy2 - oy1)
        gx_start = ox1 + int(pw * 0.015)
        gx_end = ox2 - int(pw * 0.015)
        gw_f = gx_end - gx_start
        cw = gw_f / 6.0
        gy_start = oy2 + max(5, int(bh * 0.85))
        avail_h = max(int(cw * 2.6), H - gy_start - int(bh * 1.6))
        ch = min(cw * 1.14, avail_h / 3.0)
        if cw < 18 or ch < 18:
            return []
        out = []
        for row_i in range(3):
            for col_i in range(6):
                cx1 = int(gx_start + col_i * cw)
                cy1 = int(gy_start + row_i * ch)
                cx2 = int(gx_start + (col_i + 1) * cw)
                cy2 = int(gy_start + (row_i + 1) * ch)
                if cy2 > H - 2 or cx2 > W - 2:
                    continue
                pad_x = max(2, int((cx2 - cx1) * 0.06))
                pad_y = max(2, int((cy2 - cy1) * 0.06))
                cell = rgb.crop((cx1 + pad_x, cy1 + pad_y, cx2 - pad_x, cy2 - pad_y)).copy()
                small_c = cell.resize((20, 20), Image.BILINEAR)
                cpx = small_c.load()
                bg_r, bg_g, bg_b = cpx[1, 1]
                bright_cnt = sat_cnt = 0
                for yy in range(2, 18):
                    for xx in range(2, 18):
                        r, g, b = cpx[xx, yy]
                        if abs(r - bg_r) + abs(g - bg_g) + abs(b - bg_b) > 30:
                            bright_cnt += 1
                        if max(r, g, b) - min(r, g, b) > 28 and max(r, g, b) > 65:
                            sat_cnt += 1
                if bright_cnt < 26 and sat_cnt < 10:
                    continue
                cw_c, ch_c = cell.size
                dr = ImageDraw.Draw(cell)
                bg_col = cell.getpixel((max(1, cw_c // 10), max(1, ch_c // 10)))
                dr.rectangle((int(cw_c * 0.80), int(ch_c * 0.80), cw_c, ch_c), fill=bg_col)
                out.append({"bbox": (cx1, cy1, cx2, cy2), "kind": "web_slot", "clean_img": cell, "pot": None})
        return out

    lt = _extract_panel_slots(rx1, ry1, rx2, ry2)
    rt = _extract_panel_slots(gx1, gy1, gx2, gy2)
    return (lt, rt) if (lt and rt) else None


def detect_split_trade_in_pil(img, icon_matcher, db, qty_badges=None):
    """
    Detects full two-sided trade windows (in-game Roblox dual navy panels OR red/green Offering vs Looking For cards).
    Returns (give_hits, get_hits) when both sides contain >= 1 recognized item, else None.
    """
    if img is None or not icon_matcher or not icon_matcher.sigs or not db or not db.items:
        return None
    W, H = img.size
    if W < 220 or H < 90 or (W / float(H)) < 1.20:
        return None

    # Mode A: Red/Green Offering vs Looking For dark trade card
    web_split = segment_split_web_trade_pil(img)
    if web_split:
        lt, rt = web_split
        gh = _match_split_tile_list(lt, icon_matcher, db, qty_badges=qty_badges)
        rh = _match_split_tile_list(rt, icon_matcher, db, qty_badges=qty_badges)
        if gh and rh:
            return (gh, rh)

    # Mode B: Roblox in-game dual navy trade window (left panel = Your Offer, right panel = Their Offer)
    tiles = segment_multi_tiles_pil(img)
    trade_tiles = [t for t in tiles if t.get("kind") in ("trade_icon", "trade_bq")]
    if len(trade_tiles) >= 2:
        # Look for a genuine central divider gap separating left & right panels
        by_x = sorted(trade_tiles, key=lambda t: (t["bbox"][0] + t["bbox"][2]) * 0.5)
        best_gap = (0, None, None)
        for i in range(len(by_x) - 1):
            left_part = by_x[:i + 1]
            right_part = by_x[i + 1:]
            max_lx2 = max(t["bbox"][2] for t in left_part)
            min_rx1 = min(t["bbox"][0] for t in right_part)
            gap = min_rx1 - max_lx2
            mid_x = (max_lx2 + min_rx1) * 0.5
            if (0.34 * W <= mid_x <= 0.66 * W) and gap >= max(24, int(W * 0.075)):
                if gap > best_gap[0]:
                    best_gap = (gap, left_part, right_part)
        if best_gap[1] and best_gap[2]:
            gh = _match_split_tile_list(best_gap[1], icon_matcher, db, qty_badges=qty_badges)
            rh = _match_split_tile_list(best_gap[2], icon_matcher, db, qty_badges=qty_badges)
            if gh and rh:
                return (gh, rh)
    return None


def copy_pil_image_to_clipboard(pil_img):
    """Copies a PIL Image directly to Windows Clipboard as CF_DIB (instant Ctrl+V into Discord/chat)."""
    try:
        buf = io.BytesIO()
        pil_img.convert("RGB").save(buf, format="BMP")
        dib_data = buf.getvalue()[14:]  # Strip 14-byte BITMAPFILEHEADER -> pure CF_DIB
        CF_DIB = 8
        GMEM_MOVEABLE = 0x0002
        k32 = ctypes.windll.kernel32
        u32 = ctypes.windll.user32
        k32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        k32.GlobalAlloc.restype = ctypes.c_void_p
        k32.GlobalLock.argtypes = [ctypes.c_void_p]
        k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        k32.GlobalFree.argtypes = [ctypes.c_void_p]
        u32.OpenClipboard.argtypes = [ctypes.c_void_p]
        u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        u32.SetClipboardData.restype = ctypes.c_void_p

        h_mem = k32.GlobalAlloc(GMEM_MOVEABLE, len(dib_data))
        if not h_mem:
            return False
        ptr = k32.GlobalLock(h_mem)
        if not ptr:
            k32.GlobalFree(h_mem)
            return False
        ctypes.memmove(ptr, dib_data, len(dib_data))
        k32.GlobalUnlock(h_mem)

        if not u32.OpenClipboard(None):
            k32.GlobalFree(h_mem)
            return False
        try:
            u32.EmptyClipboard()
            res = u32.SetClipboardData(CF_DIB, h_mem)
            if not res:
                k32.GlobalFree(h_mem)
                return False
            return True
        finally:
            u32.CloseClipboard()
    except Exception:
        return False


def _load_card_font(size, bold=False):
    from PIL import ImageFont
    names = ["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]
    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for nm in names:
        p = os.path.join(win_fonts, nm)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_vector_stars(draw, x, y, pot, size=14, gap=4):
    """Draws 5 crisp vector potential stars (filled gold / hollow dark) with zero font-glyph issues."""
    for i in range(5):
        cx = x + i * (size + gap) + size / 2.0
        cy = y + size / 2.0
        r_out = size * 0.48
        r_in = size * 0.21
        pts = []
        for k in range(10):
            ang = math.radians(-90 + k * 36)
            rad = r_out if (k % 2 == 0) else r_in
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        if i < pot:
            draw.polygon(pts, fill="#f5b83d", outline="#ffd66b")
        else:
            draw.polygon(pts, fill="#222633", outline="#4a5064")


def _clean_card_text(s):
    """Strips non-BMP emoji characters that Pillow Segoe UI renders as empty boxes."""
    if not s:
        return ""
    s = str(s).replace("★", "*").replace("☆", "")
    out = []
    for ch in s:
        cp = ord(ch)
        if cp <= 0x26FF or (0x2700 <= cp <= 0x27BF and ch in "✓✗✕✔✖✦★☆"):
            if ch in "★☆💡⚠💎⚖📸📋🎒🤝📈":
                continue
            out.append(ch)
        elif cp < 0x10000 and not (0xD800 <= cp <= 0xDFFF):
            out.append(ch)
    return re.sub(r"\s{2,}", " ", "".join(out)).strip()


def _hex_to_rgb(hx, fallback=(245, 184, 61)):
    try:
        hx = hx.lstrip("#")
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))
    except Exception:
        return fallback


def render_item_share_card_pil(item, ev, wax_slots=None, pot=5, wax_odds=None, icon_pil=None, lang="en"):
    """Renders a sleek, crisp dark PNG summary card for any inspected Beequip/Cub/Voucher/Sticker."""
    from PIL import Image, ImageDraw
    en = (lang == "en")
    W = 680
    is_bq = (item.get("type") == "beequip")
    has_ev = bool(is_bq and ev and ev.get("wax_ev"))
    tip_txt = _clean_card_text((wax_odds or {}).get("badge", "") or (wax_odds or {}).get("tip", "")) if is_bq else ""
    note_txt = _clean_card_text((ev or {}).get("why", "") or (ev or {}).get("label", ""))
    sub_txt = _clean_card_text((ev or {}).get("extra", "") or (ev or {}).get("note", ""))

    H = 264 + (62 if has_ev else 0) + (34 if tip_txt else 0) + (22 if sub_txt else 0)
    img = Image.new("RGB", (W, H), "#0d0f14")
    dr = ImageDraw.Draw(img)

    # Outer card panel + left accent bar
    accent_hex = "#f5b83d"
    if is_bq and ev:
        if ev.get("is_impossible"):
            accent_hex = "#ef4444"
        elif has_ev:
            accent_hex = "#a855f7"
        elif (ev.get("lo") or 0) >= 20:
            accent_hex = "#22c55e"
    else:
        lo_v = float((ev or {}).get("lo") or item.get("low") or 0)
        if lo_v >= 20:
            accent_hex = "#22c55e"
        elif lo_v >= 5:
            accent_hex = "#5865f2"

    dr.rounded_rectangle((10, 10, W - 10, H - 10), radius=16, fill="#151822", outline="#2a2f42", width=2)
    dr.rounded_rectangle((18, 22, 24, H - 22), radius=3, fill=accent_hex)

    f_meta = _load_card_font(12, bold=True)
    f_name = _load_card_font(24, bold=True)
    f_lbl = _load_card_font(12, bold=True)
    f_val = _load_card_font(28, bold=True)
    f_mid = _load_card_font(15, bold=True)
    f_sub = _load_card_font(13, bold=False)

    # Icon box
    ix, iy = 40, 26
    dr.rounded_rectangle((ix, iy, ix + 68, iy + 68), radius=12, fill="#1d2230", outline="#2e3449", width=1)
    if icon_pil is not None:
        try:
            ic = icon_pil.convert("RGBA")
            ic.thumbnail((56, 56), Image.LANCZOS)
            ox = ix + (68 - ic.width) // 2
            oy = iy + (68 - ic.height) // 2
            img.paste(ic, (ox, oy), ic)
        except Exception:
            pass

    # Title + category + stars/waxes
    tx = 122
    cat_s = _clean_card_text(tr_cat(item.get("category", "")).upper())
    dr.text((tx, 26), f"{cat_s}  •  VALUE ESTIMATE", font=f_meta, fill="#8b94a8")
    dr.text((tx, 44), _clean_card_text(item.get("name", ""))[:32], font=f_name, fill="#f3f5f8")
    if is_bq:
        _draw_vector_stars(dr, tx, 78, int(pot or 0), size=14, gap=4)
        w_cnt = sum(1 for s in (wax_slots or []) if s)
        c_cnt = sum(1 for s in (wax_slots or []) if s == "caustic")
        if w_cnt == 0:
            w_desc = "0/5 Unwaxed"
        elif c_cnt:
            w_desc = f"{w_cnt}/5 ({c_cnt} Caustic)"
        else:
            w_desc = f"{w_cnt}/5 Waxed"
        dr.text((tx + 98, 77), f"•  {w_desc}", font=f_sub, fill="#a5b4fc" if c_cnt else "#9ca3b5")
    else:
        dem = _clean_card_text(pretty_demand(item.get("demand", "")))
        if dem:
            dr.text((tx, 77), f"Demand: {dem}", font=f_sub, fill="#9ca3b5")

    # Main value boxes
    y = 112
    price_str = _clean_card_text((ev or {}).get("stat_price_str") or (ev or {}).get("price_str") or (ev or {}).get("trade_disp") or item.get("price_pretty") or "—")
    if is_bq:
        show_turp = bool((ev or {}).get("show_turp"))
        b1_lbl = _clean_card_text((ev or {}).get("stat_title") or ("IF 5/5 WAXED" if has_ev else "ROLLED STATS"))
        b1_x2 = 424 if show_turp else (W - 26)
        dr.rounded_rectangle((40, y, b1_x2, y + 76), radius=12, fill="#11141c", outline="#282d3f", width=1)
        dr.text((54, y + 10), b1_lbl[:34], font=f_lbl, fill="#8b94a8")
        dr.text((54, y + 31), price_str[:24], font=f_val, fill=accent_hex if not has_ev else "#f5b83d")

        if show_turp:
            dr.rounded_rectangle((438, y, W - 26, y + 76), radius=12, fill="#11141c", outline="#282d3f", width=1)
            t_lbl = _clean_card_text((ev or {}).get("turp_title") or f"TURPENTINE ({int(pot or 0)}*)")
            dr.text((452, y + 10), t_lbl[:22], font=f_lbl, fill="#8b94a8")
            t_str = _clean_card_text((ev or {}).get("turp_price_str") or "—")
            t_col = "#22c55e" if (ev or {}).get("turp_better") else "#cbd5e1"
            dr.text((452, y + 34), t_str[:18], font=_load_card_font(20, bold=True), fill=t_col)
    else:
        dr.rounded_rectangle((40, y, W - 26, y + 76), radius=12, fill="#11141c", outline="#282d3f", width=1)
        dr.text((54, y + 10), "LIVE MARKET VALUE", font=f_lbl, fill="#8b94a8")
        dr.text((54, y + 31), price_str[:34], font=f_val, fill=accent_hex)
    y += 88

    # Optional Open-Slots Wax EV Highlight Box
    if has_ev:
        we = ev["wax_ev"]
        dr.rounded_rectangle((40, y, W - 26, y + 54), radius=10, fill="#1c1630", outline="#7c3aed", width=2)
        we_title = _clean_card_text(we.get("badge") or we.get("title") or "Open Wax Slots EV")
        we_p = _clean_card_text(we.get("ev_str") or we.get("price_str") or "")
        we_sub = _clean_card_text(we.get("detail") or we.get("sub") or "")
        dr.text((54, y + 8), we_title[:42], font=f_lbl, fill="#c4b5fd")
        dr.text((54, y + 27), we_sub[:60], font=f_sub, fill="#9ca3b5")
        f_evp = _load_card_font(20, bold=True)
        tw = dr.textlength(we_p, font=f_evp)
        dr.text((W - 40 - tw, y + 13), we_p, font=f_evp, fill="#d8b4fe")
        y += 64

    # Details / Stats summary
    if note_txt:
        dr.text((42, y), note_txt[:74], font=f_mid, fill="#e2e8f0")
        y += 22
    if sub_txt:
        dr.text((42, y), sub_txt[:84], font=f_sub, fill="#8b94a8")
        y += 20
    if tip_txt:
        dr.rounded_rectangle((40, y + 2, W - 26, y + 28), radius=7, fill="#1a1f2e", outline="#2c344a", width=1)
        dr.text((52, y + 7), tip_txt[:76], font=f_lbl, fill="#fbbf24")
        y += 34

    # Footer
    today_s = datetime.now().strftime("%Y-%m-%d")
    dr.line((40, H - 36, W - 26, H - 36), fill="#242938", width=1)
    dr.text((40, H - 29), f"BSS Value Inspector v{APP_VERSION}  •  Bee Swarm Simulator", font=f_lbl, fill="#64748b")
    rt = f"Live Est.  {today_s}"
    rw = dr.textlength(rt, font=f_lbl)
    dr.text((W - 26 - rw, H - 29), rt, font=f_lbl, fill="#64748b")
    return img


def render_trade_share_card_pil(give_list, get_list, info, lang="en"):
    """Renders a sleek, crisp dark PNG trade verdict card for instant Ctrl+V sharing."""
    from PIL import Image, ImageDraw
    W = 720
    max_rows = max(len(give_list), len(get_list), 1)
    shown_rows = min(max_rows, 8)
    extra_hint = bool(info.get("hint"))
    extra_bal = bool(info.get("balance_hint"))
    H = 192 + shown_rows * 24 + (24 if max_rows > 8 else 0) + (24 if extra_hint else 0) + (24 if extra_bal else 0)

    img = Image.new("RGB", (W, H), "#0d0f14")
    dr = ImageDraw.Draw(img)

    col_hex = {"GOLD": "#f5b83d", "GREEN": "#22c55e", "RED": "#ef4444", "MUTED": "#94a3b8"}.get(info.get("color", "GOLD"), "#f5b83d")
    dr.rounded_rectangle((10, 10, W - 10, H - 10), radius=16, fill="#151822", outline="#2a2f42", width=2)
    dr.rounded_rectangle((18, 22, 24, H - 22), radius=3, fill=col_hex)

    f_lbl = _load_card_font(12, bold=True)
    f_ver = _load_card_font(22, bold=True)
    f_sum = _load_card_font(16, bold=True)
    f_row = _load_card_font(13, bold=False)
    f_rowb = _load_card_font(13, bold=True)

    # Header Verdict
    dr.text((40, 22), "TRADE CALCULATOR VERDICT", font=f_lbl, fill="#8b94a8")
    dr.text((40, 39), _clean_card_text(info.get("verdict", ""))[:52], font=f_ver, fill=col_hex)

    # Progress bar
    bx1, bx2, by1, by2 = 40, W - 26, 74, 84
    dr.rounded_rectangle((bx1, by1, bx2, by2), radius=5, fill="#2c1d24")
    fill_w = max(14, int((bx2 - bx1) * float(info.get("prog", 0.5))))
    dr.rounded_rectangle((bx1, by1, bx1 + fill_w, by2), radius=5, fill=col_hex)

    # Two columns: YOU GIVE vs YOU GET
    cy = 98
    col_w = (W - 78) // 2
    c1x, c2x = 40, 40 + col_w + 12
    box_h = 44 + shown_rows * 24 + (20 if max_rows > 8 else 0)

    for cx, title, accent, total_s, arr in [
        (c1x, "YOU GIVE", "#ef4444", fmt_signs(info["g_lo"], info["g_hi"]), give_list),
        (c2x, "YOU GET", "#22c55e", fmt_signs(info["r_lo"], info["r_hi"]), get_list),
    ]:
        dr.rounded_rectangle((cx, cy, cx + col_w, cy + box_h), radius=11, fill="#11141c", outline="#272d3e", width=1)
        dr.text((cx + 12, cy + 10), title, font=f_lbl, fill=accent)
        tw = dr.textlength(total_s, font=f_sum)
        dr.text((cx + col_w - 12 - tw, cy + 8), total_s, font=f_sum, fill="#f3f5f8")
        dr.line((cx + 12, cy + 32, cx + col_w - 12, cy + 32), fill="#232838", width=1)
        ry = cy + 38
        if not arr:
            dr.text((cx + 12, ry), "— Empty —", font=f_row, fill="#64748b")
        else:
            for item_x in arr[:8]:
                nm = _clean_card_text(item_x.get("name", ""))
                if len(nm) > 25:
                    nm = nm[:24] + "…"
                dp = _clean_card_text(item_x.get("disp", ""))
                dr.text((cx + 12, ry), nm, font=f_row, fill="#e2e8f0")
                dw = dr.textlength(dp, font=f_rowb)
                dr.text((cx + col_w - 12 - dw, ry), dp, font=f_rowb, fill="#cbd5e1")
                ry += 24
            if len(arr) > 8:
                dr.text((cx + 12, ry), f"+ {len(arr) - 8} more item(s)...", font=f_lbl, fill="#8b94a8")

    fy = cy + box_h + 10
    if extra_hint:
        dr.text((40, fy), _clean_card_text(info["hint"])[:90], font=f_lbl, fill="#f5b83d")
        fy += 22
    if extra_bal:
        dr.text((40, fy), _clean_card_text(info["balance_hint"])[:90], font=f_lbl, fill="#93c5fd")
        fy += 22

    today_s = datetime.now().strftime("%Y-%m-%d")
    dr.line((40, H - 34, W - 26, H - 34), fill="#242938", width=1)
    dr.text((40, H - 27), f"BSS Value Inspector v{APP_VERSION}  •  Trade Calculator", font=f_lbl, fill="#64748b")
    rw = dr.textlength(today_s, font=f_lbl)
    dr.text((W - 26 - rw, H - 27), today_s, font=f_lbl, fill="#64748b")
    return img


def render_trade_ad_card_pil(give_list, get_list, info, icon_loader=None, lang="en"):
    """Renders a clean OFFERING / LOOKING FOR trade post PNG card (with item icons, no WIN/LOSE verdict)."""
    from PIL import Image, ImageDraw
    W = 740
    max_rows = max(len(give_list), len(get_list), 1)
    shown_rows = min(max_rows, 8)
    row_h = 30
    H = 148 + shown_rows * row_h + (22 if max_rows > 8 else 0)

    img = Image.new("RGB", (W, H), "#0f1218")
    dr = ImageDraw.Draw(img)

    # Subtle slate utility frame
    dr.rounded_rectangle((10, 10, W - 10, H - 10), radius=12, fill="#161a23", outline="#2a3142", width=2)

    f_hdr = _load_card_font(13, bold=True)
    f_title = _load_card_font(18, bold=True)
    f_sum = _load_card_font(14, bold=True)
    f_row = _load_card_font(13, bold=False)
    f_rowb = _load_card_font(13, bold=True)
    f_meta = _load_card_font(11, bold=True)

    en = (lang == "en")
    dr.text((26, 22), "TRADE OFFER" if en else "ОБЪЯВЛЕНИЕ О ТРЕЙДЕ", font=f_title, fill="#eef2f8")
    today_s = datetime.now().strftime("%Y-%m-%d")
    rw_top = dr.textlength(today_s, font=f_meta)
    dr.text((W - 26 - rw_top, 28), today_s, font=f_meta, fill="#7c879d")

    cy = 56
    col_w = (W - 64) // 2
    c1x, c2x = 26, 26 + col_w + 12
    box_h = 44 + shown_rows * row_h + (20 if max_rows > 8 else 0)

    for cx, title, accent, total_s, arr in [
        (c1x, "OFFERING" if en else "ОТДАЮ", "#f59e0b", fmt_signs(info["g_lo"], info["g_hi"]), give_list),
        (c2x, "LOOKING FOR" if en else "ИЩУ", "#34d399", fmt_signs(info["r_lo"], info["r_hi"]), get_list),
    ]:
        dr.rounded_rectangle((cx, cy, cx + col_w, cy + box_h), radius=10, fill="#11141c", outline="#262d3d", width=1)
        dr.rounded_rectangle((cx + 10, cy + 10, cx + 14, cy + 28), radius=2, fill=accent)
        dr.text((cx + 22, cy + 11), title, font=f_hdr, fill=accent)
        tw = dr.textlength(total_s, font=f_sum)
        dr.text((cx + col_w - 12 - tw, cy + 10), total_s, font=f_sum, fill="#e2e8f0")
        dr.line((cx + 10, cy + 36, cx + col_w - 10, cy + 36), fill="#222838", width=1)

        ry = cy + 42
        if not arr:
            dr.text((cx + 14, ry + 4), "Open to offers" if en else "Жду предложения", font=f_row, fill="#748099")
        else:
            for item_x in arr[:8]:
                tx_off = cx + 12
                if icon_loader is not None:
                    ic = icon_loader(item_x.get("key", ""))
                    if ic is not None:
                        try:
                            ic2 = ic.convert("RGBA")
                            ic2.thumbnail((22, 22), Image.LANCZOS)
                            img.paste(ic2, (cx + 12, ry + (24 - ic2.height) // 2), ic2)
                            tx_off = cx + 40
                        except Exception:
                            pass
                nm = _clean_card_text(item_x.get("name", ""))
                max_ch = 22 if tx_off > cx + 20 else 26
                if len(nm) > max_ch:
                    nm = nm[:max_ch - 1] + "…"
                dp = _clean_card_text(item_x.get("disp", ""))
                dr.text((tx_off, ry + 4), nm, font=f_row, fill="#e5eaf3")
                dw = dr.textlength(dp, font=f_rowb)
                dr.text((cx + col_w - 12 - dw, ry + 4), dp, font=f_rowb, fill="#9fb0c9")
                ry += row_h
            if len(arr) > 8:
                dr.text((cx + 14, ry + 2), f"+ {len(arr) - 8} more...", font=f_meta, fill="#7c879d")

    dr.text((26, H - 30), f"BSS Value Inspector v{APP_VERSION}", font=f_meta, fill="#64748b")
    rt = "Est. values in Star Signs" if en else "Оценка в Star Signs"
    rw = dr.textlength(rt, font=f_meta)
    dr.text((W - 26 - rw, H - 30), rt, font=f_meta, fill="#64748b")
    return img


# ───────────── Roblox API и лёгкое чтение логов ─────────────
user_cache, log_pos, log_bufs, log_last_seen = {}, {}, {}, {}


def fmt_account_date(iso):
    try:
        return datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S").strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        return "—"


def client_label(path):
    m = re.search(r"(\d{8})T(\d{6})Z", os.path.basename(path))
    if m:
        t = m.group(2)
        return f"Старт {t[:2]}:{t[2:4]}:{t[4:]} UTC"
    return os.path.basename(path)[-22:]


def get_roblox_user(user_id):
    if user_id in user_cache:
        return user_cache[user_id]
    info = {"name": "Ошибка API", "display": "—", "created": "—"}
    req = urllib.request.Request(f"https://users.roblox.com/v1/users/{int(user_id)}", headers={"User-Agent": "BSSInspector/5.0"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            info = {
                "name": data.get("name", "Не найден"),
                "display": data.get("displayName", "—"),
                "created": fmt_account_date(data.get("created", "")),
            }
            user_cache[user_id] = info
            break
        except urllib.error.HTTPError as err:
            if err.code == 429:
                time.sleep(1.2)
                continue
            break
        except Exception:
            time.sleep(0.8)
    return info


def _set_tool_window_no_anim(win, no_activate=False):
    """Помечает вспомогательное окно как WS_EX_TOOLWINDOW и отключает DWM-анимации показа/скрытия,
    чтобы Windows 11 DWM / NVIDIA 144Hz MPO не переключал DirectFlip-плоскости поверх DirectX-игр."""
    try:
        win.update_idletasks()
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        GWL_EXSTYLE = -20
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_APPWINDOW = 0x00040000
        WS_EX_NOACTIVATE = 0x08000000
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        new_ex = (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
        if no_activate:
            new_ex |= WS_EX_NOACTIVATE
        if new_ex != ex:
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_ex)
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 3, ctypes.byref(val), ctypes.sizeof(val))  # DWMWA_TRANSITIONS_FORCEDISABLED
    except Exception:
        pass


# ───────────── Оверлей выделения области мышкой (Рамка) ─────────────
class SnipOverlay:
    """
    Непрозрачный (без WS_EX_LAYERED и без fullscreen DirectFlip!) оверлей на базе замороженного снимка экрана:
    - высота на 1px меньше экрана (vh - 1) + WS_EX_TOOLWINDOW + DWMWA_TRANSITIONS_FORCEDISABLED:
      Windows 11 DWM никогда не классифицирует окно как Fullscreen DirectFlip takeover поверх Roblox 144Hz!
    - рисуется полностью скрытым (withdraw -> PhotoImage -> deiconify), без чёрной вспышки кадра.
    """
    _DIM_LUT = [((i * 170) >> 8) for i in range(256)] * 3

    def __init__(self, root, theme, on_done, screen_img=None):
        self.root = root
        self.theme = theme
        self.on_done = on_done
        self.start_x = self.start_y = 0
        self.rect_id = None
        self.size_id = None
        self.banner_bg_id = None
        self._done_called = False
        self._full_img = screen_img
        self._bg_photo = None

        self.vx, self.vy, self.vw, self.vh = get_virtual_screen_rect()
        # На 1px ниже полного монитора: гарантированно отключает Windows DWM Fullscreen Independent Flip / MPO handover!
        self._ov_h = max(120, self.vh - 1)
        if self._full_img is None:
            try:
                from PIL import ImageGrab
                self._full_img = ImageGrab.grab(include_layered_windows=False, all_screens=True).convert("RGB")
            except Exception:
                self._full_img = None

        self.win = tk.Toplevel(root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.geometry(f"{self.vw}x{self._ov_h}+{self.vx}+{self.vy}")
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#0a0d12", cursor="crosshair")

        self.canvas = tk.Canvas(self.win, bg="#0a0d12", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)

        if self._full_img is not None:
            try:
                from PIL import Image as _PILImage, ImageTk as _ImageTk
                disp_img = self._full_img
                if disp_img.size != (self.vw, self.vh):
                    disp_img = disp_img.resize((self.vw, self.vh), _PILImage.Resampling.BILINEAR)
                if disp_img.height > self._ov_h:
                    disp_img = disp_img.crop((0, 0, self.vw, self._ov_h))
                dimmed = disp_img.point(self._DIM_LUT)
                self._bg_photo = _ImageTk.PhotoImage(dimmed)
                self.canvas.create_image(0, 0, anchor="nw", image=self._bg_photo)
            except Exception:
                self._bg_photo = None

        sw = root.winfo_screenwidth()
        bx = sw // 2 - self.vx
        by = 44 - self.vy
        hint_txt = (
            "Drag around any item card  •  Esc / Right-click to cancel"
            if CURRENT_LANG == "en"
            else "Обведите мышкой любую карточку предмета  •  Esc / правый клик — отмена"
        )
        self.banner_bg_id = self.canvas.create_rectangle(
            bx - 275, by - 18, bx + 275, by + 18,
            fill="#111318", outline=theme["PRIMARY"], width=1,
        )
        self.canvas.create_text(
            bx, by, text=hint_txt, fill=theme["GOLD"], font=(FONT, 12, "bold"),
        )

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._cancel)
        self.win.bind("<Escape>", self._cancel)
        _set_tool_window_no_anim(self.win, no_activate=False)
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def _finish(self, rect):
        if self._done_called:
            return
        self._done_called = True
        pre_img = None
        if rect and self._full_img is not None:
            try:
                x, y, w, h = rect
                fw, fh = self._full_img.size
                sx = fw / float(max(1, self.vw))
                sy = fh / float(max(1, self.vh))
                cx1 = max(0, min(fw - 1, int(round((x - self.vx) * sx))))
                cy1 = max(0, min(fh - 1, int(round((y - self.vy) * sy))))
                cx2 = max(cx1 + 1, min(fw, int(round((x - self.vx + w) * sx))))
                cy2 = max(cy1 + 1, min(fh, int(round((y - self.vy + h) * sy))))
                pre_img = self._full_img.crop((cx1, cy1, cx2, cy2)).copy()
            except Exception:
                pre_img = None
        self._full_img = None
        self._bg_photo = None
        try:
            self.win.destroy()
        except Exception:
            pass
        self.on_done(rect, pre_img)

    def _on_press(self, event):
        self.start_x, self.start_y = event.x_root, event.y_root
        cx, cy = event.x, event.y
        self.rect_id = self.canvas.create_rectangle(
            cx, cy, cx, cy, outline=self.theme["GOLD"], width=2, fill="",
        )
        self.size_id = self.canvas.create_text(
            cx + 8, cy - 12, text="", fill=self.theme["GOLD"], font=(FONT, 10, "bold"), anchor="w"
        )

    def _on_drag(self, event):
        if not self.rect_id:
            return
        x0, y0 = self.start_x - self.vx, self.start_y - self.vy
        x1, y1 = event.x, event.y
        self.canvas.coords(self.rect_id, x0, y0, x1, y1)
        w, h = abs(event.x_root - self.start_x), abs(event.y_root - self.start_y)
        self.canvas.coords(self.size_id, min(x0, x1) + 6, max(18, min(y0, y1) - 12))
        self.canvas.itemconfigure(self.size_id, text=f"{w} × {h}")

    def _on_release(self, event):
        if not self.rect_id:
            return
        x1, y1 = min(self.start_x, event.x_root), min(self.start_y, event.y_root)
        x2, y2 = max(self.start_x, event.x_root), max(self.start_y, event.y_root)
        w, h = x2 - x1, y2 - y1
        self._finish((x1, y1, w, h) if (w >= 25 and h >= 25) else None)

    def _cancel(self, _event=None):
        self._finish(None)


# ───────────── Окно настройки горячих клавиш (для ноутбуков) ─────────────
def vk_to_name(vk):
    if 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x30 <= vk <= 0x39:
        return chr(vk)
    if 0x70 <= vk <= 0x7B:
        return f"F{vk - 0x6F}"
    names = {0xC0: "`", 0x20: "Space", 0x09: "Tab", 0x2D: "Insert", 0x24: "Home", 0x23: "End"}
    return names.get(vk, f"Key{vk}")


def format_hotkey(mod, vk):
    parts = []
    if mod & MOD_CONTROL:
        parts.append("Ctrl")
    if mod & MOD_ALT:
        parts.append("Alt")
    if mod & MOD_SHIFT:
        parts.append("Shift")
    parts.append(vk_to_name(vk))
    return "+".join(parts)


class HotkeyDialog:
    def __init__(self, parent, theme, cur_snip, cur_scan, on_save):
        self.on_save = on_save
        self.snip = dict(cur_snip)
        self.scan = dict(cur_scan)
        self.capturing = None

        en = (CURRENT_LANG == "en")
        self.win = tk.Toplevel(parent)
        self.win.title("Hotkey Settings" if en else "Горячие клавиши")
        self.win.geometry("380x272")
        self.win.resizable(False, False)
        self.win.configure(bg=theme["BG"])
        self.win.attributes("-topmost", True)
        self.win.transient(parent)
        self.win.grab_set()
        _apply_dwm_dark_titlebar(self.win, theme["BG"], theme["TEXT"])
        if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
            try:
                self.win.iconbitmap(APP_ICON_ICO)
            except Exception:
                pass
        tk.Label(
            self.win, text="Hotkey Settings" if en else "Настройка горячих клавиш", bg=theme["BG"], fg=theme["GOLD"],
            font=(FONT, 12, "bold"),
        ).pack(anchor="w", padx=16, pady=(14, 4))
        tk.Label(
            self.win,
            text=(
                "Alt+letter works best on laptops (no Fn needed).\nWorks on any keyboard layout."
                if en
                else "На ноутбуках лучше использовать Alt+буква (без Fn).\nРаботает и на русской, и на английской раскладке."
            ),
            bg=theme["BG"], fg=theme["MUTED"], font=(FONT, 8), justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 10))

        self.snip_var = tk.StringVar(value=self.snip["label"])
        self.scan_var = tk.StringVar(value=self.scan["label"])

        for key_id, lbl, var in [
            ("snip", "Scan Area:" if en else "Выделить область:", self.snip_var),
            ("scan", "Quick Scan:" if en else "Быстрый скан:", self.scan_var),
        ]:
            row = tk.Frame(self.win, bg=theme["PANEL"], highlightthickness=1, highlightbackground=theme["BORDER"])
            row.pack(fill="x", padx=16, pady=4)
            tk.Label(row, text=lbl, bg=theme["PANEL"], fg=theme["TEXT"], font=(FONT, 9), padx=10, pady=7).pack(side="left")
            btn = tk.Button(
                row, textvariable=var, relief="flat", bd=0, cursor="hand2",
                bg=theme["SELECT"], fg=theme["PRIMARY"], font=(FONT, 9, "bold"), padx=12, pady=4,
                command=lambda k=key_id: self._start_capture(k),
            )
            btn.pack(side="right", padx=8, pady=4)

        self.hint_var = tk.StringVar(
            value="Click a hotkey button, then press a new combination" if en else "Нажмите на клавишу справа, затем зажмите новое сочетание"
        )
        tk.Label(self.win, textvariable=self.hint_var, bg=theme["BG"], fg=theme["PRIMARY"], font=(FONT, 8)).pack(pady=(6, 6))

        foot = tk.Frame(self.win, bg=theme["BG"])
        foot.pack(fill="x", padx=16, pady=(2, 10))
        tk.Button(
            foot, text="Reset (Alt+Q / Alt+X)" if en else "Сбросить (Alt+Q / Alt+X)", relief="flat", bd=0, cursor="hand2",
            bg=theme["PANEL_ALT"], fg=theme["MUTED"], font=(FONT, 8), padx=8, pady=5,
            command=self._reset_defaults,
        ).pack(side="left")
        tk.Button(
            foot, text="Save" if en else "Сохранить", relief="flat", bd=0, cursor="hand2",
            bg=theme["PRIMARY"], fg=theme["BG"], font=(FONT, 9, "bold"), padx=14, pady=5,
            command=self._save,
        ).pack(side="right")

        self.win.bind("<KeyPress>", self._on_key)

    def _start_capture(self, target):
        en = (CURRENT_LANG == "en")
        self.capturing = target
        (self.snip_var if target == "snip" else self.scan_var).set("Press keys…" if en else "Нажмите клавиши…")
        self.hint_var.set(
            "Press a key combo (e.g. Alt+Q, Ctrl+1, F4)…" if en
            else "Нажмите нужное сочетание (например Alt+Q, Ctrl+1, F4)…"
        )

    def _on_key(self, event):
        if not self.capturing:
            return
        en = (CURRENT_LANG == "en")
        vk = event.keycode
        # Игнорируем нажатие одних лишь модификаторов (Ctrl, Alt, Shift)
        if vk in (16, 17, 18, 91, 92, 160, 161, 162, 163, 164, 165):
            return
        mod = 0
        if event.state & 0x0004:
            mod |= MOD_CONTROL
        if event.state & 0x20000 or event.state & 0x0008:
            mod |= MOD_ALT
        if event.state & 0x0001:
            mod |= MOD_SHIFT
        # Защитим буквы/цифры без модификаторов (иначе нельзя будет печатать!)
        if mod == 0 and not (0x70 <= vk <= 0x7B):
            self.hint_var.set(
                "Hold Alt, Ctrl, or Shift for letters/numbers!" if en
                else "Для букв и цифр зажмите Alt, Ctrl или Shift!"
            )
            return
        lbl = format_hotkey(mod, vk)
        entry = {"mod": mod, "vk": vk, "label": lbl}
        if self.capturing == "snip":
            self.snip = entry
            self.snip_var.set(lbl)
        else:
            self.scan = entry
            self.scan_var.set(lbl)
        self.capturing = None
        self.hint_var.set(
            f"Set to: {lbl}. Click Save." if en else f"Задано: {lbl}. Нажмите «Сохранить»."
        )

    def _reset_defaults(self):
        self.snip = dict(DEFAULT_SETTINGS["snip_hotkey"])
        self.scan = dict(DEFAULT_SETTINGS["scan_hotkey"])
        self.snip_var.set(self.snip["label"])
        self.scan_var.set(self.scan["label"])
        self.capturing = None

    def _save(self):
        en = (CURRENT_LANG == "en")
        if self.snip["mod"] == self.scan["mod"] and self.snip["vk"] == self.scan["vk"]:
            self.hint_var.set(
                "Hotkeys must be different!" if en else "Сочетания клавиш должны отличаться!"
            )
            return
        self.capturing = None
        self.win.destroy()
        self.on_save(self.snip, self.scan)


# ═════════════════════════════════════════════════════════════════════════════
#  v1.0 — ULTRA-LIGHT DISCORD PHOENIX UI + CLEAN INSTALLER & UNINSTALLER
# ═════════════════════════════════════════════════════════════════════════════

APP_ICON_ICO = globals().get("BSS_APP_ICON_ICO") or os.path.join(APP_DIR, "assets", "app_icon.ico")
APP_ICON_PNG = globals().get("BSS_APP_ICON_PNG") or os.path.join(APP_DIR, "assets", "app_icon.png")
INSTALLED_EXE_PATH = os.path.join(INSTALL_DIR, "BSS_Value_Inspector.exe")
UNINSTALL_REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BSSValueInspector"


def _sh_folder_path(csidl, fallback=""):
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
            return buf.value
    except Exception:
        pass
    return fallback


def is_running_from_install_dir():
    if not IS_FROZEN:
        return True
    try:
        return os.path.abspath(sys.executable).lower() == os.path.abspath(INSTALLED_EXE_PATH).lower()
    except Exception:
        return False


def _desktop_and_start_lnk_paths():
    desktop = _sh_folder_path(0x0010, os.path.join(os.path.expanduser("~"), "Desktop"))
    start_p = _sh_folder_path(
        0x0002,
        os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs"),
    )
    return (
        os.path.join(desktop, "BSS Value Inspector.lnk"),
        os.path.join(start_p, "BSS Value Inspector.lnk"),
    )


def get_install_status():
    d_lnk, s_lnk = _desktop_and_start_lnk_paths()
    return {
        "is_frozen": IS_FROZEN,
        "installed_in_dir": is_running_from_install_dir(),
        "installed_in_appdata": is_running_from_install_dir(),
        "exe_installed": os.path.isfile(INSTALLED_EXE_PATH),
        "has_desktop_shortcut": os.path.isfile(d_lnk),
        "has_start_shortcut": os.path.isfile(s_lnk),
        "current_exe": sys.executable if IS_FROZEN else os.path.abspath(globals().get("__file__", "")),
        "install_dir": INSTALL_DIR,
        "installed_exe": INSTALLED_EXE_PATH,
    }


def register_windows_uninstall(exe_path):
    """Регистрирует приложение в «Параметры → Приложения» и «Пуск → Удалить» (HKCU, без прав админа)."""
    try:
        size_kb = max(1024, int(os.path.getsize(exe_path) // 1024)) if os.path.isfile(exe_path) else 22000
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_KEY) as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "BSS Value Inspector")
            winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, APP_VERSION)
            winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, "BSS Value Inspector")
            winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, os.path.dirname(exe_path))
            winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, f"{exe_path},0")
            winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ, f'"{exe_path}" --uninstall')
            winreg.SetValueEx(k, "URLInfoAbout", 0, winreg.REG_SZ, "https://kmita6e-a11y.github.io/Bss_Value_Inspector/")
            winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)
    except Exception:
        pass


def unregister_windows_uninstall():
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_REG_KEY)
    except Exception:
        pass


def _is_downloads_or_temp_exe(path):
    if not path:
        return False
    low = os.path.abspath(path).lower()
    home = os.path.expanduser("~").lower()
    checks = [
        os.path.join(home, "downloads"),
        os.path.join(home, "desktop"),
        _sh_folder_path(0x0010, "").lower(),
        tempfile.gettempdir().lower(),
    ]
    return any(c and low.startswith(c) for c in checks)


def install_app_and_shortcuts(create_desktop=True, create_start_menu=True):
    """Устанавливает .exe в C:\\Users\\<Имя>\\BSS Value Inspector, создаёт ярлыки + Uninstall и регистрирует в Windows."""
    os.makedirs(INSTALL_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    target = INSTALLED_EXE_PATH
    args_str = ""
    icon_loc = f"{target},0"
    cleanup_src = ""

    if IS_FROZEN:
        cur_exe = os.path.abspath(sys.executable)
        if cur_exe.lower() != os.path.abspath(target).lower():
            tmp = target + ".inst.tmp"
            shutil.copy2(cur_exe, tmp)
            os.replace(tmp, target)
            if _is_downloads_or_temp_exe(cur_exe):
                cleanup_src = cur_exe
    else:
        local_exe = os.path.join(APP_DIR, "BSS_Value_Inspector.exe")
        if os.path.isfile(local_exe):
            tmp = target + ".inst.tmp"
            shutil.copy2(local_exe, tmp)
            os.replace(tmp, target)
        else:
            target = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.isfile(target):
                target = sys.executable
            args_str = f'"{os.path.join(APP_DIR, "launcher.pyw")}"'
            icon_dst = os.path.join(INSTALL_DIR, "app_icon.ico")
            if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
                shutil.copy2(APP_ICON_ICO, icon_dst)
                icon_loc = f"{icon_dst},0"
            else:
                icon_loc = f"{target},0"

    # Подчищаем старый .exe из скрытой AppData (если остался от legacy v16/v17)
    legacy_exe = os.path.join(DATA_DIR, "BSS_Value_Inspector.exe")
    if os.path.isfile(legacy_exe) and os.path.abspath(legacy_exe).lower() != os.path.abspath(target).lower():
        try:
            os.remove(legacy_exe)
        except Exception:
            pass

    d_lnk, s_lnk = _desktop_and_start_lnk_paths()
    u_lnk = os.path.join(INSTALL_DIR, "Uninstall BSS Value Inspector.lnk")
    ps_lines = ["$ws = New-Object -ComObject WScript.Shell"]
    work_dir = os.path.dirname(target)

    def _add_lnk(lnk_path, t_path=target, a_str=args_str, desc="BSS Value Inspector — Bee Swarm Simulator Value & Wax EV Tool", ic_loc=icon_loc):
        lp = lnk_path.replace("'", "''")
        tp = t_path.replace("'", "''")
        wd = work_dir.replace("'", "''")
        ic = ic_loc.replace("'", "''")
        ar = a_str.replace("'", "''")
        ds = desc.replace("'", "''")
        ps_lines.append(f"$s = $ws.CreateShortcut('{lp}')")
        ps_lines.append(f"$s.TargetPath = '{tp}'")
        if ar:
            ps_lines.append(f"$s.Arguments = '{ar}'")
        ps_lines.append(f"$s.WorkingDirectory = '{wd}'")
        ps_lines.append(f"$s.IconLocation = '{ic}'")
        ps_lines.append(f"$s.Description = '{ds}'")
        ps_lines.append("$s.Save()")

    if create_desktop:
        _add_lnk(d_lnk)
    if create_start_menu:
        _add_lnk(s_lnk)
    if target.lower().endswith(".exe"):
        _add_lnk(
            u_lnk,
            t_path=target,
            a_str="--uninstall",
            desc="Uninstall BSS Value Inspector completely",
            ic_loc="imageres.dll,-5304",
        )
        register_windows_uninstall(target)

    st = subprocess.STARTUPINFO()
    st.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    subprocess.check_call(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "\n".join(ps_lines)],
        creationflags=0x08000000, startupinfo=st, timeout=15,
    )
    return {
        "ok": True,
        "install_dir": INSTALL_DIR,
        "installed_exe": target,
        "desktop_lnk": d_lnk if create_desktop else "",
        "start_lnk": s_lnk if create_start_menu else "",
        "uninstall_lnk": u_lnk,
        "cleanup_source_exe": cleanup_src,
        "should_relaunch": bool(IS_FROZEN and os.path.abspath(sys.executable).lower() != os.path.abspath(target).lower()),
    }


def launch_installed_and_cleanup_source(installed_exe, source_exe=""):
    """Запускает установленный .exe из C:\\Users\\<Имя>\\BSS Value Inspector и удаляет старый файл из Загрузок."""
    rel = globals().get("BSS_RELEASE_MUTEX")
    if callable(rel):
        try:
            rel()
        except Exception:
            pass
    cno = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    if source_exe and os.path.isfile(source_exe) and os.path.abspath(source_exe).lower() != os.path.abspath(installed_exe).lower():
        es_src = source_exe.replace("'", "''")
        es_dst = installed_exe.replace("'", "''")
        ps_script = "\n".join([
            "for ($i = 0; $i -lt 25; $i++) { if (-not (Get-Process -Name 'BSS_Value_Inspector' -ErrorAction SilentlyContinue)) { break }; Start-Sleep -Milliseconds 250 }",
            "Start-Sleep -Milliseconds 300",
            f"Remove-Item -LiteralPath '{es_src}' -Force -ErrorAction SilentlyContinue",
            f"Start-Process -FilePath '{es_dst}'",
        ])
        enc = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", enc],
            cwd=tempfile.gettempdir(),
            env=_clean_restart_env(),
            creationflags=cno | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
            close_fds=True,
        )
    else:
        subprocess.Popen([installed_exe], cwd=os.path.dirname(installed_exe), env=_clean_restart_env(), close_fds=True)


def uninstall_shortcuts():
    d_lnk, s_lnk = _desktop_and_start_lnk_paths()
    removed = []
    for p in (d_lnk, s_lnk, os.path.join(INSTALL_DIR, "Uninstall BSS Value Inspector.lnk")):
        if p and os.path.isfile(p):
            try:
                os.remove(p)
                removed.append(p)
            except Exception:
                pass
    unregister_windows_uninstall()
    return {"ok": True, "removed": removed}


def uninstall_full_app(parent=None, silent=False):
    """Полное чистое удаление программы, папки, кэша, ярлыков и записи в Приложениях Windows."""
    en = (CURRENT_LANG == "en")
    if not silent:
        title = "Uninstall BSS Value Inspector" if en else "Удаление BSS Value Inspector"
        msg = (
            f"Completely remove BSS Value Inspector from your PC?\n\n"
            f"Will delete:\n"
            f"• App folder: {INSTALL_DIR}\n"
            f"• Settings & cache: {DATA_DIR}\n"
            f"• Desktop & Start Menu shortcuts + Windows Apps entry"
        ) if en else (
            f"Полностью удалить BSS Value Inspector с компьютера?\n\n"
            f"Будут удалены:\n"
            f"• Папка программы: {INSTALL_DIR}\n"
            f"• Кэш и настройки: {DATA_DIR}\n"
            f"• Ярлыки (Рабочий стол, Пуск) и запись в Приложениях Windows"
        )
        if not messagebox.askyesno(title, msg, icon="warning", parent=parent):
            return False

    uninstall_shortcuts()
    rel = globals().get("BSS_RELEASE_MUTEX")
    if callable(rel):
        try:
            rel()
        except Exception:
            pass

    tmp_dir = tempfile.gettempdir()
    cur_exe = os.path.abspath(sys.executable) if IS_FROZEN else ""
    paths_to_del = [INSTALL_DIR, DATA_DIR]
    if cur_exe and os.path.isfile(cur_exe):
        low = cur_exe.lower()
        if not low.startswith(os.path.abspath(INSTALL_DIR).lower()) and not low.startswith(os.path.abspath(DATA_DIR).lower()):
            paths_to_del.append(cur_exe)

    ps_lines = [
        "for ($i = 0; $i -lt 30; $i++) { if (-not (Get-Process -Name 'BSS_Value_Inspector' -ErrorAction SilentlyContinue)) { break }; Start-Sleep -Milliseconds 250 }",
        "Start-Sleep -Milliseconds 350",
    ] + [f"Remove-Item -LiteralPath '{p.replace(chr(39), chr(39)*2)}' -Recurse -Force -ErrorAction SilentlyContinue" for p in paths_to_del]
    enc = base64.b64encode("\n".join(ps_lines).encode("utf-16le")).decode("ascii")
    cno = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", enc],
        cwd=tmp_dir,
        creationflags=cno | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
        close_fds=True,
    )
    return True


def _load_icon_url_map():
    out = {}
    candidates = [
        ICON_URLS_PATH,
        os.path.join(APP_DIR, "icon_urls_cache.json"),
    ] + sorted(glob.glob(os.path.join(APP_DIR, "*_icon_urls.json")))
    for p in candidates:
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict) and d:
                    for k, u in d.items():
                        nk = re.sub(r"[^a-z0-9_]+", "", str(k).lower())
                        if nk and isinstance(u, str) and u.startswith("http"):
                            out[nk] = u
                    if out:
                        return out
            except Exception:
                pass
    return out


# ═════════════════════════════════════════════════════════════════════════════
#  v17.0 — ULTRA-LIGHT DISCORD PHOENIX UI (CustomTkinter + Pillow, ~50 MB RAM)
# ═════════════════════════════════════════════════════════════════════════════

PHOENIX_THEMES = {
    "phoenix": {
        "name": "Phoenix Dark",
        "RAIL": "#0f1013", "SIDEBAR": "#18191d", "BG": "#1e1f24",
        "CARD": "#25272e", "CARD_ALT": "#2b2e37", "HOVER": "#343844",
        "BORDER": "#323540", "TEXT": "#f2f3f5", "MUTED": "#949ba4",
        "BLURPLE": "#5865f2", "BLURPLE_H": "#4752c4",
        "GOLD": "#f5b942", "GOLD_BG": "#342c1c",
        "PURPLE": "#c084fc", "PURPLE_BG": "#2c213a",
        "GREEN": "#23a55a", "GREEN_BG": "#1b3326",
        "RED": "#f23f43", "RED_BG": "#3b1f23",
        "CYAN": "#38bdf8",
    },
    "onyx": {
        "name": "Onyx AMOLED",
        "RAIL": "#060709", "SIDEBAR": "#0d0e12", "BG": "#121318",
        "CARD": "#181a21", "CARD_ALT": "#1f222b", "HOVER": "#282c38",
        "BORDER": "#252834", "TEXT": "#f2f3f5", "MUTED": "#8b93a1",
        "BLURPLE": "#5865f2", "BLURPLE_H": "#4752c4",
        "GOLD": "#f5b942", "GOLD_BG": "#2b2314",
        "PURPLE": "#c084fc", "PURPLE_BG": "#231930",
        "GREEN": "#23a55a", "GREEN_BG": "#14291e",
        "RED": "#f23f43", "RED_BG": "#30171b",
        "CYAN": "#38bdf8",
    },
    "honey": {
        "name": "Honey Amber",
        "RAIL": "#100d0a", "SIDEBAR": "#18130e", "BG": "#1f1913",
        "CARD": "#282018", "CARD_ALT": "#31271d", "HOVER": "#3d3124",
        "BORDER": "#3e3226", "TEXT": "#f7f1e8", "MUTED": "#a69887",
        "BLURPLE": "#f59e0b", "BLURPLE_H": "#d97706",
        "GOLD": "#fcd34d", "GOLD_BG": "#3a2e18",
        "PURPLE": "#d8b4fe", "PURPLE_BG": "#302138",
        "GREEN": "#4ade80", "GREEN_BG": "#1d3323",
        "RED": "#fb7185", "RED_BG": "#3b1f24",
        "CYAN": "#38bdf8",
    },
    "blurple": {
        "name": "Midnight Blurple",
        "RAIL": "#0d0f1a", "SIDEBAR": "#141729", "BG": "#191d33",
        "CARD": "#212642", "CARD_ALT": "#282e4f", "HOVER": "#323961",
        "BORDER": "#343b63", "TEXT": "#eef2ff", "MUTED": "#94a0c4",
        "BLURPLE": "#6366f1", "BLURPLE_H": "#4f46e5",
        "GOLD": "#fbbf24", "GOLD_BG": "#332a1b",
        "PURPLE": "#c084fc", "PURPLE_BG": "#2b2144",
        "GREEN": "#34d399", "GREEN_BG": "#18332c",
        "RED": "#f87171", "RED_BG": "#3a1f28",
        "CYAN": "#38bdf8",
    },
}


def _hex_to_colorref(hex_str):
    h = str(hex_str or "#0f1013").lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return r | (g << 8) | (b << 16)


def _apply_dwm_dark_titlebar(win, caption_hex="#0f1013", text_hex="#f2f3f5"):
    """Красит нативный системный заголовок Windows 10/11 в цвет Discord Phoenix (плавный drag + мгновенное закрытие)."""
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        dwm = ctypes.windll.dwmapi
        val_dark = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val_dark), ctypes.sizeof(val_dark))
        cap_col = ctypes.c_uint(_hex_to_colorref(caption_hex))
        txt_col = ctypes.c_uint(_hex_to_colorref(text_hex))
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_col), ctypes.sizeof(cap_col))
        dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(txt_col), ctypes.sizeof(txt_col))
    except Exception:
        pass


class BSSPhoenixCTkApp:
    """Ультра-лёгкий Discord Phoenix интерфейс на CustomTkinter + Pillow (~50 MB RAM, 0% idle CPU)."""

    def __init__(self, root):
        import customtkinter as ctk
        global CURRENT_LANG
        self.ctk = ctk
        self.root = root
        self.settings = load_settings()
        CURRENT_LANG = "ru" if self.settings.get("lang") == "ru" else "en"
        self.theme_id = self.settings.get("phoenix_theme") or "phoenix"
        if self.theme_id not in PHOENIX_THEMES:
            self.theme_id = "phoenix"
        self.P = PHOENIX_THEMES[self.theme_id]

        self.db = ValueDatabase()
        self.icon_matcher = IconMatcher()
        self.icon_url_map = _load_icon_url_map()
        load_live_market_cache()
        self.ev_queue = queue.Queue()

        self._img_cache = {}
        self._img_cache_order = deque(maxlen=40)
        self._failed_icon_urls = set()
        self._logo_img = self._load_logo_ctk(42)
        self._wax_ctk_imgs = {}
        self._wax_preset_img = None
        self._load_wax_ctk_imgs()

        self._running = True
        self.rapid_ocr = None
        self.rapid_init_done = False
        self.ocr_busy = False
        self.snip_active = False
        self.refresh_busy = False
        self._refresh_lock = threading.Lock()
        self.update_meta = {}
        self.local_sheet_sig = ""
        self.update_cfg = resolve_update_config()
        self.effective_update_link = self.update_cfg.get("fallback_link", "")
        self.update_check_busy = False
        self.pending_update_info = None
        self.update_dismissed = False
        self.update_countdown = 0
        self.update_timer_id = None
        self._hk_thread_id = None
        self._hk_thread = None

        self.on_top = True
        self.hover_enabled = False
        self.hover_event = threading.Event()
        self.active_tab = "inspector"
        self._market_dirty = True
        self._inv_dirty = True
        self.inv_filter = "all"
        self.inv_query = ""
        self._inv_clear_armed = False
        self.mw_filter = "all"
        self.mw_query = ""
        self._mw_rows_cache = None
        self._mw_visible_rows = []
        self._inv_visible_entries = []
        self._inv_search_after = None
        self._mw_search_after = None
        self._trade_search_after = None
        self._suggest_open = False
        self._trade_suggest_open = False
        self.is_mini = False
        self._normal_geo = "670x760"
        self.raw_tbl_open = False
        self.settings_win = None
        self._settings_tabs = None
        self._settings_tab_map = {}
        self._trade_browser_win = None
        self._trade_bq_win = None
        self._small_tk_icons = {}
        self._small_ctk_icons = {}
        self.modal_hk_var = None
        self._tip_win = None
        self._tip_after = None
        self._tip_hide_after = None
        self._tip_owner = None

        self.current_item = None
        self.current_source = ""
        self.current_log_meta = None
        self.current_eval = None
        self.last_ocr_bq_info = None
        self.inferred_candidates = []
        self.last_extra_warn = ""

        self.bq_pot = 3
        self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
        self.bq_wax_mode = "waxed"
        self.bq_waxes_num = 5
        self.bq_sub_idx = 0
        self.bq_row_idx = 0
        self.bq_col_idx = 0
        self.bq_unw_stat_idx = 0
        self.bq_extra_hb_idx = 0
        self.bq_prewax_unw_idx = None
        self.bq_wax_deltas = {}
        self.bq_req_ab = False
        self.bq_below_min = None
        self._pre_clamp_cell = None

        self.recent_list = []
        self.inventory_list = load_inventory()
        self.trade_give = []
        self.trade_get = []
        self.classic_history = []
        self.sel_log_meta = None
        self.ocr_mode_name = "Fast OCR" if RAPID_OCR_LIBS else "Windows OCR"

        self._configure_root()
        self._build_ui()
        self._load_initial_db()

        self._init_log_positions()
        threading.Thread(target=self._log_watcher, daemon=True).start()
        self._start_hotkey_thread()
        threading.Thread(target=self._hover_worker, daemon=True).start()

        self.root.bind("<Control-v>", lambda _e: self._on_ctrl_v())
        self.root.bind("<Control-V>", lambda _e: self._on_ctrl_v())
        self.root.bind("<Button-1>", self._on_root_click, add="+")
        self.root.bind("<Configure>", self._on_root_configure, add="+")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        globals()["BSS_APP_STARTED"] = True
        # Очищаем attempted_exe_ver после успешного запуска новой версии лаунчера
        meta_patch = {}
        if self.update_meta.get("attempted_exe_ver") == APP_VERSION:
            meta_patch["attempted_exe_ver"] = ""
        if self.update_cfg.get("github_repo") and self.update_meta.get("github_repo") != self.update_cfg["github_repo"]:
            meta_patch["github_repo"] = self.update_cfg["github_repo"]
            meta_patch["github_branch"] = self.update_cfg["github_branch"]
        if self.effective_update_link and self.update_meta.get("update_link") != self.effective_update_link:
            meta_patch["update_link"] = self.effective_update_link
        if meta_patch:
            self.update_meta.update(meta_patch)
            patch_update_meta(meta_patch)

        self.root.after(180, self._poll_events)
        if self.update_cfg.get("github_repo"):
            self.root.after(2400, self._start_live_prices_sync)
        if LAUNCHER_ACTIVE and (self.update_cfg.get("github_repo") or self.update_cfg.get("manifest_url") or self.effective_update_link):
            self.root.after(5200, self._start_app_update_check)

    def _load_logo_ctk(self, size=42):
        try:
            from PIL import Image
            if APP_ICON_PNG and os.path.isfile(APP_ICON_PNG):
                im = Image.open(APP_ICON_PNG).convert("RGBA")
                return self.ctk.CTkImage(light_image=im, dark_image=im, size=(size, size))
        except Exception:
            pass
        return None

    def _configure_root(self):
        self.ctk.set_appearance_mode("dark")
        self.root.title(f"BSS Value Inspector v{APP_VERSION}")
        self.root.geometry(self._normal_geo)
        self.root.minsize(640, 600)
        self.root.configure(fg_color=self.P["RAIL"])
        self.root.attributes("-topmost", self.on_top)
        if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
            try:
                self.root.iconbitmap(APP_ICON_ICO)
            except Exception:
                pass
        _apply_dwm_dark_titlebar(self.root, self.P["RAIL"], self.P["TEXT"])
        self._apply_ttk_dark_style()

    def _apply_ttk_dark_style(self):
        P = self.P
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure(
            "Treeview", background=P["SIDEBAR"], fieldbackground=P["SIDEBAR"],
            foreground=P["TEXT"], rowheight=26, borderwidth=0, relief="flat", font=(FONT, 9),
        )
        st.configure(
            "Treeview.Heading", background=P["CARD_ALT"], foreground=P["MUTED"],
            relief="flat", borderwidth=0, font=(FONT, 9, "bold"), padding=(8, 5),
        )
        st.map("Treeview", background=[("selected", P["BLURPLE"])], foreground=[("selected", "#ffffff")])
        st.layout("Phoenix.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure(
            "Phoenix.Treeview", background=P["CARD"], fieldbackground=P["CARD"],
            foreground=P["TEXT"], rowheight=30, borderwidth=0, relief="flat", font=(FONT, 10),
        )
        st.configure(
            "Phoenix.Treeview.Heading", background=P["SIDEBAR"], foreground=P["MUTED"],
            relief="flat", borderwidth=0, font=(FONT, 9, "bold"), padding=(8, 6),
        )
        st.map("Phoenix.Treeview", background=[("selected", P["BLURPLE"])], foreground=[("selected", "#ffffff")])
        st.configure(
            "Dark.Vertical.TScrollbar",
            background=P["CARD_ALT"], troughcolor=P["SIDEBAR"],
            bordercolor=P["SIDEBAR"], arrowcolor=P["MUTED"], relief="flat", width=10,
        )
        st.map("Dark.Vertical.TScrollbar", background=[("active", P["HOVER"])])

    def _on_close(self):
        self._running = False
        try:
            self.hover_event.set()
        except Exception:
            pass
        if self._hk_thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._hk_thread_id, 0x0012, 0, 0)
            except Exception:
                pass
        self._hide_tooltip()
        try:
            if self.settings_win and self.settings_win.winfo_exists():
                self.settings_win.destroy()
        except Exception:
            pass
        rel = globals().get("BSS_RELEASE_MUTEX")
        if callable(rel):
            try:
                rel()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def _load_wax_ctk_imgs(self):
        try:
            from PIL import Image
            for wk, b64 in WAX_ICONS_B64.items():
                try:
                    im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
                    self._wax_ctk_imgs[wk] = self.ctk.CTkImage(light_image=im, dark_image=im, size=(16, 16))
                    if wk == "caustic":
                        self._wax_preset_img = self.ctk.CTkImage(light_image=im, dark_image=im, size=(14, 14))
                except Exception:
                    pass
        except Exception:
            pass

    def _icon_for_key(self, key):
        nk = re.sub(r"[^a-z0-9_]+", "", str(key or "").lower())
        if not nk:
            return ""
        # 1. Локальные встроенные / закэшированные иконки (мгновенно, без сети!)
        for d in (
            os.path.join(getattr(sys, "_MEIPASS", ""), "assets", "icons"),
            os.path.join(APP_DIR, "assets", "icons"),
            ICONS_CACHE_DIR,
        ):
            if d:
                p = os.path.join(d, f"{nk}.png")
                if os.path.isfile(p):
                    return f"local:{p}"
        # 2. Иконка биквипа из репозитория (скачается 1 раз ~3 КБ и сохранится в кэш)
        if nk in BEEQUIP_ICON_KEYS or nk in EXTRA_REPO_ICON_KEYS:
            repo = (self.update_cfg.get("github_repo") or GITHUB_REPO or "").strip()
            br = (self.update_cfg.get("github_branch") or GITHUB_BRANCH or "main").strip()
            if repo:
                return f"https://raw.githubusercontent.com/{repo}/{br}/assets/icons/{nk}.png"
        # 3. Стикеры, кубы, ваучеры и скины ульев
        return self.icon_url_map.get(nk, "")

    def _ctk_scale(self):
        try:
            sc = float(self.ctk.ScalingTracker.get_widget_scaling(self.root))
            return sc if sc > 0.2 else 1.0
        except Exception:
            return 1.0

    def _clear_ctk_image(self, widget):
        """Обходит баг CustomTkinter: configure(image=None) не очищает старую tk-картинку в _label / _image_label."""
        try:
            widget.configure(image=None)
        except Exception:
            pass
        for attr, hide_grid in (("_label", False), ("_image_label", True)):
            sub = getattr(widget, attr, None)
            if sub is not None:
                try:
                    sub.configure(image="")
                    if hide_grid:
                        sub.grid_forget()
                except Exception:
                    pass

    def _fallback_icon_for_item(self, item):
        cat = str((item or {}).get("category") or "").lower()
        if "куб" in cat or "cub" in cat or "мишк" in cat:
            return "🐻"
        if "ваучер" in cat or "voucher" in cat or "сервис" in cat:
            return "🎟"
        if "уль" in cat or "hive" in cat:
            return "🏠"
        if "гриб" in cat or "mushroom" in cat:
            return "🍄"
        if "медвед" in cat or "bear" in cat:
            return "🧸"
        if "стикер" in cat or "sticker" in cat or "штамп" in cat or "beesmas" in cat:
            return "🏷"
        return "🐝"

    def _is_descendant(self, widget, ancestor):
        w = widget
        while w is not None:
            if w == ancestor:
                return True
            w = getattr(w, "master", None)
        return False

    def _on_root_click(self, event):
        w = getattr(event, "widget", None)
        try:
            if self.suggest_frame.winfo_ismapped():
                if not (self._is_descendant(w, self.suggest_frame) or self._is_descendant(w, self.search_entry)):
                    self._hide_suggest()
        except Exception:
            pass
        try:
            if self.trade_suggest_frame.winfo_ismapped():
                if not (self._is_descendant(w, self.trade_suggest_frame) or self._is_descendant(w, self.trade_search_entry)):
                    self._hide_trade_suggest()
        except Exception:
            pass

    def _on_root_configure(self, event):
        if getattr(event, "widget", None) is self.root:
            if getattr(self, "_suggest_open", False):
                self._hide_suggest()
            if getattr(self, "_trade_suggest_open", False):
                self._hide_trade_suggest()

    def _request_item_icon_async(self, item_key, url):
        if not url:
            return
        if item_key in self._img_cache:
            self._apply_hero_img(self._img_cache[item_key])
            return
        if url in self._failed_icon_urls:
            return

        if url.startswith("local:"):
            lpath = url[6:]
            try:
                from PIL import Image
                im = Image.open(lpath).convert("RGBA")
                cimg = self.ctk.CTkImage(light_image=im, dark_image=im, size=(46, 46))
                if len(self._img_cache_order) >= 25:
                    old_k = self._img_cache_order.popleft()
                    self._img_cache.pop(old_k, None)
                self._img_cache[item_key] = cimg
                self._img_cache_order.append(item_key)
                self._apply_hero_img(cimg)
                return
            except Exception:
                return

        def worker():
            try:
                from PIL import Image
                raw = _http_get_bytes(url, APP_VERSION, max_bytes=1024 * 1024, timeout=8)
                if not raw:
                    self._failed_icon_urls.add(url)
                    return
                im = Image.open(io.BytesIO(raw)).convert("RGBA")
                # Кэшируем все валидные иконки (биквипы, кубы, ваучеры, стикеры), чтобы они больше не протухали (403)
                try:
                    os.makedirs(ICONS_CACHE_DIR, exist_ok=True)
                    safe_k = re.sub(r"[^a-z0-9_]+", "", str(item_key).lower())
                    if safe_k:
                        with open(os.path.join(ICONS_CACHE_DIR, f"{safe_k}.png"), "wb") as f:
                            f.write(raw)
                except Exception:
                    pass
                self.ev_queue.put(("icon_img_ready", (item_key, im)))
            except Exception:
                self._failed_icon_urls.add(url)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_hero_img(self, ctk_img):
        try:
            if hasattr(self, "hero_img_lbl") and self.hero_img_lbl.winfo_exists():
                self.hero_img_lbl.configure(image=ctk_img, text="")
        except Exception:
            pass

    def _copy_text(self, text):
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update()
            return True
        except Exception:
            return False

    # ───────────── BUILD DISCORD PHOENIX UI ─────────────
    def _build_ui(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        snip_lbl = self.settings["snip_hotkey"]["label"]
        scan_lbl = self.settings["scan_hotkey"]["label"]

        # UI widget pools & visual diff caches (zero widget churn -> smooth 0-lag clicks & typing)
        self._recent_pool = []
        self._recent_empty_lbl = None
        self._suggest_pool = []
        self._bq_vis_cache = {}
        self._raw_tbl_dirty_item = None
        self._search_after = None

        # Main full container (hidden in Mini mode)
        self.main_shell = ctk.CTkFrame(self.root, fg_color=P["RAIL"], corner_radius=0)
        self.main_shell.pack(fill="both", expand=True)

        # 1. Install Desktop Shortcut Banner (only when frozen & not installed/pinned yet)
        inst = get_install_status()
        show_inst = (
            inst["is_frozen"]
            and (not inst["installed_in_appdata"] or not inst["has_desktop_shortcut"])
            and not bool(self.settings.get("install_dismissed", False))
        )
        self.install_banner = ctk.CTkFrame(self.main_shell, fg_color="#232852", corner_radius=0, height=34)
        ctk.CTkLabel(
            self.install_banner,
            text="📌 Install to your user folder & pin to Desktop (cleans Downloads)?" if en else "📌 Установить в папку пользователя и создать ярлык (уберёт копию из Загрузок)?",
            text_color="#e0e7ff", font=(FONT, 11, "bold"),
        ).pack(side="left", padx=12, pady=5)
        ctk.CTkButton(
            self.install_banner, text="✕", width=26, height=22, corner_radius=6,
            fg_color="transparent", hover_color=P["HOVER"], text_color=P["MUTED"],
            command=self._dismiss_install_banner,
        ).pack(side="right", padx=(2, 8), pady=5)
        ctk.CTkButton(
            self.install_banner, text="Install & Pin" if en else "Установить", width=96, height=24, corner_radius=7,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 11, "bold"),
            command=lambda: self._run_install_shortcuts(relaunch=True),
        ).pack(side="right", padx=4, pady=5)
        if show_inst:
            self.install_banner.pack(side="top", fill="x")
        elif IS_FROZEN and is_running_from_install_dir():
            register_windows_uninstall(os.path.abspath(sys.executable))

        # 2. Manual-Only Update Banner (никогда не обновляет и не перезапускает без клика пользователя!)
        self.update_banner = ctk.CTkFrame(self.main_shell, fg_color=P["GREEN_BG"], corner_radius=0, height=34)
        self.update_msg_var = tk.StringVar(value="")
        ctk.CTkLabel(
            self.update_banner, textvariable=self.update_msg_var,
            text_color="#dcfce7", font=(FONT, 11, "bold"),
        ).pack(side="left", padx=12, pady=5)
        ctk.CTkButton(
            self.update_banner, text="Later" if en else "Позже", width=56, height=24, corner_radius=7,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"),
            command=self._defer_update,
        ).pack(side="right", padx=(3, 8), pady=5)
        ctk.CTkButton(
            self.update_banner, text="What's new" if en else "Что нового", width=84, height=24, corner_radius=7,
            fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"),
            command=self._pause_upd_open_details,
        ).pack(side="right", padx=3, pady=5)
        self.btn_upd_now = ctk.CTkButton(
            self.update_banner, text="Update" if en else "Обновить", width=72, height=24, corner_radius=7,
            fg_color=P["GREEN"], hover_color="#1d8f4d", text_color="#fff", font=(FONT, 11, "bold"),
            command=self._start_download_and_install_update,
        )
        self.btn_upd_now.pack(side="right", padx=3, pady=5)

        # 3. Bottom Status Bar
        self.status_bar = ctk.CTkFrame(self.main_shell, fg_color=P["RAIL"], corner_radius=0, height=26)
        self.status_bar.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="Loading values…" if en else "Загрузка базы…")
        ctk.CTkLabel(
            self.status_bar, textvariable=self.status_var,
            text_color=P["MUTED"], font=(FONT, 10), anchor="w",
        ).pack(side="left", padx=12, pady=3)
        self.btn_ver_pill = ctk.CTkButton(
            self.status_bar, text=f"v{APP_VERSION}", width=58, height=20, corner_radius=9,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 10, "bold"),
            command=lambda: self.open_settings_modal("updates"),
        )
        self.btn_ver_pill.pack(side="right", padx=8, pady=3)
        self._add_tooltip(
            self.btn_ver_pill,
            "Check for updates & changelog" if en else "Проверить обновления и список изменений",
        )

        # 4. Workspace: Left Discord Rail + Active Screen
        ws = ctk.CTkFrame(self.main_shell, fg_color=P["BG"], corner_radius=0)
        ws.pack(side="top", fill="both", expand=True)

        self.rail = ctk.CTkFrame(ws, fg_color=P["RAIL"], width=72, corner_radius=0)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)

        self.rail_btns = {}
        nav_items = [
            ("inspector", "🔍\nCheck" if en else "🔍\nЦена", "Scan or search any item value" if en else "Узнать цену любого предмета или сканировать экран"),
            ("trade", "🤝\nTrade" if en else "🤝\nТрейд", "Compare trade offers (W/F/L) & make Trade Ads" if en else "Сравнить трейд (W/F/L) и сделать пост-объявление"),
            ("market", "📈\nMarket" if en else "📈\nРынок", "Live rising/dropping prices & Beesmas quests" if en else "Живой рынок: рост/падение цен и квесты Beesmas"),
            ("inventory", "🎒\nBag" if en else "🎒\nСумка", "Save your items and track total net worth" if en else "Сохранённые предметы и общая стоимость сумки"),
            ("log", "🛡\nDupes" if en else "🛡\nСтикеры", "Check sticker Creator, Trades & Duped/Locked in Roblox" if en else "Проверка стикеров в Roblox: создатель, Duped и Locked"),
        ]
        for tid, lbl, tip in nav_items:
            b = ctk.CTkButton(
                self.rail, text=lbl, width=58, height=46, corner_radius=12,
                fg_color=P["CARD"], hover_color=P["BLURPLE"], text_color=P["TEXT"],
                font=(FONT, 10, "bold"), command=lambda k=tid: self.switch_tab(k),
            )
            b.pack(padx=7, pady=(8, 0))
            self._add_tooltip(b, tip)
            self.rail_btns[tid] = b

        # Bottom rail controls
        self.btn_settings_rail = ctk.CTkButton(
            self.rail, text="⚙", width=40, height=38, corner_radius=12,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 16),
            command=lambda: self.open_settings_modal("settings"),
        )
        self.btn_settings_rail.pack(side="bottom", pady=(0, 8))
        self._add_tooltip(
            self.btn_settings_rail,
            "Settings, themes, updates & uninstall" if en else "Настройки, темы, обновления и удаление",
        )
        self.btn_help_rail = ctk.CTkButton(
            self.rail, text="❓", width=40, height=38, corner_radius=12,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 15),
            command=lambda: self.open_settings_modal("guide"),
        )
        self.btn_help_rail.pack(side="bottom", pady=(0, 6))
        self._add_tooltip(
            self.btn_help_rail,
            "Quick guide & hotkeys" if en else "Справка и горячие клавиши",
        )
        self.btn_lang_rail = ctk.CTkButton(
            self.rail, text=CURRENT_LANG.upper(), width=40, height=32, corner_radius=10,
            fg_color=P["CARD"], hover_color=P["BLURPLE"], text_color=P["GOLD"], font=(FONT, 11, "bold"),
            command=self.toggle_language,
        )
        self.btn_lang_rail.pack(side="bottom", pady=(0, 6))
        self._add_tooltip(
            self.btn_lang_rail,
            "Switch language (EN / RU)" if en else "Переключить язык (EN / RU)",
        )

        # Main Screen Container
        self.screen_area = ctk.CTkFrame(ws, fg_color=P["BG"], corner_radius=0)
        self.screen_area.pack(side="left", fill="both", expand=True)

        self.views = {}
        self._build_inspector_view(snip_lbl, scan_lbl)
        self._build_inventory_view()
        self._build_trade_view()
        self._build_market_view()
        self._build_log_view()
        self._build_mini_shell(snip_lbl)

        # Floating search suggestions popups
        self.suggest_frame = ctk.CTkFrame(self.root, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=10)
        self.suggest_items = []
        self.trade_suggest_frame = ctk.CTkFrame(self.root, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=10)
        self.trade_suggest_items = []

        self.switch_tab(self.active_tab)

    def _build_inspector_view(self, snip_lbl, scan_lbl):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")

        wrap = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["inspector"] = wrap

        # Command bar (pinned at top — right-side buttons packed FIRST so they never clip at 100%-150% DPI)
        cmd = ctk.CTkFrame(wrap, fg_color=P["BG"], corner_radius=0)
        cmd.pack(fill="x", padx=10, pady=(10, 6))

        self.btn_mini = ctk.CTkButton(
            cmd, text="Mini" if en else "Мини", height=34, width=48 if en else 50, corner_radius=9,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"),
            command=lambda: self.toggle_mini_mode(True),
        )
        self.btn_mini.pack(side="right")
        self._add_tooltip(
            self.btn_mini,
            "Mini mode — compact floating bar" if en else "Мини-режим — компактная полоска поверх экрана",
        )

        self.btn_ontop = ctk.CTkButton(
            cmd, text="Pin" if en else "Поверх", height=34, width=44 if en else 60, corner_radius=9,
            fg_color=P["BLURPLE"] if self.on_top else P["CARD"], hover_color=P["BLURPLE_H"],
            text_color="#fff" if self.on_top else P["MUTED"], font=(FONT, 11, "bold"),
            command=self._toggle_on_top,
        )
        self.btn_ontop.pack(side="right", padx=(0, 4))
        self._add_tooltip(
            self.btn_ontop,
            lambda: (
                ("Always on top: ON — click to unpin" if self.on_top else "Always on top: OFF — click to pin above game")
                if CURRENT_LANG == "en"
                else ("Поверх всех окон: ВКЛ — нажмите, чтобы открепить" if self.on_top else "Поверх всех окон: ВЫКЛ — закрепить поверх игры")
            ),
        )

        self.btn_refresh = ctk.CTkButton(
            cmd, text="↻", height=34, width=32, corner_radius=9,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 14, "bold"),
            command=self._on_refresh_click,
        )
        self.btn_refresh.pack(side="right", padx=(0, 4))
        self._add_tooltip(
            self.btn_refresh,
            "Refresh live market prices" if en else "Обновить живые цены",
        )

        self.btn_snip = ctk.CTkButton(
            cmd, text=f"Scan ({snip_lbl})" if en else f"Обвести ({snip_lbl})",
            height=34, width=112 if en else 128, corner_radius=9,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 12, "bold"),
            command=self.start_snip_scan,
        )
        self.btn_snip.pack(side="right", padx=(0, 4))
        self._add_tooltip(
            self.btn_snip,
            f"Drag around any Beequip, Sticker, or Trade window (Quick cursor scan: {scan_lbl})"
            if en else
            f"Обвести мышкой биквип, стикер или окно трейда (быстрый скан под курсором: {scan_lbl})",
        )

        self.search_entry = ctk.CTkEntry(
            cmd, height=34, width=110, corner_radius=9,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search items (Smiley, Cub, Voucher)…" if en else "Поиск предметов (Smiley, Cub, Ваучер)…",
            font=(FONT, 12),
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.search_entry.bind("<KeyRelease>", self._on_search_change)
        self.search_entry.bind("<Return>", self._on_search_enter)
        self.search_entry.bind("<Escape>", lambda _e: self._hide_suggest())

        # Scrollable body
        self.insp_scroll = ctk.CTkScrollableFrame(
            wrap, fg_color=P["BG"], scrollbar_button_color=P["CARD_ALT"],
            scrollbar_button_hover_color=P["HOVER"], corner_radius=0,
        )
        self.insp_scroll.pack(fill="both", expand=True, padx=6, pady=(0, 4))
        body = self.insp_scroll

        # Candidate strip
        self.cand_bar = ctk.CTkFrame(body, fg_color="#232852", border_width=1, border_color=P["BLURPLE"], corner_radius=10)
        self.cand_inner = ctk.CTkFrame(self.cand_bar, fg_color="transparent")
        self.cand_inner.pack(fill="x", padx=8, pady=6)

        # Multi-Scan Batch Card (shown only when 2+ items detected in a trade window or sticker grid)
        self.multi_items = []
        self.multi_card = ctk.CTkFrame(body, fg_color="#171b2b", border_width=1, border_color=P["BLURPLE"], corner_radius=12)
        mh = ctk.CTkFrame(self.multi_card, fg_color="transparent")
        mh.pack(fill="x", padx=10, pady=(8, 4))
        self.multi_title_var = tk.StringVar(value="")
        ctk.CTkLabel(mh, textvariable=self.multi_title_var, text_color="#a5b4fc", font=(FONT, 12, "bold"), anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkButton(mh, text="✕", width=24, height=22, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["RED"], text_color=P["MUTED"], font=(FONT, 10, "bold"), command=self._dismiss_multi_scan).pack(side="right")
        self.multi_list_box = tk.Frame(self.multi_card, bg="#171b2b", bd=0, highlightthickness=0)
        self.multi_list_box.pack(fill="x", padx=10, pady=(0, 6))
        m_act = ctk.CTkFrame(self.multi_card, fg_color="transparent")
        m_act.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(m_act, text="+ All Give" if en else "+ Все в Отдаю", height=26, width=88, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 10, "bold"), command=lambda: self._add_multi_to_trade("give")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(m_act, text="+ All Get" if en else "+ Все в Получаю", height=26, width=88, corner_radius=7, fg_color=P["GOLD"], hover_color="#fbbf24", text_color="#0e1015", font=(FONT, 10, "bold"), command=lambda: self._add_multi_to_trade("get")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(m_act, text="★ All Bag" if en else "★ Все в Сумку", height=26, width=88, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], border_width=1, border_color=P["GOLD"], text_color=P["GOLD"], font=(FONT, 10, "bold"), command=self._add_multi_to_bag).pack(side="left")

        # Welcome Onboarding Card (clear 2-step entry point for new users)
        self.welcome_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=14)
        self.welcome_card.pack(fill="x", padx=6, pady=(2, 8))
        wh = ctk.CTkFrame(self.welcome_card, fg_color="transparent")
        wh.pack(fill="x", padx=14, pady=(14, 10))
        if self._logo_img:
            ctk.CTkLabel(wh, image=self._logo_img, text="").pack(side="left", padx=(0, 12))
        wt = ctk.CTkFrame(wh, fg_color="transparent")
        wt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            wt, text="Check any BSS value in 1 click" if en else "Проверь цену любого предмета в 1 клик",
            text_color=P["TEXT"], font=(FONT, 16, "bold"), anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            wt, text="Works on Beequip cards, Stickers, Vouchers, Cubs & full Trade windows" if en else "Работает на биквипах, стикерах, ваучерах, кубах и окнах трейда",
            text_color=P["MUTED"], font=(FONT, 11), anchor="w",
        ).pack(fill="x")

        tiles = ctk.CTkFrame(self.welcome_card, fg_color="transparent")
        tiles.pack(fill="x", padx=14, pady=(2, 8))
        tiles.grid_columnconfigure(0, weight=1, uniform="ob")
        tiles.grid_columnconfigure(1, weight=1, uniform="ob")
        self.btn_welcome_scan = ctk.CTkButton(
            tiles,
            text=(f"Scan Screen ({snip_lbl})\nDrag around item or trade" if en else f"Обвести на экране ({snip_lbl})\nВыдели предмет или трейд"),
            height=64, corner_radius=10,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], border_width=0,
            text_color="#ffffff", font=(FONT, 12, "bold"),
            command=self.start_snip_scan,
        )
        self.btn_welcome_scan.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            tiles,
            text=("Paste Screenshot (Ctrl+V)\nFrom clipboard or Win+Shift+S" if en else "Вставить скрин (Ctrl+V)\nИз буфера или Win+Shift+S"),
            height=64, corner_radius=10,
            fg_color=P["SIDEBAR"], hover_color=P["HOVER"], border_width=1, border_color=P["BORDER"],
            text_color=P["TEXT"], font=(FONT, 12, "bold"),
            command=self._on_ctrl_v,
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ctk.CTkLabel(
            self.welcome_card,
            text="Or type any item name in the search box above." if en else "Или просто введи название предмета в поиск сверху.",
            text_color=P["MUTED"], font=(FONT, 11), anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 8))

        self.quick_wrap = ctk.CTkFrame(self.welcome_card, fg_color="transparent")
        self.quick_wrap.pack(fill="x", padx=14, pady=(0, 12))

        # ── DISCORD EMBED HERO CARD ──
        self.hero_outer = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        self.hero_accent = ctk.CTkFrame(self.hero_outer, fg_color=P["GOLD"], width=5, corner_radius=4)
        self.hero_accent.pack(side="left", fill="y", padx=(4, 0), pady=6)

        hero = ctk.CTkFrame(self.hero_outer, fg_color="transparent")
        hero.pack(side="left", fill="both", expand=True, padx=12, pady=10)

        htop = ctk.CTkFrame(hero, fg_color="transparent")
        htop.pack(fill="x")
        thumb_box = ctk.CTkFrame(htop, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], width=54, height=54, corner_radius=11)
        thumb_box.pack(side="left", padx=(0, 12))
        thumb_box.pack_propagate(False)
        self.hero_img_lbl = ctk.CTkLabel(thumb_box, text="🐝", font=(FONT, 22), text_color=P["GOLD"])
        self.hero_img_lbl.pack(expand=True)

        hmeta = ctk.CTkFrame(htop, fg_color="transparent")
        hmeta.pack(side="left", fill="x", expand=True)
        self.c_meta_var = tk.StringVar(value="")
        ctk.CTkLabel(hmeta, textvariable=self.c_meta_var, text_color=P["MUTED"], font=(FONT, 10, "bold"), anchor="w").pack(fill="x")
        self.c_name_var = tk.StringVar(value="")
        ctk.CTkLabel(hmeta, textvariable=self.c_name_var, text_color=P["TEXT"], font=(FONT, 18, "bold"), anchor="w").pack(fill="x")
        self.c_badge_var = tk.StringVar(value="")
        self.c_badge_lbl = ctk.CTkLabel(hmeta, textvariable=self.c_badge_var, text_color=P["GOLD"], font=(FONT, 11, "bold"), anchor="w")
        self.c_badge_lbl.pack(fill="x")

        # Value tiles row
        vrow = ctk.CTkFrame(hero, fg_color="transparent")
        vrow.pack(fill="x", pady=(8, 6))
        vrow.grid_columnconfigure(0, weight=5)
        vrow.grid_columnconfigure(1, weight=4)

        self.tile1 = ctk.CTkFrame(vrow, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=10)
        self.tile1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.t1_lbl_var = tk.StringVar(value="VALUE")
        ctk.CTkLabel(self.tile1, textvariable=self.t1_lbl_var, text_color=P["MUTED"], font=(FONT, 9, "bold"), anchor="w").pack(fill="x", padx=10, pady=(7, 0))
        self.t1_val_var = tk.StringVar(value="—")
        self.t1_val_lbl = ctk.CTkLabel(self.tile1, textvariable=self.t1_val_var, text_color=P["GOLD"], font=(FONT, 20, "bold"), anchor="w")
        self.t1_val_lbl.pack(fill="x", padx=10, pady=(0, 2))
        self.t1_sub_var = tk.StringVar(value="")
        ctk.CTkLabel(self.tile1, textvariable=self.t1_sub_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w").pack(fill="x", padx=10, pady=(0, 7))

        self.tile2 = ctk.CTkFrame(vrow, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=10)
        self.tile2.grid(row=0, column=1, sticky="nsew")
        self.t2_lbl_var = tk.StringVar(value="DEMAND")
        self.t2_lbl = ctk.CTkLabel(self.tile2, textvariable=self.t2_lbl_var, text_color=P["MUTED"], font=(FONT, 9, "bold"), anchor="w")
        self.t2_lbl.pack(fill="x", padx=10, pady=(7, 0))
        self.t2_val_var = tk.StringVar(value="—")
        self.t2_val_lbl = ctk.CTkLabel(self.tile2, textvariable=self.t2_val_var, text_color=P["TEXT"], font=(FONT, 15, "bold"), anchor="w")
        self.t2_val_lbl.pack(fill="x", padx=10, pady=(2, 2))
        self.t2_prog = ctk.CTkProgressBar(self.tile2, height=6, corner_radius=4, fg_color=P["CARD"], progress_color=P["GOLD"])
        self.t2_sub_var = tk.StringVar(value="")
        ctk.CTkLabel(self.tile2, textvariable=self.t2_sub_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w").pack(fill="x", padx=10, pady=(0, 6))

        # Purple Caustic Gamble EV Card
        self.ev_card = ctk.CTkFrame(hero, fg_color=P["PURPLE_BG"], border_width=1, border_color=P["PURPLE"], corner_radius=10)
        ev_top = ctk.CTkFrame(self.ev_card, fg_color="transparent")
        ev_top.pack(fill="x", padx=10, pady=(7, 2))
        self.ev_badge_var = tk.StringVar(value="")
        ctk.CTkLabel(ev_top, textvariable=self.ev_badge_var, text_color="#e9d5ff", font=(FONT, 11, "bold"), anchor="w").pack(side="left")
        self.ev_price_var = tk.StringVar(value="")
        ctk.CTkLabel(ev_top, textvariable=self.ev_price_var, text_color=P["PURPLE"], font=(FONT, 15, "bold"), anchor="e").pack(side="right")
        self.ev_prog = ctk.CTkProgressBar(self.ev_card, height=7, corner_radius=4, fg_color="#181224", progress_color=P["PURPLE"])
        self.ev_prog.pack(fill="x", padx=10, pady=(2, 3))
        self.ev_detail_var = tk.StringVar(value="")
        ctk.CTkLabel(self.ev_card, textvariable=self.ev_detail_var, text_color="#d8b4fe", font=(FONT, 10), anchor="w", justify="left", wraplength=440).pack(fill="x", padx=10, pady=(0, 7))

        # Breakdown strip
        self.why_strip = ctk.CTkFrame(hero, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=8)
        self.why_strip.pack(fill="x", pady=(2, 8))
        self.verdict_var = tk.StringVar(value="")
        self.verdict_lbl = ctk.CTkLabel(self.why_strip, textvariable=self.verdict_var, text_color=P["GREEN"], font=(FONT, 11, "bold"), anchor="w", justify="left", wraplength=440, cursor="hand2")
        self.verdict_lbl.bind("<Button-1>", lambda _e: self._open_wax_odds_panel())
        self._add_tooltip(
            self.verdict_lbl,
            "Click to view detailed Wax Odds & full stat table" if en else "Нажмите, чтобы открыть шансы восков и полную таблицу",
        )
        self.why_main_var = tk.StringVar(value="")
        self.why_main_lbl = ctk.CTkLabel(self.why_strip, textvariable=self.why_main_var, text_color=P["TEXT"], font=(FONT, 11, "bold"), anchor="w", justify="left", wraplength=440)
        self.why_main_lbl.pack(fill="x", padx=10, pady=(6, 1))
        self.why_extra_var = tk.StringVar(value="")
        ctk.CTkLabel(self.why_strip, textvariable=self.why_extra_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w", justify="left", wraplength=440).pack(fill="x", padx=10, pady=(0, 6))

        # Action row
        arow = ctk.CTkFrame(hero, fg_color="transparent")
        arow.pack(fill="x")
        ctk.CTkButton(arow, text=tr("btn_give"), height=28, width=68, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"), command=lambda: self.add_current_to_trade("give")).pack(side="left", padx=(0, 4))
        ctk.CTkButton(arow, text=tr("btn_get"), height=28, width=68, corner_radius=7, fg_color=P["GOLD"], hover_color="#e0a62e", text_color="#111214", font=(FONT, 11, "bold"), command=lambda: self.add_current_to_trade("get")).pack(side="left", padx=(0, 4))
        self.btn_save_inv = ctk.CTkButton(arow, text=tr("btn_save"), height=28, width=72, corner_radius=7, fg_color=P["GOLD_BG"], hover_color=P["HOVER"], border_width=1, border_color=P["GOLD"], text_color=P["GOLD"], font=(FONT, 11, "bold"), command=self.save_current_to_inventory)
        self.btn_save_inv.pack(side="left", padx=(0, 4))
        self._add_tooltip(
            self.btn_save_inv,
            "Save exact item, stars & waxes to My Inventory" if en else "Сохранить предмет (звёзды, воски и статы) в Мой инвентарь",
        )
        ctk.CTkButton(arow, text=tr("btn_copy"), height=28, width=68, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"), command=self.copy_current_for_discord).pack(side="left", padx=(0, 4))
        self.btn_share_png = ctk.CTkButton(arow, text="PNG", height=28, width=48, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["BLURPLE"], border_width=1, border_color=P["BORDER"], text_color="#a5b4fc", font=(FONT, 11, "bold"), command=self.share_current_card_png)
        self.btn_share_png.pack(side="left")
        self._add_tooltip(
            self.btn_share_png,
            "Copy clean PNG value card to clipboard (paste with Ctrl+V)" if en else "Скопировать PNG-карточку оценки в буфер (вставка Ctrl+V)",
        )
        self.btn_tbl = ctk.CTkButton(arow, text=tr("btn_tbl_show"), height=28, width=82, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"), command=self.toggle_raw_table)
        self.btn_tbl.pack(side="right")

        # Raw Table + Wax Odds Panel (collapsible inside hero)
        self.raw_tbl_wrap = ctk.CTkFrame(hero, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=8, height=160)
        self.raw_tbl_wrap.pack_propagate(False)

        self.wax_odds_box = ctk.CTkFrame(self.raw_tbl_wrap, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=7)
        self.wo_hdr_var = tk.StringVar(value="")
        self.wo_hdr_lbl = ctk.CTkLabel(self.wax_odds_box, textvariable=self.wo_hdr_var, text_color=P["GOLD"], font=(FONT, 11, "bold"), anchor="w", justify="left", wraplength=430)
        self.wo_hdr_lbl.pack(fill="x", padx=8, pady=(5, 2))
        self.wo_body_var = tk.StringVar(value="")
        ctk.CTkLabel(self.wax_odds_box, textvariable=self.wo_body_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w", justify="left", wraplength=430).pack(fill="x", padx=8, pady=(0, 5))

        self.raw_tree_box = ctk.CTkFrame(self.raw_tbl_wrap, fg_color="transparent")
        self.raw_tree_box.pack(fill="both", expand=True)
        self.raw_tree = ttk.Treeview(self.raw_tree_box, show="headings", height=5)
        r_vsb = ttk.Scrollbar(self.raw_tree_box, orient="vertical", command=self.raw_tree.yview)
        r_hsb = ttk.Scrollbar(self.raw_tree_box, orient="horizontal", command=self.raw_tree.xview)
        self.raw_tree.configure(yscrollcommand=r_vsb.set, xscrollcommand=r_hsb.set)
        r_vsb.pack(side="right", fill="y")
        r_hsb.pack(side="bottom", fill="x")
        self.raw_tree.pack(fill="both", expand=True, padx=3, pady=3)

        # ── BEEQUIP CONFIGURATOR CARD ──
        self.bq_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        if not hasattr(self, "bq_editor_open"):
            self.bq_editor_open = True
        bq_hdr = ctk.CTkFrame(self.bq_card, fg_color="transparent")
        bq_hdr.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(
            bq_hdr,
            text="Adjust Beequip Stats" if en else "Настройка статов биквипа",
            text_color=P["TEXT"], font=(FONT, 11, "bold"), anchor="w",
        ).pack(side="left")
        ctk.CTkLabel(
            bq_hdr,
            text="  •  click stars, slots or stats" if en else "  •  кликни звёзды, слоты или статы",
            text_color=P["MUTED"], font=(FONT, 10), anchor="w",
        ).pack(side="left")
        self.btn_bq_toggle = ctk.CTkButton(
            bq_hdr,
            text=("Hide ▴" if self.bq_editor_open else "Edit ▾") if en else ("Скрыть ▴" if self.bq_editor_open else "Изменить ▾"),
            width=68 if en else 82, height=22, corner_radius=6,
            fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 10, "bold"),
            command=self._toggle_bq_editor,
        )
        self.btn_bq_toggle.pack(side="right")

        self.bq_body = ctk.CTkFrame(self.bq_card, fg_color="transparent")
        if self.bq_editor_open:
            self.bq_body.pack(fill="x")

        self.req_ab_var = tk.BooleanVar(value=False)
        self.req_ab_bar = ctk.CTkFrame(self.bq_body, fg_color=P["GOLD_BG"], corner_radius=8)
        self.req_ab_chk = ctk.CTkCheckBox(
            self.req_ab_bar, text="", variable=self.req_ab_var, command=self._recalc_beequip,
            fg_color=P["GOLD"], hover_color="#e0a62e", checkmark_color="#111", text_color=P["GOLD"], font=(FONT, 11, "bold"),
        )
        self.req_ab_chk.pack(anchor="w", padx=10, pady=6)

        # Potential Stars row
        r_pot = ctk.CTkFrame(self.bq_body, fg_color="transparent")
        r_pot.pack(fill="x", padx=12, pady=(4, 6))
        self.r_pot = r_pot
        ctk.CTkLabel(r_pot, text=tr("lbl_pot"), text_color=P["MUTED"], font=(FONT, 11, "bold"), width=74, anchor="w").pack(side="left")
        self.star_zero_btn = ctk.CTkButton(
            r_pot, text="0★", width=36, height=30, corner_radius=7,
            fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"),
            command=lambda: self._set_pot(0),
        )
        self.star_zero_btn.pack(side="left", padx=(0, 4))
        self.star_btns = []
        for p in range(1, 6):
            sb = ctk.CTkButton(
                r_pot, text="★", width=36, height=30, corner_radius=7,
                fg_color=P["SIDEBAR"], hover_color=P["GOLD_BG"], text_color="#4b5563", font=(FONT, 16, "bold"),
                command=lambda pv=p: self._set_pot(pv),
            )
            sb.pack(side="left", padx=(0, 4))
            self.star_btns.append(sb)
        self.pot_readout = tk.StringVar(value="3/5★")
        ctk.CTkLabel(r_pot, textvariable=self.pot_readout, text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="left", padx=6)

        # Wax presets row
        r_pre = ctk.CTkFrame(self.bq_body, fg_color="transparent")
        r_pre.pack(fill="x", padx=12, pady=(0, 5))
        ctk.CTkLabel(r_pre, text=tr("lbl_waxes"), text_color=P["MUTED"], font=(FONT, 11, "bold"), width=74, anchor="w").pack(side="left")
        self.preset_btns = {}
        for pk, plbl, pcmd in [
            ("unwaxed", tr("wax_unw"), lambda: self._set_wax_preset("unwaxed")),
            ("partial", tr("wax_1c"), lambda: self._set_wax_preset("1caustic")),
            ("waxed", tr("wax_5"), lambda: self._set_wax_preset("waxed")),
        ]:
            kw = {}
            if pk == "partial" and self._wax_preset_img:
                kw["image"] = self._wax_preset_img
                kw["compound"] = "left"
            pb = ctk.CTkButton(
                r_pre, text=plbl, height=26, width=102 if pk == "partial" else 96, corner_radius=13,
                fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"),
                command=pcmd, **kw,
            )
            pb.pack(side="left", padx=(0, 5))
            self.preset_btns[pk] = pb

        # 5 Interactive Wax Slots
        r_sl = ctk.CTkFrame(self.bq_body, fg_color="transparent")
        r_sl.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(r_sl, text="Slots:" if en else "Слоты:", text_color=P["MUTED"], font=(FONT, 10, "bold"), width=74, anchor="w").pack(side="left")
        slots_grid = ctk.CTkFrame(r_sl, fg_color="transparent")
        slots_grid.pack(side="left", fill="x", expand=True)
        self.wax_slot_btns = []
        for idx in range(5):
            slots_grid.grid_columnconfigure(idx, weight=1, uniform="ws")
            wb = ctk.CTkButton(
                slots_grid, text="+ Empty", height=32, corner_radius=8,
                fg_color=P["SIDEBAR"], hover_color=P["HOVER"], border_width=1, border_color=P["BORDER"],
                text_color=P["MUTED"], font=(FONT, 10, "bold"),
                command=lambda i=idx: self._cycle_wax_slot(i),
            )
            wb.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 4, 0))
            wb.bind("<Button-3>", lambda _e, i=idx: self._clear_wax_slot(i))
            self._add_tooltip(
                wb,
                "Left-click: change wax • Right-click: clear" if en else "ЛКМ: сменить воск • ПКМ: очистить слот",
            )
            self.wax_slot_btns.append(wb)

        # Stat OptionMenus
        self.stat_box = ctk.CTkFrame(self.bq_body, fg_color="transparent")
        self.stat_box.pack(fill="x", padx=12, pady=(0, 10))
        self.opt_rows = {}
        for key_id, lbl_k, cb_fn in [
            ("sub", "lbl_variant", self._on_sub_opt),
            ("row", "lbl_cond", self._on_row_opt),
            ("col", "lbl_stat", self._on_col_opt),
            ("hb2", "lbl_hb2", self._on_hb2_opt),
            ("unw", "lbl_unw_stat", self._on_unw_opt),
        ]:
            rf = ctk.CTkFrame(self.stat_box, fg_color="transparent")
            ctk.CTkLabel(rf, text=tr(lbl_k), text_color=P["MUTED"], font=(FONT, 11, "bold"), width=74, anchor="w").pack(side="left")
            om = ctk.CTkOptionMenu(
                rf, values=["—"], height=30, corner_radius=8,
                fg_color=P["SIDEBAR"], button_color=P["CARD_ALT"], button_hover_color=P["HOVER"],
                dropdown_fg_color=P["SIDEBAR"], dropdown_hover_color=P["HOVER"], text_color=P["TEXT"],
                font=(FONT, 11, "bold"), command=cb_fn,
            )
            om.pack(side="left", fill="x", expand=True)
            self.opt_rows[key_id] = (rf, om)

        # ── RECENT ITEMS CARD (auto-hidden when empty) ──
        rec_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        self.rec_card = rec_card
        rh = ctk.CTkFrame(rec_card, fg_color="transparent")
        rh.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(rh, text=tr("recent_hdr"), text_color=P["MUTED"], font=(FONT, 10, "bold")).pack(side="left")
        ctk.CTkButton(rh, text=tr("clear"), width=56, height=22, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 10, "bold"), command=self._clear_recent).pack(side="right")
        self.recent_box = ctk.CTkFrame(rec_card, fg_color="transparent")
        self.recent_box.pack(fill="x", padx=10, pady=(0, 8))
        self._render_recent()

    def _build_inventory_view(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        v = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["inventory"] = v

        # Top summary header
        hdr = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        hdr.pack(fill="x", padx=12, pady=(10, 6))
        hl = ctk.CTkFrame(hdr, fg_color="transparent")
        hl.pack(side="left", padx=12, pady=9, fill="x", expand=True)
        ctk.CTkLabel(hl, text="My Inventory" if en else "Мой инвентарь", text_color=P["TEXT"], font=(FONT, 15, "bold"), anchor="w").pack(fill="x")
        self.inv_total_var = tk.StringVar(value="0 items  •  Total: 0 signs" if en else "0 предметов  •  Итого: 0 signs")
        ctk.CTkLabel(hl, textvariable=self.inv_total_var, text_color=P["GOLD"], font=(FONT, 12, "bold"), anchor="w").pack(fill="x", pady=(1, 0))

        hbtns = ctk.CTkFrame(hdr, fg_color="transparent")
        hbtns.pack(side="right", padx=10, pady=9)
        self.btn_inv_clear = ctk.CTkButton(
            hbtns, text=tr("clear"), width=62, height=28, corner_radius=7,
            fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fca5a5", font=(FONT, 11, "bold"),
            command=self._clear_inventory_click,
        )
        self.btn_inv_clear.pack(side="right", padx=(5, 0))
        ctk.CTkButton(
            hbtns, text="📋 Copy" if en else "📋 Копировать", width=86, height=28, corner_radius=7,
            fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"),
            command=self._copy_inventory_summary,
        ).pack(side="right")
        self.btn_inv_add = ctk.CTkButton(
            hbtns, text="+ Add" if en else "+ Добавить", width=78 if en else 98, height=28, corner_radius=7,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 11, "bold"),
            command=lambda: self._open_item_browser_modal(mode="bag"),
        )
        self.btn_inv_add.pack(side="right", padx=(0, 5))

        # Filters + Search
        fbar = ctk.CTkFrame(v, fg_color="transparent")
        fbar.pack(fill="x", padx=12, pady=(0, 6))
        self.inv_search_entry = ctk.CTkEntry(
            fbar, height=28, width=155, corner_radius=8,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search bag…" if en else "Поиск…",
            font=(FONT, 11),
        )
        self.inv_search_entry.pack(side="right", padx=(6, 0))
        if self.inv_query:
            self.inv_search_entry.insert(0, self.inv_query)
        self.inv_search_entry.bind("<KeyRelease>", self._on_inv_search)

        self.inv_filter_btns = {}
        inv_pills = [
            ("all", "All" if en else "Все"),
            ("beequips", "Beequips" if en else "Биквипы"),
            ("cubs", "Cubs" if en else "Кубы"),
            ("vouchers", "Vouchers" if en else "Ваучеры"),
            ("stickers", "Stickers" if en else "Стикеры"),
        ]
        for fk, flbl in inv_pills:
            act = (self.inv_filter == fk)
            pb = ctk.CTkButton(
                fbar, text=flbl, height=26, width=46 if fk == "all" else 68, corner_radius=12,
                fg_color=P["BLURPLE"] if act else P["SIDEBAR"], hover_color=P["BLURPLE_H"],
                text_color="#fff" if act else P["MUTED"], font=(FONT, 10, "bold"),
                command=lambda k=fk: self._set_inv_filter(k),
            )
            pb.pack(side="left", padx=(0, 4))
            self.inv_filter_btns[fk] = pb

        # Ultra-fast native Treeview table (0 lag, 1 OS widget!)
        tcard = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        tcard.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        self.inv_empty_lbl = ctk.CTkLabel(
            tcard,
            text=(
                "Your Bag is empty.\nOpen any item in Check and click '★ Save' to track your net worth."
                if en else
                "Сумка пуста.\nОткройте любой предмет в Поиске и нажмите «★ Сохр.», чтобы считать общую стоимость."
            ),
            text_color=P["MUTED"], font=(FONT, 12), justify="center", wraplength=420,
        )
        self.inv_tree_wrap = tk.Frame(tcard, bg=P["CARD"])
        self.inv_tree = ttk.Treeview(
            self.inv_tree_wrap, style="Phoenix.Treeview",
            columns=("name", "roll", "qty", "val"), show="headings", selectmode="browse",
        )
        self.inv_tree.heading("name", text="Item" if en else "Предмет", anchor="w")
        self.inv_tree.heading("roll", text="Roll / Type" if en else "Статы / Тип", anchor="w")
        self.inv_tree.heading("qty", text="Qty" if en else "Шт.", anchor="center")
        self.inv_tree.heading("val", text="Value" if en else "Цена", anchor="e")
        self.inv_tree.column("name", width=155, minwidth=100, anchor="w", stretch=True)
        self.inv_tree.column("roll", width=195, minwidth=110, anchor="w", stretch=True)
        self.inv_tree.column("qty", width=44, minwidth=36, anchor="center", stretch=False)
        self.inv_tree.column("val", width=112, minwidth=85, anchor="e", stretch=False)
        self.inv_tree.tag_configure("even", background=P["CARD"])
        self.inv_tree.tag_configure("odd", background=P["SIDEBAR"])
        inv_vsb = ttk.Scrollbar(self.inv_tree_wrap, orient="vertical", style="Dark.Vertical.TScrollbar", command=self.inv_tree.yview)
        self.inv_tree.configure(yscrollcommand=inv_vsb.set)
        inv_vsb.pack(side="right", fill="y")
        self.inv_tree.pack(side="left", fill="both", expand=True)
        self.inv_tree.bind("<Double-1>", lambda _e: self._inv_action_sel("open"))
        self.inv_tree.bind("<Delete>", lambda _e: self._inv_action_sel("delete"))

        # Clear bottom action bar (no tiny unreadable buttons!)
        abar = ctk.CTkFrame(v, fg_color="transparent")
        abar.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkButton(abar, text="🔍 Open" if en else "🔍 Открыть", width=92, height=30, corner_radius=8, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 11, "bold"), command=lambda: self._inv_action_sel("open")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(abar, text="+ Give" if en else "+ Отдаю", width=80, height=30, corner_radius=8, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 11, "bold"), command=lambda: self._inv_action_sel("give")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(abar, text="−", width=32, height=30, corner_radius=8, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 13, "bold"), command=lambda: self._inv_action_sel("minus")).pack(side="left", padx=(0, 3))
        ctk.CTkButton(abar, text="+", width=32, height=30, corner_radius=8, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 13, "bold"), command=lambda: self._inv_action_sel("plus")).pack(side="left", padx=(0, 6))
        ctk.CTkButton(abar, text="✕ Delete" if en else "✕ Удалить", width=86, height=30, corner_radius=8, fg_color=P["SIDEBAR"], hover_color=P["RED_BG"], text_color=P["MUTED"], font=(FONT, 11, "bold"), command=lambda: self._inv_action_sel("delete")).pack(side="right")
        self._inv_dirty = True

    def _build_trade_view(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        v = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["trade"] = v

        top = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        top.pack(fill="x", padx=12, pady=(10, 6))
        tr1 = ctk.CTkFrame(top, fg_color="transparent")
        tr1.pack(fill="x", padx=12, pady=(10, 6))
        self.trade_verdict_var = tk.StringVar(
            value="Scan a trade or add items below" if en else "Просканируй трейд или добавь предметы ниже"
        )
        self.trade_verdict_lbl = ctk.CTkLabel(tr1, textvariable=self.trade_verdict_var, text_color=P["GOLD"], font=(FONT, 14, "bold"), anchor="w")
        self.trade_verdict_lbl.pack(side="left", fill="x", expand=True)
        snip_lbl_t = self.settings["snip_hotkey"]["label"]
        self.btn_trade_scan = ctk.CTkButton(
            tr1, text=f"Scan Trade ({snip_lbl_t})" if en else f"Скан трейда ({snip_lbl_t})",
            width=128 if en else 142, height=28, corner_radius=7,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 11, "bold"),
            command=self.start_snip_scan,
        )
        self.btn_trade_scan.pack(side="right", padx=(6, 0))
        self._add_tooltip(
            self.btn_trade_scan,
            "Drag around a full Roblox trade window or Offering/LF card (or press Ctrl+V)"
            if en else
            "Обведи окно обмена Roblox или карточку Offering / Looking For (или нажми Ctrl+V)",
        )

        self.trade_prog = ctk.CTkProgressBar(top, height=9, corner_radius=5, fg_color=P["RED_BG"], progress_color=P["GOLD"])
        self.trade_prog.set(0.5)
        self.trade_prog.pack(fill="x", padx=12, pady=(0, 6))

        tr_act = ctk.CTkFrame(top, fg_color="transparent")
        tr_act.pack(fill="x", padx=12, pady=(0, 8))
        self.btn_trade_png = ctk.CTkButton(tr_act, text="W/F/L PNG", width=82, height=26, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["BLURPLE"], border_width=1, border_color=P["BORDER"], text_color="#a5b4fc", font=(FONT, 10, "bold"), command=self.share_trade_card_png)
        self.btn_trade_png.pack(side="left", padx=(0, 5))
        self._add_tooltip(
            self.btn_trade_png,
            "Copy PNG trade verdict card to clipboard (paste with Ctrl+V)" if en else "Скопировать PNG-карточку оценки W/F/L в буфер (Ctrl+V)",
        )
        self.btn_trade_ad_png = ctk.CTkButton(tr_act, text="Trade Ad" if en else "Пост PNG", width=76, height=26, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["GREEN_BG"], border_width=1, border_color=P["BORDER"], text_color="#86efac", font=(FONT, 10, "bold"), command=self.share_trade_ad_png)
        self.btn_trade_ad_png.pack(side="left", padx=(0, 5))
        self._add_tooltip(
            self.btn_trade_ad_png,
            "Copy clean OFFERING / LOOKING FOR Trade Ad PNG (with icons, no verdict)" if en else "Скопировать PNG-объявление ОТДАЮ / ИЩУ (с иконками, без вердикта)",
        )
        ctk.CTkButton(tr_act, text="Copy Text" if en else "Текст", width=74 if en else 62, height=26, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], font=(FONT, 10, "bold"), command=self.copy_trade_summary).pack(side="left", padx=(0, 5))
        btn_sw = ctk.CTkButton(tr_act, text="⇄ Swap" if en else "⇄ Местами", width=66 if en else 84, height=26, corner_radius=7, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 10, "bold"), command=self.swap_trade_sides)
        btn_sw.pack(side="left")
        self._add_tooltip(btn_sw, "Swap Give & Get sides" if en else "Поменять местами Отдаю и Получаю")
        ctk.CTkButton(tr_act, text=tr("trade_reset"), width=58, height=26, corner_radius=7, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fca5a5", font=(FONT, 10, "bold"), command=self.clear_trade).pack(side="right")

        self.trade_hint_var = tk.StringVar(value="")
        self.trade_hint_lbl = ctk.CTkLabel(top, textvariable=self.trade_hint_var, text_color=P["MUTED"], font=(FONT, 10, "bold"), anchor="w", justify="left", wraplength=520)
        self.trade_bal_var = tk.StringVar(value="")
        self.trade_bal_lbl = ctk.CTkLabel(top, textvariable=self.trade_bal_var, text_color="#93c5fd", font=(FONT, 10, "bold"), anchor="w", justify="left", wraplength=520)

        # Quick-Add Search Bar + Visual Item Browser (debounced, 0 lag!)
        tbar = ctk.CTkFrame(v, fg_color="transparent")
        tbar.pack(fill="x", padx=12, pady=(0, 8))
        self.trade_search_entry = ctk.CTkEntry(
            tbar, height=34, corner_radius=9,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search item or stat (Smiley HM, Toy Drum 4 BAP, Bee Cub)…" if en else "Поиск предмета или стата (Smiley HM, Drum 4 BAP, Bee Cub)…",
            font=(FONT, 11),
        )
        self.trade_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.trade_search_entry.bind("<KeyRelease>", self._on_trade_search_change)
        self.trade_search_entry.bind("<Escape>", lambda _e: self._hide_trade_suggest())
        self.trade_search_entry.bind("<Return>", lambda _e: self._quick_add_trade_top("give"))

        self.btn_trade_browse = ctk.CTkButton(
            tbar, text="Browse" if en else "Каталог", width=70 if en else 76, height=34, corner_radius=9,
            fg_color=P["CARD_ALT"], hover_color=P["BLURPLE"], border_width=1, border_color=P["BORDER"],
            text_color=P["TEXT"], font=(FONT, 11, "bold"),
            command=lambda: self._open_item_browser_modal(mode="trade", default_side="give"),
        )
        self.btn_trade_browse.pack(side="left", padx=(0, 4))
        self._add_tooltip(
            self.btn_trade_browse,
            "Pick items visually by category & icons (Beequips, Stickers, Cubs, From Bag)"
            if en else
            "Выбрать предметы по категориям и иконкам (Биквипы, Стикеры, Кубы, Из сумки)",
        )
        ctk.CTkButton(
            tbar, text="+ Give" if en else "+ Отд", width=62, height=34, corner_radius=9,
            fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 11, "bold"),
            command=lambda: self._quick_add_trade_top("give"),
        ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(
            tbar, text="+ Get" if en else "+ Пол", width=60, height=34, corner_radius=9,
            fg_color=P["GREEN_BG"], hover_color=P["GREEN"], text_color="#bbf7d0", font=(FONT, 11, "bold"),
            command=lambda: self._quick_add_trade_top("get"),
        ).pack(side="left")

        cols = ctk.CTkFrame(v, fg_color="transparent")
        cols.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        cols.grid_columnconfigure(0, weight=1, uniform="tc")
        cols.grid_columnconfigure(1, weight=1, uniform="tc")
        cols.grid_rowconfigure(0, weight=1)

        self.give_sum_var = tk.StringVar(value="0 signs")
        self.get_sum_var = tk.StringVar(value="0 signs")
        self.give_list_frame = self._make_trade_col(cols, 0, "YOU GIVE" if en else "ВЫ ОТДАЁТЕ", P["RED"], self.give_sum_var, "give")
        self.get_list_frame = self._make_trade_col(cols, 1, "YOU GET" if en else "ВЫ ПОЛУЧАЕТЕ", P["GREEN"], self.get_sum_var, "get")
        self._render_trade()

    def _make_trade_col(self, parent, col_i, title, accent, sum_var, side):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        card = ctk.CTkFrame(parent, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        card.grid(row=0, column=col_i, sticky="nsew", padx=(0 if col_i == 0 else 6, 0))
        ctk.CTkFrame(card, fg_color=accent, height=3, corner_radius=2).pack(fill="x", padx=10, pady=(6, 0))
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=10, pady=(6, 4))
        ctk.CTkLabel(hdr, text=title, text_color=accent, font=(FONT, 11, "bold")).pack(side="left")
        ctk.CTkLabel(hdr, textvariable=sum_var, text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="right")

        sf = ctk.CTkScrollableFrame(
            card, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=P["BORDER"], scrollbar_button_hover_color=P["HOVER"],
        )
        sf.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        ctk.CTkButton(
            card,
            text=("+ Add to Give" if side == "give" else "+ Add to Get") if en else ("+ Добавить в Отдаю" if side == "give" else "+ Добавить в Получаю"),
            height=26, corner_radius=7,
            fg_color=P["SIDEBAR"], hover_color=P["RED_BG"] if side == "give" else P["GREEN_BG"],
            text_color=P["MUTED"], font=(FONT, 10, "bold"),
            command=lambda s=side: self._open_item_browser_modal(mode="trade", default_side=s),
        ).pack(fill="x", padx=8, pady=(0, 6))
        return sf

    def _build_market_view(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        v = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["market"] = v

        hdr = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        hdr.pack(fill="x", padx=12, pady=(10, 6))
        hl = ctk.CTkFrame(hdr, fg_color="transparent")
        hl.pack(side="left", padx=12, pady=9, fill="x", expand=True)
        ctk.CTkLabel(hl, text="Live Market Watch" if en else "Живой рынок (Market Watch)", text_color=P["TEXT"], font=(FONT, 15, "bold"), anchor="w").pack(fill="x")
        self.mw_sub_var = tk.StringVar(value="")
        ctk.CTkLabel(hl, textvariable=self.mw_sub_var, text_color=P["MUTED"], font=(FONT, 11), anchor="w").pack(fill="x")
        ctk.CTkButton(hdr, text="↻ Sync Live" if en else "↻ Обновить", width=92, height=30, corner_radius=8, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], font=(FONT, 11, "bold"), command=lambda: self._start_live_prices_sync(manual=True)).pack(side="right", padx=10)

        # Market filter pills + debounced search
        mbar = ctk.CTkFrame(v, fg_color="transparent")
        mbar.pack(fill="x", padx=12, pady=(0, 4))
        self.mw_filter_btns = {}
        mw_pills = [
            ("all", "All" if en else "Все"),
            ("quests", "Quests" if en else "Квесты"),
            ("up", "▲ Up" if en else "▲ Рост"),
            ("down", "▼ Down" if en else "▼ Спад"),
            ("beequips", "Beequips" if en else "Биквипы"),
            ("cubs", "Cubs" if en else "Кубы"),
            ("vouchers", "Vouchers" if en else "Ваучеры"),
            ("stickers", "Stickers" if en else "Стикеры"),
        ]
        for fk, flbl in mw_pills:
            act = (self.mw_filter == fk)
            pw = 36 if fk == "all" else (58 if fk in ("up", "down", "cubs", "quests") else 64)
            pb = ctk.CTkButton(
                mbar, text=flbl, height=26, width=pw, corner_radius=12,
                fg_color=P["BLURPLE"] if act else P["SIDEBAR"], hover_color=P["BLURPLE_H"],
                text_color="#fff" if act else P["MUTED"], font=(FONT, 10, "bold"),
                command=lambda k=fk: self._set_mw_filter(k),
            )
            pb.pack(side="left", padx=(0, 4))
            self.mw_filter_btns[fk] = pb

        ms_row = ctk.CTkFrame(v, fg_color="transparent")
        ms_row.pack(fill="x", padx=12, pady=(0, 6))
        self.mw_search_entry = ctk.CTkEntry(
            ms_row, height=28, corner_radius=8,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search market (Snow Cub, Elf Cap, Bear Bee)…" if en else "Поиск по рынку (Snow Cub, Elf Cap, Bear Bee)…",
            font=(FONT, 11),
        )
        self.mw_search_entry.pack(fill="x", expand=True)
        if self.mw_query:
            self.mw_search_entry.insert(0, self.mw_query)
        self.mw_search_entry.bind("<KeyRelease>", self._on_mw_search)

        # Ultra-fast native Treeview (145 rows in ~2 ms instead of 955 ms!)
        mcard = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        mcard.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        mw_wrap = tk.Frame(mcard, bg=P["CARD"])
        mw_wrap.pack(fill="both", expand=True, padx=4, pady=4)
        self.mw_tree = ttk.Treeview(
            mw_wrap, style="Phoenix.Treeview",
            columns=("name", "info", "price", "was"), show="headings", selectmode="browse",
        )
        self.mw_tree.heading("name", text="Item (2x click = open)" if en else "Предмет (2× клик = открыть)", anchor="w")
        self.mw_tree.heading("info", text="Details" if en else "Инфо", anchor="w")
        self.mw_tree.heading("price", text="Live" if en else "Сейчас", anchor="e")
        self.mw_tree.heading("was", text="Was" if en else "Было", anchor="e")
        self.mw_tree.column("name", width=155, minwidth=105, anchor="w", stretch=True)
        self.mw_tree.column("info", width=185, minwidth=110, anchor="w", stretch=True)
        self.mw_tree.column("price", width=105, minwidth=85, anchor="e", stretch=False)
        self.mw_tree.column("was", width=72, minwidth=55, anchor="e", stretch=False)
        self.mw_tree.tag_configure("up", foreground=P["GREEN"], background=P["CARD"])
        self.mw_tree.tag_configure("down", foreground=P["RED"], background=P["CARD"])
        self.mw_tree.tag_configure("stable", foreground=P["GOLD"], background=P["CARD"])
        self.mw_tree.tag_configure("up_odd", foreground=P["GREEN"], background=P["SIDEBAR"])
        self.mw_tree.tag_configure("down_odd", foreground=P["RED"], background=P["SIDEBAR"])
        self.mw_tree.tag_configure("stable_odd", foreground=P["GOLD"], background=P["SIDEBAR"])
        mw_vsb = ttk.Scrollbar(mw_wrap, orient="vertical", style="Dark.Vertical.TScrollbar", command=self.mw_tree.yview)
        self.mw_tree.configure(yscrollcommand=mw_vsb.set)
        mw_vsb.pack(side="right", fill="y")
        self.mw_tree.pack(side="left", fill="both", expand=True)
        self.mw_tree.bind("<Double-1>", lambda _e: self._mw_action_sel("open"))

        # Clean bottom action bar
        mfoot = ctk.CTkFrame(v, fg_color="transparent")
        mfoot.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkButton(mfoot, text="🔍 Open in Check" if en else "🔍 Открыть", width=116, height=30, corner_radius=8, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 11, "bold"), command=lambda: self._mw_action_sel("open")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(mfoot, text="+ Give" if en else "+ Отдаю", width=80, height=30, corner_radius=8, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 11, "bold"), command=lambda: self._mw_action_sel("give")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(mfoot, text="+ Get" if en else "+ Получаю", width=86, height=30, corner_radius=8, fg_color=P["GREEN_BG"], hover_color=P["GREEN"], text_color="#bbf7d0", font=(FONT, 11, "bold"), command=lambda: self._mw_action_sel("get")).pack(side="left")

        self._market_dirty = True
        self._mw_rows_cache = None

    def _build_log_view(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        v = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["log"] = v

        card = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        card.pack(fill="x", padx=12, pady=(10, 8))
        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(10, 6))
        self.log_title_var = tk.StringVar(value="Roblox Sticker History" if en else "История стикеров Roblox")
        ctk.CTkLabel(top, textvariable=self.log_title_var, text_color=P["TEXT"], font=(FONT, 14, "bold")).pack(side="left")
        ctk.CTkButton(top, text=tr("clear"), width=56, height=24, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 10, "bold"), command=self._clear_log).pack(side="right", padx=(4, 0))
        ctk.CTkButton(top, text="CSV", width=46, height=24, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], font=(FONT, 10, "bold"), command=self._export_log_csv).pack(side="right", padx=(4, 0))
        ctk.CTkButton(top, text=tr("roblox_profile"), width=98, height=24, corner_radius=6, fg_color=P["GOLD"], hover_color="#e0a62e", text_color="#111", font=(FONT, 10, "bold"), command=self._open_sel_roblox).pack(side="right")

        self.log_info_var = tk.StringVar(
            value="Click any sticker inside Roblox to inspect its Creator, Trade Count, Duped & Locked status." if en
            else "Кликните любой стикер в Roblox — здесь появятся Создатель, Трейды, Duped и Locked."
        )
        ctk.CTkLabel(card, textvariable=self.log_info_var, text_color=P["MUTED"], font=(FONT, 11), anchor="w", wraplength=510).pack(fill="x", padx=12, pady=(0, 10))

        tcard = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        tcard.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        cols = ("sticker_name", "creator", "trades", "duped", "locked", "created")
        self.log_tree = ttk.Treeview(tcard, columns=cols, show="headings")
        for cid, lbl, w in [("sticker_name", "Sticker", 130), ("creator", "Creator", 96), ("trades", "Trades", 48), ("duped", "Duped", 48), ("locked", "Locked", 50), ("created", "Created", 112)]:
            self.log_tree.heading(cid, text=lbl, anchor="w")
            self.log_tree.column(cid, width=w, minwidth=44, anchor="w", stretch=True)
        self.log_tree.tag_configure("flagged", foreground=P["RED"])
        self.log_tree.bind("<<TreeviewSelect>>", self._on_log_select)
        l_vsb = ttk.Scrollbar(tcard, orient="vertical", command=self.log_tree.yview)
        l_hsb = ttk.Scrollbar(tcard, orient="horizontal", command=self.log_tree.xview)
        self.log_tree.configure(yscrollcommand=l_vsb.set, xscrollcommand=l_hsb.set)
        l_vsb.pack(side="right", fill="y", pady=(6, 4), padx=(0, 4))
        l_hsb.pack(side="bottom", fill="x", padx=6, pady=(0, 4))
        self.log_tree.pack(fill="both", expand=True, padx=(6, 0), pady=(6, 0))

    def _build_mini_shell(self, snip_lbl):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        self.mini_shell = ctk.CTkFrame(self.root, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BLURPLE"], corner_radius=0)

        # Pack right-side controls FIRST so long item text NEVER pushes buttons off-screen!
        self.btn_mini_expand = ctk.CTkButton(
            self.mini_shell, text="↗", width=32, height=30, corner_radius=8,
            fg_color=P["CARD"], hover_color=P["HOVER"], font=(FONT, 13, "bold"),
            command=lambda: self.toggle_mini_mode(False),
        )
        self.btn_mini_expand.pack(side="right", padx=(0, 8), pady=8)
        self._add_tooltip(
            self.btn_mini_expand,
            "Expand back to full window (or double-click bar)" if en else "Развернуть в полное окно (или двойной клик по полоске)",
        )

        self.btn_mini_snip = ctk.CTkButton(
            self.mini_shell, text=f"Scan {snip_lbl}" if en else f"Скан {snip_lbl}",
            width=88, height=30, corner_radius=8,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], font=(FONT, 11, "bold"),
            command=self.start_snip_scan,
        )
        self.btn_mini_snip.pack(side="right", padx=(0, 5), pady=8)

        self.mini_price_var = tk.StringVar(value="—")
        self.mini_price_lbl = ctk.CTkLabel(
            self.mini_shell, textvariable=self.mini_price_var,
            text_color=P["GOLD"], font=(FONT, 13, "bold"), anchor="e",
        )
        self.mini_price_lbl.pack(side="right", padx=(4, 8), pady=8)

        left = ctk.CTkFrame(self.mini_shell, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=(10, 4), pady=6)
        self.mini_title_var = tk.StringVar(value=tr("ready"))
        lbl_mt = ctk.CTkLabel(left, textvariable=self.mini_title_var, text_color=P["TEXT"], font=(FONT, 12, "bold"), anchor="w", width=10)
        lbl_mt.pack(fill="x")
        self.mini_sub_var = tk.StringVar(value=f"{snip_lbl} scan • Ctrl+V paste" if en else f"{snip_lbl} скан • Ctrl+V буфер")
        lbl_ms = ctk.CTkLabel(left, textvariable=self.mini_sub_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w", width=10)
        lbl_ms.pack(fill="x")

        # Double-click anywhere on the mini bar to expand back to full window
        expand_fn = lambda _e=None: self.toggle_mini_mode(False)
        for w in (self.mini_shell, left, lbl_mt, lbl_ms, self.mini_price_lbl):
            try:
                w.bind("<Double-Button-1>", expand_fn)
            except Exception:
                pass

    def _set_mini_info(self, title=None, sub=None, price=None):
        if title is not None:
            t = str(title).strip()
            self.mini_title_var.set((t[:26] + "…") if len(t) > 27 else t)
        if sub is not None:
            s = str(sub).strip()
            self.mini_sub_var.set((s[:38] + "…") if len(s) > 39 else s)
        if price is not None:
            self.mini_price_var.set(str(price).strip())

    # ───────────── LIGHTWEIGHT HOVER TOOLTIPS (0% IDLE CPU) ─────────────
    def _add_tooltip(self, widget, text_or_fn):
        targets = [widget]
        for attr in ("_canvas", "_text_label", "_image_label"):
            sub = getattr(widget, attr, None)
            if sub is not None:
                targets.append(sub)

        def on_enter(_e=None):
            if self._tip_hide_after:
                try:
                    self.root.after_cancel(self._tip_hide_after)
                except Exception:
                    pass
                self._tip_hide_after = None
            if self._tip_owner is widget and self._tip_win and self._tip_win.winfo_exists():
                return
            if self._tip_after:
                try:
                    self.root.after_cancel(self._tip_after)
                except Exception:
                    pass
            self._tip_owner = widget
            self._tip_after = self.root.after(220, lambda w=widget, tf=text_or_fn: self._show_tooltip(w, tf))

        def on_leave(_e=None):
            if self._tip_hide_after:
                try:
                    self.root.after_cancel(self._tip_hide_after)
                except Exception:
                    pass
            self._tip_hide_after = self.root.after(60, lambda w=widget: self._maybe_hide_tooltip(w))

        def on_click(_e=None):
            self._hide_tooltip()

        for t in targets:
            try:
                t.bind("<Enter>", on_enter, add="+")
                t.bind("<Leave>", on_leave, add="+")
                t.bind("<ButtonPress-1>", on_click, add="+")
            except Exception:
                pass

    def _pointer_inside(self, widget):
        try:
            if not widget or not widget.winfo_exists() or not widget.winfo_ismapped():
                return False
            px, py = self.root.winfo_pointerxy()
            wx, wy = widget.winfo_rootx(), widget.winfo_rooty()
            ww, wh = widget.winfo_width(), widget.winfo_height()
            return wx <= px <= wx + ww and wy <= py <= wy + wh
        except Exception:
            return False

    def _maybe_hide_tooltip(self, widget):
        self._tip_hide_after = None
        if not self._pointer_inside(widget):
            self._hide_tooltip()

    def _show_tooltip(self, widget, text_or_fn):
        self._tip_after = None
        if not self._running or not self._pointer_inside(widget):
            return
        txt = text_or_fn() if callable(text_or_fn) else str(text_or_fn or "")
        if not txt:
            return
        self._hide_tooltip()
        try:
            P = self.P
            tw = tk.Toplevel(self.root)
            tw.withdraw()
            tw.overrideredirect(True)
            tw.attributes("-topmost", True)
            tw.configure(bg=P["BORDER"])
            lbl = tk.Label(
                tw, text=txt, bg="#111214", fg=P["TEXT"],
                font=(FONT, 9), padx=8, pady=4, justify="left",
            )
            lbl.pack(padx=1, pady=1)
            tw.update_idletasks()
            tw_w, tw_h = tw.winfo_reqwidth(), tw.winfo_reqheight()
            wx, wy = widget.winfo_rootx(), widget.winfo_rooty()
            ww, wh = widget.winfo_width(), widget.winfo_height()
            vx, vy, vw, vh = get_virtual_screen_rect()
            x = wx + (ww - tw_w) // 2
            y = wy + wh + 6
            if x + tw_w > vx + vw - 8:
                x = vx + vw - tw_w - 8
            if x < vx + 8:
                x = vx + 8
            if y + tw_h > vy + vh - 8:
                y = wy - tw_h - 6
            tw.geometry(f"+{int(x)}+{int(y)}")
            _set_tool_window_no_anim(tw, no_activate=True)
            tw.deiconify()
            self._tip_win = tw
            self._tip_owner = widget
        except Exception:
            self._hide_tooltip()

    def _hide_tooltip(self):
        for attr in ("_tip_after", "_tip_hide_after"):
            aid = getattr(self, attr, None)
            if aid:
                try:
                    self.root.after_cancel(aid)
                except Exception:
                    pass
                setattr(self, attr, None)
        tw = getattr(self, "_tip_win", None)
        if tw:
            try:
                if tw.winfo_exists():
                    tw.destroy()
            except Exception:
                pass
        self._tip_win = None
        self._tip_owner = None

    # ───────────── NAVIGATION, MINI, THEME & LANGUAGE ─────────────
    def switch_tab(self, tab):
        P = self.P
        self._hide_tooltip()
        self._hide_suggest()
        self._hide_trade_suggest()
        self.active_tab = tab
        for k, f in self.views.items():
            if k == tab:
                f.pack(fill="both", expand=True)
            else:
                f.pack_forget()
        for k, b in self.rail_btns.items():
            b.configure(fg_color=P["BLURPLE"] if k == tab else P["CARD"])
        if tab == "market" and getattr(self, "_market_dirty", True):
            self._render_market_watch()
        elif tab == "inventory" and getattr(self, "_inv_dirty", True):
            self._render_inventory()

    def _toggle_on_top(self):
        P = self.P
        self.on_top = not self.on_top
        self.root.attributes("-topmost", self.on_top)
        self.btn_ontop.configure(
            fg_color=P["BLURPLE"] if self.on_top else P["CARD"],
            text_color="#fff" if self.on_top else P["MUTED"],
        )

    def toggle_mini_mode(self, mini):
        self._hide_tooltip()
        self._hide_suggest()
        self._hide_trade_suggest()
        want_mini = bool(mini)
        if want_mini:
            if not self.is_mini:
                try:
                    if self.root.state() == "zoomed":
                        self.root.state("normal")
                        self.root.update_idletasks()
                except Exception:
                    pass
                self._normal_geo = self.root.geometry()
            self.is_mini = True
            self.main_shell.pack_forget()
            self.mini_shell.pack(fill="both", expand=True)
            self.root.minsize(400, 60)
            self.root.maxsize(760, 68)
            self.root.resizable(True, False)
            self.root.geometry("460x64")
            self.root.attributes("-topmost", True)
        else:
            self.is_mini = False
            self.mini_shell.pack_forget()
            self.main_shell.pack(fill="both", expand=True)
            self.root.resizable(True, True)
            self.root.maxsize(0, 0)
            self.root.minsize(640, 600)
            self.root.geometry(self._normal_geo)
            self.root.attributes("-topmost", self.on_top)

    def toggle_language(self):
        global CURRENT_LANG
        CURRENT_LANG = "ru" if CURRENT_LANG == "en" else "en"
        self.settings["lang"] = CURRENT_LANG
        save_settings(self.settings)
        self._rebuild_ui()

    def set_phoenix_theme(self, tid):
        if tid not in PHOENIX_THEMES:
            return
        self.theme_id = tid
        self.P = PHOENIX_THEMES[tid]
        self.settings["phoenix_theme"] = tid
        save_settings(self.settings)
        self._rebuild_ui()

    def _rebuild_ui(self):
        self._hide_tooltip()
        saved_item = self.current_item
        saved_src = self.current_source
        saved_meta = self.current_log_meta
        saved_cands = list(self.inferred_candidates)
        for mw_attr in ("settings_win", "_trade_browser_win", "_trade_bq_win"):
            mw = getattr(self, mw_attr, None)
            if mw and mw.winfo_exists():
                try:
                    mw.destroy()
                except Exception:
                    pass
            setattr(self, mw_attr, None)
        for w in self.root.winfo_children():
            w.destroy()
        self.root.configure(fg_color=self.P["RAIL"])
        _apply_dwm_dark_titlebar(self.root, self.P["RAIL"], self.P["TEXT"])
        self._apply_ttk_dark_style()
        saved_mini = self.is_mini
        self._build_ui()
        self._render_quick_items()
        self._render_trade()
        self._render_log_table()
        if saved_item:
            self.show_item(saved_item, source=saved_src, log_meta=saved_meta, add_recent=False, preserve_state=True, candidates=saved_cands)
        if self.pending_update_info and not self.update_dismissed:
            self._show_update_banner()
        if saved_mini:
            self.toggle_mini_mode(True)
        self._set_status()

    # ───────────── SEARCH & QUICK ITEMS ─────────────
    def _render_quick_items(self):
        if not (hasattr(self, "quick_wrap") and self.quick_wrap.winfo_exists()):
            return
        for w in self.quick_wrap.winfo_children():
            w.destroy()
        P = self.P
        ctk = self.ctk
        picks = ["smileysticker", "toydrum", "candyring", "pinecone", "cubbuddyvoucher", "bearbeevoucher"]
        found = [self.db.items[k] for k in picks if k in self.db.items]
        if not found:
            return
        ctk.CTkLabel(self.quick_wrap, text="TRY AN EXAMPLE" if CURRENT_LANG == "en" else "ПРИМЕРЫ ДЛЯ СТАРТА", text_color=P["MUTED"], font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
        row = ctk.CTkFrame(self.quick_wrap, fg_color="transparent")
        row.pack(fill="x")
        for it in found[:4]:
            ctk.CTkButton(
                row, text=it["name"], height=26, corner_radius=7,
                fg_color=P["SIDEBAR"], hover_color=P["HOVER"], border_width=1, border_color=P["BORDER"],
                text_color=P["TEXT"], font=(FONT, 11, "bold"),
                command=lambda item=it: self.show_item(item, source="Quick"),
            ).pack(side="left", padx=(0, 5))

    def _on_search_change(self, _e=None):
        if getattr(self, "_search_after", None):
            try:
                self.root.after_cancel(self._search_after)
            except Exception:
                pass
            self._search_after = None
        if not self.search_entry.get().strip():
            self._hide_suggest()
            return
        self._search_after = self.root.after(45, self._render_search_suggest)

    def _render_search_suggest(self):
        self._search_after = None
        q = self.search_entry.get().strip()
        if not q:
            self._hide_suggest()
            return
        res = self.db.search_list(q, limit=8)
        self.suggest_items = res
        if not res:
            self._hide_suggest()
            return
        P = self.P
        ctk = self.ctk
        pool = getattr(self, "_suggest_pool", [])
        while len(pool) < len(res):
            b = ctk.CTkButton(
                self.suggest_frame, text="", height=30, corner_radius=6, anchor="w",
                fg_color="transparent", hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"),
            )
            pool.append(b)
        self._suggest_pool = pool
        for i, b in enumerate(pool):
            if i < len(res):
                it = res[i]
                pr = it["price_pretty"] if it["type"] != "beequip" else "Beequip"
                ov = get_live_override(it["key"])
                if ov and ov.get("low") is not None:
                    pr = fmt_signs(float(ov["low"]), float(ov.get("high", ov["low"])))
                b.configure(
                    text=f"{it['name']}   •   {tr_cat(it['category'])}   ({pr})",
                    command=lambda item=it: self._pick_suggest(item),
                )
                if b.winfo_manager() != "pack":
                    b.pack(fill="x", padx=4, pady=1)
            else:
                if b.winfo_manager() == "pack":
                    b.pack_forget()
        sc = self._ctk_scale()
        x = (self.search_entry.winfo_rootx() - self.root.winfo_rootx()) / sc
        y = (self.search_entry.winfo_rooty() - self.root.winfo_rooty() + self.search_entry.winfo_height() + 4) / sc
        w = max(280, self.search_entry.winfo_width() / sc)
        self.suggest_frame.configure(width=w)
        self._suggest_open = True
        self.suggest_frame.place(x=x, y=y)
        self.suggest_frame.lift()

    def _on_search_enter(self, _e=None):
        if self.suggest_items:
            self._pick_suggest(self.suggest_items[0])

    def _pick_suggest(self, item):
        self._hide_suggest()
        self.search_entry.delete(0, "end")
        self.show_item(item, source="Search")

    def _hide_suggest(self):
        self._suggest_open = False
        try:
            self.suggest_frame.place_forget()
        except Exception:
            pass

    # ───────────── SHOW ITEM & BEEQUIP CONTROLS ─────────────
    def show_item(self, item, source="Search", log_meta=None, bq_info=None, card_open=True,
                  add_recent=True, preserve_state=False, candidates=None):
        P = self.P
        self.current_item = item
        self.current_source = source
        self.current_log_meta = log_meta
        self.last_ocr_bq_info = bq_info
        self.inferred_candidates = candidates or []
        self.last_extra_warn = "" if card_open else (
            "Stats not visible — select them manually below." if CURRENT_LANG == "en"
            else "Статы не видны на скрине — выберите вручную ниже."
        )

        self.welcome_card.pack_forget()
        if self.hero_outer.winfo_manager() != "pack":
            if self.rec_card.winfo_manager() == "pack":
                self.hero_outer.pack(fill="x", padx=6, pady=(2, 8), before=self.rec_card)
            else:
                self.hero_outer.pack(fill="x", padx=6, pady=(2, 8))
        self._render_candidates()

        # Item icon (полностью сбрасываем прошлую tk-картинку перед загрузкой новой!)
        self._clear_ctk_image(self.hero_img_lbl)
        self.hero_img_lbl.configure(text=self._fallback_icon_for_item(item))
        iurl = self._icon_for_key(item["key"])
        if iurl:
            self._request_item_icon_async(item["key"], iurl)

        self.c_meta_var.set(f"{tr_cat(item['category']).upper()}  •  {source.upper()}")
        self.c_name_var.set(item["name"])

        if item["type"] == "beequip":
            self.btn_tbl.pack(side="right")
            if self.bq_card.winfo_manager() != "pack":
                self.bq_card.pack(fill="x", padx=6, pady=(0, 8), after=self.hero_outer)

            req_rule = REQUIRED_ABILITY_RULES.get(item["key"])
            if not preserve_state:
                if bq_info:
                    w = bq_info.get("waxes")
                    wtypes = list(bq_info.get("wax_types") or [])
                    if w == 0:
                        self.bq_wax_slots = ["", "", "", "", ""]
                    elif w is not None and 1 <= w <= 4:
                        self.bq_wax_slots = (wtypes + ["hard"] * 5)[:w] + [""] * (5 - w)
                    else:
                        self.bq_wax_slots = (wtypes + ["hard"] * 5)[:5]
                    self._sync_wax_mode()
                    self.bq_pot = bq_info["pot"] if bq_info.get("pot") is not None else 3
                    si, ri, ci = find_best_cell_for_ocr(item, bq_info)
                    self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx = si, ri, ci
                    # If wax icons were cropped out of the screenshot (no visual wax types detected),
                    # and OCR saw a "(from Wax)" ability OR default "hard" is impossible while "caustic" makes it valid -> promote slot 0 to caustic!
                    if (not wtypes) and (w is not None and 1 <= w <= 5) and ("caustic" not in self.bq_wax_slots):
                        req_ok_tmp = check_required_ability(req_rule[0], bq_info["abilities"]) if req_rule else True
                        need_caustic = bool(bq_info.get("has_from_wax_ability"))
                        if not need_caustic:
                            f_hard = check_wax_stat_feasibility(item, self.bq_wax_slots, si, ri, ci, 0, req_ok_tmp)
                            if (f_hard or {}).get("level") == "impossible":
                                test_slots = list(self.bq_wax_slots)
                                test_slots[0] = "caustic"
                                f_caust = check_wax_stat_feasibility(item, test_slots, si, ri, ci, 0, req_ok_tmp)
                                if not f_caust or f_caust.get("level") != "impossible":
                                    need_caustic = True
                        if need_caustic:
                            self.bq_wax_slots[0] = "caustic"
                            self._sync_wax_mode()
                    self.bq_extra_hb_idx = find_best_extra_hb_for_ocr(item, si, bq_info)
                    self.bq_below_min = check_below_min_tier_for_ocr(item, si, ri, ci, bq_info)
                    self.bq_unw_stat_idx = find_best_unwaxed_stat_for_ocr(item, bq_info)
                    self.bq_prewax_unw_idx = find_prewax_unwaxed_stat_for_ocr(item, bq_info)
                    self.bq_wax_deltas = dict(bq_info.get("wax_deltas") or {})
                    self._pre_clamp_cell = None
                    self.bq_req_ab = check_required_ability(req_rule[0], bq_info["abilities"]) if req_rule else True
                else:
                    self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
                    self._sync_wax_mode()
                    self.bq_pot = 3
                    self.bq_sub_idx = self.bq_row_idx = self.bq_col_idx = self.bq_unw_stat_idx = self.bq_extra_hb_idx = 0
                    self.bq_prewax_unw_idx = None
                    self.bq_wax_deltas = {}
                    self.bq_below_min = None
                    self._pre_clamp_cell = None
                    self.bq_req_ab = False if req_rule else True
                self.req_ab_var.set(self.bq_req_ab)

            if req_rule:
                self.req_ab_chk.configure(text=req_ability_label(req_rule))
                if self.req_ab_bar.winfo_manager() != "pack":
                    self.req_ab_bar.pack(fill="x", padx=12, pady=(10, 0), before=self.r_pot)
            else:
                self.req_ab_bar.pack_forget()

            self._populate_beequip_dropdowns(item)
            self._raw_tbl_dirty_item = item
            if self.raw_tbl_open:
                self._fill_raw_table(item)
                self._raw_tbl_dirty_item = None
            self._recalc_beequip()
            if add_recent and self.current_eval:
                st = {
                    "pot": self.bq_pot, "wax_slots": list(self.bq_wax_slots),
                    "sub": self.bq_sub_idx, "row": self.bq_row_idx, "col": self.bq_col_idx,
                    "hb2": self.bq_extra_hb_idx,
                    "unw_stat": self.bq_unw_stat_idx, "req_ab": self.req_ab_var.get(),
                    "prewax_unw": self.bq_prewax_unw_idx, "wax_deltas": dict(self.bq_wax_deltas),
                }
                self._push_recent(item, self.current_eval["price_str"], self.current_eval["label"], st)
        else:
            self.bq_card.pack_forget()
            self.ev_card.pack_forget()
            self.verdict_lbl.pack_forget()
            self.wax_odds_box.pack_forget()
            self.raw_tbl_wrap.configure(height=160)
            self.current_wax_odds = None
            self.raw_tbl_wrap.pack_forget()
            self.raw_tbl_open = False
            self.btn_tbl.pack_forget()

            ov = get_live_override(item["key"])
            disp_lo, disp_hi, disp_price, disp_dem = item["low"], item["high"], item["price_pretty"], item["demand"]
            trend_txt, live_note, is_live = "", "", False
            if ov and ov.get("low") is not None:
                is_live = True
                disp_lo = float(ov["low"])
                disp_hi = float(ov.get("high", disp_lo))
                disp_price = fmt_signs(disp_lo, disp_hi)
                if ov.get("demand"):
                    disp_dem = str(ov["demand"])
                td = str(ov.get("trend") or "").lower()
                trend_txt = tr("trend_down") if td == "down" else (tr("trend_up") if td == "up" else (tr("trend_stable") if td == "stable" else ""))
                live_note = str(ov.get("note") or "")

            flagged = bool(log_meta and (log_meta["duped"] == "true" or log_meta["locked"] == "true"))
            ck = "RED" if flagged else price_color_key(disp_lo, disp_hi)
            col_map = {"GOLD": P["GOLD"], "GREEN": P["GREEN"], "PURPLE": P["PURPLE"], "RED": P["RED"], "TEXT": P["TEXT"], "MUTED": P["MUTED"]}
            self.hero_accent.configure(fg_color=col_map.get(ck, P["GOLD"]))

            badges = []
            if is_live:
                badges.append("LIVE MARKET")
            if trend_txt:
                badges.append(trend_txt)
            if flagged:
                badges.append("⚠ DUPED / LOCKED")
            self.c_badge_var.set("  •  ".join(badges))
            self.c_badge_lbl.configure(text_color=P["RED"] if flagged else (P["CYAN"] if is_live else P["GOLD"]))

            self.t1_lbl_var.set("LIVE MARKET VALUE" if is_live else "VALUE")
            self.t1_val_var.set(disp_price)
            self.t1_val_lbl.configure(text_color=col_map.get(ck, P["GOLD"]))
            self.t1_sub_var.set(f"was {item['price_pretty']}" if is_live else "")

            dem_txt, dem_ck = pretty_demand(disp_dem)
            self.tile2.configure(fg_color=P["SIDEBAR"], border_color=P["BORDER"])
            self.t2_lbl_var.set(tr("demand").upper())
            self.t2_lbl.configure(text_color=P["MUTED"])
            self.t2_val_var.set(dem_txt)
            self.t2_val_lbl.configure(text_color=col_map.get(dem_ck, P["MUTED"]))
            dm = re.match(r"(\d+(?:\.\d+)?)\s*/\s*10", str(disp_dem or ""))
            if dm:
                dv = min(1.0, float(dm.group(1)) / 10.0)
                self.t2_prog.set(dv)
                self.t2_prog.configure(progress_color=col_map.get(dem_ck, P["GOLD"]))
                self.t2_prog.pack(fill="x", padx=10, pady=(2, 4))
            else:
                self.t2_prog.pack_forget()
            self.t2_sub_var.set("")

            self.current_eval = {
                "price_str": disp_price, "trade_disp": disp_price,
                "lo": disp_lo, "hi": disp_hi, "label": tr_cat(item["category"]),
            }

            if log_meta:
                self.why_main_var.set(f"Creator: {log_meta['creator']} • Trades: {log_meta['trades']}" + (" • FLAGGED!" if flagged else " • Clean"))
                self.why_main_lbl.configure(text_color=P["RED"] if flagged else P["GREEN"])
                self.why_extra_var.set(f"Created: {log_meta['created']} UTC" + (f" • {live_note}" if live_note else ""))
            else:
                self.why_main_var.set(f"{tr_cat(item['category'])} — {disp_price}")
                self.why_main_lbl.configure(text_color=P["TEXT"])
                self.why_extra_var.set(live_note or ("Click a sticker in Roblox to check creator & Duped/Locked flags." if CURRENT_LANG == "en" else "Кликните стикер в Roblox для проверки создателя и Duped/Locked."))

            self._set_mini_info(item["name"], f"{tr_cat(item['category'])} • {dem_txt}", disp_price)
            if add_recent:
                self._push_recent(item, disp_price, tr_cat(item["category"]))

    def _render_candidates(self):
        for w in self.cand_inner.winfo_children():
            w.destroy()
        if len(self.inferred_candidates) <= 1:
            self.cand_bar.pack_forget()
            return
        ctk = self.ctk
        P = self.P
        ctk.CTkLabel(self.cand_inner, text="Similar matches:" if CURRENT_LANG == "en" else "Похожие варианты:", text_color="#a5b4fc", font=(FONT, 10, "bold")).pack(anchor="w", pady=(0, 4))
        row = ctk.CTkFrame(self.cand_inner, fg_color="transparent")
        row.pack(fill="x")
        for c in self.inferred_candidates[:5]:
            ctk.CTkButton(
                row, text=c["name"], height=24, corner_radius=7,
                fg_color=P["CARD"], hover_color=P["BLURPLE"], text_color=P["TEXT"], font=(FONT, 10, "bold"),
                command=lambda it=c: self.show_item(it, source="Candidate", bq_info=self.last_ocr_bq_info, candidates=self.inferred_candidates),
            ).pack(side="left", padx=(0, 4))
        anchor = (
            self.hero_outer if self.hero_outer.winfo_manager() == "pack"
            else (self.welcome_card if self.welcome_card.winfo_manager() == "pack" else self.rec_card)
        )
        if anchor and anchor.winfo_manager() == "pack":
            self.cand_bar.pack(fill="x", padx=6, pady=(0, 6), before=anchor)
        else:
            self.cand_bar.pack(fill="x", padx=6, pady=(0, 6))

    def _sync_wax_mode(self):
        used = sum(1 for s in self.bq_wax_slots if s)
        self.bq_waxes_num = used
        self.bq_wax_mode = "unwaxed" if used == 0 else ("waxed" if used >= 5 else "partial")

    def _toggle_bq_editor(self):
        self.bq_editor_open = not getattr(self, "bq_editor_open", True)
        en = (CURRENT_LANG == "en")
        if self.bq_editor_open:
            if self.bq_body.winfo_manager() != "pack":
                self.bq_body.pack(fill="x")
            self.btn_bq_toggle.configure(text="Hide ▴" if en else "Скрыть ▴")
        else:
            self.bq_body.pack_forget()
            self.btn_bq_toggle.configure(text="Edit ▾" if en else "Изменить ▾")

    def _set_pot(self, p):
        self.bq_pot = p
        self.bq_prewax_unw_idx = None
        self.bq_wax_deltas = {}
        self._recalc_beequip()

    def _clamp_to_feasible_cell(self):
        """Вариант А: при переключении на 1–4 воска автоматически переводит невозможный стат на лучший физически достижимый,
        и запоминает исходный стат, чтобы при прощёлкивании слота (Hard -> Soft -> Swirl -> Hard) он возвращался обратно!"""
        it = self.current_item
        if not it or it.get("type") != "beequip":
            return
        req_ab = self.req_ab_var.get()
        # Если ранее авто-кламп временно снизил стат (напр. на шаге Swirled), пробуем восстановить исходный при новом наборе восков
        saved = getattr(self, "_pre_clamp_cell", None)
        if saved and saved[0] == self.bq_sub_idx:
            _, s_ri, s_ci, s_hb2 = saved
            if self.bq_wax_mode != "partial":
                self.bq_row_idx, self.bq_col_idx, self.bq_extra_hb_idx = s_ri, s_ci, s_hb2
                self._pre_clamp_cell = None
                return
            sf = check_wax_stat_feasibility(
                it, self.bq_wax_slots, self.bq_sub_idx, s_ri, s_ci,
                extra_hb_idx=s_hb2, has_req_ability=req_ab,
            )
            if not (sf and sf.get("level") == "impossible"):
                self.bq_row_idx, self.bq_col_idx, self.bq_extra_hb_idx = s_ri, s_ci, s_hb2
                self._pre_clamp_cell = None
                return
        if self.bq_wax_mode != "partial":
            return
        cur_f = check_wax_stat_feasibility(
            it, self.bq_wax_slots, self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx,
            extra_hb_idx=getattr(self, "bq_extra_hb_idx", 0), has_req_ability=req_ab,
        )
        if not (cur_f and cur_f.get("level") == "impossible"):
            return
        if not getattr(self, "_pre_clamp_cell", None):
            self._pre_clamp_cell = (self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx, getattr(self, "bq_extra_hb_idx", 0))
        # Сначала пробуем сбросить 2-й бонус
        if getattr(self, "bq_extra_hb_idx", 0) > 0:
            f0 = check_wax_stat_feasibility(
                it, self.bq_wax_slots, self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx,
                extra_hb_idx=0, has_req_ability=req_ab,
            )
            if not (f0 and f0.get("level") == "impossible"):
                self.bq_extra_hb_idx = 0
                return
        self.bq_extra_hb_idx = 0
        subs = it.get("subtables", [])
        if not subs or not (0 <= self.bq_sub_idx < len(subs)):
            return
        sub = subs[self.bq_sub_idx]
        # Ищем ближайший достижимый (ri, ci) вниз от текущего выбора (наиболее высокий валидный стат!)
        best = None
        for ri in range(len(sub["rows"])):
            for ci in range(len(sub["cols"])):
                f = check_wax_stat_feasibility(
                    it, self.bq_wax_slots, self.bq_sub_idx, ri, ci, extra_hb_idx=0, has_req_ability=req_ab,
                )
                if not (f and f.get("level") == "impossible"):
                    # Предпочитаем максимально близкий (не выше текущего) и с большим суммарным индексом
                    dist = abs(ri - self.bq_row_idx) + abs(ci - self.bq_col_idx)
                    cand = (ri <= self.bq_row_idx and ci <= self.bq_col_idx, ri + ci, -dist, ri, ci)
                    if best is None or cand > best:
                        best = cand
        if best is not None:
            self.bq_row_idx, self.bq_col_idx = best[3], best[4]

    def _set_wax_preset(self, pre):
        if pre == "unwaxed":
            self.bq_wax_slots = ["", "", "", "", ""]
        elif pre == "1caustic":
            self.bq_wax_slots = ["caustic", "", "", "", ""]
        else:
            self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
        self.bq_prewax_unw_idx = None
        self.bq_wax_deltas = {}
        self._sync_wax_mode()
        self._clamp_to_feasible_cell()
        if self.current_item and self.current_item.get("type") == "beequip":
            self._populate_row_col_opts(self.current_item)
        self._recalc_beequip()

    def _cycle_wax_slot(self, idx):
        order = ["", "caustic", "hard", "soft", "swirled"]
        cur = self.bq_wax_slots[idx]
        self.bq_wax_slots[idx] = order[(order.index(cur) + 1) % len(order)] if cur in order else ""
        self.bq_prewax_unw_idx = None
        self.bq_wax_deltas = {}
        self._sync_wax_mode()
        self._clamp_to_feasible_cell()
        if self.current_item and self.current_item.get("type") == "beequip":
            self._populate_row_col_opts(self.current_item)
        self._recalc_beequip()

    def _clear_wax_slot(self, idx):
        self.bq_wax_slots[idx] = ""
        self.bq_prewax_unw_idx = None
        self.bq_wax_deltas = {}
        self._sync_wax_mode()
        self._clamp_to_feasible_cell()
        if self.current_item and self.current_item.get("type") == "beequip":
            self._populate_row_col_opts(self.current_item)
        self._recalc_beequip()

    def _populate_beequip_dropdowns(self, item):
        subs = item.get("subtables", [])
        self._sub_vals = [s["title"] for s in subs]
        if len(self._sub_vals) > 1:
            self.bq_sub_idx = min(self.bq_sub_idx, len(self._sub_vals) - 1)
            self.opt_rows["sub"][1].configure(values=self._sub_vals)
            self.opt_rows["sub"][1].set(self._sub_vals[self.bq_sub_idx])
        else:
            self.bq_sub_idx = 0
        self._populate_row_col_opts(item)
        um = item.get("unwaxed_matrix")
        ik = item.get("key", "")
        self._unw_vals = [expand_stat_readable(s, item_key=ik) for s in um["stats"]] if (um and um.get("stats")) else []
        if self._unw_vals:
            self.bq_unw_stat_idx = min(self.bq_unw_stat_idx, len(self._unw_vals) - 1)
            self.opt_rows["unw"][1].configure(values=self._unw_vals)
            self.opt_rows["unw"][1].set(self._unw_vals[self.bq_unw_stat_idx])

    def _populate_row_col_opts(self, item):
        subs = item.get("subtables", [])
        ik = item.get("key", "")
        self._row_vals, self._col_vals = [], []
        self._row_disp, self._col_disp, self._hb2_disp = [], [], []
        if subs:
            si = min(self.bq_sub_idx, len(subs) - 1)
            sub = subs[si]
            self._row_vals = [expand_stat_readable(r[0], item_key=ik) for r in sub["rows"]]
            self._col_vals = [expand_stat_readable(c, item_key=ik) for c in sub["cols"]]
            is_partial = (self.bq_wax_mode == "partial")
            req_ab = self.req_ab_var.get()

            if len(self._row_vals) > 1:
                self.bq_row_idx = min(self.bq_row_idx, len(self._row_vals) - 1)
                for ri, lbl in enumerate(self._row_vals):
                    if is_partial:
                        # Строка невозможна, только если НИ ОДИН столбец в ней не достижим с текущими восками
                        any_ok = any(
                            not (check_wax_stat_feasibility(item, self.bq_wax_slots, si, ri, ci, 0, req_ab) or {}).get("level") == "impossible"
                            for ci in range(len(self._col_vals))
                        )
                        self._row_disp.append(lbl if any_ok else f"⛔ {lbl}")
                    else:
                        self._row_disp.append(lbl)
                self.opt_rows["row"][1].configure(values=self._row_disp)
                self.opt_rows["row"][1].set(self._row_disp[self.bq_row_idx])
            else:
                self.bq_row_idx = 0

            if len(self._col_vals) > 1:
                self.bq_col_idx = min(self.bq_col_idx, len(self._col_vals) - 1)
                for ci, lbl in enumerate(self._col_vals):
                    if is_partial:
                        f = check_wax_stat_feasibility(item, self.bq_wax_slots, si, self.bq_row_idx, ci, 0, req_ab)
                        self._col_disp.append(f"⛔ {lbl}" if (f and f.get("level") == "impossible") else lbl)
                    else:
                        self._col_disp.append(lbl)
                self.opt_rows["col"][1].configure(values=self._col_disp)
                self.opt_rows["col"][1].set(self._col_disp[self.bq_col_idx])
            else:
                self.bq_col_idx = 0

            ehb_opts = get_extra_hb_options(ik, sub.get("title", ""))
            self._hb2_vals = [o["label_en"] if CURRENT_LANG == "en" else o["label_ru"] for o in ehb_opts]
            if len(self._hb2_vals) > 1:
                self.bq_extra_hb_idx = min(getattr(self, "bq_extra_hb_idx", 0), len(self._hb2_vals) - 1)
                for hi, lbl in enumerate(self._hb2_vals):
                    if is_partial and hi > 0:
                        f = check_wax_stat_feasibility(item, self.bq_wax_slots, si, self.bq_row_idx, self.bq_col_idx, hi, req_ab)
                        self._hb2_disp.append(f"⛔ {lbl}" if (f and f.get("level") == "impossible") else lbl)
                    else:
                        self._hb2_disp.append(lbl)
                self.opt_rows["hb2"][1].configure(values=self._hb2_disp)
                self.opt_rows["hb2"][1].set(self._hb2_disp[self.bq_extra_hb_idx])
            else:
                self.bq_extra_hb_idx = 0
                self._hb2_vals = []

    def _on_sub_opt(self, val):
        if val in self._sub_vals:
            self.bq_sub_idx = self._sub_vals.index(val)
            self.bq_row_idx = self.bq_col_idx = self.bq_extra_hb_idx = 0
            self.bq_below_min = None
            self._pre_clamp_cell = None
            self.bq_prewax_unw_idx = None
            self.bq_wax_deltas = {}
            self._clamp_to_feasible_cell()
            self._populate_row_col_opts(self.current_item)
            self._recalc_beequip()

    def _on_hb2_opt(self, val):
        clean = val[2:] if isinstance(val, str) and val.startswith("⛔ ") else val
        if clean in getattr(self, "_hb2_vals", []):
            self.bq_extra_hb_idx = self._hb2_vals.index(clean)
            self._pre_clamp_cell = None
            self.bq_prewax_unw_idx = None
            self._recalc_beequip()

    def _on_row_opt(self, val):
        clean = val[2:] if isinstance(val, str) and val.startswith("⛔ ") else val
        if clean in self._row_vals:
            self.bq_row_idx = self._row_vals.index(clean)
            self.bq_below_min = None
            self._pre_clamp_cell = None
            self.bq_prewax_unw_idx = None
            self.bq_wax_deltas = {}
            if self.bq_wax_mode == "partial" and self.current_item:
                self._populate_row_col_opts(self.current_item)
            self._recalc_beequip()

    def _on_col_opt(self, val):
        clean = val[2:] if isinstance(val, str) and val.startswith("⛔ ") else val
        if clean in self._col_vals:
            self.bq_col_idx = self._col_vals.index(clean)
            self.bq_below_min = None
            self._pre_clamp_cell = None
            self.bq_prewax_unw_idx = None
            self.bq_wax_deltas = {}
            if self.bq_wax_mode == "partial" and self.current_item:
                self._populate_row_col_opts(self.current_item)
            self._recalc_beequip()

    def _on_unw_opt(self, val):
        if val in self._unw_vals:
            self.bq_unw_stat_idx = self._unw_vals.index(val)
            self._recalc_beequip()

    def _refresh_bq_visuals(self):
        P = self.P
        vc = getattr(self, "_bq_vis_cache", None)
        if vc is None:
            vc = self._bq_vis_cache = {}

        z_st = (self.bq_pot == 0)
        if vc.get("star0") != z_st:
            vc["star0"] = z_st
            self.star_zero_btn.configure(fg_color=P["BLURPLE"] if z_st else P["SIDEBAR"], text_color="#fff" if z_st else P["MUTED"])
        for i, sb in enumerate(self.star_btns, start=1):
            lit = (i <= self.bq_pot)
            sk = f"s{i}"
            if vc.get(sk) != lit:
                vc[sk] = lit
                sb.configure(fg_color=P["GOLD_BG"] if lit else P["SIDEBAR"], text_color=P["GOLD"] if lit else "#4b5563")
        pot_txt = f"{self.bq_pot}/5★"
        if self.pot_readout.get() != pot_txt:
            self.pot_readout.set(pot_txt)

        filled_w = [s for s in self.bq_wax_slots if s]
        c_used = sum(1 for s in filled_w if s == "caustic")
        for pk, pb in self.preset_btns.items():
            act = (pk == self.bq_wax_mode)
            if pk == "partial":
                if act and filled_w:
                    if c_used > 0:
                        plbl = f"{len(filled_w)}/5 Caustic"
                        pimg = self._wax_preset_img
                    else:
                        plbl = f"{len(filled_w)}/5 Wax" if CURRENT_LANG == "en" else f"{len(filled_w)}/5 воск"
                        pimg = self._wax_ctk_imgs.get(filled_w[0]) or self._wax_preset_img
                else:
                    plbl = tr("wax_1c")
                    pimg = self._wax_preset_img
                p_st = (act, plbl, id(pimg) if pimg is not None else 0)
                pk_k = f"pre_{pk}"
                if vc.get(pk_k) != p_st:
                    vc[pk_k] = p_st
                    bg = P["PURPLE"] if act else P["SIDEBAR"]
                    kw_p = {"text": plbl, "fg_color": bg, "text_color": "#111" if act else P["MUTED"]}
                    if pimg is not None:
                        kw_p["image"] = pimg
                        kw_p["compound"] = "left"
                    pb.configure(**kw_p)
            else:
                pk_k = f"pre_{pk}"
                if vc.get(pk_k) != act:
                    vc[pk_k] = act
                    bg = P["GOLD"] if act else P["SIDEBAR"]
                    pb.configure(fg_color=bg, text_color="#111" if act else P["MUTED"])

        styles = {
            "": ("+ Empty", P["SIDEBAR"], P["BORDER"], P["MUTED"]),
            "caustic": ("Caustic", "#132e1e", "#22c55e", "#dcfce7"),
            "hard": ("Hard", "#3a2114", "#f97316", "#ffedd5"),
            "soft": ("Soft", "#2d2b20", "#d6c88a", "#fefce8"),
            "swirled": ("Swirl", "#333114", "#eab308", "#fef9c3"),
        }
        for i, wb in enumerate(self.wax_slot_btns):
            wt = self.bq_wax_slots[i] if i < len(self.bq_wax_slots) else ""
            if wt not in styles:
                wt = "hard" if wt else ""
            wimg = self._wax_ctk_imgs.get(wt) if wt else None
            w_st = (wt, id(wimg) if wimg is not None else 0)
            wk = f"w{i}"
            if vc.get(wk) != w_st:
                vc[wk] = w_st
                lbl, bg, brd, fg = styles[wt]
                if wimg is None:
                    self._clear_ctk_image(wb)
                    wb.configure(text=lbl, fg_color=bg, border_color=brd, text_color=fg)
                else:
                    wb.configure(
                        text=lbl, image=wimg, compound="left",
                        fg_color=bg, border_color=brd, text_color=fg,
                    )

        is_unw = (self.bq_wax_mode == "unwaxed")
        for k, show in [
            ("sub", (not is_unw) and len(getattr(self, "_sub_vals", [])) > 1),
            ("row", (not is_unw) and len(getattr(self, "_row_vals", [])) > 1),
            ("col", (not is_unw) and len(getattr(self, "_col_vals", [])) > 1),
            ("hb2", (not is_unw) and len(getattr(self, "_hb2_vals", [])) > 1),
            ("unw", is_unw and len(getattr(self, "_unw_vals", [])) > 0),
        ]:
            rf = self.opt_rows[k][0]
            if show:
                rf.pack(fill="x", pady=(0, 4))
            else:
                rf.pack_forget()

    def _recalc_beequip(self):
        if not self.current_item or self.current_item["type"] != "beequip":
            return
        P = self.P
        self._refresh_bq_visuals()
        ev = evaluate_beequip(
            self.current_item, self.bq_wax_mode, self.bq_pot,
            self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx,
            waxes_count=self.bq_waxes_num, has_req_ability=self.req_ab_var.get(),
            unw_stat_idx=self.bq_unw_stat_idx, wax_slots=self.bq_wax_slots,
            below_min=self.bq_below_min,
            prewax_unw_idx=self.bq_prewax_unw_idx, wax_deltas=self.bq_wax_deltas,
            extra_hb_idx=getattr(self, "bq_extra_hb_idx", 0),
        )
        self.current_eval = ev
        col_map = {"GOLD": P["GOLD"], "GREEN": P["GREEN"], "PURPLE": P["PURPLE"], "RED": P["RED"], "TEXT": P["TEXT"], "MUTED": P["MUTED"]}
        tier_col = P["PURPLE"] if ev.get("wax_ev") else (P["GREEN"] if ev["turp_better"] else col_map.get(ev["color_key"], P["GOLD"]))
        self.hero_accent.configure(fg_color=tier_col)

        c_cnt = sum(1 for s in self.bq_wax_slots if s == "caustic")
        stars = "★" * self.bq_pot + "☆" * (5 - self.bq_pot)
        self.c_badge_var.set(f"{stars}   •   {self.bq_waxes_num}/5" + (f" ({c_cnt} Caustic)" if c_cnt else ""))
        self.c_badge_lbl.configure(text_color=P["PURPLE"] if c_cnt else P["GOLD"])

        self.t1_lbl_var.set(ev["stat_title"])
        self.t1_val_var.set(ev["stat_price_str"])
        self.t1_val_lbl.configure(text_color=col_map.get(ev["stat_color_key"], P["GOLD"]))
        self.t1_sub_var.set(ev.get("stat_sub", ""))

        self.t2_prog.pack_forget()
        if ev["show_turp"]:
            self.tile2.grid(row=0, column=1, sticky="nsew")
            self.tile2.configure(fg_color=P["GREEN_BG"] if ev["turp_better"] else P["SIDEBAR"], border_color=P["GREEN"] if ev["turp_better"] else P["BORDER"])
            self.t2_lbl_var.set(ev["turp_title"])
            self.t2_lbl.configure(text_color=P["GREEN"] if ev["turp_better"] else P["MUTED"])
            self.t2_val_var.set(ev["turp_price_str"])
            self.t2_val_lbl.configure(text_color=col_map.get(ev["turp_color_key"], P["MUTED"]))
            self.t2_sub_var.set(ev.get("turp_sub") or f"Turp: {fmt_num(get_turp_cost())}s")
        else:
            self.tile2.grid_forget()

        wev = ev.get("wax_ev")
        if wev:
            self.ev_badge_var.set(wev["badge"])
            self.ev_price_var.set(wev["ev_str"])
            self.ev_prog.set(max(0.06, min(1.0, (wev.get("hit_pct") or 0) / 100.0)))
            self.ev_detail_var.set(wev["detail"])
            if self.ev_card.winfo_manager() != "pack":
                self.ev_card.pack(fill="x", pady=(2, 6), before=self.why_strip)
        else:
            self.ev_card.pack_forget()

        self.current_wax_odds = compute_wax_odds_and_verdict(
            self.current_item, ev, self.bq_pot, self.bq_wax_slots,
            sub_idx=self.bq_sub_idx, row_idx=self.bq_row_idx, col_idx=self.bq_col_idx,
            lang=CURRENT_LANG,
        )
        wo = self.current_wax_odds
        if wo:
            self.verdict_var.set(wo["badge"])
            self.verdict_lbl.configure(text_color=col_map.get(wo["color"], P["GOLD"]))
            if self.verdict_lbl.winfo_manager() != "pack":
                self.verdict_lbl.pack(fill="x", padx=10, pady=(6, 0), before=self.why_main_lbl)
            if self.raw_tbl_open:
                self._refresh_wax_odds_panel()
        else:
            self.verdict_lbl.pack_forget()

        self.why_main_var.set(ev["why"])
        self.why_main_lbl.configure(text_color=P["TEXT"])
        ex = [ev["extra"]]
        if self.last_extra_warn:
            ex.append(self.last_extra_warn)
        elif self.last_ocr_bq_info and self.last_ocr_bq_info.get("tags"):
            ex.append("OCR: " + " • ".join(self.last_ocr_bq_info["tags"]))
        if self.settings.get("scan_debug") and self.last_ocr_bq_info:
            d = self.last_ocr_bq_info
            ex.append(f"[DEBUG] pot={d.get('pot')} waxes={d.get('waxes')} types={d.get('wax_types')}")
        self.why_extra_var.set("\n".join(ex))

        self._set_mini_info(
            f"{self.current_item['name']} ({self.bq_pot}★)",
            wev["badge"] if wev else ev["why"],
            ev["mini_price"],
        )

    def _refresh_wax_odds_panel(self):
        P = self.P
        wo = getattr(self, "current_wax_odds", None)
        if wo and self.current_item and self.current_item.get("type") == "beequip":
            col_map = {"GOLD": P["GOLD"], "GREEN": P["GREEN"], "PURPLE": P["PURPLE"], "RED": P["RED"], "MUTED": P["MUTED"]}
            self.wo_hdr_var.set(wo["badge"])
            self.wo_hdr_lbl.configure(text_color=col_map.get(wo["color"], P["GOLD"]))
            body_lines = [wo["hard_line"], wo["caustic_line"], wo["next_line"]]
            self.wo_body_var.set("\n".join(ln for ln in body_lines if ln))
            if self.wax_odds_box.winfo_manager() != "pack":
                self.wax_odds_box.pack(fill="x", padx=5, pady=(5, 2), before=self.raw_tree_box)
            self.raw_tbl_wrap.configure(height=245)
        else:
            self.wax_odds_box.pack_forget()
            self.raw_tbl_wrap.configure(height=160)

    def _open_wax_odds_panel(self):
        if not self.raw_tbl_open:
            self.toggle_raw_table()

    def toggle_raw_table(self):
        self.raw_tbl_open = not self.raw_tbl_open
        if self.raw_tbl_open:
            if getattr(self, "_raw_tbl_dirty_item", None) is not None:
                self._fill_raw_table(self._raw_tbl_dirty_item)
                self._raw_tbl_dirty_item = None
            self._refresh_wax_odds_panel()
            self.raw_tbl_wrap.pack(fill="x", pady=(8, 0))
            self.btn_tbl.configure(text=tr("btn_tbl_hide"))
        else:
            self.raw_tbl_wrap.pack_forget()
            self.btn_tbl.configure(text=tr("btn_tbl_show"))

    def _fill_raw_table(self, item):
        self.raw_tree.delete(*self.raw_tree.get_children())
        rows = item.get("raw_rows", [])
        if not rows:
            return
        max_c = max(len(r) for r in rows)
        cids = [f"c{i}" for i in range(max_c)]
        self.raw_tree["columns"] = cids
        hdr = rows[0] + [""] * (max_c - len(rows[0]))
        for i, cid in enumerate(cids):
            ht = hdr[i] or f"#{i + 1}"
            self.raw_tree.heading(cid, text=ht, anchor="w")
            self.raw_tree.column(cid, width=max(60, min(130, len(ht) * 8 + 14)), minwidth=46, anchor="w", stretch=False)
        for r in rows[1:45]:
            self.raw_tree.insert("", "end", values=r + [""] * (max_c - len(r)))

    def copy_current_for_discord(self):
        if not self.current_item or not self.current_eval:
            return
        it, ev = self.current_item, self.current_eval
        if it["type"] == "beequip":
            c_cnt = sum(1 for s in self.bq_wax_slots if s == "caustic")
            wd = "0/5 Unwaxed" if self.bq_waxes_num == 0 else (f"{self.bq_waxes_num}/5 ({c_cnt} Caustic)" if c_cnt else f"{self.bq_waxes_num}/5 Waxed")
            line = f"{it['name']} • {self.bq_pot}★ • {wd} • Est: {ev['trade_disp']}"
            if ev.get("wax_ev"):
                line += f" ({ev['wax_ev']['rem']} open slots)"
        else:
            line = f"{it['name']} • Est: {ev['trade_disp']}"
        if self._copy_text(line):
            self._set_status(tr("copied"))


    def _load_cached_pil_icon(self, item_key):
        try:
            from PIL import Image
            nk = re.sub(r"[^a-z0-9_]+", "", str(item_key or "").lower())
            if not nk:
                return None
            for d in (
                os.path.join(getattr(sys, "_MEIPASS", ""), "assets", "icons"),
                os.path.join(APP_DIR, "assets", "icons"),
                ICONS_CACHE_DIR,
            ):
                if d:
                    p = os.path.join(d, f"{nk}.png")
                    if os.path.isfile(p):
                        return Image.open(p).convert("RGBA")
        except Exception:
            pass
        return None

    def _get_small_pil_icon(self, item_key, size=24):
        """Instant offline RGBA icon for any of the 348 items (PNG cache first, then icon_bank_v2 sig)."""
        try:
            from PIL import Image
            pil = self._load_cached_pil_icon(item_key)
            if pil is None:
                if not self.icon_matcher.sigs and not getattr(self, "_icon_bank_tried", False):
                    self._icon_bank_tried = True
                    try:
                        self.icon_matcher.load(self.update_cfg, allow_network=False)
                        if self.icon_matcher.sigs:
                            self._icon_matcher_loaded = True
                    except Exception:
                        pass
                nk = re.sub(r"[^a-z0-9_]+", "", str(item_key or "").lower())
                sig = self.icon_matcher.sigs.get(item_key) or self.icon_matcher.sigs.get(nk)
                if sig and len(sig.get("rgb", b"")) == 768 and len(sig.get("mask", b"")) == 256:
                    im16 = Image.frombytes("RGB", (16, 16), sig["rgb"]).convert("RGBA")
                    im16.putalpha(Image.frombytes("L", (16, 16), sig["mask"]))
                    ar = max(0.45, min(2.2, float(sig.get("ar", 1.0))))
                    if ar >= 1.0:
                        tw, th = size, max(8, int(round(size / ar)))
                    else:
                        tw, th = max(8, int(round(size * ar))), size
                    pil = im16.resize((tw, th), Image.BICUBIC)
            if pil is None:
                return None
            im = pil.convert("RGBA")
            im.thumbnail((size, size), Image.LANCZOS)
            canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
            return canvas
        except Exception:
            return None

    def _get_small_tk_icon(self, item_key, size=22):
        ck = (item_key, size)
        cached = self._small_tk_icons.get(ck)
        if cached is not None:
            return cached
        pil = self._get_small_pil_icon(item_key, size=size)
        if pil is None:
            return None
        try:
            from PIL import ImageTk
            ph = ImageTk.PhotoImage(pil)
            if len(self._small_tk_icons) > 280:
                self._small_tk_icons.clear()
            self._small_tk_icons[ck] = ph
            return ph
        except Exception:
            return None

    def _get_small_ctk_icon(self, item_key, size=28):
        ck = (item_key, size)
        cached = self._small_ctk_icons.get(ck)
        if cached is not None:
            return cached
        pil = self._get_small_pil_icon(item_key, size=size)
        if pil is None:
            return None
        try:
            cimg = self.ctk.CTkImage(light_image=pil, dark_image=pil, size=(size, size))
            if len(self._small_ctk_icons) > 260:
                self._small_ctk_icons.clear()
            self._small_ctk_icons[ck] = cimg
            return cimg
        except Exception:
            return None

    def share_current_card_png(self):
        if not self.current_item or not self.current_eval:
            return
        en = (CURRENT_LANG == "en")
        ic = self._load_cached_pil_icon(self.current_item["key"])
        card = render_item_share_card_pil(
            self.current_item,
            self.current_eval,
            wax_slots=list(self.bq_wax_slots),
            pot=self.bq_pot,
            wax_odds=self.current_wax_odds,
            icon_pil=ic,
            lang=CURRENT_LANG,
        )
        if copy_pil_image_to_clipboard(card):
            self._set_status("PNG card copied — press Ctrl+V to paste!" if en else "PNG-карточка скопирована — вставьте через Ctrl+V!")
            if hasattr(self, "btn_share_png"):
                self.btn_share_png.configure(text="✓ PNG", text_color=self.P["GREEN"])
                self.root.after(1600, lambda: self.btn_share_png.winfo_exists() and self.btn_share_png.configure(text="PNG", text_color="#a5b4fc"))
        else:
            self._set_status("Could not copy PNG to clipboard" if en else "Не удалось скопировать PNG в буфер")

    def share_trade_card_png(self):
        en = (CURRENT_LANG == "en")
        if not self.trade_give and not self.trade_get:
            self._set_status("Add items to Trade first" if en else "Сначала добавьте предметы в Трейд")
            return
        info = analyze_trade(self.trade_give, self.trade_get, self.db.items, lang=CURRENT_LANG)
        card = render_trade_share_card_pil(self.trade_give, self.trade_get, info, lang=CURRENT_LANG)
        if copy_pil_image_to_clipboard(card):
            self._set_status("Trade PNG copied — press Ctrl+V to paste!" if en else "PNG трейда скопирован — вставьте через Ctrl+V!")
            if hasattr(self, "btn_trade_png"):
                self.btn_trade_png.configure(text="✓", text_color=self.P["GREEN"])
                self.root.after(1600, lambda: self.btn_trade_png.winfo_exists() and self.btn_trade_png.configure(text="PNG", text_color="#a5b4fc"))
        else:
            self._set_status("Could not copy PNG to clipboard" if en else "Не удалось скопировать PNG в буфер")

    def share_trade_ad_png(self):
        en = (CURRENT_LANG == "en")
        if not self.trade_give and not self.trade_get:
            self._set_status("Add items to Trade first" if en else "Сначала добавьте предметы в Трейд")
            return
        info = analyze_trade(self.trade_give, self.trade_get, self.db.items, lang=CURRENT_LANG)
        card = render_trade_ad_card_pil(
            self.trade_give, self.trade_get, info,
            icon_loader=self._load_cached_pil_icon, lang=CURRENT_LANG,
        )
        if copy_pil_image_to_clipboard(card):
            self._set_status("Trade Ad PNG copied — press Ctrl+V to post!" if en else "PNG-объявление скопировано — вставьте через Ctrl+V!")
            if hasattr(self, "btn_trade_ad_png"):
                self.btn_trade_ad_png.configure(text="✓", text_color=self.P["GREEN"])
                self.root.after(1600, lambda: self.btn_trade_ad_png.winfo_exists() and self.btn_trade_ad_png.configure(text="Ad" if en else "Пост", text_color="#86efac"))
        else:
            self._set_status("Could not copy PNG to clipboard" if en else "Не удалось скопировать PNG в буфер")

    def _apply_split_trade_results(self, give_hits, get_hits, source="Scan"):
        en = (CURRENT_LANG == "en")
        self.trade_give.clear()
        self.trade_get.clear()
        for arr, target in ((give_hits, self.trade_give), (get_hits, self.trade_get)):
            for g in (arr or []):
                it = g["item"]
                qty = max(1, int(g["qty"]))
                lo, hi = float(g["lo"]), float(g["hi"])
                ulo = float(g.get("ulo", lo / qty))
                uhi = float(g.get("uhi", hi / qty))
                sub_lbl = ""
                bq_st = None
                if it.get("type") == "beequip":
                    pot = int(g["pot"]) if (g.get("pot") is not None and 0 <= int(g["pot"]) <= 5) else 4
                    sub_lbl = f"{pot}★"
                    bq_st = {"pot": pot, "wax_slots": ["", "", "", "", ""], "sub": 0, "row": 0, "col": 0, "unw_stat": 0, "hb2": 0, "req_ab": bool(REQUIRED_ABILITY_RULES.get(it["key"]))}
                entry = {
                    "key": it["key"], "base_name": it["name"], "sub_label": sub_lbl,
                    "qty": qty, "unit_low": ulo, "unit_high": uhi,
                    "bq_state": bq_st, "custom_price": None,
                }
                self._sync_trade_entry(entry)
                target.append(entry)
        self._render_trade()
        self.switch_tab("trade")
        g_cnt = sum(int(x["qty"]) for x in (give_hits or []))
        r_cnt = sum(int(x["qty"]) for x in (get_hits or []))
        info = analyze_trade(self.trade_give, self.trade_get, self.db.items, lang=CURRENT_LANG)
        verd = _clean_card_text(info.get("verdict", ""))
        self._set_status(
            f"Split Trade ({source}): {g_cnt} Give vs {r_cnt} Get — {verd}"
            if en else
            f"Скан трейда ({source}): {g_cnt} Отдаю vs {r_cnt} Получаю — {verd}"
        )

    def _adjust_multi_qty(self, idx, delta):
        if 0 <= idx < len(self.multi_items):
            g = self.multi_items[idx]
            nq = max(0, min(99, int(g["qty"]) + delta))
            if nq == 0:
                self.multi_items.pop(idx)
            else:
                g["qty"] = nq
                g["lo"] = g["ulo"] * nq
                g["hi"] = g["uhi"] * nq
                g["disp"] = fmt_signs(g["lo"], g["hi"])
            if len(self.multi_items) < 1:
                self._dismiss_multi_scan()
            else:
                self._show_multi_scan_results(self.multi_items, source="Scan")

    def _dismiss_multi_scan(self):
        self.multi_items = []
        if hasattr(self, "multi_card") and self.multi_card.winfo_manager() == "pack":
            self.multi_card.pack_forget()

    def _show_multi_scan_results(self, hits, source="Scan"):
        self.multi_items = list(hits or [])
        if len(self.multi_items) < 1:
            self._dismiss_multi_scan()
            return
        en = (CURRENT_LANG == "en")
        P = self.P
        tot_lo = sum(x["lo"] for x in self.multi_items)
        tot_hi = sum(x["hi"] for x in self.multi_items)
        tot_cnt = sum(x["qty"] for x in self.multi_items)
        self.multi_title_var.set(
            f"Multi-Scan ({source}): {tot_cnt} items  •  Est. {fmt_signs(tot_lo, tot_hi)}"
            if en else
            f"Мульти-скан ({source}): {tot_cnt} предм.  •  ≈ {fmt_signs(tot_lo, tot_hi)}"
        )
        for w in self.multi_list_box.winfo_children():
            w.destroy()
        bg_row = "#1e2336"
        bg_alt = "#191d2e"
        for idx, g in enumerate(self.multi_items[:12]):
            rbg = bg_row if (idx % 2 == 0) else bg_alt
            row = tk.Frame(self.multi_list_box, bg=rbg, cursor="hand2")
            row.pack(fill="x", pady=1)
            it = g["item"]
            pot_s = f" ({g['pot']}★)" if (it.get("type") == "beequip" and g.get("pot") is not None) else ""
            lbl_txt = f"  {g['qty']}×  {it['name']}{pot_s}"
            l1 = tk.Label(row, text=lbl_txt, bg=rbg, fg=P["TEXT"], font=(FONT, 10, "bold"), anchor="w", padx=4, pady=3)
            l1.pack(side="left", fill="x", expand=True)
            b_plus = tk.Label(row, text=" + ", bg="#262c42", fg=P["TEXT"], font=(FONT, 9, "bold"), cursor="hand2")
            b_plus.pack(side="right", padx=(2, 4), pady=2)
            b_minus = tk.Label(row, text=" − ", bg="#262c42", fg=P["MUTED"], font=(FONT, 9, "bold"), cursor="hand2")
            b_minus.pack(side="right", padx=(4, 0), pady=2)
            b_plus.bind("<Button-1>", lambda _e, i=idx: self._adjust_multi_qty(i, +1))
            b_minus.bind("<Button-1>", lambda _e, i=idx: self._adjust_multi_qty(i, -1))
            l2 = tk.Label(row, text=g["disp"] + " ", bg=rbg, fg=P["GOLD"], font=(FONT, 10, "bold"), anchor="e", padx=4, pady=3)
            l2.pack(side="right")
            cb = lambda _e, item_obj=it: self.show_item(item_obj, source="Multi-Scan")
            row.bind("<Button-1>", cb)
            l1.bind("<Button-1>", cb)
            l2.bind("<Button-1>", cb)
        if len(self.multi_items) > 12:
            more_t = f"  +{len(self.multi_items) - 12} more items…" if en else f"  + ещё {len(self.multi_items) - 12} предм.…"
            tk.Label(self.multi_list_box, text=more_t, bg="#171b2b", fg=P["MUTED"], font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(2, 0))

        # Pack multi_card at top of inspector scroll area
        self.welcome_card.pack_forget()
        if self.multi_card.winfo_manager() != "pack":
            if self.hero_outer.winfo_manager() == "pack":
                self.multi_card.pack(fill="x", padx=6, pady=(2, 8), before=self.hero_outer)
            elif self.rec_card.winfo_manager() == "pack":
                self.multi_card.pack(fill="x", padx=6, pady=(2, 8), before=self.rec_card)
            else:
                self.multi_card.pack(fill="x", padx=6, pady=(2, 8))
        # Also open the top-value item in the inspector below for immediate details
        top_g = max(self.multi_items, key=lambda x: x["hi"])
        self.show_item(top_g["item"], source="Multi-Scan")

    def _add_multi_to_trade(self, side):
        if not self.multi_items:
            return
        en = (CURRENT_LANG == "en")
        added = 0
        for g in self.multi_items:
            it = g["item"]
            qty = max(1, int(g["qty"]))
            ulo = float(g.get("ulo", float(g["lo"]) / qty))
            uhi = float(g.get("uhi", float(g["hi"]) / qty))
            sub_lbl = ""
            bq_st = None
            if it.get("type") == "beequip":
                pot = int(g["pot"]) if (g.get("pot") is not None and 0 <= int(g["pot"]) <= 5) else 4
                sub_lbl = f"{pot}★"
                bq_st = {"pot": pot, "wax_slots": ["", "", "", "", ""], "sub": 0, "row": 0, "col": 0, "unw_stat": 0, "hb2": 0, "req_ab": bool(REQUIRED_ABILITY_RULES.get(it["key"]))}
            self._upsert_trade_entry(side, it, ulo, uhi, sub_label=sub_lbl, qty=qty, bq_state=bq_st, render=False)
            added += qty
        self._render_trade()
        self.switch_tab("trade")
        side_s = ("Give" if side == "give" else "Get") if en else ("Отдаю" if side == "give" else "Получаю")
        self._set_status(f"Added {added} items to {side_s}!" if en else f"Добавлено {added} предм. в «{side_s}»!")

    def _add_multi_to_bag(self):
        if not self.multi_items:
            return
        en = (CURRENT_LANG == "en")
        added = 0
        for g in self.multi_items:
            it = g["item"]
            qty = int(g["qty"])
            st = None
            if it.get("type") == "beequip":
                p = g["pot"] if (g.get("pot") is not None and 0 <= g["pot"] <= 5) else 4
                st = {"pot": p, "wax_slots": ["", "", "", "", ""], "sub": 0, "row": 0, "col": 0, "hb2": 0, "unw_stat": 0, "req_ab": True}
            sig = self._inv_state_sig(it["key"], st)
            found = next((x for x in self.inventory_list if self._inv_state_sig(x["key"], x.get("state")) == sig), None)
            if found:
                found["qty"] = min(999, int(found.get("qty") or 1) + qty)
            else:
                self.inventory_list.append({
                    "id": f"inv_{int(time.time()*1000)}_{len(self.inventory_list)}",
                    "key": it["key"], "name": it["name"], "type": it.get("type", "item"),
                    "qty": qty, "state": st,
                })
            added += qty
        save_inventory(self.inventory_list)
        self._inv_dirty = True
        self._set_status(f"Saved {added} items to My Bag!" if en else f"Сохранено {added} предм. в Сумку!")

    # ───────────── RECENT, TRADE, MARKET WATCH, STICKER LOG ─────────────
    def _push_recent(self, item, price_str, info_str, state=None):
        entry = {"item": item, "price": price_str, "info": info_str, "state": state}
        if self.recent_list and self.recent_list[0]["item"]["key"] == item["key"]:
            self.recent_list[0] = entry
        else:
            self.recent_list.insert(0, entry)
            self.recent_list = self.recent_list[:15]
        self._render_recent()

    def _render_recent(self):
        P = self.P
        pool = getattr(self, "_recent_pool", None)
        if pool is None:
            pool = self._recent_pool = []
        if not self.recent_list:
            for item_w in pool:
                if item_w[0].winfo_manager() == "pack":
                    item_w[0].pack_forget()
            if hasattr(self, "rec_card") and self.rec_card.winfo_manager() == "pack":
                self.rec_card.pack_forget()
            return
        if hasattr(self, "rec_card") and self.rec_card.winfo_manager() != "pack":
            self.rec_card.pack(fill="x", padx=6, pady=(6, 8))
        if getattr(self, "_recent_empty_lbl", None) is not None and self._recent_empty_lbl.winfo_manager() == "pack":
            self._recent_empty_lbl.pack_forget()
        while len(pool) < len(self.recent_list):
            idx = len(pool)
            row = tk.Frame(self.recent_box, bg=P["SIDEBAR"], cursor="hand2")
            del_b = tk.Label(row, text="✕", bg=P["SIDEBAR"], fg=P["MUTED"], font=(FONT, 9, "bold"), padx=6, pady=4, cursor="hand2")
            del_b.pack(side="right", padx=(2, 3))
            del_b.bind("<Button-1>", lambda _e, i=idx: self._del_recent(i))
            pr_l = tk.Label(row, text="", bg=P["SIDEBAR"], fg=P["GOLD"], font=(FONT, 9, "bold"), anchor="e", cursor="hand2")
            pr_l.pack(side="right", padx=6, pady=4)
            sel_l = tk.Label(row, text="", bg=P["SIDEBAR"], fg=P["TEXT"], font=(FONT, 9, "bold"), anchor="w", cursor="hand2")
            sel_l.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=4)
            for bw in (row, pr_l, sel_l):
                bw.bind("<Button-1>", lambda _e, i=idx: self._select_recent(i))
            pool.append([row, pr_l, sel_l, None, None])
        for idx, slot in enumerate(pool):
            row, pr_l, sel_l, prev_lbl, prev_pr = slot
            if idx < len(self.recent_list):
                rec = self.recent_list[idx]
                if prev_pr != rec["price"]:
                    slot[4] = rec["price"]
                    pr_l.configure(text=rec["price"])
                lbl_txt = f"{rec['item']['name']}  •  {rec['info']}"
                if len(lbl_txt) > 48:
                    lbl_txt = lbl_txt[:47] + "…"
                if prev_lbl != lbl_txt:
                    slot[3] = lbl_txt
                    sel_l.configure(text=lbl_txt)
                if row.winfo_manager() != "pack":
                    row.pack(fill="x", pady=2)
            else:
                if row.winfo_manager() == "pack":
                    row.pack_forget()

    def _select_recent(self, idx):
        if not (0 <= idx < len(self.recent_list)):
            return
        rec = self.recent_list[idx]
        st = rec.get("state")
        if st and rec["item"]["type"] == "beequip":
            self.bq_pot = st.get("pot", 3)
            self.bq_wax_slots = list(st.get("wax_slots") or ["hard"] * 5)[:5]
            self._sync_wax_mode()
            self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx = st.get("sub", 0), st.get("row", 0), st.get("col", 0)
            self.bq_unw_stat_idx = st.get("unw_stat", 0)
            self.bq_extra_hb_idx = st.get("hb2", 0)
            self.bq_prewax_unw_idx = st.get("prewax_unw", None)
            self.bq_wax_deltas = dict(st.get("wax_deltas") or {})
            self.bq_below_min = None
            self.req_ab_var.set(bool(st.get("req_ab", False)))
            self.show_item(rec["item"], source="Recent", add_recent=False, preserve_state=True)
        else:
            self.show_item(rec["item"], source="Recent", add_recent=False)

    def _del_recent(self, idx):
        if 0 <= idx < len(self.recent_list):
            self.recent_list.pop(idx)
            self._render_recent()

    def _clear_recent(self):
        self.recent_list.clear()
        self._render_recent()

    # ───────────── MY INVENTORY (SAVED ITEMS) ─────────────
    def _capture_current_bq_state(self):
        return {
            "pot": int(self.bq_pot),
            "wax_slots": list(self.bq_wax_slots[:5]),
            "sub": int(self.bq_sub_idx),
            "row": int(self.bq_row_idx),
            "col": int(self.bq_col_idx),
            "unw_stat": int(self.bq_unw_stat_idx),
            "hb2": int(getattr(self, "bq_extra_hb_idx", 0)),
            "prewax_unw": self.bq_prewax_unw_idx,
            "wax_deltas": dict(self.bq_wax_deltas or {}),
            "req_ab": bool(self.req_ab_var.get()),
            "below_min": dict(self.bq_below_min) if isinstance(self.bq_below_min, dict) else None,
        }

    def _inv_state_sig(self, key, state):
        if not state:
            return (key, None)
        return (
            key,
            int(state.get("pot", 3)),
            tuple(state.get("wax_slots") or []),
            int(state.get("sub", 0)),
            int(state.get("row", 0)),
            int(state.get("col", 0)),
            int(state.get("unw_stat", 0)),
            int(state.get("hb2", 0)),
            bool(state.get("req_ab", False)),
            json.dumps(state.get("below_min"), sort_keys=True) if state.get("below_min") else "",
        )

    def _save_item_to_inventory(self, it, state=None, qty=1):
        if not it:
            return
        en = (CURRENT_LANG == "en")
        qty = max(1, min(999, int(qty or 1)))
        sig = self._inv_state_sig(it["key"], state)
        for existing in self.inventory_list:
            if self._inv_state_sig(existing["key"], existing.get("state")) == sig:
                existing["qty"] = min(999, int(existing.get("qty") or 1) + qty)
                save_inventory(self.inventory_list)
                self._inv_dirty = True
                if self.active_tab == "inventory":
                    self._render_inventory()
                self._set_status(
                    f"Saved in Bag (×{existing['qty']}): {it['name']}" if en
                    else f"В сумке (×{existing['qty']}): {it['name']}"
                )
                return
        entry = {
            "id": f"{it['key']}_{int(time.time() * 1000)}",
            "key": it["key"],
            "name": it["name"],
            "type": it.get("type", "item"),
            "qty": qty,
            "state": state,
        }
        self.inventory_list.insert(0, entry)
        save_inventory(self.inventory_list)
        self._inv_dirty = True
        if self.active_tab == "inventory":
            self._render_inventory()
        self._set_status(f"Saved to Bag: {it['name']}" if en else f"Сохранено в сумку: {it['name']}")

    def save_current_to_inventory(self):
        if not self.current_item:
            return
        it = self.current_item
        state = self._capture_current_bq_state() if it.get("type") == "beequip" else None
        self._save_item_to_inventory(it, state=state, qty=1)

    def _eval_inventory_entry(self, entry):
        """Динамически пересчитывает актуальную цену сохранённого предмета из текущей БД + Live Market."""
        it = self.db.items.get(entry.get("key", ""))
        if not it:
            return None, 0.0, 0.0, "—", ""
        if it.get("type") == "beequip":
            st = entry.get("state") or {}
            slots = list(st.get("wax_slots") or ["", "", "", "", ""])[:5]
            while len(slots) < 5:
                slots.append("")
            w_num = sum(1 for s in slots if s)
            w_mode = "unwaxed" if w_num == 0 else ("waxed" if w_num >= 5 else "partial")
            pot = int(st.get("pot", 3))
            ev = evaluate_beequip(
                it, w_mode, pot,
                int(st.get("sub", 0)), int(st.get("row", 0)), int(st.get("col", 0)),
                waxes_count=w_num, has_req_ability=bool(st.get("req_ab", False)),
                unw_stat_idx=int(st.get("unw_stat", 0)), wax_slots=slots,
                below_min=st.get("below_min"),
                prewax_unw_idx=st.get("prewax_unw"),
                wax_deltas=st.get("wax_deltas") or {},
                extra_hb_idx=int(st.get("hb2", 0)),
            )
            lo = float(ev["lo"]) if ev.get("lo") is not None else 0.0
            hi = float(ev["hi"]) if ev.get("hi") is not None else lo
            c_cnt = sum(1 for s in slots if s == "caustic")
            if w_num == 0:
                w_tag = "0/5 Unw"
            elif c_cnt:
                w_tag = f"{w_num}/5 ({c_cnt}C)"
            else:
                w_tag = f"{w_num}/5 Wax"
            detail = f"{pot}★ • {w_tag} • {ev.get('label', '')}".strip(" •")
            return it, lo, hi, ev.get("trade_disp") or fmt_signs(lo, hi), detail
        ov = get_live_override(it["key"])
        if ov and ov.get("low") is not None:
            lo = float(ov["low"])
            hi = float(ov.get("high", lo))
            return it, lo, hi, fmt_signs(lo, hi), tr_cat(it.get("category", ""))
        lo = float(it["low"]) if it.get("low") is not None else 0.0
        hi = float(it["high"]) if it.get("high") is not None else lo
        return it, lo, hi, it.get("price_pretty") or fmt_signs(lo, hi), tr_cat(it.get("category", ""))

    def _set_inv_filter(self, fk):
        self.inv_filter = fk
        P = self.P
        for k, b in getattr(self, "inv_filter_btns", {}).items():
            act = (k == fk)
            b.configure(fg_color=P["BLURPLE"] if act else P["SIDEBAR"], text_color="#fff" if act else P["MUTED"])
        self._render_inventory()

    def _on_inv_search(self, _e=None):
        if getattr(self, "_inv_search_after", None):
            try:
                self.root.after_cancel(self._inv_search_after)
            except Exception:
                pass
        def _do():
            self._inv_search_after = None
            try:
                self.inv_query = self.inv_search_entry.get().strip().lower()
            except Exception:
                self.inv_query = ""
            self._render_inventory()
        self._inv_search_after = self.root.after(55, _do)

    def _inv_selected_entry(self):
        sel = self.inv_tree.selection()
        if not sel:
            if self._inv_visible_entries:
                return self._inv_visible_entries[0]
            return None
        try:
            idx = int(sel[0])
            if 0 <= idx < len(self._inv_visible_entries):
                return self._inv_visible_entries[idx]
        except Exception:
            pass
        return None

    def _inv_action_sel(self, act):
        e = self._inv_selected_entry()
        if not e:
            return
        if act == "open":
            self._inv_open_item(e)
        elif act == "give":
            self._inv_add_to_trade(e, "give")
        elif act == "plus":
            self._inv_adjust_qty(e["id"], 1)
        elif act == "minus":
            self._inv_adjust_qty(e["id"], -1)
        elif act == "delete":
            self._inv_delete(e["id"])

    def _inv_adjust_qty(self, entry_id, delta):
        for i, e in enumerate(self.inventory_list):
            if e["id"] == entry_id:
                nq = int(e.get("qty") or 1) + delta
                if nq <= 0:
                    self.inventory_list.pop(i)
                else:
                    e["qty"] = min(999, nq)
                save_inventory(self.inventory_list)
                self._render_inventory(select_id=entry_id)
                return

    def _inv_delete(self, entry_id):
        self.inventory_list = [e for e in self.inventory_list if e["id"] != entry_id]
        save_inventory(self.inventory_list)
        self._render_inventory()

    def _clear_inventory_click(self):
        en = (CURRENT_LANG == "en")
        if not self.inventory_list:
            return
        if not self._inv_clear_armed:
            self._inv_clear_armed = True
            try:
                self.btn_inv_clear.configure(text="Sure?" if en else "Точно?")
            except Exception:
                pass
            def disarm():
                self._inv_clear_armed = False
                try:
                    if self.btn_inv_clear.winfo_exists():
                        self.btn_inv_clear.configure(text=tr("clear"))
                except Exception:
                    pass
            self.root.after(3000, disarm)
            return
        self._inv_clear_armed = False
        try:
            self.btn_inv_clear.configure(text=tr("clear"))
        except Exception:
            pass
        self.inventory_list.clear()
        save_inventory(self.inventory_list)
        self._render_inventory()
        self._set_status("Inventory cleared" if en else "Инвентарь очищен")

    def _inv_open_item(self, entry):
        it = self.db.items.get(entry.get("key", ""))
        if not it:
            return
        self.switch_tab("inspector")
        st = entry.get("state")
        if st and it.get("type") == "beequip":
            self.bq_pot = int(st.get("pot", 3))
            self.bq_wax_slots = list(st.get("wax_slots") or ["hard"] * 5)[:5]
            while len(self.bq_wax_slots) < 5:
                self.bq_wax_slots.append("")
            self._sync_wax_mode()
            self.bq_sub_idx = int(st.get("sub", 0))
            self.bq_row_idx = int(st.get("row", 0))
            self.bq_col_idx = int(st.get("col", 0))
            self.bq_unw_stat_idx = int(st.get("unw_stat", 0))
            self.bq_extra_hb_idx = int(st.get("hb2", 0))
            self.bq_prewax_unw_idx = st.get("prewax_unw")
            self.bq_wax_deltas = dict(st.get("wax_deltas") or {})
            self.bq_below_min = dict(st.get("below_min")) if isinstance(st.get("below_min"), dict) else None
            self._pre_clamp_cell = None
            self.req_ab_var.set(bool(st.get("req_ab", False)))
            self.show_item(it, source="Bag", add_recent=False, preserve_state=True)
        else:
            self.show_item(it, source="Bag", add_recent=False)

    def _inv_add_to_trade(self, entry, side="give"):
        it, lo, hi, disp, detail = self._eval_inventory_entry(entry)
        if not it:
            return
        sub_lbl = detail if it.get("type") == "beequip" else ""
        bq_st = dict(entry.get("state")) if (it.get("type") == "beequip" and isinstance(entry.get("state"), dict)) else None
        self._upsert_trade_entry(side, it, lo, hi, sub_label=sub_lbl, qty=1, bq_state=bq_st, render=True)
        en = (CURRENT_LANG == "en")
        self._set_status(
            f"Added to Give: {it['name']}" if (side == "give" and en)
            else (f"Added to Get: {it['name']}" if en
                  else (f"Добавлено в Отдаю: {it['name']}" if side == "give" else f"Добавлено в Получаю: {it['name']}"))
        )

    def _copy_inventory_summary(self):
        en = (CURRENT_LANG == "en")
        if not self.inventory_list:
            return
        lines = []
        tot_lo, tot_hi, tot_cnt = 0.0, 0.0, 0
        for e in self.inventory_list:
            it, lo, hi, disp, detail = self._eval_inventory_entry(e)
            if not it:
                continue
            q = max(1, int(e.get("qty") or 1))
            tot_lo += lo * q
            tot_hi += hi * q
            tot_cnt += q
            q_s = f" ×{q}" if q > 1 else ""
            d_s = f" [{detail}]" if (it.get("type") == "beequip" and detail) else ""
            val_s = fmt_signs(lo * q, hi * q) if q > 1 else disp
            lines.append(f"• {it['name']}{d_s}{q_s} — {val_s}")
        hdr = (
            f"My Inventory ({tot_cnt} items • Total: {fmt_signs(tot_lo, tot_hi)}):"
            if en else
            f"Мой инвентарь ({tot_cnt} шт. • Итого: {fmt_signs(tot_lo, tot_hi)}):"
        )
        if self._copy_text(hdr + "\n" + "\n".join(lines)):
            self._set_status("Inventory copied!" if en else "Инвентарь скопирован!")

    def _render_inventory(self, select_id=None):
        self._inv_dirty = False
        en = (CURRENT_LANG == "en")
        tot_lo, tot_hi, tot_cnt = 0.0, 0.0, 0
        evaluated = []
        for e in self.inventory_list:
            it, lo, hi, disp, detail = self._eval_inventory_entry(e)
            if not it:
                continue
            q = max(1, int(e.get("qty") or 1))
            tot_lo += lo * q
            tot_hi += hi * q
            tot_cnt += q
            evaluated.append((e, it, q, lo, hi, disp, detail))

        self.inv_total_var.set(
            f"{tot_cnt} items  •  Total: {fmt_signs(tot_lo, tot_hi)}"
            if en else
            f"{tot_cnt} шт.  •  Итого: {fmt_signs(tot_lo, tot_hi)}"
        )

        self.inv_tree.delete(*self.inv_tree.get_children())
        self._inv_visible_entries = []
        if not evaluated:
            self.inv_tree_wrap.pack_forget()
            self.inv_empty_lbl.pack(expand=True, padx=16, pady=36)
            return

        self.inv_empty_lbl.pack_forget()
        if self.inv_tree_wrap.winfo_manager() != "pack":
            self.inv_tree_wrap.pack(fill="both", expand=True, padx=4, pady=4)

        q_txt = (self.inv_query or "").strip().lower()
        sel_iid = None
        for e, it, q, lo, hi, disp, detail in evaluated:
            if self.inv_filter != "all" and classify_item_group(it) != self.inv_filter:
                continue
            if q_txt and q_txt not in it["name"].lower() and q_txt not in detail.lower():
                continue
            idx = len(self._inv_visible_entries)
            self._inv_visible_entries.append(e)
            val_str = fmt_signs(lo * q, hi * q) if q > 1 else disp
            tag = "even" if (idx % 2 == 0) else "odd"
            self.inv_tree.insert("", "end", iid=str(idx), values=(it["name"], detail or "—", f"×{q}", val_str), tags=(tag,))
            if select_id and e["id"] == select_id:
                sel_iid = str(idx)
        if sel_iid is not None:
            self.inv_tree.selection_set(sel_iid)
        elif self._inv_visible_entries:
            self.inv_tree.selection_set("0")

    # ───────────── TRADE CALCULATOR ─────────────
    def _sync_trade_entry(self, entry):
        """Keeps derived name/low/high/disp in sync with qty, unit price, bq_state, and custom_price."""
        qty = max(1, min(999, int(entry.get("qty") or 1)))
        entry["qty"] = qty
        cp = entry.get("custom_price")
        if isinstance(cp, (tuple, list)) and len(cp) == 2:
            ulo, uhi = float(cp[0]), float(cp[1])
        else:
            ulo = float(entry.get("unit_low", entry.get("low", 0.0)) or 0.0)
            uhi = float(entry.get("unit_high", entry.get("high", ulo)) or ulo)
            entry["unit_low"] = ulo
            entry["unit_high"] = uhi
        lo, hi = ulo * qty, uhi * qty
        entry["low"] = lo
        entry["high"] = hi
        entry["disp"] = fmt_signs(lo, hi)
        base = entry.get("base_name") or entry.get("name") or ""
        entry["base_name"] = base
        sub = str(entry.get("sub_label") or "").strip()
        full = f"{base} ({sub})" if sub else base
        entry["name"] = f"{qty}× {full}" if qty > 1 else full
        return entry

    def _upsert_trade_entry(self, side, item, unit_lo, unit_hi, sub_label="", qty=1, bq_state=None, custom_price=None, render=True):
        arr = self.trade_give if side == "give" else self.trade_get
        qty = max(1, min(999, int(qty or 1)))
        sig = self._inv_state_sig(item["key"], bq_state)
        if custom_price is None:
            for ex in arr:
                if ex.get("custom_price") is None and ex.get("key") == item["key"]:
                    if self._inv_state_sig(ex["key"], ex.get("bq_state")) == sig and str(ex.get("sub_label") or "") == str(sub_label or ""):
                        ex["qty"] = min(999, int(ex.get("qty") or 1) + qty)
                        self._sync_trade_entry(ex)
                        if render:
                            self._render_trade()
                        return ex
        entry = {
            "key": item["key"],
            "base_name": item["name"],
            "sub_label": str(sub_label or "").strip(),
            "qty": qty,
            "unit_low": float(unit_lo),
            "unit_high": float(unit_hi),
            "bq_state": dict(bq_state) if isinstance(bq_state, dict) else None,
            "custom_price": tuple(custom_price) if isinstance(custom_price, (tuple, list)) and len(custom_price) == 2 else None,
        }
        self._sync_trade_entry(entry)
        arr.append(entry)
        if render:
            self._render_trade()
        return entry

    def _format_bq_trade_label(self, item, state, ev):
        pot = int(state.get("pot", 5))
        slots = list(state.get("wax_slots") or ["", "", "", "", ""])[:5]
        w_num = sum(1 for s in slots if s)
        c_cnt = sum(1 for s in slots if s == "caustic")
        if w_num == 0:
            w_tag = "0/5 Unw"
        elif c_cnt:
            w_tag = f"{w_num}/5 ({c_cnt}C)"
        else:
            w_tag = f"{w_num}/5 Wax"
        lbl = str((ev or {}).get("label") or "").strip()
        if w_num == 0:
            return f"{pot}★ {w_tag}" + (f" • {lbl}" if (lbl and "unwax" not in lbl.lower()) else "")
        return f"{lbl} • {pot}★ {w_tag}" if lbl else f"{pot}★ {w_tag}"

    def add_current_to_trade(self, side):
        if not self.current_item or not self.current_eval:
            return
        ev = self.current_eval
        lo = float(ev["lo"]) if ev["lo"] is not None else 0.0
        hi = float(ev["hi"]) if ev["hi"] is not None else lo
        bq_st = self._capture_current_bq_state() if self.current_item["type"] == "beequip" else None
        sub_lbl = self._format_bq_trade_label(self.current_item, bq_st, ev) if bq_st else ""
        self._upsert_trade_entry(side, self.current_item, lo, hi, sub_label=sub_lbl, qty=1, bq_state=bq_st, render=True)
        self._set_status(("Added to Give" if side == "give" else "Added to Get") if CURRENT_LANG == "en" else ("Добавлено в Отдаю" if side == "give" else "Добавлено в Получаю"))

    def _rm_trade(self, side, idx):
        arr = self.trade_give if side == "give" else self.trade_get
        if 0 <= idx < len(arr):
            arr.pop(idx)
            self._render_trade()

    def _adjust_trade_qty(self, side, idx, delta):
        arr = self.trade_give if side == "give" else self.trade_get
        if 0 <= idx < len(arr):
            nq = int(arr[idx].get("qty") or 1) + delta
            if nq <= 0:
                arr.pop(idx)
            else:
                arr[idx]["qty"] = min(999, nq)
                self._sync_trade_entry(arr[idx])
            self._render_trade()

    def _edit_trade_row(self, side, idx):
        arr = self.trade_give if side == "give" else self.trade_get
        if not (0 <= idx < len(arr)):
            return
        entry = arr[idx]
        it = self.db.items.get(entry.get("key", ""))
        if not it:
            return
        self._open_trade_item_modal(
            it, mode="trade_edit", default_side=side,
            preset_state=entry.get("bq_state"),
            edit_side=side, edit_idx=idx,
            init_qty=int(entry.get("qty") or 1),
            init_custom=entry.get("custom_price"),
        )

    def swap_trade_sides(self):
        self.trade_give, self.trade_get = self.trade_get, self.trade_give
        self._render_trade()
        self._set_status("Swapped Give ⇄ Get" if CURRENT_LANG == "en" else "Стороны трейда поменяны")

    def clear_trade(self):
        self.trade_give.clear()
        self.trade_get.clear()
        self._render_trade()

    def copy_trade_summary(self):
        en = (CURRENT_LANG == "en")
        info = analyze_trade(self.trade_give, self.trade_get, self.db.items, lang=CURRENT_LANG)
        g_lines = [f"• {x['name']} ({x['disp']})" for x in self.trade_give] or (["• Nothing"] if en else ["• Пусто"])
        r_lines = [f"• {x['name']} ({x['disp']})" for x in self.trade_get] or (["• Nothing"] if en else ["• Пусто"])
        parts = [
            f"{'Giving' if en else 'Отдаю'} ({self.give_sum_var.get()}):",
            *g_lines,
            f"{'Getting' if en else 'Получаю'} ({self.get_sum_var.get()}):",
            *r_lines,
            f"{'Verdict' if en else 'Итог'}: {info['verdict']}",
        ]
        if info.get("hint"):
            parts.append(info["hint"])
        if self._copy_text("\n".join(parts)):
            self._set_status("Trade copied!" if en else "Трейд скопирован!")

    def _hide_trade_suggest(self):
        self._trade_suggest_open = False
        try:
            self.trade_suggest_frame.place_forget()
        except Exception:
            pass

    def _item_quick_trade_vals(self, item, preset_state=None):
        if preset_state is None:
            _qck = (id(item), item["key"], CURRENT_LANG)
            _qhit = _QUICK_TRADE_CACHE.get(_qck)
            if _qhit is not None:
                return _qhit
        if item["type"] == "beequip":
            if preset_state:
                slots = list(preset_state.get("wax_slots") or ["hard"] * 5)[:5]
                while len(slots) < 5:
                    slots.append("")
                w_num = sum(1 for s in slots if s)
                w_m = "unwaxed" if w_num == 0 else ("waxed" if w_num >= 5 else "partial")
                pot = int(preset_state.get("pot", 5))
                ev = evaluate_beequip(
                    item, w_m, pot,
                    int(preset_state.get("sub", 0)), int(preset_state.get("row", 0)), int(preset_state.get("col", 0)),
                    waxes_count=w_num, has_req_ability=bool(preset_state.get("req_ab", True)),
                    unw_stat_idx=int(preset_state.get("unw_stat", 0)), wax_slots=slots,
                    extra_hb_idx=int(preset_state.get("hb2", 0)), skip_top_rolls=True,
                )
                lo = float(ev["lo"]) if ev["lo"] is not None else 0.0
                hi = float(ev["hi"]) if ev["hi"] is not None else lo
                lbl = self._format_bq_trade_label(item, preset_state, ev)
                return f"{item['name']} ({lbl})", lo, hi, ev["trade_disp"]
            ev = evaluate_beequip(item, "unwaxed", 5, 0, 0, 0, skip_top_rolls=True)
            tag = "5★ Unw"
            if ev["lo"] is None:
                ev = evaluate_beequip(item, "waxed", 5, 0, 0, 0, skip_top_rolls=True)
                tag = "5★ Waxed"
            lo = float(ev["lo"]) if ev["lo"] is not None else 0.0
            hi = float(ev["hi"]) if ev["hi"] is not None else lo
            res = (f"{item['name']} ({tag})", lo, hi, ev["trade_disp"])
            _QUICK_TRADE_CACHE[_qck] = res
            return res
        ov = get_live_override(item["key"])
        if ov and ov.get("low") is not None:
            lo = float(ov["low"])
            hi = float(ov.get("high", lo))
            res = (item["name"], lo, hi, fmt_signs(lo, hi))
        else:
            lo = float(item["low"]) if item["low"] is not None else 0.0
            hi = float(item["high"]) if item["high"] is not None else lo
            res = (item["name"], lo, hi, item["price_pretty"])
        if preset_state is None:
            _QUICK_TRADE_CACHE[_qck] = res
        return res

    def _add_item_direct_to_trade(self, item, side, preset_state=None):
        self._hide_trade_suggest()
        try:
            self.trade_search_entry.delete(0, "end")
        except Exception:
            pass
        if item.get("type") == "beequip":
            self._open_trade_item_modal(item, mode="trade_add", default_side=side, preset_state=preset_state)
            return
        _, lo, hi, _ = self._item_quick_trade_vals(item)
        self._upsert_trade_entry(side, item, lo, hi, sub_label="", qty=1, bq_state=None, render=True)
        self._set_status(
            (f"Added to Give: {item['name']}" if side == "give" else f"Added to Get: {item['name']}")
            if CURRENT_LANG == "en"
            else (f"Добавлено в Отдаю: {item['name']}" if side == "give" else f"Добавлено в Получаю: {item['name']}")
        )

    def _quick_add_trade_top(self, side):
        q = self.trade_search_entry.get().strip()
        if not q:
            self._open_item_browser_modal(mode="trade", default_side=side)
            return
        res = self.trade_suggest_items or parse_trade_query_hint(q, self.db, limit=6)
        if res:
            it, pst, _ = res[0]
            self._add_item_direct_to_trade(it, side, preset_state=pst)

    def _on_trade_search_change(self, _e=None):
        if getattr(self, "_trade_search_after", None):
            try:
                self.root.after_cancel(self._trade_search_after)
            except Exception:
                pass
        if not self.trade_search_entry.get().strip():
            self._hide_trade_suggest()
            return
        self._trade_search_after = self.root.after(50, self._render_trade_suggest)

    def _render_trade_suggest(self):
        self._trade_search_after = None
        q = self.trade_search_entry.get().strip()
        if not q:
            self._hide_trade_suggest()
            return
        res = parse_trade_query_hint(q, self.db, limit=7)
        self.trade_suggest_items = res
        if not res:
            self._hide_trade_suggest()
            return
        for w in self.trade_suggest_frame.winfo_children():
            w.destroy()
        P = self.P
        en = (CURRENT_LANG == "en")
        for it, pst, badge in res:
            _, _, _, pr = self._item_quick_trade_vals(it, preset_state=pst)
            is_bq = (it.get("type") == "beequip")
            row = tk.Frame(self.trade_suggest_frame, bg=P["SIDEBAR"], cursor="hand2")
            row.pack(fill="x", padx=6, pady=2)

            ic = self._get_small_tk_icon(it["key"], size=22)
            if ic is not None:
                il = tk.Label(row, image=ic, bg=P["SIDEBAR"])
                il.image = ic
                il.pack(side="left", padx=(4, 5), pady=2)
                il.bind("<Button-1>", lambda _ev, item=it, ps=pst: self._add_item_direct_to_trade(item, "give", preset_state=ps))

            bg_get = tk.Label(row, text="+Get" if en else "+Пол", bg=P["GREEN_BG"], fg="#bbf7d0", font=(FONT, 9, "bold"), padx=7, pady=3, cursor="hand2")
            bg_get.pack(side="right", padx=(3, 2))
            bg_get.bind("<Button-1>", lambda _ev, item=it, ps=pst: self._add_item_direct_to_trade(item, "get", preset_state=ps))
            bg_give = tk.Label(row, text="+Give" if en else "+Отд", bg=P["RED_BG"], fg="#fecaca", font=(FONT, 9, "bold"), padx=7, pady=3, cursor="hand2")
            bg_give.pack(side="right", padx=(4, 0))
            bg_give.bind("<Button-1>", lambda _ev, item=it, ps=pst: self._add_item_direct_to_trade(item, "give", preset_state=ps))

            if is_bq:
                sub_hint = badge if badge else ("Pick stats / wax ⚙" if en else "Выбрать статы ⚙")
                txt = f"{it['name']}  •  {sub_hint}  ({pr})"
            else:
                txt = f"{it['name']}  •  {pr}"
            lbl = tk.Label(row, text=txt, bg=P["SIDEBAR"], fg=P["TEXT"], font=(FONT, 9, "bold"), anchor="w", cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True, padx=2, pady=3)
            lbl.bind("<Button-1>", lambda _ev, item=it, ps=pst: self._add_item_direct_to_trade(item, "give", preset_state=ps))
            row.bind("<Button-1>", lambda _ev, item=it, ps=pst: self._add_item_direct_to_trade(item, "give", preset_state=ps))

        sc = self._ctk_scale()
        x = (self.trade_search_entry.winfo_rootx() - self.root.winfo_rootx()) / sc
        y = (self.trade_search_entry.winfo_rooty() - self.root.winfo_rooty() + self.trade_search_entry.winfo_height() + 4) / sc
        w = max(430, (self.trade_search_entry.winfo_width() / sc) + 205)
        self.trade_suggest_frame.configure(width=w)
        self._trade_suggest_open = True
        self.trade_suggest_frame.place(x=x, y=y)
        self.trade_suggest_frame.lift()

    def _render_trade(self):
        P = self.P
        en = (CURRENT_LANG == "en")
        for arr in (self.trade_give, self.trade_get):
            for x in arr:
                if "qty" not in x or "unit_low" not in x:
                    x["qty"] = int(x.get("qty") or 1)
                    x["unit_low"] = float(x.get("low") or 0.0) / max(1, x["qty"])
                    x["unit_high"] = float(x.get("high") or x["unit_low"]) / max(1, x["qty"])
                    if "base_name" not in x:
                        x["base_name"] = x.get("name", "")
                    self._sync_trade_entry(x)

        info = analyze_trade(self.trade_give, self.trade_get, self.db.items, lang=CURRENT_LANG)
        self.give_sum_var.set(fmt_signs(info["g_lo"], info["g_hi"]))
        self.get_sum_var.set(fmt_signs(info["r_lo"], info["r_hi"]))
        self.trade_prog.set(info["prog"])
        col_map = {"GOLD": P["GOLD"], "GREEN": P["GREEN"], "RED": P["RED"], "MUTED": P["MUTED"]}
        vcol = col_map.get(info["color"], P["GOLD"])
        self.trade_verdict_var.set(info["verdict"])
        self.trade_verdict_lbl.configure(text_color=vcol)
        self.trade_prog.configure(progress_color=vcol)

        if info.get("hint"):
            self.trade_hint_var.set(info["hint"])
            self.trade_hint_lbl.configure(text_color=col_map.get(info["hint_color"], P["MUTED"]))
            if self.trade_hint_lbl.winfo_manager() != "pack":
                self.trade_hint_lbl.pack(fill="x", padx=12, pady=(0, 4 if info.get("balance_hint") else 8))
        else:
            if self.trade_hint_lbl.winfo_manager() == "pack":
                self.trade_hint_lbl.pack_forget()

        if info.get("balance_hint"):
            self.trade_bal_var.set(info["balance_hint"])
            if self.trade_bal_lbl.winfo_manager() != "pack":
                self.trade_bal_lbl.pack(fill="x", padx=12, pady=(0, 8))
        else:
            if self.trade_bal_lbl.winfo_manager() == "pack":
                self.trade_bal_lbl.pack_forget()

        for side, container, arr in [
            ("give", self.give_list_frame, self.trade_give),
            ("get", self.get_list_frame, self.trade_get),
        ]:
            for w in container.winfo_children():
                w.destroy()
            if not arr:
                emp = tk.Label(
                    container,
                    text=(
                        "Empty — search above,\nclick Browse, or Scan Trade"
                        if en else
                        "Пусто — найди выше,\nоткрой Каталог или Скан трейда"
                    ),
                    bg=P["CARD"], fg=P["MUTED"], font=(FONT, 10), justify="center", pady=28,
                )
                emp.pack(fill="x", expand=True)
                continue

            for idx, x in enumerate(arr):
                rbg = P["SIDEBAR"] if (idx % 2 == 0) else P["CARD_ALT"]
                card = tk.Frame(container, bg=rbg, highlightbackground=P["BORDER"], highlightthickness=1)
                card.pack(fill="x", padx=2, pady=3)

                top_r = tk.Frame(card, bg=rbg)
                top_r.pack(fill="x", padx=6, pady=(5, 2))

                ic = self._get_small_tk_icon(x.get("key", ""), size=24)
                if ic is not None:
                    il = tk.Label(top_r, image=ic, bg=rbg)
                    il.image = ic
                    il.pack(side="left", padx=(0, 6))

                # Compact inline action controls on right: - qty +  Edit  X
                act_r = tk.Frame(top_r, bg=rbg)
                act_r.pack(side="right", padx=(4, 0))

                b_del = tk.Label(act_r, text="✕", bg=rbg, fg=P["MUTED"], font=(FONT, 9, "bold"), padx=4, pady=1, cursor="hand2")
                b_del.pack(side="right")
                b_del.bind("<Button-1>", lambda _e, s=side, i=idx: self._rm_trade(s, i))
                b_del.bind("<Enter>", lambda _e, b=b_del: b.configure(fg=P["RED"]))
                b_del.bind("<Leave>", lambda _e, b=b_del: b.configure(fg=P["MUTED"]))

                b_ed = tk.Label(act_r, text="✎", bg=rbg, fg="#93c5fd", font=(FONT, 10, "bold"), padx=4, pady=1, cursor="hand2")
                b_ed.pack(side="right", padx=(0, 1))
                b_ed.bind("<Button-1>", lambda _e, s=side, i=idx: self._edit_trade_row(s, i))
                self._add_tooltip(b_ed, "Edit stats, wax, qty or custom price" if en else "Изменить статы, воск, кол-во или цену")

                b_pl = tk.Label(act_r, text="+", bg=P["CARD"], fg=P["TEXT"], font=(FONT, 9, "bold"), padx=4, pady=0, cursor="hand2")
                b_pl.pack(side="right", padx=(1, 3))
                b_pl.bind("<Button-1>", lambda _e, s=side, i=idx: self._adjust_trade_qty(s, i, +1))

                qty = int(x.get("qty") or 1)
                if qty > 1:
                    tk.Label(act_r, text=f"×{qty}", bg=rbg, fg=P["TEXT"], font=(FONT, 9, "bold"), padx=2).pack(side="right")

                b_mn = tk.Label(act_r, text="−", bg=P["CARD"], fg=P["MUTED"], font=(FONT, 9, "bold"), padx=4, pady=0, cursor="hand2")
                b_mn.pack(side="right", padx=(0, 1))
                b_mn.bind("<Button-1>", lambda _e, s=side, i=idx: self._adjust_trade_qty(s, i, -1))

                base_n = x.get("base_name") or x.get("name") or ""
                lbl_n = tk.Label(top_r, text=base_n, bg=rbg, fg=P["TEXT"], font=(FONT, 10, "bold"), anchor="w", cursor="hand2")
                lbl_n.pack(side="left", fill="x", expand=True)
                lbl_n.bind("<Button-1>", lambda _e, s=side, i=idx: self._edit_trade_row(s, i))

                # Second line: full unclipped price + Beequip stats / custom tag
                bot_r = tk.Frame(card, bg=rbg)
                bot_r.pack(fill="x", padx=6, pady=(0, 5))
                price_txt = x.get("disp", "0 signs")
                if x.get("custom_price") is not None:
                    price_txt += " • custom" if en else " • своя"
                tk.Label(bot_r, text=price_txt, bg=rbg, fg=P["GOLD"], font=(FONT, 10, "bold"), anchor="w").pack(side="left")

                sub_t = str(x.get("sub_label") or "").strip()
                if sub_t:
                    tk.Label(
                        card, text=sub_t, bg=rbg, fg=P["MUTED"],
                        font=(FONT, 9), anchor="w", justify="left", wraplength=245,
                    ).pack(fill="x", padx=8, pady=(0, 5))

    # ───────────── REUSABLE BEEQUIP & PRICE CONFIGURATOR MODAL ─────────────
    def _open_trade_item_modal(self, item, mode="trade_add", default_side="give", preset_state=None, edit_side=None, edit_idx=None, init_qty=1, init_custom=None):
        if not item:
            return
        if self._trade_bq_win and self._trade_bq_win.winfo_exists():
            try:
                self._trade_bq_win.destroy()
            except Exception:
                pass
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        is_bq = (item.get("type") == "beequip")

        win = ctk.CTkToplevel(self.root, fg_color=P["BG"])
        self._trade_bq_win = win
        win.title(
            (f"Configure {item['name']}" if is_bq else f"Edit {item['name']}")
            if en else
            (f"Настроить: {item['name']}" if is_bq else f"Изменить: {item['name']}")
        )
        mw, mh = (485, 560) if is_bq else (410, 270)
        try:
            rx = self.root.winfo_rootx() + max(20, (self.root.winfo_width() - mw) // 2)
            ry = self.root.winfo_rooty() + max(20, (self.root.winfo_height() - mh) // 2)
            win.geometry(f"{mw}x{mh}+{rx}+{ry}")
        except Exception:
            win.geometry(f"{mw}x{mh}")
        win.resizable(False, False)
        win.transient(self.root)
        _apply_dwm_dark_titlebar(win, P["RAIL"], P["TEXT"])
        if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
            try:
                win.iconbitmap(APP_ICON_ICO)
            except Exception:
                pass

        # Header with icon + live price
        hdr = ctk.CTkFrame(win, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        hdr.pack(fill="x", padx=12, pady=(12, 8))
        h_in = ctk.CTkFrame(hdr, fg_color="transparent")
        h_in.pack(fill="x", padx=12, pady=10)
        ic_img = self._get_small_ctk_icon(item["key"], size=36)
        if ic_img is not None:
            ctk.CTkLabel(h_in, text="", image=ic_img, width=40).pack(side="left", padx=(0, 10))
        h_txt = ctk.CTkFrame(h_in, fg_color="transparent")
        h_txt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(h_txt, text=item["name"], text_color=P["TEXT"], font=(FONT, 15, "bold"), anchor="w").pack(fill="x")
        val_var = tk.StringVar(value="—")
        val_lbl = ctk.CTkLabel(h_txt, textvariable=val_var, text_color=P["GOLD"], font=(FONT, 14, "bold"), anchor="w")
        val_lbl.pack(fill="x", pady=(1, 0))
        sub_var = tk.StringVar(value="")
        ctk.CTkLabel(h_txt, textvariable=sub_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w").pack(fill="x")

        qty_state = {"qty": max(1, min(999, int(init_qty or 1)))}
        custom_var = tk.StringVar(
            value=(
                f"{fmt_num(init_custom[0])}" if (init_custom and abs(init_custom[0] - init_custom[1]) < 0.001)
                else (f"{fmt_num(init_custom[0])}-{fmt_num(init_custom[1])}" if init_custom else "")
            )
        )

        # Shared state for Beequip controls
        subs = item.get("subtables") or []
        ik = item.get("key", "")
        req_rule = REQUIRED_ABILITY_RULES.get(ik)
        um = item.get("unwaxed_matrix")
        unw_vals = [expand_stat_readable(s, item_key=ik) for s in um["stats"]] if (um and um.get("stats")) else []

        if isinstance(preset_state, dict):
            init_slots = list(preset_state.get("wax_slots") or ["", "", "", "", ""])[:5]
            while len(init_slots) < 5:
                init_slots.append("")
            st = {
                "pot": int(preset_state.get("pot", 5)),
                "wax_slots": init_slots,
                "sub": int(preset_state.get("sub", 0)),
                "row": int(preset_state.get("row", 0)),
                "col": int(preset_state.get("col", 0)),
                "unw_stat": int(preset_state.get("unw_stat", 0)),
                "hb2": int(preset_state.get("hb2", 0)),
                "req_ab": bool(preset_state.get("req_ab", bool(req_rule))),
            }
        else:
            # Default to Waxed when the Beequip has subtables (e.g. Smiley Sticker -> With HM immediately visible!)
            st = {
                "pot": 5,
                "wax_slots": ["hard", "hard", "hard", "hard", "hard"] if subs else ["", "", "", "", ""],
                "sub": 0,
                "row": 0,
                "col": 0,
                "unw_stat": 0,
                "hb2": 0,
                "req_ab": bool(req_rule),
            }

        eval_holder = {"ev": None, "lo": 0.0, "hi": 0.0, "label": ""}

        if is_bq:
            body = ctk.CTkFrame(win, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
            body.pack(fill="both", expand=True, padx=12, pady=(0, 8))

            # Optional Req Ability checkbox
            req_var = tk.BooleanVar(value=st["req_ab"])
            if req_rule:
                rb = ctk.CTkFrame(body, fg_color=P["GOLD_BG"], corner_radius=8)
                rb.pack(fill="x", padx=10, pady=(8, 4))
                ctk.CTkCheckBox(
                    rb, text=req_ability_label(req_rule), variable=req_var,
                    fg_color=P["GOLD"], text_color=P["GOLD"], font=(FONT, 11, "bold"),
                    command=lambda: _recalc(),
                ).pack(anchor="w", padx=8, pady=5)

            # Stars row
            r_pot = ctk.CTkFrame(body, fg_color="transparent")
            r_pot.pack(fill="x", padx=10, pady=(8, 4))
            ctk.CTkLabel(r_pot, text="Stars:" if en else "Звёзды:", width=76, anchor="w", text_color=P["MUTED"], font=(FONT, 11, "bold")).pack(side="left")
            m_star_zero = ctk.CTkButton(r_pot, text="0★", width=34, height=26, corner_radius=6, font=(FONT, 10, "bold"), command=lambda: _set_pot(0))
            m_star_zero.pack(side="left", padx=(0, 4))
            m_stars = []
            for p_i in range(1, 6):
                sb = ctk.CTkButton(r_pot, text="★", width=34, height=26, corner_radius=6, font=(FONT, 14, "bold"), command=lambda p=p_i: _set_pot(p))
                sb.pack(side="left", padx=(0, 3))
                m_stars.append(sb)
            pot_lbl_var = tk.StringVar(value=f"{st['pot']}/5★")
            ctk.CTkLabel(r_pot, textvariable=pot_lbl_var, text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="left", padx=(6, 0))

            # Wax presets row
            r_wp = ctk.CTkFrame(body, fg_color="transparent")
            r_wp.pack(fill="x", padx=10, pady=(2, 4))
            ctk.CTkLabel(r_wp, text="Waxes:" if en else "Воски:", width=76, anchor="w", text_color=P["MUTED"], font=(FONT, 11, "bold")).pack(side="left")
            m_presets = {}
            for pk, plbl in [("unwaxed", "0/5 Unwaxed" if en else "0/5 чистый"), ("partial", "1/5 Caustic"), ("waxed", "5/5 Waxed" if en else "5/5 воск")]:
                pb = ctk.CTkButton(r_wp, text=plbl, height=26, width=98, corner_radius=7, font=(FONT, 10, "bold"), command=lambda k=pk: _set_preset(k))
                pb.pack(side="left", padx=(0, 5))
                m_presets[pk] = pb

            # 5 Wax slots row
            r_ws = ctk.CTkFrame(body, fg_color="transparent")
            r_ws.pack(fill="x", padx=10, pady=(0, 6))
            ctk.CTkLabel(r_ws, text="Slots:" if en else "Слоты:", width=76, anchor="w", text_color=P["MUTED"], font=(FONT, 10)).pack(side="left")
            m_slots = []
            for wi in range(5):
                wb = ctk.CTkButton(r_ws, text="+ Empty", width=66, height=25, corner_radius=6, border_width=1, font=(FONT, 9, "bold"), command=lambda i=wi: _cycle_slot(i))
                wb.pack(side="left", padx=(0, 3))
                wb.bind("<Button-3>", lambda _e, i=wi: _clear_slot(i))
                m_slots.append(wb)

            # Dynamic Dropdowns (Type / Stat % / Bonus / 2nd Bonus / Base Stat)
            dd_wrap = ctk.CTkFrame(body, fg_color="transparent")
            dd_wrap.pack(fill="x", padx=10, pady=(2, 6))
            dd_rows = {}
            dd_meta = [
                ("sub", "Type:" if en else "Вариант:"),
                ("row", "Stat %:" if en else "Стат %:"),
                ("col", "Bonus:" if en else "Бонус:"),
                ("hb2", "2nd Bonus:" if en else "2-й бонус:"),
                ("unw", "Base Stat:" if en else "Баз. стат:"),
            ]
            dd_lists = {"sub": [], "row": [], "col": [], "hb2": [], "unw": unw_vals}

            def _make_dd_cb(dk):
                def _cb(val):
                    clean = val[2:] if isinstance(val, str) and val.startswith("⛔ ") else val
                    arr_v = dd_lists.get(dk, [])
                    if clean not in arr_v:
                        return
                    ni = arr_v.index(clean)
                    if dk == "sub":
                        st["sub"] = ni
                        st["row"] = st["col"] = st["hb2"] = 0
                        _refresh_dd_opts()
                    elif dk == "row":
                        st["row"] = ni
                        _refresh_dd_opts()
                    elif dk == "col":
                        st["col"] = ni
                        _refresh_dd_opts()
                    elif dk == "hb2":
                        st["hb2"] = ni
                    elif dk == "unw":
                        st["unw_stat"] = ni
                    _recalc()
                return _cb

            for dk, dlbl in dd_meta:
                rf = ctk.CTkFrame(dd_wrap, fg_color="transparent")
                ctk.CTkLabel(rf, text=dlbl, width=76, anchor="w", text_color=P["MUTED"], font=(FONT, 11, "bold")).pack(side="left")
                om = ctk.CTkOptionMenu(
                    rf, values=["—"], height=28, corner_radius=7,
                    fg_color=P["SIDEBAR"], button_color=P["BLURPLE"], button_hover_color=P["BLURPLE_H"],
                    dropdown_fg_color=P["SIDEBAR"], dropdown_hover_color=P["HOVER"],
                    text_color=P["TEXT"], font=(FONT, 11, "bold"),
                    command=_make_dd_cb(dk),
                )
                om.pack(side="left", fill="x", expand=True)
                dd_rows[dk] = (rf, om)

            def _cur_wax_mode():
                wn = sum(1 for s in st["wax_slots"] if s)
                return ("unwaxed" if wn == 0 else ("waxed" if wn >= 5 else "partial")), wn

            def _refresh_dd_opts():
                wm, _ = _cur_wax_mode()
                is_partial = (wm == "partial")
                dd_lists["sub"] = [s["title"] for s in subs]
                if len(dd_lists["sub"]) > 1:
                    st["sub"] = min(st["sub"], len(dd_lists["sub"]) - 1)
                    dd_rows["sub"][1].configure(values=dd_lists["sub"])
                    dd_rows["sub"][1].set(dd_lists["sub"][st["sub"]])
                else:
                    st["sub"] = 0

                dd_lists["row"] = []
                dd_lists["col"] = []
                dd_lists["hb2"] = []
                if subs:
                    si = min(st["sub"], len(subs) - 1)
                    sub = subs[si]
                    dd_lists["row"] = [expand_stat_readable(r[0], item_key=ik) for r in sub["rows"]]
                    dd_lists["col"] = [expand_stat_readable(c, item_key=ik) for c in sub["cols"]]
                    if len(dd_lists["row"]) > 1:
                        st["row"] = min(st["row"], len(dd_lists["row"]) - 1)
                        r_disp = []
                        for ri, lbl in enumerate(dd_lists["row"]):
                            if is_partial:
                                ok = any(not (check_wax_stat_feasibility(item, st["wax_slots"], si, ri, ci, 0, req_var.get()) or {}).get("level") == "impossible" for ci in range(len(dd_lists["col"])))
                                r_disp.append(lbl if ok else f"⛔ {lbl}")
                            else:
                                r_disp.append(lbl)
                        dd_rows["row"][1].configure(values=r_disp)
                        dd_rows["row"][1].set(r_disp[st["row"]])
                    else:
                        st["row"] = 0

                    if len(dd_lists["col"]) > 1:
                        st["col"] = min(st["col"], len(dd_lists["col"]) - 1)
                        c_disp = []
                        for ci, lbl in enumerate(dd_lists["col"]):
                            if is_partial:
                                f = check_wax_stat_feasibility(item, st["wax_slots"], si, st["row"], ci, 0, req_var.get())
                                c_disp.append(f"⛔ {lbl}" if (f and f.get("level") == "impossible") else lbl)
                            else:
                                c_disp.append(lbl)
                        dd_rows["col"][1].configure(values=c_disp)
                        dd_rows["col"][1].set(c_disp[st["col"]])
                    else:
                        st["col"] = 0

                    ehb_opts = get_extra_hb_options(ik, sub.get("title", ""))
                    dd_lists["hb2"] = [o["label_en"] if en else o["label_ru"] for o in ehb_opts]
                    if len(dd_lists["hb2"]) > 1:
                        st["hb2"] = min(st["hb2"], len(dd_lists["hb2"]) - 1)
                        h_disp = []
                        for hi, lbl in enumerate(dd_lists["hb2"]):
                            if is_partial and hi > 0:
                                f = check_wax_stat_feasibility(item, st["wax_slots"], si, st["row"], st["col"], hi, req_var.get())
                                h_disp.append(f"⛔ {lbl}" if (f and f.get("level") == "impossible") else lbl)
                            else:
                                h_disp.append(lbl)
                        dd_rows["hb2"][1].configure(values=h_disp)
                        dd_rows["hb2"][1].set(h_disp[st["hb2"]])
                    else:
                        st["hb2"] = 0
                        dd_lists["hb2"] = []

                if unw_vals:
                    st["unw_stat"] = min(st["unw_stat"], len(unw_vals) - 1)
                    dd_rows["unw"][1].configure(values=unw_vals)
                    dd_rows["unw"][1].set(unw_vals[st["unw_stat"]])

            def _set_pot(p):
                st["pot"] = p
                _recalc()

            def _set_preset(pk):
                if pk == "unwaxed":
                    st["wax_slots"] = ["", "", "", "", ""]
                elif pk == "partial":
                    st["wax_slots"] = ["caustic", "", "", "", ""]
                else:
                    st["wax_slots"] = ["hard", "hard", "hard", "hard", "hard"]
                _refresh_dd_opts()
                _recalc()

            def _cycle_slot(idx):
                order = ["", "caustic", "hard", "soft", "swirled"]
                cur = st["wax_slots"][idx]
                st["wax_slots"][idx] = order[(order.index(cur) + 1) % len(order)] if cur in order else ""
                _refresh_dd_opts()
                _recalc()

            def _clear_slot(idx):
                st["wax_slots"][idx] = ""
                _refresh_dd_opts()
                _recalc()

            _refresh_dd_opts()

        # Quantity + Optional Custom Price bar (both Beequips and normal items)
        qcard = ctk.CTkFrame(win, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        qcard.pack(fill="x", padx=12, pady=(0, 8))
        qr = ctk.CTkFrame(qcard, fg_color="transparent")
        qr.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(qr, text="Qty:" if en else "Шт:", text_color=P["MUTED"], font=(FONT, 11, "bold")).pack(side="left")
        qty_lbl_var = tk.StringVar(value=str(qty_state["qty"]))

        def _chg_qty(d):
            qty_state["qty"] = max(1, min(999, qty_state["qty"] + d))
            qty_lbl_var.set(str(qty_state["qty"]))
            _recalc()

        ctk.CTkButton(qr, text="−", width=28, height=26, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], font=(FONT, 12, "bold"), command=lambda: _chg_qty(-1)).pack(side="left", padx=(6, 2))
        ctk.CTkLabel(qr, textvariable=qty_lbl_var, width=28, text_color=P["TEXT"], font=(FONT, 12, "bold")).pack(side="left")
        ctk.CTkButton(qr, text="+", width=28, height=26, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], font=(FONT, 12, "bold"), command=lambda: _chg_qty(+1)).pack(side="left", padx=(2, 12))

        if mode != "bag_add":
            ctk.CTkLabel(qr, text="Custom:" if en else "Своя цена:", text_color=P["MUTED"], font=(FONT, 11, "bold")).pack(side="left")
            ce = ctk.CTkEntry(
                qr, textvariable=custom_var, width=108, height=26, corner_radius=7,
                fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
                text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
                placeholder_text="auto (e.g. 25)" if en else "авто (напр. 25)",
                font=(FONT, 10),
            )
            ce.pack(side="left", padx=(6, 0), fill="x", expand=True)
            ce.bind("<KeyRelease>", lambda _e: _recalc())

        def _recalc():
            cp = parse_custom_price_input(custom_var.get()) if mode != "bag_add" else None
            q = qty_state["qty"]
            if is_bq:
                st["req_ab"] = bool(req_var.get())
                wm, wn = _cur_wax_mode()
                m_star_zero.configure(fg_color=P["BLURPLE"] if st["pot"] == 0 else P["SIDEBAR"], text_color="#fff" if st["pot"] == 0 else P["MUTED"])
                for i_s, sb in enumerate(m_stars, 1):
                    lit = (i_s <= st["pot"])
                    sb.configure(fg_color=P["GOLD_BG"] if lit else P["SIDEBAR"], text_color=P["GOLD"] if lit else "#4b5563")
                pot_lbl_var.set(f"{st['pot']}/5★")

                for pk, pb in m_presets.items():
                    act = (pk == wm)
                    bg = (P["PURPLE"] if pk == "partial" else P["GOLD"]) if act else P["SIDEBAR"]
                    pb.configure(fg_color=bg, text_color="#111" if act else P["MUTED"])

                styles = {
                    "": ("+ Empty", P["SIDEBAR"], P["BORDER"], P["MUTED"]),
                    "caustic": ("Caustic", "#132e1e", "#22c55e", "#dcfce7"),
                    "hard": ("Hard", "#3a2114", "#f97316", "#ffedd5"),
                    "soft": ("Soft", "#2d2b20", "#d6c88a", "#fefce8"),
                    "swirled": ("Swirl", "#333114", "#eab308", "#fef9c3"),
                }
                for i_w, wb in enumerate(m_slots):
                    wt = st["wax_slots"][i_w] if st["wax_slots"][i_w] in styles else ""
                    lbl_w, bg_w, brd_w, fg_w = styles[wt]
                    wb.configure(text=lbl_w, fg_color=bg_w, border_color=brd_w, text_color=fg_w)

                is_unw = (wm == "unwaxed")
                for dk, show in [
                    ("sub", (not is_unw) and len(dd_lists["sub"]) > 1),
                    ("row", (not is_unw) and len(dd_lists["row"]) > 1),
                    ("col", (not is_unw) and len(dd_lists["col"]) > 1),
                    ("hb2", (not is_unw) and len(dd_lists["hb2"]) > 1),
                    ("unw", is_unw and len(unw_vals) > 0),
                ]:
                    rf = dd_rows[dk][0]
                    if show:
                        rf.pack(fill="x", pady=(0, 5))
                    else:
                        rf.pack_forget()

                ev = evaluate_beequip(
                    item, wm, st["pot"], st["sub"], st["row"], st["col"],
                    waxes_count=wn, has_req_ability=st["req_ab"],
                    unw_stat_idx=st["unw_stat"], wax_slots=st["wax_slots"],
                    extra_hb_idx=st["hb2"],
                )
                lo = float(ev["lo"]) if ev["lo"] is not None else 0.0
                hi = float(ev["hi"]) if ev["hi"] is not None else lo
                eval_holder["ev"] = ev
                eval_holder["lo"] = lo
                eval_holder["hi"] = hi
                eval_holder["label"] = self._format_bq_trade_label(item, st, ev)
                if cp is not None:
                    val_var.set(fmt_signs(cp[0] * q, cp[1] * q) + (" (custom)" if en else " (своя цена)"))
                    val_lbl.configure(text_color="#93c5fd")
                else:
                    val_var.set(fmt_signs(lo * q, hi * q) if q > 1 else ev["trade_disp"])
                    val_lbl.configure(text_color=P["GOLD"] if ev["lo"] is not None else P["MUTED"])
                sub_var.set(eval_holder["label"] + (f"  •  Turp: {ev['turp_price_str']}" if ev.get("show_turp") and ev.get("turp_better") else ""))
            else:
                _, lo, hi, disp = self._item_quick_trade_vals(item)
                eval_holder["lo"] = lo
                eval_holder["hi"] = hi
                eval_holder["label"] = ""
                if cp is not None:
                    val_var.set(fmt_signs(cp[0] * q, cp[1] * q) + (" (custom)" if en else " (своя цена)"))
                    val_lbl.configure(text_color="#93c5fd")
                else:
                    val_var.set(fmt_signs(lo * q, hi * q) if q > 1 else disp)
                    val_lbl.configure(text_color=P["GOLD"])
                sub_var.set(tr_cat(item.get("category", "")))

        _recalc()

        # Footer action buttons
        foot = ctk.CTkFrame(win, fg_color="transparent")
        foot.pack(fill="x", padx=12, pady=(0, 12))

        def _commit(target_side=None):
            cp = parse_custom_price_input(custom_var.get()) if mode != "bag_add" else None
            q = qty_state["qty"]
            bq_st = dict(st) if is_bq else None
            if bq_st:
                bq_st["wax_slots"] = list(st["wax_slots"])
            if mode == "bag_add":
                self._save_item_to_inventory(item, state=bq_st, qty=q)
            elif mode == "trade_edit" and edit_side is not None and edit_idx is not None:
                arr = self.trade_give if edit_side == "give" else self.trade_get
                if 0 <= edit_idx < len(arr):
                    ex = arr[edit_idx]
                    ex["qty"] = q
                    ex["unit_low"] = eval_holder["lo"]
                    ex["unit_high"] = eval_holder["hi"]
                    ex["sub_label"] = eval_holder["label"]
                    ex["bq_state"] = bq_st
                    ex["custom_price"] = cp
                    self._sync_trade_entry(ex)
                    self._render_trade()
                    self._set_status(f"Updated: {item['name']}" if en else f"Обновлено: {item['name']}")
            else:
                s = target_side or default_side or "give"
                self._upsert_trade_entry(
                    s, item, eval_holder["lo"], eval_holder["hi"],
                    sub_label=eval_holder["label"], qty=q, bq_state=bq_st, custom_price=cp, render=True,
                )
                self._set_status(
                    (f"Added to Give: {item['name']}" if s == "give" else f"Added to Get: {item['name']}")
                    if en else
                    (f"Добавлено в Отдаю: {item['name']}" if s == "give" else f"Добавлено в Получаю: {item['name']}")
                )
            try:
                win.destroy()
            except Exception:
                pass

        def _delete_edited():
            if edit_side is not None and edit_idx is not None:
                self._rm_trade(edit_side, edit_idx)
            try:
                win.destroy()
            except Exception:
                pass

        if mode == "bag_add":
            ctk.CTkButton(foot, text="Cancel" if en else "Отмена", width=90, height=34, corner_radius=9, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"), command=win.destroy).pack(side="left")
            ctk.CTkButton(foot, text="★ Save to Bag" if en else "★ В сумку", height=34, corner_radius=9, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 12, "bold"), command=lambda: _commit()).pack(side="right", fill="x", expand=True, padx=(8, 0))
        elif mode == "trade_edit":
            ctk.CTkButton(foot, text="✕ Remove" if en else "✕ Удалить", width=96, height=34, corner_radius=9, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 11, "bold"), command=_delete_edited).pack(side="left")
            ctk.CTkButton(foot, text="Save Changes" if en else "Сохранить", height=34, corner_radius=9, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 12, "bold"), command=lambda: _commit()).pack(side="right", fill="x", expand=True, padx=(8, 0))
        else:
            # trade_add: show both + Give and + Get clearly!
            give_primary = (default_side != "get")
            b_g = ctk.CTkButton(
                foot, text="+ Add to Give" if en else "+ В Отдаю", height=36, corner_radius=9,
                fg_color=P["RED"] if give_primary else P["RED_BG"], hover_color=P["RED"],
                text_color="#fff" if give_primary else "#fecaca", font=(FONT, 12, "bold"),
                command=lambda: _commit("give"),
            )
            b_g.pack(side="left", fill="x", expand=True, padx=(0, 5))
            b_r = ctk.CTkButton(
                foot, text="+ Add to Get" if en else "+ В Получаю", height=36, corner_radius=9,
                fg_color=P["GREEN"] if not give_primary else P["GREEN_BG"], hover_color=P["GREEN"],
                text_color="#111" if not give_primary else "#bbf7d0", font=(FONT, 12, "bold"),
                command=lambda: _commit("get"),
            )
            b_r.pack(side="left", fill="x", expand=True, padx=(5, 0))

        win.bind("<Escape>", lambda _e: win.destroy())
        win.bind("<Return>", lambda _e: _commit(default_side))
        win.focus_force()

    # ───────────── VISUAL ITEM BROWSER MODAL (ULTRA-FAST SINGLE-CANVAS GRID) ─────────────
    def _open_item_browser_modal(self, mode="trade", default_side="give"):
        if self._trade_browser_win and self._trade_browser_win.winfo_exists():
            try:
                self._trade_browser_win.destroy()
            except Exception:
                pass
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")

        win = ctk.CTkToplevel(self.root, fg_color=P["BG"])
        self._trade_browser_win = win
        win.title("Browse Items" if en else "Каталог предметов")
        mw, mh = 660, 560
        try:
            rx = self.root.winfo_rootx() + max(10, (self.root.winfo_width() - mw) // 2)
            ry = self.root.winfo_rooty() + max(10, (self.root.winfo_height() - mh) // 2)
            win.geometry(f"{mw}x{mh}+{rx}+{ry}")
        except Exception:
            win.geometry(f"{mw}x{mh}")
        win.minsize(560, 440)
        win.transient(self.root)
        _apply_dwm_dark_titlebar(win, P["RAIL"], P["TEXT"])
        if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
            try:
                win.iconbitmap(APP_ICON_ICO)
            except Exception:
                pass

        state = {
            "cat": "beequips" if mode == "trade" else "all",
            "side": default_side,
            "q": "",
            "after": None,
            "tiles": [],
            "img_refs": [],
            "hover_idx": -1,
            "tile_w": 196,
            "tile_h": 68,
            "gap": 8,
            "pad": 8,
            "cols": 3,
        }

        # Pre-cache static quick prices once per modal open (eliminates redundant evals)
        quick_price_cache = {}
        def _cached_quick_pr(it, pst=None):
            if pst is not None:
                return self._item_quick_trade_vals(it, preset_state=pst)[3]
            k = it["key"]
            v = quick_price_cache.get(k)
            if v is None:
                v = self._item_quick_trade_vals(it)[3]
                quick_price_cache[k] = v
            return v

        # Top Search + Side Switcher (native tk widgets inside dark card -> <5ms create!)
        top = tk.Frame(win, bg=P["CARD"], highlightbackground=P["BORDER"], highlightthickness=1)
        top.pack(fill="x", padx=12, pady=(10, 6))
        r1 = tk.Frame(top, bg=P["CARD"])
        r1.pack(fill="x", padx=10, pady=(8, 6))

        s_entry = ctk.CTkEntry(
            r1, height=32, corner_radius=8,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search item or stat (Smiley HM, Bear Bee, Star Sign)…" if en else "Поиск предмета или стата (Smiley HM, Bear Bee, Star Sign)…",
            font=(FONT, 11),
        )
        s_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        side_btns = {}
        if mode == "trade":
            def _set_side(ns):
                state["side"] = ns
                side_btns["give"].configure(bg=P["RED"] if ns == "give" else P["SIDEBAR"], fg="#fff" if ns == "give" else P["MUTED"])
                side_btns["get"].configure(bg=P["GREEN"] if ns == "get" else P["SIDEBAR"], fg="#111" if ns == "get" else P["MUTED"])

            bg = tk.Label(r1, text="→ Give" if en else "→ Отдаю", font=(FONT, 10, "bold"), padx=10, pady=6, cursor="hand2")
            bg.pack(side="left", padx=(0, 4))
            bg.bind("<Button-1>", lambda _e: _set_side("give"))
            br = tk.Label(r1, text="→ Get" if en else "→ Получаю", font=(FONT, 10, "bold"), padx=10, pady=6, cursor="hand2")
            br.pack(side="left")
            br.bind("<Button-1>", lambda _e: _set_side("get"))
            side_btns["give"] = bg
            side_btns["get"] = br
            _set_side(default_side)

        # Lightweight native category pills (0ms overhead!)
        r2 = tk.Frame(top, bg=P["CARD"])
        r2.pack(fill="x", padx=10, pady=(0, 8))
        pills = [
            ("all", "All" if en else "Все"),
            ("beequips", "Beequips" if en else "Биквипы"),
            ("cubs", "Cubs" if en else "Кубы"),
            ("vouchers", "Vouchers" if en else "Ваучеры"),
            ("hives", "Hives" if en else "Ульи"),
            ("stickers", "Stickers" if en else "Стикеры"),
            ("services", "Services" if en else "Сервис"),
        ]
        if mode == "trade":
            pills.append(("bag", f"Bag ({len(self.inventory_list)})" if en else f"Сумка ({len(self.inventory_list)})"))

        cat_btns = {}
        def _set_cat(ck):
            state["cat"] = ck
            for k, b in cat_btns.items():
                act = (k == ck)
                b.configure(bg=P["BLURPLE"] if act else P["SIDEBAR"], fg="#fff" if act else P["MUTED"])
            _render_canvas()

        for ck, clbl in pills:
            b = tk.Label(r2, text=clbl, font=(FONT, 9, "bold"), padx=9, pady=4, cursor="hand2")
            b.pack(side="left", padx=(0, 4))
            b.bind("<Button-1>", lambda _e, k=ck: _set_cat(k))
            cat_btns[ck] = b

        toast_var = tk.StringVar(
            value=(
                "Click any Beequip to pick stats & wax (e.g. Smiley Sticker → With HM) • Click stickers/cubs to add instantly"
                if en else
                "Кликни по биквипу, чтобы выбрать статы и воск (напр. Smiley Sticker → With HM) • Стикеры/кубы добавляются сразу"
            )
        )
        toast_lbl = tk.Label(win, textvariable=toast_var, bg=P["BG"], fg=P["MUTED"], font=(FONT, 9, "bold"), anchor="w")
        toast_lbl.pack(fill="x", padx=14, pady=(0, 4))

        # Single-Canvas ultra-fast visual tile grid + dark CTkScrollbar
        gwrap = tk.Frame(win, bg=P["CARD"], highlightbackground=P["BORDER"], highlightthickness=1)
        gwrap.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        cv = tk.Canvas(gwrap, bg=P["CARD"], highlightthickness=0, bd=0, cursor="hand2")
        vsb = ctk.CTkScrollbar(gwrap, orientation="vertical", command=cv.yview, fg_color=P["CARD"], button_color=P["BORDER"], button_hover_color=P["HOVER"])
        cv.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y", padx=(0, 2), pady=4)
        cv.pack(side="left", fill="both", expand=True)

        def _cat_matches(it, ck):
            if ck == "all":
                return True
            if ck == "beequips":
                return it.get("type") == "beequip"
            cat = str(it.get("category") or "").lower()
            if ck == "cubs":
                return "куб" in cat or "cub" in cat
            if ck == "vouchers":
                return "ваучер" in cat or "voucher" in cat
            if ck == "hives":
                return "уль" in cat or "hive" in cat
            if ck == "services":
                return "сервис" in cat or "service" in cat
            if ck == "stickers":
                return it.get("type") != "beequip" and not any(x in cat for x in ("куб", "cub", "ваучер", "voucher", "уль", "hive", "сервис", "service"))
            return True

        def _on_tile_click(item, preset=None, bag_entry=None):
            if bag_entry is not None:
                self._inv_add_to_trade(bag_entry, side=state["side"])
                side_s = ("Give" if state["side"] == "give" else "Get") if en else ("Отдаю" if state["side"] == "give" else "Получаю")
                toast_var.set(f"✓ Added from Bag to {side_s}: {item['name']}" if en else f"✓ Добавлено из сумки в {side_s}: {item['name']}")
                toast_lbl.configure(fg=P["GREEN"])
                return
            if item.get("type") == "beequip":
                self._open_trade_item_modal(
                    item,
                    mode="bag_add" if mode == "bag" else "trade_add",
                    default_side=state["side"],
                    preset_state=preset,
                )
                return
            if mode == "bag":
                self._save_item_to_inventory(item, state=None, qty=1)
                toast_var.set(f"✓ Saved to Bag: {item['name']}" if en else f"✓ Добавлено в сумку: {item['name']}")
                toast_lbl.configure(fg=P["GREEN"])
            else:
                _, lo, hi, _ = self._item_quick_trade_vals(item)
                self._upsert_trade_entry(state["side"], item, lo, hi, sub_label="", qty=1, bq_state=None, render=True)
                side_s = ("Give" if state["side"] == "give" else "Get") if en else ("Отдаю" if state["side"] == "give" else "Получаю")
                toast_var.set(f"✓ Added to {side_s}: {item['name']}" if en else f"✓ Добавлено в {side_s}: {item['name']}")
                toast_lbl.configure(fg=P["GREEN"])

        def _collect_tiles():
            q = state["q"]
            ck = state["cat"]
            out = []
            if ck == "bag":
                for e in self.inventory_list:
                    it, lo, hi, disp, detail = self._eval_inventory_entry(e)
                    if not it:
                        continue
                    if q and (q.lower() not in it["name"].lower() and q.lower() not in detail.lower()):
                        continue
                    qty_b = f" ×{e.get('qty', 1)}" if int(e.get("qty") or 1) > 1 else ""
                    out.append({
                        "item": it, "preset": None, "bag_entry": e,
                        "title": it["name"] + qty_b, "price": disp,
                        "sub": detail or "From Bag", "sub_fg": P["MUTED"], "is_bq": False,
                    })
                return out

            if q:
                raw_hits = parse_trade_query_hint(q, self.db, limit=90)
                items_list = [(it, pst, badge) for (it, pst, badge) in raw_hits if _cat_matches(it, ck)]
            else:
                filtered = [it for it in self.db.items.values() if _cat_matches(it, ck)]
                filtered.sort(key=lambda x: (-(float(x.get("high") or x.get("low") or 0.0)), x["name"]))
                items_list = [(it, None, "") for it in filtered]

            for it, pst, badge in items_list:
                is_bq = (it.get("type") == "beequip")
                pr = _cached_quick_pr(it, pst)
                if is_bq:
                    sub_b = badge if badge else ("⚙ Pick stats & wax" if en else "⚙ Выбрать статы и воск")
                    fg_b = "#93c5fd"
                else:
                    sub_b = tr_cat(it.get("category", ""))
                    fg_b = P["MUTED"]
                out.append({
                    "item": it, "preset": pst, "bag_entry": None,
                    "title": it["name"], "price": pr,
                    "sub": sub_b, "sub_fg": fg_b, "is_bq": is_bq,
                })
            return out

        def _render_canvas():
            cv.delete("all")
            state["img_refs"].clear()
            state["hover_idx"] = -1
            tiles = _collect_tiles()
            state["tiles"] = tiles

            cw = max(520, cv.winfo_width() if cv.winfo_width() > 100 else (mw - 46))
            cols = 3
            pad = state["pad"]
            gap = state["gap"]
            tw = max(150, (cw - pad * 2 - gap * (cols - 1)) // cols)
            th = state["tile_h"]
            state["tile_w"] = tw
            state["cols"] = cols

            if not tiles:
                msg = (
                    ("Your Bag is empty — add items to Bag first." if en else "Сумка пуста — сначала сохрани предметы в сумку.")
                    if state["cat"] == "bag"
                    else ("No matching items found." if en else "Ничего не найдено.")
                )
                cv.create_text(cw // 2, 70, text=msg, fill=P["MUTED"], font=(FONT, 11))
                cv.configure(scrollregion=(0, 0, cw, 160))
                cv.yview_moveto(0.0)
                return

            max_chars = max(14, (tw - 52) // 7)
            for idx, td in enumerate(tiles):
                r_i, c_i = divmod(idx, cols)
                x1 = pad + c_i * (tw + gap)
                y1 = pad + r_i * (th + gap)
                x2 = x1 + tw
                y2 = y1 + th
                rect_id = cv.create_rectangle(x1, y1, x2, y2, fill=P["SIDEBAR"], outline=P["BORDER"], width=1)
                td["rect_id"] = rect_id

                ic = self._get_small_tk_icon(td["item"]["key"], size=28)
                if ic is not None:
                    state["img_refs"].append(ic)
                    cv.create_image(x1 + 22, y1 + th // 2, image=ic)

                title_s = td["title"]
                if len(title_s) > max_chars:
                    title_s = title_s[:max_chars - 1] + "…"
                sub_s = td["sub"]
                if len(sub_s) > max_chars + 4:
                    sub_s = sub_s[:max_chars + 3] + "…"

                cv.create_text(x1 + 42, y1 + 16, text=title_s, fill=P["TEXT"], font=(FONT, 9, "bold"), anchor="w")
                cv.create_text(x1 + 42, y1 + 35, text=td["price"], fill=P["GOLD"], font=(FONT, 9, "bold"), anchor="w")
                cv.create_text(x1 + 42, y1 + 53, text=sub_s, fill=td["sub_fg"], font=(FONT, 8, "bold" if td["is_bq"] else "normal"), anchor="w")

            total_rows = (len(tiles) + cols - 1) // cols
            total_h = pad * 2 + total_rows * th + max(0, total_rows - 1) * gap
            cv.configure(scrollregion=(0, 0, cw, max(total_h, 120)))
            cv.yview_moveto(0.0)

        def _hit_tile_index(event):
            cx = cv.canvasx(event.x)
            cy = cv.canvasy(event.y)
            pad, gap, tw, th, cols = state["pad"], state["gap"], state["tile_w"], state["tile_h"], state["cols"]
            if cx < pad or cy < pad:
                return -1
            c_i = int((cx - pad) // (tw + gap))
            r_i = int((cy - pad) // (th + gap))
            if c_i < 0 or c_i >= cols or r_i < 0:
                return -1
            lx = (cx - pad) - c_i * (tw + gap)
            ly = (cy - pad) - r_i * (th + gap)
            if lx > tw or ly > th:
                return -1
            idx = r_i * cols + c_i
            return idx if 0 <= idx < len(state["tiles"]) else -1

        def _on_motion(event):
            ni = _hit_tile_index(event)
            oi = state["hover_idx"]
            if ni == oi:
                return
            if 0 <= oi < len(state["tiles"]):
                try:
                    cv.itemconfigure(state["tiles"][oi]["rect_id"], fill=P["SIDEBAR"], outline=P["BORDER"])
                except Exception:
                    pass
            state["hover_idx"] = ni
            if 0 <= ni < len(state["tiles"]):
                try:
                    cv.itemconfigure(state["tiles"][ni]["rect_id"], fill=P["HOVER"], outline=P["BLURPLE"])
                except Exception:
                    pass

        def _on_leave(_e):
            oi = state["hover_idx"]
            if 0 <= oi < len(state["tiles"]):
                try:
                    cv.itemconfigure(state["tiles"][oi]["rect_id"], fill=P["SIDEBAR"], outline=P["BORDER"])
                except Exception:
                    pass
            state["hover_idx"] = -1

        def _on_click(event):
            idx = _hit_tile_index(event)
            if 0 <= idx < len(state["tiles"]):
                td = state["tiles"][idx]
                _on_tile_click(td["item"], preset=td["preset"], bag_entry=td["bag_entry"])

        def _on_wheel(event):
            step = -2 if event.delta > 0 else 2
            cv.yview_scroll(step, "units")

        last_cw = [0]
        def _on_cfg(event):
            if abs(event.width - last_cw[0]) > 24:
                last_cw[0] = event.width
                _render_canvas()

        cv.bind("<Motion>", _on_motion)
        cv.bind("<Leave>", _on_leave)
        cv.bind("<Button-1>", _on_click)
        cv.bind("<MouseWheel>", _on_wheel)
        cv.bind("<Configure>", _on_cfg)

        def _on_q(_e=None):
            if state["after"]:
                try:
                    win.after_cancel(state["after"])
                except Exception:
                    pass
            def _do():
                state["after"] = None
                state["q"] = s_entry.get().strip()
                if state["q"] and state["cat"] != "bag":
                    state["cat"] = "all"
                    for k, b in cat_btns.items():
                        b.configure(bg=P["BLURPLE"] if k == "all" else P["SIDEBAR"], fg="#fff" if k == "all" else P["MUTED"])
                _render_canvas()
            state["after"] = win.after(55, _do)

        s_entry.bind("<KeyRelease>", _on_q)
        win.bind("<Escape>", lambda _e: win.destroy())
        _set_cat(state["cat"])
        s_entry.focus_set()

    # ───────────── MARKET WATCH (ULTRA-FAST TREEVIEW) ─────────────
    def _open_market_watch_item(self, item, preset_state=None):
        self.switch_tab("inspector")
        if preset_state and item.get("type") == "beequip":
            self.bq_pot = preset_state.get("pot", 5)
            self.bq_wax_slots = list(preset_state.get("wax_slots") or ["hard"] * 5)[:5]
            self._sync_wax_mode()
            self.bq_sub_idx = preset_state.get("sub", 0)
            self.bq_row_idx = preset_state.get("row", 0)
            self.bq_col_idx = preset_state.get("col", 0)
            self.bq_unw_stat_idx = preset_state.get("unw_stat", 0)
            self.bq_extra_hb_idx = preset_state.get("hb2", 0)
            self.bq_below_min = None
            self.req_ab_var.set(bool(preset_state.get("req_ab", True)))
            self.show_item(item, source="Market Watch", preserve_state=True)
        else:
            self.show_item(item, source="Market Watch")

    def _add_market_row_to_trade(self, item, lo, hi, lp, note, side):
        en = (CURRENT_LANG == "en")
        sub_lbl = note.split("•")[0].strip() if (item.get("type") == "beequip" and note) else ""
        self._upsert_trade_entry(side, item, float(lo), float(hi), sub_label=sub_lbl, qty=1, bq_state=None, render=True)
        self._set_status(
            f"Added to {'Give' if side == 'give' else 'Get'}: {item['name']}" if en
            else f"Добавлено в {'Отдаю' if side == 'give' else 'Получаю'}: {item['name']}"
        )

    def _mw_action_sel(self, act):
        sel = self.mw_tree.selection()
        if not sel:
            if not self._mw_visible_rows:
                return
            idx = 0
        else:
            try:
                idx = int(sel[0])
            except Exception:
                return
        if not (0 <= idx < len(self._mw_visible_rows)):
            return
        it, lo_v, hi_v, lp, _sp, _td, note, pstate, _grp = self._mw_visible_rows[idx]
        if act == "open":
            self._open_market_watch_item(it, pstate)
        elif act in ("give", "get"):
            self._add_market_row_to_trade(it, lo_v, hi_v, lp, note, act)

    def _set_mw_filter(self, fk):
        self.mw_filter = fk
        P = self.P
        for k, b in getattr(self, "mw_filter_btns", {}).items():
            act = (k == fk)
            b.configure(fg_color=P["BLURPLE"] if act else P["SIDEBAR"], text_color="#fff" if act else P["MUTED"])
        self._render_market_watch(rebuild_rows=False)

    def _on_mw_search(self, _e=None):
        if getattr(self, "_mw_search_after", None):
            try:
                self.root.after_cancel(self._mw_search_after)
            except Exception:
                pass
        def _do():
            self._mw_search_after = None
            try:
                self.mw_query = self.mw_search_entry.get().strip().lower()
            except Exception:
                self.mw_query = ""
            self._render_market_watch(rebuild_rows=False)
        self._mw_search_after = self.root.after(55, _do)

    def _find_waxed_rule_coords(self, item, rule):
        rs = norm_compact(rule.get("sub", ""))
        rr = norm_compact(rule.get("row", ""))
        rc = norm_compact(rule.get("col", ""))
        for si, sub in enumerate(item.get("subtables", [])):
            if rs and rs not in norm_compact(sub.get("title", "")):
                continue
            cols = sub.get("cols", [])
            for ri, (r_lbl, vals) in enumerate(sub.get("rows", [])):
                if rr and rr != norm_compact(r_lbl):
                    continue
                for ci, cell in enumerate(vals):
                    c_lbl = cols[ci] if ci < len(cols) else ""
                    if rc and rc != norm_compact(c_lbl):
                        continue
                    _, lo, hi, _, _ = parse_price_info(cell)
                    sp = pretty_price(cell, lo, hi) if lo is not None else ""
                    return si, ri, ci, sp
        return 0, 0, 0, ""

    def _build_market_rows(self):
        with LIVE_MARKET_LOCK:
            ovs = dict(LIVE_MARKET.get("overrides", {}))
            uovs = dict(LIVE_MARKET.get("unwaxed_overrides", {}))
            wovs = {k: list(v) for k, v in LIVE_MARKET.get("waxed_overrides", {}).items()}
            covs = dict(LIVE_MARKET.get("caustic_overrides", {}))
            upd = LIVE_MARKET.get("updated_at", "")
        rows = []
        for wk, rules in wovs.items():
            it = self.db.items.get(wk)
            if not it:
                continue
            for rule in rules:
                if rule.get("low") is None or rule.get("show_in_watch") is False:
                    continue
                si, ri, ci, sp = self._find_waxed_rule_coords(it, rule)
                rlbl = str(rule.get("label") or "").strip()
                nt = str(rule.get("note") or "").strip()
                sub_lbl = f"{rlbl} • {nt}" if (rlbl and nt) else (rlbl or nt or "Waxed")
                pstate = {"pot": 5, "wax_slots": ["hard"] * 5, "sub": si, "row": ri, "col": ci, "unw_stat": 0, "req_ab": True}
                lo_v, hi_v = float(rule["low"]), float(rule.get("high", rule["low"]))
                rows.append((it, lo_v, hi_v, fmt_signs(lo_v, hi_v), sp, str(rule.get("trend") or "down"), sub_lbl, pstate, "beequips"))
        for uk, uov in uovs.items():
            parts = uk.split(":")
            it = self.db.items.get(parts[0])
            if not it or uov.get("low") is None:
                continue
            pot_val = int(parts[1]) if (len(parts) > 1 and parts[1].isdigit()) else 5
            stat_key = parts[2] if len(parts) > 2 else ""
            unw_idx = 0
            sp = ""
            um = it.get("unwaxed_matrix")
            if stat_key and um and um.get("stats"):
                for idx_s, s_raw in enumerate(um["stats"]):
                    if norm_compact(s_raw) == stat_key:
                        unw_idx = idx_s
                        ue = um["prices"].get((pot_val, idx_s))
                        if ue and ue[1] is not None:
                            sp = pretty_price(ue[0], ue[1], ue[2])
                        break
            if not sp:
                sheet_u = it.get("unwaxed_by_pot", {}).get(pot_val)
                sp = sheet_u[0] if (sheet_u and sheet_u[1] is not None) else ""
            pot_tag = f"{pot_val}★ Unwaxed"
            sub_lbl = f"{pot_tag} • {uov.get('note')}" if uov.get("note") else pot_tag
            pstate = {"pot": pot_val, "wax_slots": ["", "", "", "", ""], "sub": 0, "row": 0, "col": 0, "unw_stat": unw_idx, "req_ab": True}
            lo_v, hi_v = float(uov["low"]), float(uov.get("high", uov["low"]))
            rows.append((it, lo_v, hi_v, fmt_signs(lo_v, hi_v), sp, str(uov.get("trend") or "down"), sub_lbl, pstate, "beequips"))
        for k, ov in ovs.items():
            it = self.db.items.get(k)
            if it and ov.get("low") is not None:
                lo_v, hi_v = float(ov["low"]), float(ov.get("high", ov["low"]))
                rows.append((it, lo_v, hi_v, fmt_signs(lo_v, hi_v), it["price_pretty"], str(ov.get("trend") or ""), str(ov.get("note") or tr_cat(it["category"])), None, classify_item_group(it)))
        for ck, cov in covs.items():
            it = self.db.items.get(ck.split(":")[0])
            if it and cov.get("low") is not None:
                lo_v, hi_v = float(cov["low"]), float(cov.get("high", cov["low"]))
                rows.append((it, lo_v, hi_v, fmt_signs(lo_v, hi_v), "", "up", f"1/5 Caustic • {cov.get('note') or 'Live'}", None, "beequips"))
        return rows, upd

    def _render_market_watch(self, rebuild_rows=True):
        self._market_dirty = False
        en = (CURRENT_LANG == "en")
        if rebuild_rows or self._mw_rows_cache is None:
            self._mw_rows_cache = self._build_market_rows()
        all_rows, upd = self._mw_rows_cache
        fk = self.mw_filter
        q_txt = (self.mw_query or "").strip().lower()
        rows = []
        for row in all_rows:
            it, lo_v, hi_v, lp, sp, td, note, pstate, grp = row
            if fk == "quests" and it["key"] not in BEESMAS_QUEST_KEYS:
                continue
            elif fk == "up" and td != "up":
                continue
            elif fk == "down" and td != "down":
                continue
            elif fk in ("beequips", "cubs", "vouchers", "stickers") and grp != fk:
                continue
            if q_txt and q_txt not in it["name"].lower() and q_txt not in note.lower():
                continue
            rows.append(row)

        self._mw_visible_rows = rows
        cnt_s = f"{len(rows)}/{len(all_rows)}" if len(rows) != len(all_rows) else f"{len(all_rows)}"
        self.mw_sub_var.set(
            f"{cnt_s} {'items' if en else 'поз.'}  •  Turp: {fmt_num(get_turp_cost())}s  •  "
            + (f"Updated: {upd[:16].replace('T',' ')} UTC" if upd else "Live prices")
        )
        self.mw_tree.delete(*self.mw_tree.get_children())
        for idx, (it, _lo, _hi, lp, sp, td, note, _ps, _grp) in enumerate(rows):
            arrow = "▼ " if td == "down" else ("▲ " if td == "up" else "")
            was_clean = ""
            if sp:
                oc = sp.replace(" signs", "").strip()
                if oc != lp.replace(" signs", "").strip():
                    was_clean = oc
            base_t = "down" if td == "down" else ("up" if td == "up" else "stable")
            tag = base_t if (idx % 2 == 0) else (base_t + "_odd")
            self.mw_tree.insert("", "end", iid=str(idx), values=(it["name"], note, f"{arrow}{lp}", was_clean), tags=(tag,))
        if rows:
            self.mw_tree.selection_set("0")

    def _render_log_table(self):
        self.log_tree.delete(*self.log_tree.get_children())
        for idx, m in enumerate(self.classic_history[:120]):
            fl = (m["duped"] == "true" or m["locked"] == "true")
            self.log_tree.insert("", "end", iid=str(idx), values=(m["sticker_name"], m["creator"], m["trades"], m["duped"], m["locked"], m["created"]), tags=("flagged",) if fl else ())

    def _on_log_select(self, _e=None):
        sel = self.log_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self.classic_history):
            m = self.classic_history[idx]
            self.sel_log_meta = m
            self.log_title_var.set(f"{m['sticker_name']} (#{m['number']})")
            self.log_info_var.set(f"Creator: {m['creator']} ({m['creator_id']}) • Trades: {m['trades']} • Duped: {m['duped']} • Locked: {m['locked']}")

    def _open_sel_roblox(self):
        if self.sel_log_meta and self.sel_log_meta.get("creator_id"):
            webbrowser.open(f"https://www.roblox.com/users/{int(self.sel_log_meta['creator_id'])}/profile")

    def _export_log_csv(self):
        if not self.classic_history:
            return
        desk = _sh_folder_path(0x0010, os.path.join(os.path.expanduser("~"), "Desktop"))
        out = os.path.join(desk, f"bss_stickers_{datetime.now().strftime('%Y%m%d_%H%M')}.csv")
        en = (CURRENT_LANG == "en")
        try:
            with open(out, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([lbl_en if en else lbl_ru for _, lbl_en, lbl_ru in CLASSIC_FIELDS])
                for m in self.classic_history:
                    w.writerow([m.get(k, "") for k, _, _ in CLASSIC_FIELDS])
            self._set_status("Exported CSV to Desktop!" if en else "CSV сохранён на Рабочий стол!")
        except Exception:
            pass

    def _clear_log(self):
        self.classic_history.clear()
        self.sel_log_meta = None
        self._render_log_table()

    # ───────────── SETTINGS / UPDATES / GUIDE MODAL ─────────────
    def open_settings_modal(self, initial_tab="settings"):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        if self.settings_win and self.settings_win.winfo_exists():
            try:
                if self._settings_tabs and initial_tab in self._settings_tab_map:
                    self._settings_tabs.set(self._settings_tab_map[initial_tab])
            except Exception:
                pass
            self.settings_win.lift()
            return
        win = ctk.CTkToplevel(self.root)
        self.settings_win = win
        win.title("Settings & Updates — BSS Value Inspector" if en else "Настройки и обновления")
        win.geometry("500x456")
        win.resizable(False, False)
        win.configure(fg_color=P["BG"])
        win.attributes("-topmost", True)
        win.transient(self.root)
        _apply_dwm_dark_titlebar(win, P["RAIL"], P["TEXT"])
        if APP_ICON_ICO and os.path.isfile(APP_ICON_ICO):
            try:
                win.iconbitmap(APP_ICON_ICO)
            except Exception:
                pass

        tabs = ctk.CTkTabview(
            win, fg_color=P["BG"], segmented_button_fg_color=P["SIDEBAR"],
            segmented_button_selected_color=P["BLURPLE"], segmented_button_selected_hover_color=P["BLURPLE_H"],
            segmented_button_unselected_color=P["SIDEBAR"], segmented_button_unselected_hover_color=P["HOVER"],
        )
        tabs.pack(fill="both", expand=True, padx=12, pady=10)
        t_set_lbl = "⚙ Settings" if en else "⚙ Настройки"
        t_upd_lbl = "🔄 Updates" if en else "🔄 Обновления"
        t_gde_lbl = "❓ Guide" if en else "❓ Гайд"
        t_set = tabs.add(t_set_lbl)
        t_upd = tabs.add(t_upd_lbl)
        t_gde = tabs.add(t_gde_lbl)
        self._settings_tabs = tabs
        self._settings_tab_map = {"settings": t_set_lbl, "updates": t_upd_lbl, "guide": t_gde_lbl}
        tabs.set(self._settings_tab_map.get(initial_tab, t_set_lbl))

        # Tab 1: Settings
        g1 = ctk.CTkFrame(t_set, fg_color=P["CARD"], corner_radius=10)
        g1.pack(fill="x", pady=(4, 8))
        r1 = ctk.CTkFrame(g1, fg_color="transparent")
        r1.pack(fill="x", padx=12, pady=(8, 6))
        ctk.CTkLabel(r1, text="Language" if en else "Язык", font=(FONT, 12, "bold")).pack(side="left")
        ctk.CTkButton(r1, text="Русский", width=76, height=26, corner_radius=7, fg_color=P["BLURPLE"] if not en else P["SIDEBAR"], command=lambda: self._set_lang("ru")).pack(side="right", padx=(4, 0))
        ctk.CTkButton(r1, text="English", width=76, height=26, corner_radius=7, fg_color=P["BLURPLE"] if en else P["SIDEBAR"], command=lambda: self._set_lang("en")).pack(side="right")

        r2 = ctk.CTkFrame(g1, fg_color="transparent")
        r2.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(r2, text="Theme" if en else "Тема", font=(FONT, 12, "bold")).pack(anchor="w", pady=(0, 4))
        tr_row = ctk.CTkFrame(r2, fg_color="transparent")
        tr_row.pack(fill="x")
        for tid, td in PHOENIX_THEMES.items():
            ctk.CTkButton(
                tr_row, text=td["name"].split()[0], height=26, width=88, corner_radius=7,
                fg_color=P["GOLD"] if tid == self.theme_id else P["SIDEBAR"],
                text_color="#111" if tid == self.theme_id else P["TEXT"],
                font=(FONT, 11, "bold"), command=lambda x=tid: self.set_phoenix_theme(x),
            ).pack(side="left", padx=(0, 4))

        g2 = ctk.CTkFrame(t_set, fg_color=P["CARD"], corner_radius=10)
        g2.pack(fill="x", pady=(0, 8))
        hov_var = tk.BooleanVar(value=self.hover_enabled)
        dbg_var = tk.BooleanVar(value=bool(self.settings.get("scan_debug", False)))
        ctk.CTkCheckBox(g2, text="Auto Hover Scan" if en else "Авто-скан при наведении", variable=hov_var, fg_color=P["BLURPLE"], command=lambda: self._set_hover(hov_var.get())).pack(anchor="w", padx=12, pady=(8, 4))
        ctk.CTkCheckBox(g2, text="Show OCR Scan Debug" if en else "Показывать отладку OCR", variable=dbg_var, fg_color=P["BLURPLE"], command=lambda: self._set_debug(dbg_var.get())).pack(anchor="w", padx=12, pady=(0, 6))
        hk_r = ctk.CTkFrame(g2, fg_color="transparent")
        hk_r.pack(fill="x", padx=12, pady=(0, 8))
        hk_prefix = "Hotkeys" if en else "Клавиши"
        self.modal_hk_var = tk.StringVar(value=f"{hk_prefix}: {self.settings['snip_hotkey']['label']} / {self.settings['scan_hotkey']['label']}")
        ctk.CTkLabel(hk_r, textvariable=self.modal_hk_var, text_color=P["MUTED"], font=(FONT, 11)).pack(side="left")
        ctk.CTkButton(hk_r, text="Change…" if en else "Изменить…", width=88, height=26, corner_radius=7, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], command=self._open_hotkey_dialog).pack(side="right")

        g3 = ctk.CTkFrame(t_set, fg_color=P["CARD"], corner_radius=10)
        g3.pack(fill="x")
        cur_loc = INSTALL_DIR if os.path.isdir(INSTALL_DIR) else APP_DIR
        disp_loc = ("…" + cur_loc[-50:]) if len(cur_loc) > 53 else cur_loc
        ctk.CTkLabel(
            g3, text=f"📁 {disp_loc}", text_color=P["MUTED"], font=(FONT, 10), anchor="w",
        ).pack(fill="x", padx=12, pady=(8, 2))
        sr = ctk.CTkFrame(g3, fg_color="transparent")
        sr.pack(fill="x", padx=12, pady=(4, 10))
        ctk.CTkButton(sr, text="📌 Install & Pin" if en else "📌 Установить", height=30, width=116, corner_radius=8, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], font=(FONT, 11, "bold"), command=lambda: self._run_install_shortcuts(relaunch=True)).pack(side="left", padx=(0, 6))
        ctk.CTkButton(sr, text="📂 Open Folder" if en else "📂 Открыть папку", height=30, width=124, corner_radius=8, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"), command=self._open_app_folder).pack(side="left", padx=(0, 6))
        ctk.CTkButton(sr, text="🗑 Uninstall App" if en else "🗑 Удалить", height=30, width=116, corner_radius=8, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fca5a5", font=(FONT, 11, "bold"), command=self._uninstall_app_click).pack(side="right")

        # Tab 2: Updates
        u_info = ctk.CTkFrame(t_upd, fg_color=P["CARD"], corner_radius=10)
        u_info.pack(fill="x", pady=(4, 8))
        ctk.CTkLabel(u_info, text=f"App v{APP_VERSION}  •  Launcher v{LAUNCHER_VERSION}  •  {'EXE' if IS_FROZEN else 'PYW'}", font=(FONT, 12, "bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(u_info, text=f"GitHub: {self.update_cfg.get('github_repo') or 'not set'}   •   Google Drive: {'OK' if self.effective_update_link else 'none'}", text_color=P["MUTED"], font=(FONT, 10), anchor="w").pack(fill="x", padx=12, pady=(0, 8))

        self.modal_upd_state = tk.StringVar(value="Click 'Check Now' to check GitHub & Google Drive." if en else "Нажмите «Проверить сейчас».")
        ctk.CTkLabel(t_upd, textvariable=self.modal_upd_state, text_color=P["CYAN"], font=(FONT, 11, "bold"), anchor="w", wraplength=420).pack(fill="x", pady=(0, 4))
        self.modal_upd_box = ctk.CTkTextbox(t_upd, height=130, fg_color=P["SIDEBAR"], text_color=P["TEXT"], font=(FONT, 11), corner_radius=8)
        self.modal_upd_box.pack(fill="x", pady=(0, 8))

        ub = ctk.CTkFrame(t_upd, fg_color="transparent")
        ub.pack(fill="x")
        self.btn_m_chk = ctk.CTkButton(ub, text=tr("upd_check_btn"), width=104 if en else 124, height=30, corner_radius=8, fg_color=P["BLURPLE"], command=lambda: self._start_app_update_check(manual=True))
        self.btn_m_chk.pack(side="left", padx=(0, 5))
        self.btn_m_inst = ctk.CTkButton(ub, text="Update" if en else "Обновить", width=92, height=30, corner_radius=8, fg_color=P["GREEN"], command=self._start_download_and_install_update)
        if self.pending_update_info:
            self.btn_m_inst.pack(side="left", padx=(0, 5))
        self._refresh_upd_modal(self.pending_update_info)
        if can_rollback_core():
            ctk.CTkButton(ub, text="Rollback" if en else "Откат", width=68, height=30, corner_radius=8, fg_color=P["CARD_ALT"], text_color=P["GOLD"], command=self._do_rollback).pack(side="left", padx=(0, 5))
        if os.path.isfile(CRASH_LOG_PATH):
            ctk.CTkButton(ub, text="Log", width=44, height=30, corner_radius=8, fg_color=P["CARD_ALT"], command=lambda: os.startfile(CRASH_LOG_PATH)).pack(side="right")
        if self.update_cfg.get("github_repo"):
            ctk.CTkButton(ub, text="GitHub", width=62, height=30, corner_radius=8, fg_color=P["CARD_ALT"], command=lambda: webbrowser.open(f"https://github.com/{self.update_cfg['github_repo']}/releases")).pack(side="right", padx=(0, 5))

        # Tab 3: Quick Guide
        guide_items = (
            [
                ("1. Scan Area (Alt+Q)", "Highlight any item card on screen. Reads stats, 0–5★ potential, item icons, and detects Caustic / Hard / Soft / Swirled waxes.", P["GOLD"]),
                ("2. 🧪 1/5 Caustic Gamble EV", "Surviving 1 Caustic Wax (25% chance) with 4 open slots adds Swirled Wax re-roll value. Click any wax slot to test!", P["GREEN"]),
                ("3. 📈 Live Market Watch", "Tracks live price shifts automatically every 20 min. Click any item in Market Watch to inspect it.", P["CYAN"]),
                ("4. 📋 Paste & Mini Mode", "Press Ctrl+V to scan copied images or text. Use Mini Mode (◱) for a compact bar — double-click it to expand back.", P["PURPLE"]),
            ]
            if en else
            [
                ("1. Выделение области (Alt+Q)", "Обведите любую карточку предмета на экране. Определяет звёзды (0–5★), иконки, статы и все 4 типа воска (Caustic / Hard / Soft / Swirled).", P["GOLD"]),
                ("2. 🎒 Сумка (Мой инвентарь)", "Нажмите «★ Сохр.» на любом предмете, чтобы добавить его в Сумку. Там считается общая стоимость всех вещей в сигнах.", P["GREEN"]),
                ("3. 🤝 Трейд и 📈 Рынок", "Двойной клик в Рынке открывает предмет, а кнопки внизу сразу кидают в Трейд. В Трейде есть % выгоды, своп сторон (⇄) и копирование.", P["CYAN"]),
                ("4. 💡 Совет и шансы воска", "На карточке биквипа есть короткий совет (продать / смыть / докрутить). Нажмите на него или «Таблица ▾», чтобы увидеть шансы Hard/Caustic.", P["PURPLE"]),
            ]
        )
        for ttl, desc, col in guide_items:
            gc = ctk.CTkFrame(t_gde, fg_color=P["CARD"], corner_radius=9)
            gc.pack(fill="x", pady=4)
            ctk.CTkLabel(gc, text=ttl, text_color=col, font=(FONT, 12, "bold"), anchor="w").pack(fill="x", padx=10, pady=(6, 1))
            ctk.CTkLabel(gc, text=desc, text_color=P["MUTED"], font=(FONT, 10), anchor="w", justify="left", wraplength=435).pack(fill="x", padx=10, pady=(0, 6))

    def _set_lang(self, l):
        global CURRENT_LANG
        CURRENT_LANG = l
        self.settings["lang"] = l
        save_settings(self.settings)
        self._rebuild_ui()

    def _set_hover(self, on):
        self.hover_enabled = bool(on)
        if self.hover_enabled:
            self.hover_event.set()
        else:
            self.hover_event.clear()

    def _set_debug(self, on):
        self.settings["scan_debug"] = bool(on)
        save_settings(self.settings)
        if self.current_item and self.current_item["type"] == "beequip":
            self._recalc_beequip()

    def _open_hotkey_dialog(self):
        P = self.P
        th = {"BG": P["BG"], "PANEL": P["CARD"], "PANEL_ALT": P["SIDEBAR"], "BORDER": P["BORDER"], "SELECT": P["HOVER"], "TEXT": P["TEXT"], "MUTED": P["MUTED"], "PRIMARY": P["BLURPLE"], "GOLD": P["GOLD"]}
        HotkeyDialog(self.root, th, self.settings["snip_hotkey"], self.settings["scan_hotkey"], self._apply_hotkeys)

    def _apply_hotkeys(self, new_snip, new_scan):
        self.settings["snip_hotkey"] = new_snip
        self.settings["scan_hotkey"] = new_scan
        save_settings(self.settings)
        en = (CURRENT_LANG == "en")
        self.btn_snip.configure(text=f"Scan ({new_snip['label']})" if en else f"Обвести ({new_snip['label']})")
        self.btn_mini_snip.configure(text=f"Scan {new_snip['label']}" if en else f"Скан {new_snip['label']}")
        if hasattr(self, "btn_trade_scan") and self.btn_trade_scan.winfo_exists():
            self.btn_trade_scan.configure(text=f"Scan Trade ({new_snip['label']})" if en else f"Скан трейда ({new_snip['label']})")
        if hasattr(self, "btn_welcome_scan") and self.btn_welcome_scan.winfo_exists():
            self.btn_welcome_scan.configure(
                text=(f"Scan Screen ({new_snip['label']})\nDrag around item or trade" if en else f"Обвести на экране ({new_snip['label']})\nВыдели предмет или трейд")
            )
        if self.modal_hk_var is not None:
            try:
                hk_prefix = "Hotkeys" if en else "Клавиши"
                self.modal_hk_var.set(f"{hk_prefix}: {new_snip['label']} / {new_scan['label']}")
            except Exception:
                pass
        if self._hk_thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._hk_thread_id, 0x0012, 0, 0)
            except Exception:
                pass
        if self._hk_thread and self._hk_thread.is_alive():
            try:
                self._hk_thread.join(timeout=0.5)
            except Exception:
                pass
        self._start_hotkey_thread()
        self._set_status(f"Hotkeys: {new_snip['label']} / {new_scan['label']}")

    def _run_install_shortcuts(self, relaunch=True):
        try:
            res = install_app_and_shortcuts(create_desktop=True, create_start_menu=True)
            self.settings["install_dismissed"] = True
            save_settings(self.settings)
            self.install_banner.pack_forget()
            self._set_status(f"Installed to {res['install_dir']}" if CURRENT_LANG == "en" else f"Установлено в {res['install_dir']}")
            if relaunch and res.get("should_relaunch"):
                launch_installed_and_cleanup_source(res["installed_exe"], res.get("cleanup_source_exe", ""))
                self._on_close()
        except Exception as err:
            self._set_status(f"Shortcut error: {err}")

    def _dismiss_install_banner(self):
        self.settings["install_dismissed"] = True
        save_settings(self.settings)
        self.install_banner.pack_forget()

    def _open_app_folder(self):
        folder = INSTALL_DIR if os.path.isdir(INSTALL_DIR) else APP_DIR
        try:
            os.startfile(folder)
        except Exception as err:
            self._set_status(f"Open folder error: {err}")

    def _uninstall_app_click(self):
        parent = self.settings_win if (self.settings_win and self.settings_win.winfo_exists()) else self.root
        if uninstall_full_app(parent=parent, silent=False):
            self._on_close()

    def _remove_shortcuts(self):
        uninstall_shortcuts()
        self._set_status("Shortcuts removed" if CURRENT_LANG == "en" else "Ярлыки удалены")

    def _refresh_upd_modal(self, info):
        if not (self.settings_win and self.settings_win.winfo_exists()):
            return
        en = (CURRENT_LANG == "en")
        self.modal_upd_box.configure(state="normal")
        self.modal_upd_box.delete("1.0", "end")
        if info and info.get("kind") in ("available", "core", "exe", "exe_manual"):
            ver = info.get("version")
            self.modal_upd_state.set(
                f"Update available: v{APP_VERSION} → v{ver} ({info.get('source')})" if en
                else f"Доступно обновление: v{APP_VERSION} → v{ver} ({info.get('source')})"
            )
            notes = "\n".join(f"✦ {x}" for x in (info.get("changelog") or [])) or ("Click 'Update' below to install." if en else "Нажмите «Обновить» ниже.")
            self.modal_upd_box.insert("1.0", notes)
            if self.btn_m_inst.winfo_manager() != "pack":
                self.btn_m_inst.pack(side="left", padx=(0, 6))
        elif info and info.get("kind") == "up_to_date":
            self.modal_upd_state.set(f"Up to date — v{APP_VERSION} ({info.get('source')})" if en else f"Установлена последняя версия v{APP_VERSION}")
            notes = "\n".join(f"✦ {x}" for x in (info.get("changelog") or [])) or ("Latest version installed." if en else "У вас самая свежая версия.")
            self.modal_upd_box.insert("1.0", notes)
        elif info and info.get("kind") == "error":
            self.modal_upd_state.set(f"Check failed: {info.get('source')}" if en else f"Ошибка проверки: {info.get('source')}")
            self.modal_upd_box.insert("1.0", "Check internet connection." if en else "Проверьте подключение к интернету.")
        else:
            self.modal_upd_box.insert(
                "1.0",
                "Updates are checked automatically, but only install when you click 'Update'." if en
                else "Проверка обновлений идёт в фоне, но установка запускается только когда вы сами нажмёте «Обновить».",
            )
        self.modal_upd_box.configure(state="disabled")

    def _do_rollback(self):
        if perform_core_rollback():
            restart_current_process()
            self._on_close()

    # ───────────── SCANNING, OCR, HOTKEYS, LOGS, AUTO-UPDATES ─────────────
    def _park_root_for_snip(self):
        """Сдвигает главное окно за пределы экрана через SetWindowPos без withdraw()/deiconify(),
        чтобы не разрушать и не пересоздавать DWM-поверхность поверх Roblox 144Hz (исключает MPO чёрные полосы)."""
        self._snip_parked = None
        try:
            if self.root.state() == "normal":
                user32 = ctypes.windll.user32
                hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
                rc = ctypes.wintypes.RECT()
                if user32.GetWindowRect(hwnd, ctypes.byref(rc)):
                    vx, vy, vw, _ = get_virtual_screen_rect()
                    SWP_NOSIZE = 0x0001
                    SWP_NOZORDER = 0x0004
                    SWP_NOACTIVATE = 0x0010
                    if user32.SetWindowPos(hwnd, 0, vx + vw + 320, vy, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE):
                        self._snip_parked = (hwnd, rc.left, rc.top)
                        return
        except Exception:
            pass
        self.root.withdraw()
        self.root.update_idletasks()

    def start_snip_scan(self):
        if self.snip_active or self.ocr_busy:
            return
        self.snip_active = True
        self._hide_tooltip()
        self._park_root_for_snip()
        # Короткая пауза 25 мс, чтобы кадр экрана обновился перед захватом
        self.root.after(25, self._open_snip_overlay)

    def _open_snip_overlay(self):
        if not self.snip_active:
            return
        screen_img = None
        try:
            from PIL import ImageGrab
            screen_img = ImageGrab.grab(include_layered_windows=False, all_screens=True).convert("RGB")
        except Exception:
            screen_img = None
        P = self.P
        th = {"PRIMARY": P["BLURPLE"], "GOLD": P["GOLD"]}
        SnipOverlay(self.root, th, self._on_snip_done, screen_img=screen_img)

    def _restore_window_smooth(self):
        # Возвращаем окно через SetWindowPos (или deiconify только если было maximized) — без WS_EX_LAYERED и без DWM-пересоздания!
        parked = getattr(self, "_snip_parked", None)
        self._snip_parked = None
        if parked:
            try:
                hwnd, ox, oy = parked
                SWP_NOSIZE = 0x0001
                SWP_NOZORDER = 0x0004
                SWP_NOACTIVATE = 0x0010
                ctypes.windll.user32.SetWindowPos(hwnd, 0, int(ox), int(oy), 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
                return
            except Exception:
                pass
        try:
            self.root.deiconify()
            self.root.update_idletasks()
        except Exception:
            pass

    def _on_snip_done(self, rect, pre_img=None):
        self.snip_active = False
        if not rect:
            self._restore_window_smooth()
            return
        x, y, w, h = rect
        if pre_img is not None:
            self._restore_window_smooth()
            self._scan_rect(x, y, w, h, source="Scan", pre_img=pre_img)
            return
        # Резервный захват, если предварительный снимок экрана не удался
        self.root.update_idletasks()
        self.root.after(70, lambda r=rect: self._capture_after_snip(r))

    def _capture_after_snip(self, rect):
        x, y, w, h = rect
        pre_img = None
        try:
            from PIL import ImageGrab
            pre_img = ImageGrab.grab(bbox=(int(x), int(y), int(x + w), int(y + h)), include_layered_windows=False, all_screens=True).convert("RGB")
        except Exception:
            pre_img = None
        self._restore_window_smooth()
        self._scan_rect(x, y, w, h, source="Scan", pre_img=pre_img)

    def _ensure_rapid_ocr(self):
        if self.rapid_init_done:
            return self.rapid_ocr
        self.rapid_init_done = True
        if not RAPID_OCR_LIBS:
            return None
        try:
            from rapidocr_onnxruntime import RapidOCR
            try:
                self.rapid_ocr = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1, use_cls=False)
            except TypeError:
                self.rapid_ocr = RapidOCR()
            self.ocr_mode_name = "Fast OCR"
        except Exception:
            self.rapid_ocr = None
            self.ocr_mode_name = "Windows OCR"
        return self.rapid_ocr

    def _ocr_box(self, x, y, w, h, app_rect=None, pre_img=None):
        if w < 25 or h < 25:
            return [], None, None, None, {}
        eng = self._ensure_rapid_ocr()
        if eng is not None:
            from PIL import Image, ImageDraw
            if pre_img is not None:
                img = pre_img.copy()
            else:
                import mss
                with mss.mss() as sct:
                    shot = sct.grab({"left": int(x), "top": int(y), "width": int(w), "height": int(h)})
                    img = Image.frombytes("RGB", shot.size, shot.rgb)
            mx, my, mw, mh = calc_mask_in_region(x, y, w, h, app_rect)
            if mw > 0 and mh > 0:
                ImageDraw.Draw(img).rectangle([mx, my, mx + mw, my + mh], fill=(0, 0, 0))
            ocr_img, sc = _prep_pil_for_ocr(img)
            res, _ = eng(ocr_img)
            lines, stars, waxes_vis = [], None, None
            for r in (res or []):
                if not r or len(r) < 2 or not r[1].strip():
                    continue
                t = r[1].strip()
                ob = [[p[0] / sc, p[1] / sc] for p in r[0]]
                lines.append(("__HB__" + t) if _line_has_yellow_pil(img, ob) else t)
                if "potential" in t.lower() and stars is None:
                    stars = count_stars_from_pil(img, ob)
                if "waxes" in t.lower() and waxes_vis is None:
                    waxes_vis = count_waxes_from_pil(img, ob)
            return lines, stars, detect_icon_color_pil(img), waxes_vis, extract_query_thumbs_pil(img)
        if pre_img is not None:
            cap_png = os.path.join(tempfile.gettempdir(), f"bss_cap_{os.getpid()}_{threading.get_ident()}.png")
            try:
                pre_img.save(cap_png, format="PNG")
                return run_windows_ocr_file(cap_png)
            finally:
                try:
                    os.remove(cap_png)
                except OSError:
                    pass
        return run_windows_ocr_screen(x, y, w, h, app_rect)

    def _ensure_icon_matcher_loaded(self):
        if not getattr(self, "_icon_matcher_loaded", False):
            self._icon_matcher_loaded = True
            try:
                self.icon_matcher.load(self.update_cfg, allow_network=True)
            except Exception:
                pass
            try:
                self.icon_matcher.sync_beequip_icons(self.update_cfg, allow_network=True)
            except Exception:
                pass

    def _resolve_ocr(self, lines, stars, icon_color, waxes_vis, thumbs, source):
        if thumbs:
            self._ensure_icon_matcher_loaded()
        item = self.db.find_in_ocr_lines(lines)
        if item:
            if item["type"] == "beequip":
                return item, analyze_beequip_ocr(lines, stars, detected_waxes=waxes_vis), is_beequip_card_open(lines), [], None
            return item, None, True, [], None
        bq_info = analyze_beequip_ocr(lines, stars, detected_waxes=waxes_vis)
        full_low = " ".join(ln[6:] if ln.startswith("__HB__") else ln for ln in (lines or [])).lower()
        looks_like_bq = bool(
            bq_info["hb_stats"] or bq_info["base_stats"] or bq_info["abilities"]
            or stars is not None or waxes_vis is not None
            or re.search(r"potential|waxes?\s*used|only\s*for|hive\s*bonus|must\s*be\s*(?:gifted|legendary|common|rare)|limit\s*[:;]?\s*[123]", full_low)
            or "roblox_box" in (thumbs or {}) or "roblox_box_clip" in (thumbs or {})
        )
        if looks_like_bq:
            cands = infer_beequip_candidates_from_stats(self.db, lines, bq_info, icon_color=icon_color)
            if thumbs and self.icon_matcher.sigs:
                bq_keys = {k for k, it in self.db.items.items() if it["type"] == "beequip"}
                bq_regions = ("roblox_box", "roblox_box_clip", "above_pot", "above_pot_in", "card_tl_0", "card_tl_1", "top_center", "top_center_in", "top", "full")
                vis = self.icon_matcher.match_thumbs(
                    thumbs, allowed_keys=bq_keys,
                    region_order=bq_regions,
                    top_k=6,
                )
                if vis:
                    vm = {k: sc for sc, k in vis}
                    v0_sc, v0_k = vis[0]
                    v_margin = (vis[1][0] - v0_sc) if len(vis) >= 2 else 25.0
                    # Уверенный визуальный матч иконки (напр. Pink Shades 29 vs 83, Kazoo 21 vs 92, Elf Cap 14 vs 69)!
                    strong_vis = (v0_sc < 52.0 and v_margin >= 12.0) or (v0_sc < 38.0)
                    if strong_vis and v0_k in self.db.items:
                        top_it = self.db.items[v0_k]
                        merged = [top_it]
                        for _, k in vis[1:]:
                            if k in self.db.items and all(x["key"] != k for x in merged):
                                merged.append(self.db.items[k])
                        for c in cands:
                            if all(x["key"] != c["key"] for x in merged):
                                merged.append(c)
                        cands = merged[:5]
                    elif cands:
                        scored = [(vm.get(c["key"], 95.0) + i * 4.0, c) for i, c in enumerate(cands)]
                        if v0_sc < 62.0 and v0_k in self.db.items and all(c["key"] != v0_k for c in cands):
                            scored.append((v0_sc - 3.0, self.db.items[v0_k]))
                        scored.sort(key=lambda x: x[0])
                        cands = [it for _, it in scored[:5]]
                    elif v0_sc <= 92.0:
                        cands = [self.db.items[k] for _, k in vis if k in self.db.items][:5]
            if cands:
                return cands[0], bq_info, True, cands, None
        if re.search(r"\bvoucher\b|ваучер", full_low):
            vs = sorted([it for it in self.db.items.values() if it["category"] == "Ваучер"], key=lambda x: -(x["low"] or 0))
            if thumbs and self.icon_matcher.sigs:
                vis = self.icon_matcher.match_thumbs(thumbs, allowed_keys={v["key"] for v in vs}, region_order=("full", "mid", "top_center", "top"), top_k=6)
                if vis:
                    vs = [self.db.items[k] for _, k in vis if k in self.db.items]
            if vs:
                return vs[0], None, True, vs[:6], None
        if thumbs and self.icon_matcher.sigs:
            # Полный поиск по всем 346 предметам (биквипы + стикеры + кубы + скины ульев + ваучеры)!
            vis = self.icon_matcher.match_thumbs(
                thumbs, allowed_keys=set(self.db.items.keys()),
                region_order=("full", "sticker_left", "roblox_box", "roblox_box_clip", "above_pot", "above_pot_in", "card_tl_0", "card_tl_1", "top_center", "top_center_in", "mid"),
                top_k=6,
            )
            if vis and vis[0][0] <= 76.0:
                best = [self.db.items[k] for _, k in vis if k in self.db.items]
                if best:
                    return best[0], (bq_info if best[0]["type"] == "beequip" else None), True, best[:5], None
        return None, None, False, [], "Nothing recognized — try dragging tightly around the card."

    def _scan_rect(self, x, y, w, h, source="Snip", pre_img=None):
        if self.ocr_busy:
            return
        self.ocr_busy = True
        msg = "Scanning…" if CURRENT_LANG == "en" else "Сканирую…"
        self._set_status(msg)
        if self.is_mini:
            self._set_mini_info(sub=msg)

        def worker():
            try:
                # Zero-OCR fast path for Red/Green Offering vs Looking For web trade cards (~25ms, 0% PowerShell CPU!)
                if pre_img is not None and segment_split_web_trade_pil(pre_img):
                    self._ensure_icon_matcher_loaded()
                    sp_fast = detect_split_trade_in_pil(pre_img, self.icon_matcher, self.db, qty_badges=None)
                    if sp_fast:
                        self.ev_queue.put(("split_trade_match", (sp_fast[0], sp_fast[1], source)))
                        return
                lines, stars, ic, wv, thumbs = self._ocr_box(x, y, w, h, app_rect=None, pre_img=pre_img)
                # Multi-Scan check for Trade/Offering windows & Sticker Book grids (skip if single open beequip card)
                if pre_img is not None and not is_beequip_card_open(lines or []):
                    self._ensure_icon_matcher_loaded()
                    q_badges = (thumbs or {}).get("__qty_badges__")
                    sp = detect_split_trade_in_pil(pre_img, self.icon_matcher, self.db, qty_badges=q_badges)
                    if sp:
                        self.ev_queue.put(("split_trade_match", (sp[0], sp[1], source)))
                        return
                    m_hits = detect_multi_icons_in_pil(
                        pre_img, self.icon_matcher, self.db,
                        qty_badges=q_badges,
                    )
                    if len(m_hits) >= 2:
                        self.ev_queue.put(("multi_match", (m_hits, source)))
                        return
                it, bq, co, cands, err = self._resolve_ocr(lines, stars, ic, wv, thumbs, source)
                if it:
                    self.ev_queue.put(("ocr_match", (it, source, bq, co, cands)))
                else:
                    self.ev_queue.put(("status", err or "Not found"))
            except Exception as e:
                self.ev_queue.put(("status", f"OCR Error: {e}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _on_ctrl_v(self):
        foc = self.root.focus_get()
        if foc in (self.search_entry._entry, getattr(getattr(self, "trade_search_entry", None), "_entry", None), getattr(getattr(self, "inv_search_entry", None), "_entry", None), getattr(getattr(self, "mw_search_entry", None), "_entry", None)):
            return
        if self.ocr_busy:
            return
        self.ocr_busy = True
        msg = "Scanning clipboard…" if CURRENT_LANG == "en" else "Сканирую буфер…"
        self._set_status(msg)
        if self.is_mini:
            self._set_mini_info(sub=msg)
        clip_txt = ""
        try:
            clip_txt = self.root.clipboard_get()
        except Exception:
            clip_txt = ""

        def worker():
            try:
                clip_img = None
                try:
                    from PIL import ImageGrab
                    raw_c = ImageGrab.grabclipboard()
                    if hasattr(raw_c, "convert"):
                        clip_img = raw_c.convert("RGB")
                except Exception:
                    clip_img = None
                if clip_img is None and clip_txt.strip():
                    lines = [ln.strip() for ln in clip_txt.splitlines() if ln.strip()]
                    stars = ic = wv = None
                    thumbs = {}
                else:
                    if clip_img is not None and segment_split_web_trade_pil(clip_img):
                        self._ensure_icon_matcher_loaded()
                        sp_fast = detect_split_trade_in_pil(clip_img, self.icon_matcher, self.db, qty_badges=None)
                        if sp_fast:
                            self.ev_queue.put(("split_trade_match", (sp_fast[0], sp_fast[1], "Clipboard")))
                            return
                    lines, stars, ic, wv, thumbs = run_windows_ocr_clipboard()
                if clip_img is not None and not is_beequip_card_open(lines or []):
                    self._ensure_icon_matcher_loaded()
                    q_badges = (thumbs or {}).get("__qty_badges__")
                    sp = detect_split_trade_in_pil(clip_img, self.icon_matcher, self.db, qty_badges=q_badges)
                    if sp:
                        self.ev_queue.put(("split_trade_match", (sp[0], sp[1], "Clipboard")))
                        return
                    m_hits = detect_multi_icons_in_pil(
                        clip_img, self.icon_matcher, self.db,
                        qty_badges=q_badges,
                    )
                    if len(m_hits) >= 2:
                        self.ev_queue.put(("multi_match", (m_hits, "Clipboard")))
                        return
                if lines is None and clip_txt.strip():
                    lines = [ln.strip() for ln in clip_txt.splitlines() if ln.strip()]
                if not lines:
                    self.ev_queue.put(("status", "No image or item text in clipboard"))
                    return
                it, bq, co, cands, err = self._resolve_ocr(lines, stars, ic, wv, thumbs, "Clipboard")
                if it:
                    self.ev_queue.put(("ocr_match", (it, "Clipboard", bq, co, cands)))
                else:
                    self.ev_queue.put(("status", err or "Not found"))
            except Exception as e:
                self.ev_queue.put(("status", f"Clipboard error: {e}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    def trigger_scan(self, source="Scan"):
        if self.ocr_busy or self.snip_active:
            return
        self.ocr_busy = True
        if source != "Hover":
            msg = "Scanning…" if CURRENT_LANG == "en" else "Сканирую…"
            self._set_status(msg)
            if self.is_mini:
                self._set_mini_info(sub=msg)
        cx, cy = get_cursor_pos()
        vx, vy, vw, vh = get_virtual_screen_rect()
        ar = (self.root.winfo_rootx(), self.root.winfo_rooty(), self.root.winfo_width(), self.root.winfo_height())

        def worker():
            try:
                bx, by = max(vx, cx - 320), max(vy, cy - 260)
                bw, bh = min(640, vx + vw - bx), min(520, vy + vh - by)
                lines, stars, ic, wv, thumbs = self._ocr_box(bx, by, bw, bh, app_rect=ar)
                it, bq, co, cands, err = self._resolve_ocr(lines, stars, ic, wv, thumbs, source)
                if it:
                    self.ev_queue.put(("ocr_match", (it, source, bq, co, cands)))
                elif source != "Hover":
                    self.ev_queue.put(("status", err or ("Point at a card or use Scan Area" if CURRENT_LANG == "en" else "Наведите на карточку или используйте «Выделить»")))
            except Exception as e:
                if source != "Hover":
                    self.ev_queue.put(("status", f"OCR Error: {e}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _start_hotkey_thread(self):
        sm, sv = self.settings["snip_hotkey"]["mod"], self.settings["snip_hotkey"]["vk"]
        cm, cv = self.settings["scan_hotkey"]["mod"], self.settings["scan_hotkey"]["vk"]

        def loop():
            u32 = ctypes.windll.user32
            self._hk_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            u32.RegisterHotKey(None, 201, sm | MOD_NOREPEAT, sv)
            u32.RegisterHotKey(None, 202, cm | MOD_NOREPEAT, cv)
            msg = MSG()
            while self._running and u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312:
                    self.ev_queue.put(("hotkey", "SNIP" if msg.wParam == 201 else "SCAN"))
            u32.UnregisterHotKey(None, 201)
            u32.UnregisterHotKey(None, 202)

        t = threading.Thread(target=loop, daemon=True)
        self._hk_thread = t
        t.start()

    def _hover_worker(self):
        last_pos, still_since, scanned_pos = (0, 0), time.time(), None
        while self._running:
            if not self.hover_enabled:
                self.hover_event.wait()
                continue
            time.sleep(0.18)
            cx, cy = get_cursor_pos()
            if abs(cx - last_pos[0]) > HOVER_RADIUS or abs(cy - last_pos[1]) > HOVER_RADIUS:
                last_pos, still_since, scanned_pos = (cx, cy), time.time(), None
                continue
            if (time.time() - still_since) >= HOVER_DELAY and scanned_pos != (cx, cy) and not self.ocr_busy and not self.snip_active:
                scanned_pos = (cx, cy)
                self.trigger_scan("Hover")

    def _init_log_positions(self):
        if not os.path.isdir(LOG_DIR):
            return
        try:
            with os.scandir(LOG_DIR) as it:
                for e in it:
                    if e.is_file() and e.name.endswith(".log"):
                        try:
                            log_pos[e.path] = e.stat().st_size
                            log_bufs[e.path] = ""
                        except OSError:
                            pass
        except OSError:
            pass

    def _log_watcher(self):
        last_activity = 0.0
        while self._running:
            active_now = False
            try:
                if os.path.isdir(LOG_DIR):
                    with os.scandir(LOG_DIR) as it:
                        for e in it:
                            if not (e.is_file() and e.name.endswith(".log")):
                                continue
                            p = e.path
                            try:
                                sz = e.stat().st_size
                            except OSError:
                                continue
                            if p not in log_pos:
                                log_pos[p] = sz; log_bufs[p] = ""; continue
                            if sz < log_pos[p]:
                                log_pos[p] = 0; log_bufs[p] = ""
                            if sz == log_pos[p]:
                                continue
                            active_now = True
                            try:
                                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                                    f.seek(log_pos[p]); chunk = f.read(); log_pos[p] = f.tell()
                            except OSError:
                                continue
                            lines = (log_bufs.get(p, "") + chunk).splitlines(True)
                            log_bufs[p] = lines.pop() if (lines and not lines[-1].endswith(("\n", "\r"))) else ""
                            for ln in lines:
                                m = LOG_PATTERN.search(ln)
                                if m:
                                    self._on_log_match(p, m)
            except Exception:
                pass
            if active_now:
                last_activity = time.time()
            time.sleep(1.4 if (time.time() - last_activity) < 15.0 else 4.5)

    def _on_log_match(self, path, m):
        name, num, cid, _crid, ctime, rid, trades, flag1 = m.groups()
        key = (name, num, cid, rid)
        now = time.time()
        if now - log_last_seen.get(key, 0) < DEDUP_SECONDS:
            return
        if len(log_last_seen) > 1000:
            cutoff = now - 60.0
            for k_old in [k for k, t_old in log_last_seen.items() if t_old < cutoff]:
                log_last_seen.pop(k_old, None)
        log_last_seen[key] = now
        u = get_roblox_user(cid)
        ts = int(ctime)
        meta = {
            "sticker_name": name, "number": num, "creator": u["name"], "display": u["display"],
            "creator_id": cid, "acc_created": u["created"],
            "created": datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%d/%m/%Y %H:%M:%S"),
            "trades": trades, "duped": flag1.lower(),
            "locked": "true" if LOCK_WINDOW_START <= ts <= LOCK_WINDOW_END else "false",
            "rid": rid, "client": client_label(path),
        }
        self.ev_queue.put(("log_sticker", meta))

    def _load_initial_db(self):
        # icon_matcher загружается лениво только при первом OCR-скане (экономит RAM и время старта)
        self._icon_matcher_loaded = False
        self.update_meta = load_update_meta()
        cands = [CACHE_PATH, os.path.join(APP_DIR, "values_cache.json")] + sorted(glob.glob(os.path.join(APP_DIR, "*_all_tabs.json")))
        loaded = False
        for cp in cands:
            if os.path.isfile(cp) and os.path.getsize(cp) > 2000:
                try:
                    with open(cp, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    self.db.load_from_dict(raw, datetime.fromtimestamp(os.path.getmtime(cp)).strftime("%d.%m.%Y %H:%M"))
                    self.local_sheet_sig = extract_sheet_sig_from_tabs(raw) or self.update_meta.get("sheet_sig", "")
                    loaded = True
                    break
                except Exception:
                    pass
        self._render_quick_items()
        self._set_status()
        gc.collect()
        self.root.after(AUTO_CHECK_INTERVAL * 1000, lambda: self.start_db_refresh(force=False, auto=True))
        if not loaded:
            self.start_db_refresh(force=True, auto=False)
        elif time.time() - float(self.update_meta.get("last_check", 0.0)) >= AUTO_CHECK_INTERVAL:
            self.root.after(2200, lambda: self.start_db_refresh(force=False, auto=True))

    def _on_refresh_click(self):
        self.start_db_refresh(force=False, auto=False)
        self._start_live_prices_sync(manual=False)

    def start_db_refresh(self, force=False, auto=False):
        with self._refresh_lock:
            if self.refresh_busy:
                return
            self.refresh_busy = True

        def worker():
            try:
                cb = None if auto else (lambda msg: self.ev_queue.put(("status", msg)))
                status, data, icon_urls, rsig = smart_sync_tabs(
                    local_sig=self.local_sheet_sig, last_full_sync=float(self.update_meta.get("last_full_sync", 0.0)),
                    force=force, progress_cb=cb,
                )
                now = time.time()
                p = {"last_check": now}
                if rsig:
                    p["sheet_sig"] = rsig; self.local_sheet_sig = rsig
                if status != "up_to_date" and data:
                    p["last_full_sync"] = now
                    self.ev_queue.put(("db_loaded", (data, auto)))
                elif not auto:
                    self.ev_queue.put(("status", "Value sheet is up to date" if CURRENT_LANG == "en" else "Цены уже актуальные"))
                patch_update_meta(p)
                if icon_urls:
                    updated_urls = False
                    for k, u in icon_urls.items():
                        nk = re.sub(r"[^a-z0-9_]+", "", str(k).lower())
                        if nk and isinstance(u, str) and u.startswith("http"):
                            if self.icon_url_map.get(nk) != u:
                                self.icon_url_map[nk] = u
                                updated_urls = True
                    if updated_urls:
                        self._failed_icon_urls.clear()
                        try:
                            os.makedirs(DATA_DIR, exist_ok=True)
                            with open(ICON_URLS_PATH, "w", encoding="utf-8") as f:
                                json.dump(self.icon_url_map, f, ensure_ascii=False, indent=1)
                        except Exception:
                            pass
                    # Не запускаем 8-поточную закачку 305 иконок при тихом старте (0% фоновой нагрузки)
                    if not auto:
                        if not getattr(self, "_icon_matcher_loaded", False):
                            self._icon_matcher_loaded = True
                            self.icon_matcher.load()
                        self.icon_matcher.sync_from_urls(icon_urls, cb)
            except Exception:
                if not auto:
                    self.ev_queue.put(("status", "Offline — using cache"))
            finally:
                with self._refresh_lock:
                    self.refresh_busy = False
                self.ev_queue.put(("refresh_done", None))

        threading.Thread(target=worker, daemon=True).start()

    def _start_live_prices_sync(self, manual=False):
        if not self.update_cfg.get("github_repo"):
            return
        cfg = dict(self.update_cfg)

        def worker():
            ok, changed = fetch_and_save_live_market(cfg)
            if (ok and changed) or manual:
                self.ev_queue.put(("live_synced", (ok, changed, manual)))

        threading.Thread(target=worker, daemon=True).start()
        if not manual:
            self.root.after(LIVE_PRICES_CHECK_INTERVAL * 1000, self._start_live_prices_sync)

    def _start_app_update_check(self, manual=False):
        has_src = bool(self.update_cfg.get("github_repo") or self.update_cfg.get("manifest_url") or self.effective_update_link)
        if not has_src or ((not manual) and (not LAUNCHER_ACTIVE)) or self.update_check_busy:
            return
        self.update_check_busy = True
        cfg = dict(self.update_cfg)
        bad = list(load_update_meta().get("bad_versions", []))

        def worker():
            res = None
            try:
                # ТОЛЬКО проверяем manifest.json (~1 КБ), ничего не скачиваем и не пишем на диск!
                res = check_update_available(cfg, APP_VERSION, LAUNCHER_VERSION, bad_versions=bad)
            except Exception:
                res = {"kind": "error", "source": "check failed"}
            finally:
                self.update_check_busy = False
            if res and res.get("kind") == "available":
                self.ev_queue.put(("upd_ready", res))
            if manual:
                self.ev_queue.put(("upd_manual", res or {"kind": "error", "source": "no response"}))

        threading.Thread(target=worker, daemon=True).start()
        if not manual:
            self.root.after(APP_UPDATE_CHECK_INTERVAL * 1000, self._start_app_update_check)

    def _on_upd_ready(self, info):
        self.pending_update_info = info
        self.update_dismissed = False
        ver = info.get("version") or ""
        self.btn_ver_pill.configure(text=f"⬆ v{ver}", fg_color=self.P["GREEN_BG"], text_color="#4ade80")
        en = (CURRENT_LANG == "en")
        self.update_msg_var.set(
            f"Update available: v{APP_VERSION} → v{ver}" if en
            else f"Доступно обновление: v{APP_VERSION} → v{ver}"
        )
        # Показываем плашку и ЖДЁМ клика пользователя — никакого авто-рестарта!
        self._show_update_banner()

    def _show_update_banner(self):
        if self.update_banner.winfo_manager() != "pack":
            self.update_banner.pack(side="top", fill="x", before=self.status_bar)

    def _pause_upd_open_details(self):
        self.open_settings_modal("updates")

    def _defer_update(self):
        self.update_dismissed = True
        self.update_banner.pack_forget()

    def _start_download_and_install_update(self):
        """Вызывается ТОЛЬКО когда пользователь сам нажал кнопку «Update»."""
        if getattr(self, "_update_downloading", False):
            return
        info = self.pending_update_info or {}
        if info.get("update_type") == "exe_manual" or info.get("kind") == "exe_manual":
            if info.get("release_url"):
                webbrowser.open(info["release_url"])
            return
        self._update_downloading = True
        ver = info.get("version") or ""
        en = (CURRENT_LANG == "en")
        self.update_msg_var.set(f"Downloading v{ver}…" if en else f"Скачиваю v{ver}…")
        try:
            self.btn_upd_now.configure(state="disabled", text="…" if en else "…")
        except Exception:
            pass
        if self.settings_win and self.settings_win.winfo_exists():
            try:
                self.btn_m_inst.configure(state="disabled", text="Downloading…" if en else "Скачиваю…")
            except Exception:
                pass

        cfg = dict(self.update_cfg)
        bad = list(load_update_meta().get("bad_versions", []))

        def worker():
            try:
                res = check_and_stage_update(cfg, APP_VERSION, LAUNCHER_VERSION, CORE_PATH, BACKUP_PATH, STAGING_DIR, bad_versions=bad)
            except Exception as err:
                res = {"kind": "error", "source": str(err)}
            self.ev_queue.put(("upd_apply_done", res))

        threading.Thread(target=worker, daemon=True).start()

    def _on_upd_apply_done(self, res):
        self._update_downloading = False
        en = (CURRENT_LANG == "en")
        if res and res.get("kind") in ("core", "exe"):
            self.pending_update_info = res
            self._restart_now_for_update()
            return
        if res and res.get("kind") == "exe_manual" and res.get("release_url"):
            webbrowser.open(res["release_url"])
        # Если не удалось — возвращаем кнопку Update в рабочее состояние
        ver = (self.pending_update_info or {}).get("version", "")
        self.update_msg_var.set(
            f"Update available: v{APP_VERSION} → v{ver}" if en
            else f"Доступно обновление: v{APP_VERSION} → v{ver}"
        )
        try:
            self.btn_upd_now.configure(state="normal", text="Update" if en else "Обновить")
        except Exception:
            pass
        if self.settings_win and self.settings_win.winfo_exists():
            try:
                self.btn_m_inst.configure(state="normal", text="Update" if en else "Обновить")
            except Exception:
                pass
        self._set_status("Update download failed — try again" if en else "Не удалось скачать обновление")

    def _restart_now_for_update(self):
        info = self.pending_update_info or {}
        if info.get("kind") == "exe_manual":
            if info.get("release_url"):
                webbrowser.open(info["release_url"])
            return
        try:
            if info.get("kind") == "exe" and info.get("staged_path"):
                apply_staged_exe_update_and_restart(info["staged_path"], target_version=info.get("version", ""))
            else:
                restart_current_process()
        except Exception as err:
            self._set_status(f"Restart manually ({err})")
            return
        self._on_close()

    def _set_status(self, extra=""):
        en = (CURRENT_LANG == "en")
        parts = [f"{len(self.db.items)} items" if en else f"{len(self.db.items)} предметов"]
        lv = get_live_override_count()
        if lv:
            parts.append(f"Live: {lv}")
        hk = self.settings["snip_hotkey"]["label"]
        parts.append(f"Hotkey: {hk}" if en else f"Клавиша: {hk}")
        if extra:
            parts.append(extra)
        self.status_var.set("  •  ".join(parts))

    def _poll_events(self):
        had_ev = False
        try:
            while True:
                try:
                    kind, payload = self.ev_queue.get_nowait()
                except queue.Empty:
                    break
                had_ev = True
                try:
                    if kind == "status":
                        self.status_var.set(payload)
                        if self.is_mini and payload:
                            self._set_mini_info(sub=payload)
                    elif kind == "hotkey":
                        if payload == "SNIP":
                            self.start_snip_scan()
                        else:
                            self.trigger_scan("Hotkey")
                    elif kind == "icon_img_ready":
                        ikey, pil_im = payload
                        cimg = self.ctk.CTkImage(light_image=pil_im, dark_image=pil_im, size=(46, 46))
                        if len(self._img_cache_order) >= 25:
                            old_k = self._img_cache_order.popleft()
                            self._img_cache.pop(old_k, None)
                        self._img_cache[ikey] = cimg
                        self._img_cache_order.append(ikey)
                        if self.current_item and self.current_item["key"] == ikey:
                            self._apply_hero_img(cimg)
                    elif kind == "db_loaded":
                        data, auto = payload
                        self.db.load_from_dict(data)
                        self._render_quick_items()
                        self._market_dirty = True
                        self._mw_rows_cache = None
                        self._inv_dirty = True
                        if self.active_tab == "market":
                            self._render_market_watch()
                        elif self.active_tab == "inventory":
                            self._render_inventory()
                        if self.current_item and self.current_item["key"] in self.db.items:
                            self.show_item(
                                self.db.items[self.current_item["key"]],
                                source=self.current_source or "Updated",
                                log_meta=self.current_log_meta,
                                bq_info=self.last_ocr_bq_info,
                                add_recent=False, preserve_state=True,
                                candidates=self.inferred_candidates,
                            )
                        self._set_status("Values updated!" if not auto else "Values auto-updated")
                    elif kind == "live_synced":
                        ok, changed, is_manual = payload
                        if ok and changed:
                            self._market_dirty = True
                            self._mw_rows_cache = None
                            self._inv_dirty = True
                            if self.active_tab == "market":
                                self._render_market_watch()
                            elif self.active_tab == "inventory":
                                self._render_inventory()
                            if self.current_item:
                                self.show_item(
                                    self.current_item,
                                    source=self.current_source or "Live",
                                    log_meta=self.current_log_meta,
                                    bq_info=self.last_ocr_bq_info,
                                    add_recent=False, preserve_state=True,
                                    candidates=self.inferred_candidates,
                                )
                        if is_manual:
                            self._set_status("Live market synced!" if ok else "Live sync failed")
                        else:
                            self._set_status()
                    elif kind == "refresh_done":
                        self._set_status()
                    elif kind == "upd_ready":
                        self._on_upd_ready(payload)
                    elif kind == "upd_manual":
                        self._refresh_upd_modal(payload)
                    elif kind == "upd_apply_done":
                        self._on_upd_apply_done(payload)
                    elif kind == "split_trade_match":
                        g_hits, r_hits, src = payload
                        self._dismiss_multi_scan()
                        self._apply_split_trade_results(g_hits, r_hits, source=src)
                    elif kind == "multi_match":
                        m_hits, src = payload
                        self.switch_tab("inspector")
                        self._show_multi_scan_results(m_hits, source=src)
                        self._set_status(f"Multi-Scan ({src}): {sum(x['qty'] for x in m_hits)} items")
                    elif kind == "ocr_match":
                        it, src, bq, co, cands = payload
                        self._dismiss_multi_scan()
                        self.switch_tab("inspector")
                        self.show_item(it, source=src, bq_info=bq, card_open=co, candidates=cands)
                        self._set_status(f"{src}: {it['name']}")
                    elif kind == "log_sticker":
                        self.classic_history.insert(0, payload)
                        self.classic_history = self.classic_history[:250]
                        self._render_log_table()
                        it = self.db.find_exact_or_fuzzy(payload["sticker_name"], min_score=0.68)
                        if it:
                            self.show_item(it, source="Roblox Log", log_meta=payload)
                except Exception as e:
                    try:
                        self._set_status(f"Error: {e}")
                    except Exception:
                        pass
        finally:
            if self._running:
                self.root.after(80 if (had_ev or self.ocr_busy) else 450, self._poll_events)


class BSSValueInspectorApp(BSSPhoenixCTkApp):
    """Compatibility alias for v4.x launchers checking class BSSValueInspectorApp."""


def run_best_ui():
    import customtkinter as ctk
    root = ctk.CTk()
    BSSPhoenixCTkApp(root)
    root.mainloop()


if __name__ == "__main__":
    run_best_ui()
