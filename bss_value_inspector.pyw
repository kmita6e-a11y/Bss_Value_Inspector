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
from datetime import datetime, timezone
from html.parser import HTMLParser
from tkinter import filedialog, messagebox, ttk

# ═════════════ ВЕРСИЯ И АВТООБНОВЛЕНИЕ ПРОГРАММЫ ═════════════
# При сборке через build_exe.bat настройки GitHub и резервная ссылка Google Диска вшиваются
# в .exe автоматически из update_config.json.
# Для выпуска обновления кода достаточно поднять APP_VERSION и обновить manifest.json (prepare_update.bat).
APP_VERSION = "1.11"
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
ICON_URLS_PATH = os.path.join(DATA_DIR, "icon_urls_cache.json")
ICONS_CACHE_DIR = os.path.join(DATA_DIR, "icons_cache")
ICON_SIGS_PATH = os.path.join(DATA_DIR, "icon_signatures.json")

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
        "hero_hint": "SNIP ({hk}) WORKS IN ROBLOX & DISCORD • CTRL+V",
        "why_hdr": "VALUE BREAKDOWN",
        "why_init": "Press {hk} (or click '✂ Snip') and drag around any card in Roblox or Discord.",
        "extra_init": "Auto-detects stars (0–5★), wax types (Caustic/Hard/Soft/Swirled), live market prices & icons.",
        "btn_give": "+ Give",
        "btn_get": "+ Get",
        "btn_copy": "📋 Copy",
        "btn_tbl_show": "Table ▾",
        "btn_tbl_hide": "Table ▴",
        "copied": "Copied Discord value line!",
        "lbl_pot": "Potential:",
        "lbl_waxes": "Wax Slots:",
        "lbl_wax_hint": "Click a slot to cycle wax type",
        "wax_unw": "0/5 Unwaxed",
        "wax_1c": "1/5 Caustic",
        "wax_5": "5/5 Waxed",
        "lbl_variant": "Variant:",
        "lbl_cond": "Condition:",
        "lbl_stat": "Stat / %:",
        "lbl_unw_stat": "0/5 Stat:",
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
            "Скин мишки": "Cub Skin", "Ваучер": "Voucher", "Прочее": "Other",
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
        "hero_hint": "РАМКА ({hk}) РАБОТАЕТ В ROBLOX И DISCORD • CTRL+V",
        "why_hdr": "РАЗБОР ЦЕНЫ",
        "why_init": "Нажмите {hk} (или кнопку «✂ Рамка») и обведите карточку в Roblox или Discord.",
        "extra_init": "Автодетект звёзд (0–5★), типов воска (Caustic/Hard/Soft/Swirled), живых цен и иконок.",
        "btn_give": "+ Отдаю",
        "btn_get": "+ Получаю",
        "btn_copy": "📋 Копировать",
        "btn_tbl_show": "Таблица ▾",
        "btn_tbl_hide": "Таблица ▴",
        "copied": "Скопировано для Discord!",
        "lbl_pot": "Звёзды:",
        "lbl_waxes": "Слоты воска:",
        "lbl_wax_hint": "Клик по слоту меняет тип воска",
        "wax_unw": "0/5 Без воска",
        "wax_1c": "1/5 Caustic",
        "wax_5": "5/5 С воском",
        "lbl_variant": "Вариант:",
        "lbl_cond": "Условие:",
        "lbl_stat": "Стат / %:",
        "lbl_unw_stat": "Стат 0/5:",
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


def apply_live_market_dict(data):
    if not isinstance(data, dict):
        return False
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
    candidates = [LIVE_PRICES_PATH]
    if not IS_FROZEN:
        candidates.append(os.path.join(APP_DIR, "prices_live.json"))
    for p in candidates:
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if apply_live_market_dict(d):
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
    repo = (cfg or {}).get("github_repo", "")
    branch = (cfg or {}).get("github_branch", "main") or "main"
    if not repo:
        return False
    url = _add_cache_buster(f"https://raw.githubusercontent.com/{repo}/{branch}/prices_live.json")
    try:
        raw = _http_get_bytes(url, APP_VERSION, max_bytes=512 * 1024, timeout=15)
        if not raw:
            return False
        d = json.loads(raw.decode("utf-8", "strict"))
        if not apply_live_market_dict(d):
            return False
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = LIVE_PRICES_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        os.replace(tmp, LIVE_PRICES_PATH)
        return True
    except Exception:
        return False

# ───────────── Темы оформления (переключение кнопкой 🎨) ─────────────
THEMES = [
    {
        "name": "Carbon Teal",
        "BG": "#0e1117",
        "PANEL": "#161b24",
        "PANEL_ALT": "#1f2633",
        "BORDER": "#2a3345",
        "ROW_A": "#161b24",
        "ROW_B": "#1b212d",
        "TEXT": "#eef2f8",
        "MUTED": "#8b96ad",
        "PRIMARY": "#38bdf8",
        "PRIMARY_H": "#7dd3fc",
        "GOLD": "#f5c542",
        "GOLD_H": "#ffd966",
        "SELECT": "#2b3548",
        "BTN_H": "#39465e",
        "GREEN": "#34d399",
        "RED": "#f87171",
        "PURPLE": "#c084fc",
        "EXPLAIN_BG": "#131c29",
    },
    {
        "name": "Honey Dark",
        "BG": "#13110f",
        "PANEL": "#1c1916",
        "PANEL_ALT": "#26221e",
        "BORDER": "#38312a",
        "ROW_A": "#1c1916",
        "ROW_B": "#221e1b",
        "TEXT": "#f5efe6",
        "MUTED": "#a3988a",
        "PRIMARY": "#f59e0b",
        "PRIMARY_H": "#fbbf24",
        "GOLD": "#fbbf24",
        "GOLD_H": "#fde68a",
        "SELECT": "#362e26",
        "BTN_H": "#473c32",
        "GREEN": "#4ade80",
        "RED": "#fb7185",
        "PURPLE": "#d8b4fe",
        "EXPLAIN_BG": "#211c15",
    },
    {
        "name": "Midnight Violet",
        "BG": "#100f1a",
        "PANEL": "#181726",
        "PANEL_ALT": "#222036",
        "BORDER": "#332f50",
        "ROW_A": "#181726",
        "ROW_B": "#1d1b2e",
        "TEXT": "#f0eff9",
        "MUTED": "#9592b3",
        "PRIMARY": "#a78bfa",
        "PRIMARY_H": "#c4b5fd",
        "GOLD": "#facc15",
        "GOLD_H": "#fef08a",
        "SELECT": "#2f2c4a",
        "BTN_H": "#3f3b61",
        "GREEN": "#34d399",
        "RED": "#fb7185",
        "PURPLE": "#e879f9",
        "EXPLAIN_BG": "#1a1730",
    },
]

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

# Обязательные способности для дорогих таблиц конкретных биквипов
REQUIRED_ABILITY_RULES = {
    "charmbracelet": ("melody", "Есть способность +Melody (обязательно для цены)", "+Melody"),
    "bangsnap": ("any_bomb_plus", "Есть способность Bomb+ (Red/Blue/Buzz Bomb+)", "Bomb+"),
    "bottlecap": ("buzz_bomb", "Есть способность +Buzz Bomb", "+Buzz Bomb"),
    "lei": ("any_boost", "Есть способность +Blue / Red Boost Token", "+Boost Token"),
}

ABBR_RU = {
    "bap": "Bee Ability Pollen (пыльца способностей)",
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
    "ppp": "Pepper Patch Pollen",
    "hfic": "Honey From Instant Conv.",
    "mbe": "Max Bee Energy (энергия пчёл)",
    "tl": "Token Link",
    "hb": "Hive Bonus",
    "cap": "Capacity (вместимость)",
    "pol": "Pollen (пыльца)",
}

ABBR_SHORT = {
    "bap": "Bee Ability Pollen [HB]",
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
    "ppp": "Pepper Patch Pollen [HB]",
    "hfic": "Honey From Instant Conv.",
    "mbe": "Max Bee Energy [HB]",
    "tl": "Token Link",
    "cap": "Capacity",
    "pol": "Pollen",
}

STAT_PATTERNS = [
    (r"honey\s*at\s*hive", "hah"),
    (r"b[ec]e\s*ab[il1t]{2,4}ty\s*po[lt1]{2}en|ab[il1t]{2,4}ty\s*po[lt1]{2}en", "bap"),
    (r"bee\s*ability\s*rate", "bar"),
    (r"ability\s*rate", "ar"),
    (r"super[-\s]*crit\s*power", "scp"),
    (r"super[-\s]*crit\s*chance", "scc"),
    (r"critical\s*power|crit\s*power", "crp"),
    (r"critical\s*chance|crit\s*chance", "crc"),
    (r"convert\s*rate\s*at\s*hive", "crah"),
    (r"convert\s*rate", "cr"),
    (r"convert\s*amount", "ca"),
    (r"gold\s*bubble\s*pollen", "gbp"),
    (r"bubble\s*pollen", "bp"),
    (r"gather\s*bubble\s*chance", "gbc"),
    (r"gather\s*flame\s*chance", "gfc"),
    (r"flame\s*pollen", "fp"),
    (r"white\s*(?:[fh][il1e]{1,3}ld\s*)?capacity", "wfc"),
    (r"blue\s*(?:[fh][il1e]{1,3}ld\s*)?capacity", "bfc"),
    (r"red\s*(?:[fh][il1e]{1,3}ld\s*)?capacity", "rfc"),
    (r"white\s*pollen", "wp"),
    (r"red\s*pollen", "rp"),
    (r"bee\s*gather\s*pollen", "bgp"),
    (r"white\s*gather\s*amount", "wga"),
    (r"red\s*gather\s*amount", "rga"),
    (r"blue\s*gather\s*amount", "bga"),
    (r"mark\s*duration", "md"),
    (r"ability\s*token\s*lifespan", "atl"),
    (r"bee\s*movespeed", "bms"),
    (r"player\s*movespeed|movement\s*speed", "pms"),
    (r"monster\s*respawn", "mrt"),
    (r"red\s*bee\s*attack", "rba"),
    (r"bee\s*attack", "ba"),
    (r"instant\s*red\s*bomb\s*conversion", "irbc"),
    (r"instant\s*red\s*conversion", "irc"),
    (r"honey\s*from\s*tokens", "hft"),
    (r"honey\s*per\s*goo", "hpg"),
    (r"pepper\s*patch\s*pollen", "ppp"),
    (r"honey\s*from\s*instant\s*conversion", "hfic"),
    (r"max\s*bee\s*energy", "mbe"),
    (r"pine\s*tree\s*forest\s*capacity", "cap"),
    (r"pine\s*tree\s*forest\s*pollen", "pol"),
    (r"\bcapacity\b", "cap"),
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
]

HB_ONLY_KEYS = {
    "scp", "scc", "bap", "hah", "hft", "hpg", "bar", "crp", "crah", "cr",
    "bp", "gbp", "fp", "wfc", "bfc", "rfc", "wp", "rp", "bgp", "atl",
    "bms", "pms", "mrt", "rba", "ba", "irc", "ppp", "hfic", "mbe",
}

# Статы, которые в таблицах (если нет слова HB) берутся из базовых статов
BASE_FIRST_KEYS = {"md", "cap", "pol", "ca", "wga", "rga", "bga", "gbc", "gfc", "irbc", "ar"}

CLASSIC_FIELDS = [
    ("time", "Время", 66),
    ("sticker", "Стикер", 195),
    ("price", "Цена (signs)", 105),
    ("creator", "Создатель", 120),
    ("display", "Display Name", 120),
    ("creator_id", "Creator ID", 95),
    ("acc_created", "Аккаунт создан", 140),
    ("number", "Номер", 85),
    ("created", "Создан (UTC)", 140),
    ("trades", "Обмены", 60),
    ("duped", "Duped", 55),
    ("locked", "Locked", 55),
    ("rid", "RandomID", 90),
    ("client", "Клиент", 125),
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
                for k in ("theme_idx", "snip_hotkey", "scan_hotkey"):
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


def expand_stat_readable(lbl):
    s = " ".join(str(lbl).split()).strip()
    is_en = (CURRENT_LANG == "en")
    if not s:
        return "Base" if is_en else "Базовый"
    low = s.lower()
    if is_en:
        exact_map = {
            "value": "Base value",
            "value:": "Base value",
            "базовая цена": "Base value",
            "no scc or focus": "No SCC or Focus",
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
            "hah+hft": "+HAH & +HFT [HB]",
            "0 cr": "No Convert Rate",
            "with cr": "With Convert Rate",
            "ticket chance": "+Ticket Chance",
            "0 md hb with hm": "0% Mark Duration [HB] + Honey Mark",
            "1 md hb with hm": "+1% Mark Duration [HB] + Honey Mark",
        }
    else:
        exact_map = {
            "value": "Базовая цена",
            "value:": "Базовая цена",
            "базовая цена": "Базовая цена",
            "no scc or focus": "Без SCC и без Focus",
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
            "hah+hft": "+HAH и +HFT [HB]",
            "0 cr": "Без Convert Rate",
            "with cr": "С Convert Rate",
            "ticket chance": "+Ticket Chance",
            "0 md hb with hm": "0% Mark Duration [HB] + Honey Mark",
            "1 md hb with hm": "+1% Mark Duration [HB] + Honey Mark",
        }
    if low in exact_map:
        return exact_map[low]

    m = re.match(r"^([<>~]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\+?)\s*([a-z]{2,5})\.?$", low)
    if m and m.group(2) in ABBR_SHORT:
        num, ab = m.group(1), m.group(2)
        unit = "" if ab in ("ca", "md", "mbe", "ba", "rba") else "%"
        return f"{num}{unit} {ABBR_SHORT[ab]}"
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
            if ps and len(r) >= 2:
                for c in r[1:]:
                    if is_price_cell(c):
                        for p in ps:
                            put(p, c)
                        break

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
            for r_idx, r in enumerate(unwaxed_grid):
                if r_idx in pot_headers:
                    cur_pcols = pot_headers[r_idx]
                    continue
                if not cur_pcols or not r or not r[0].strip():
                    continue
                r0 = r[0].strip()
                if r0.lower() in ("value", "value:", "legend") or len(r0) > 24:
                    continue
                row_has_price = any(
                    ci < len(r) and (is_price_cell(r[ci]) or ("," in r[ci] and re.match(r"^\d", r[ci].strip())))
                    for ci, _ in cur_pcols
                )
                if not row_has_price:
                    continue
                si = add_stat(r0)
                for ci, ps in cur_pcols:
                    if ci < len(r) and r[ci].strip():
                        for p in ps:
                            set_price(p, si, r[ci])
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
    return best_i


def build_waxed_subtables(grid, tab_name):
    if not grid:
        return []
    low_name = tab_name.lower().strip()

    if len(grid) == 1:
        for c in grid[0]:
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
                        extras.append({"title": "BGA Values", "cols": cols, "rows": sub_rows})
                        return extras

    return extras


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
        subtables[0]["title"] = "WGA Values"
    subtables.extend(extract_extra_subtables(rows, tab_name))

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


def extract_sig_from_rgba_buffer(raw_rgba, w, h):
    """
    Чистый Python (работает и с Pillow, и без Pillow через Windows System.Drawing!):
    Вырезает фон по альфа-каналу ИЛИ BFS-заливкой от краёв, обрезает строго по силуэту
    и строит 16×16 RGBA-сигнатуру с сохранением пропорций (ar).
    """
    if not raw_rgba or w < 6 or h < 6 or len(raw_rgba) < w * h * 4:
        return None
    mv = memoryview(raw_rgba)

    # 1. Проверяем наличие реальной прозрачности (PNG иконки)
    step = max(1, (w * h) // 350)
    trans_cnt = tot = 0
    for idx in range(0, w * h, step):
        tot += 1
        if mv[idx * 4 + 3] < 128:
            trans_cnt += 1
    has_alpha = (trans_cnt >= max(4, int(tot * 0.08)))

    fg = bytearray(w * h)
    if has_alpha:
        for i in range(w * h):
            if mv[i * 4 + 3] >= 128:
                fg[i] = 1
    else:
        # Медианный цвет рамки + BFS-заливка фона от всех 4 сторон (не съедает тёмные/белые детали внутри!)
        br, bg, bb = [], [], []
        for x in range(w):
            for y in (0, h - 1):
                o = (y * w + x) * 4
                br.append(mv[o]); bg.append(mv[o + 1]); bb.append(mv[o + 2])
        for y in range(h):
            for x in (0, w - 1):
                o = (y * w + x) * 4
                br.append(mv[o]); bg.append(mv[o + 1]); bb.append(mv[o + 2])
        br.sort(); bg.sort(); bb.sort()
        m = len(br) // 2
        bg_r, bg_g, bg_b = br[m], bg[m], bb[m]

        thr = 32
        bg_vis = bytearray(w * h)
        q = deque()

        def try_seed(x, y):
            p = y * w + x
            if bg_vis[p]:
                return
            o = p * 4
            if abs(mv[o] - bg_r) + abs(mv[o + 1] - bg_g) + abs(mv[o + 2] - bg_b) <= thr:
                bg_vis[p] = 1
                q.append(p)

        for x in range(w):
            try_seed(x, 0)
            try_seed(x, h - 1)
        for y in range(h):
            try_seed(0, y)
            try_seed(w - 1, y)

        while q:
            p = q.popleft()
            cx, cy = p % w, p // w
            if cx > 0:
                np = p - 1
                if not bg_vis[np]:
                    o = np * 4
                    if abs(mv[o] - bg_r) + abs(mv[o + 1] - bg_g) + abs(mv[o + 2] - bg_b) <= thr:
                        bg_vis[np] = 1; q.append(np)
            if cx + 1 < w:
                np = p + 1
                if not bg_vis[np]:
                    o = np * 4
                    if abs(mv[o] - bg_r) + abs(mv[o + 1] - bg_g) + abs(mv[o + 2] - bg_b) <= thr:
                        bg_vis[np] = 1; q.append(np)
            if cy > 0:
                np = p - w
                if not bg_vis[np]:
                    o = np * 4
                    if abs(mv[o] - bg_r) + abs(mv[o + 1] - bg_g) + abs(mv[o + 2] - bg_b) <= thr:
                        bg_vis[np] = 1; q.append(np)
            if cy + 1 < h:
                np = p + w
                if not bg_vis[np]:
                    o = np * 4
                    if abs(mv[o] - bg_r) + abs(mv[o + 1] - bg_g) + abs(mv[o + 2] - bg_b) <= thr:
                        bg_vis[np] = 1; q.append(np)

        for i in range(w * h):
            if not bg_vis[i]:
                fg[i] = 1

    # 2. Плотная рамка объекта (игнорируем шум в 1 пиксель)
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
    bw, bh = x2 - x1, y2 - y1
    if bw < 5 or bh < 5:
        return None

    # 3. Билинейное сжатие вырезанного объекта в 16×16 (256 пикселей — мгновенно в чистом Python)
    rgb = bytearray(256 * 3)
    mask = bytearray(256)
    for oy in range(16):
        sy_f = y1 + (oy + 0.5) * bh / 16.0 - 0.5
        sy0 = max(y1, min(y2 - 1, int(math.floor(sy_f))))
        sy1 = min(y2 - 1, sy0 + 1)
        wy = max(0.0, min(1.0, sy_f - sy0))
        iy = 1.0 - wy
        r0_off, r1_off = sy0 * w, sy1 * w
        for ox in range(16):
            sx_f = x1 + (ox + 0.5) * bw / 16.0 - 0.5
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

            oi = oy * 16 + ox
            mask[oi] = int(a00 * w00 + a01 * w01 + a10 * w10 + a11 * w11)
            o00, o01, o10, o11 = p00 * 4, p01 * 4, p10 * 4, p11 * 4
            rgb[oi * 3] = int(mv[o00] * w00 + mv[o01] * w01 + mv[o10] * w10 + mv[o11] * w11)
            rgb[oi * 3 + 1] = int(mv[o00 + 1] * w00 + mv[o01 + 1] * w01 + mv[o10 + 1] * w10 + mv[o11 + 1] * w11)
            rgb[oi * 3 + 2] = int(mv[o00 + 2] * w00 + mv[o01 + 2] * w01 + mv[o10 + 2] * w10 + mv[o11 + 2] * w11)

    return {"rgb": bytes(rgb), "mask": bytes(mask), "ar": round(bw / float(bh), 3)}


def extract_sig_from_pil(img):
    """Извлекает 16×16 сигнатуру из PIL.Image (с предварительным сжатием до 64px для скорости)."""
    try:
        from PIL import Image
        rgba = img.convert("RGBA")
        w, h = rgba.size
        if w < 6 or h < 6:
            return None
        if max(w, h) > 64:
            sc = 64.0 / max(w, h)
            rgba = rgba.resize((max(8, int(round(w * sc))), max(8, int(round(h * sc)))), Image.Resampling.BILINEAR)
            w, h = rgba.size
        return extract_sig_from_rgba_buffer(rgba.tobytes(), w, h)
    except Exception:
        return None


def extract_query_thumbs_pil(img):
    """Извлекает кандидатные области иконки из скриншота (full / above_pot / top_center / top_left / top / mid)."""
    w, h = img.size
    thumbs = {}
    if w >= 12 and h >= 12:
        s_full = extract_sig_from_pil(img)
        if s_full:
            thumbs["full"] = s_full
    if w >= 55 and h >= 75:
        # Верхний центр карточки (bsstrades.com / Discord — строго над строкой Potential)
        tc_crop = img.crop((int(w * 0.16), int(h * 0.02), int(w * 0.84), int(h * 0.33)))
        s_tc = extract_sig_from_pil(tc_crop)
        if s_tc:
            thumbs["top_center"] = s_tc
        # Внутренний квадрат иконки (срезает цветную квадратную рамку bsstrades вокруг иконки)
        tci_crop = img.crop((int(w * 0.25), int(h * 0.05), int(w * 0.75), int(h * 0.31)))
        s_tci = extract_sig_from_pil(tci_crop)
        if s_tci:
            thumbs["top_center_in"] = s_tci
        # Верхний левый квадрат иконки на карточках Roblox (отделён от Level/Color/Limit/Potential справа)
        tl_crop = img.crop((int(w * 0.03), int(h * 0.08), int(w * 0.46), int(h * 0.34)))
        s_tl = extract_sig_from_pil(tl_crop)
        if s_tl:
            thumbs["top_left"] = s_tl
        top_crop = img.crop((int(w * 0.06), int(h * 0.02), int(w * 0.94), int(h * 0.42)))
        s_top = extract_sig_from_pil(top_crop)
        if s_top:
            thumbs["top"] = s_top
        mid_crop = img.crop((int(w * 0.04), int(h * 0.18), int(w * 0.96), int(h * 0.82)))
        s_mid = extract_sig_from_pil(mid_crop)
        if s_mid:
            thumbs["mid"] = s_mid
    return thumbs


def sig_distance(q, ref, dx=0, dy=0):
    """Взвешенное перцептивное расстояние (RGB + центр 1.35× + силуэт IoU + пропорции)."""
    q_rgb, q_m, q_ar = q["rgb"], q["mask"], q["ar"]
    r_rgb, r_m, r_ar = ref["rgb"], ref["mask"], ref["ar"]
    color_sum = 0.0
    color_w = 0.0
    inter = 0
    union = 0
    for y in range(16):
        qy = y + dy
        r_row = y * 16
        if qy < 0 or qy >= 16:
            for x in range(16):
                if r_m[r_row + x] >= 110:
                    union += 1
            continue
        q_row = qy * 16
        for x in range(16):
            ri = r_row + x
            ra = r_m[ri] >= 110
            qx = x + dx
            if 0 <= qx < 16:
                qi = q_row + qx
                qa = q_m[qi] >= 110
            else:
                qi = -1
                qa = False
            if ra and qa:
                inter += 1
                union += 1
                w = _W16[ri]
                dr = abs(q_rgb[qi * 3] - r_rgb[ri * 3])
                dg = abs(q_rgb[qi * 3 + 1] - r_rgb[ri * 3 + 1])
                db = abs(q_rgb[qi * 3 + 2] - r_rgb[ri * 3 + 2])
                color_sum += ((2 * dr + 4 * dg + 3 * db) / 9.0) * w
                color_w += w
            elif ra or qa:
                union += 1
    if color_w < 8.0 or union == 0:
        return 999.0
    color_err = color_sum / color_w
    iou = inter / float(union)
    sil_pen = (1.0 - iou) * 28.0
    ar_pen = min(28.0, abs(math.log((q_ar + 0.05) / (r_ar + 0.05))) * 18.0)
    return color_err + sil_pen + ar_pen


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
            if ($mx -gt 64) {
                $sc = 64.0 / [double]$mx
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
        self.syncing = False

    def load(self):
        self.sigs.clear()
        legacy_path = os.path.join(APP_DIR, "icon_signatures.json")
        src_path = ICON_SIGS_PATH if os.path.isfile(ICON_SIGS_PATH) else (legacy_path if os.path.isfile(legacy_path) else None)
        if not src_path:
            return 0
        try:
            with open(src_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in (data or {}).items():
                try:
                    rgb = base64.b64decode(v["rgb"])
                    mask = base64.b64decode(v["mask"])
                    if len(rgb) == 768 and len(mask) == 256:
                        self.sigs[k] = {"rgb": rgb, "mask": mask, "ar": float(v.get("ar", 1.0))}
                except Exception:
                    pass
            if src_path != ICON_SIGS_PATH and self.sigs:
                self.save()
        except Exception:
            pass
        return len(self.sigs)

    def save(self):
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
            with open(ICON_SIGS_PATH, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
        except Exception:
            pass

    def sync_from_urls(self, icon_urls, progress_cb=None):
        """
        Скачивает только отсутствующие иконки прямо в память (без захламления диска PNG-файлами),
        строит 16×16 сигнатуры и сохраняет всё в один компактный файл в AppData.
        """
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
                    progress_cb(f"Скачивание иконок: {done}/{total}…")

        if raw_map:
            if progress_cb:
                progress_cb("Индексация иконок…")
            self._index_raw_bytes(raw_map)
            self.save()
        return len(self.sigs)

    def sync_beequip_icons(self, cfg=None, allow_network=True):
        """
        Индексирует все 41 иконку биквипов из встроенной папки assets/icons или кэша
        (а при hot-update без локальной папки — докачивает 1 раз из GitHub Raw).
        Позволяет точно узнавать биквипы на карточках без названия (bsstrades.com / Discord).
        """
        missing = [k for k in sorted(BEEQUIP_ICON_KEYS) if k not in self.sigs]
        if not missing:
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
            self.save()
        return len(raw_map)

    def _index_raw_bytes(self, raw_map):
        # Путь 1: Pillow — 100% в оперативной памяти (0 файлов на диске)
        try:
            from PIL import Image
            for k, raw in raw_map.items():
                try:
                    with Image.open(io.BytesIO(raw)) as im:
                        sig = extract_sig_from_pil(im)
                    if sig:
                        self.sigs[k] = sig
                except Exception:
                    pass
            return
        except Exception:
            pass

        # Путь 2: встроенный Windows System.Drawing во временной папке %TEMP% с мгновенной очисткой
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
                    sig = extract_sig_from_rgba_buffer(raw, int(nw_s), int(nh_s))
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

    def match_sig(self, q_sig, allowed_keys=None, top_k=5):
        if not q_sig or not self.sigs:
            return []
        coarse = []
        for k, ref in self.sigs.items():
            if allowed_keys is not None and k not in allowed_keys:
                continue
            coarse.append((sig_distance(q_sig, ref, 0, 0), k))
        if not coarse:
            return []
        coarse.sort()
        refined = []
        for base_sc, k in coarse[:12]:
            ref = self.sigs[k]
            best = base_sc
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                sc = sig_distance(q_sig, ref, dx, dy)
                if sc < best:
                    best = sc
            refined.append((best, k))
        refined.sort()
        return refined[:top_k]

    def match_thumbs(self, thumbs, allowed_keys=None, region_order=("full", "top", "mid"), top_k=5):
        if not thumbs or not self.sigs:
            return []
        best_by_key = {}
        for rk in region_order:
            q = thumbs.get(rk)
            if not q:
                continue
            for sc, k in self.match_sig(q, allowed_keys=allowed_keys, top_k=max(6, top_k)):
                if k not in best_by_key or sc < best_by_key[k]:
                    best_by_key[k] = sc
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
                if not is_newer_version(remote_ver, cur_version):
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
    if "irc" in all_keys or "rose" in low_all:
        add("roseheadband", 85)
    elif "ca" in all_keys:
        ca_v = hb.get("ca", base.get("ca", 0.0))
        if ca_v >= 45.0 or (not (all_keys & {"rp", "bgp", "hah", "hpg", "cap", "bfc", "wfc"}) and "reindeer fetch" not in low_all):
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
    wm = re.search(r"waxes?\s*used\s*[:\-]?\s*(\d)", full_low)
    has_wax_parens = bool(re.search(r"\(\s*\d+(?:\.\d+)?\s*[+-]\s*\d+", full_low))
    is_lf_or_offering = bool(
        re.search(r"\d+(?:\.\d+)?\s*\+\s*%|\b\d+\s*md\b", full_low)
    )
    is_roblox_ui = any(
        m in full_low for m in ("level:", "color:", "limit:", "only for", "unequip", "put in storage", "discard")
    )
    if wm:
        waxes = int(wm.group(1))
    elif "unwaxed" in full_low or re.search(r"\bunw\b", full_low):
        waxes = 0
    elif "full wax" in full_low or "5/5" in full_low or is_lf_or_offering:
        waxes = 5

    # Parse explicit wax types from Discord text (e.g., "1 caustic", "1/5 caustic", "2c 3h", "caustic waxed")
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
        base_stats["pol"] = float(pm_pine.group(2))
        if pm_pine.group(3):
            base_stats["ar"] = float(pm_pine.group(3))
        tags.append(f"Pine {pm_pine.group(0)}")

    # Объединяем перенесённые строки вида "[Hive Bonus] +1% Mark" + "Duration" с сохранением флага жёлтого цвета.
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
        if i + 1 < len(ocr_lines):
            raw_nxt = ocr_lines[i + 1].strip()
            nxt_yellow = raw_nxt.startswith("__HB__")
            nxt = raw_nxt[6:].strip() if nxt_yellow else raw_nxt
            is_parens_nxt = bool(nxt and re.match(r"^\(\s*\d+(?:\.\d+)?\s*[+•\-]\s*\d+(?:\.\d+)?\s*\)$", nxt))
            nxt_words = re.sub(r"\([^)]*\)", "", nxt).split() if nxt else []
            is_wrap_tail = bool(
                nxt
                and not _has_complete_stat(cur)
                and not (len(nxt_words) >= 2 and _has_complete_stat(nxt))
                and not re.match(r"^[+\[\(0-9]", nxt)
                and len(nxt) <= 18
                and re.search(r"(duration|pollen|power|chance|rate|capacity|amount|energy|lifespan|conversion|attack|mark|link|band)", nxt, re.I)
            )
            if is_parens_nxt or is_wrap_tail:
                merged_lines.append((cur + " " + nxt, cur_yellow or nxt_yellow))
                i += 2
                continue
        merged_lines.append((cur, cur_yellow))
        i += 1

    pending_hb = False
    for line, is_yellow_hb in merged_lines:
        ll = line.lower().strip()
        if not ll:
            continue
        line_has_hb = ("hive bonus" in ll) or ("[hive" in ll) or ("hive]" in ll) or bool(re.search(r"\bhb\b", ll))
        is_hb = line_has_hb or pending_hb or is_yellow_hb

        # Способности
        if not re.search(r"\d+\s*%", ll) or "ability" in ll or "mel" in ll:
            for apat, akey in ABILITY_PATTERNS:
                if re.search(apat, ll):
                    abilities.add(akey)
                    lbl = "+" + akey.replace("_plus", "+").replace("_", " ").title()
                    if lbl not in tags:
                        tags.append(lbl)

        # Полные названия статов (как в Roblox и на карточках BSSTRADES / Discord, включая 6+% и 5+% и 4,9%)
        no_p = re.sub(r"\([^)]*\)", "", ll)
        # Типичная OCR-замена "10" -> "IO" / "I0" / "l0" / "1O" в начале строки на мелких карточках
        no_p = re.sub(r"^\s*[il1][o0](?=\s*[\.+%,'`\u2022]|\s+[a-z])", "10", no_p)
        num_m = re.search(r"([+-]?\d+(?:[.,]\d+)?)\s*\+?\s*(?:%|x)?", no_p)
        raw_num_s = num_m.group(1) if num_m else ""
        val = float(raw_num_s.replace(",", ".")) if raw_num_s else None
        if val is None:
            pm_sum = re.search(r"\(\s*(\d+(?:\.\d+)?)\s*[+•\-]\s*(\d+(?:\.\d+)?)\s*\)", ll)
            if pm_sum:
                a_v, b_v = float(pm_sum.group(1)), float(pm_sum.group(2))
                val = round(a_v + b_v, 2)
                raw_num_s = str(val)

        matched_full = False
        for spat, skey in STAT_PATTERNS:
            if re.search(spat, ll):
                matched_full = True
                # Авто-исправление потерянной точки Windows OCR на мелких карточках (напр. "49% Blue Field Capacity" -> 4.9%)
                if val is not None and skey in ("bfc", "wfc", "rfc", "hft") and ("." not in raw_num_s and "," not in raw_num_s) and 10.0 <= abs(val) <= 99.0:
                    val = round(val / 10.0, 2)
                # Mark Duration >= 3% (напр. 10% MD) — всегда базовый стат, а не MD Hive Bonus (0–2%)
                treat_as_hb = is_hb and not (skey == "md" and val is not None and val >= 3.0 and not line_has_hb)
                if treat_as_hb:
                    if val is not None or skey not in hb_stats:
                        hb_stats[skey] = val if val is not None else 1.0
                        tags.append(f"HB +{fmt_num(hb_stats[skey])}% {skey.upper()}")
                elif val is not None and skey in base_stats and skey not in hb_stats and (skey != "md" or val < 3.0):
                    # Страховка для BSSTRADES.COM: если стат встретился дважды (напр. +10% MD и +1% MD),
                    # второй — это жёлтый [Hive Bonus]!
                    hb_stats[skey] = val
                    tags.append(f"HB +{fmt_num(val)}% {skey.upper()}")
                elif val is not None and skey not in base_stats:
                    base_stats[skey] = val
                    tags.append(f"+{fmt_num(val)}% {skey.upper()}")
                pending_hb = False
                break
        if not matched_full and line_has_hb:
            pending_hb = True

        # Короткая запись из Discord-чата / Offering ("4ar", "72 ca", "10MD", "6+rp", "2 bap", "10 hah")
        if not matched_full:
            for sm in re.finditer(r"\b(\d+(?:\.\d+)?)\s*\+?\s*(bap|hah|hft|hpg|bar|ar|scp|scc|crp|crah|cr|ca|gbp|bp|gbc|gfc|fp|wfc|bfc|rfc|wp|rp|bgp|wga|rga|bga|md|atl|bms|pms|mrt|rba|ba|irbc|irc|ppp|mbe)\b", ll):
                sv, sk = float(sm.group(1)), sm.group(2)
                treat_as_hb = (sk in HB_ONLY_KEYS) or (is_hb and not (sk == "md" and sv >= 3.0 and not line_has_hb))
                if treat_as_hb:
                    hb_stats[sk] = sv
                    tags.append(f"{fmt_num(sv)} {sk.upper()}")
                else:
                    base_stats[sk] = sv
                    tags.append(f"{fmt_num(sv)} {sk.upper()}")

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

    return {
        "waxes": waxes, "wax_types": wax_types, "pot": pot,
        "hb_stats": hb_stats, "base_stats": base_stats,
        "abilities": abilities, "tags": uniq[:6],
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
        target = float(m_num.group(1))
        tol = 0.04 if ("." in m_num.group(1)) else 0.15
        return abs(actual_val - target) <= tol
    return False


def _score_axis(label, info, item_key=""):
    s = label.lower().strip()
    if not s or s in ("value", "value:", "цена", "любые статы", "базовая цена", "rose headband"):
        return 1
    hb, base, abs_s = info["hb_stats"], info["base_stats"], info["abilities"]

    def gval(k, force_hb=False):
        if force_hb:
            return hb.get(k, 0.0)
        if k in BASE_FIRST_KEYS:
            return base.get(k, hb.get(k, 0.0))
        if k in HB_ONLY_KEYS:
            if k in hb:
                return hb[k]
            # Защита от путаницы с базовыми статами Pink Shades (19% SCC base, 43% CRP base)
            if k in base:
                bv = base[k]
                if k == "scc" and bv > 5:
                    return 0.0
                if k == "crp" and item_key == "pinkshades":
                    return 0.0
                if k == "bap" and item_key == "pinkshades":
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
        return 14 if len(hb) == 0 else 2
    if s == "no ar no hb":
        return 25 if (base.get("ar", 0) == 0 and hb.get("ar", 0) == 0 and len(hb) == 0) else -10
    if s == "ar no hb":
        return 25 if ((base.get("ar", 0) > 0 or hb.get("ar", 0) > 0) and len(hb) == 0) else -10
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
        ("inferno", "inferno"),
    ]:
        if word in s:
            score += 22 if akey in abs_s else -18
    # Обычные бомбы (без '+') для Bang Snap и Smiley Sticker (Blue Bomb)
    for akey, word in [("blue_bomb", "blue bomb"), ("red_bomb", "red bomb"), ("buzz_bomb", "buzz bomb")]:
        if word in s and (word + "+") not in s:
            score += 22 if akey in abs_s else -18

    if "pollen" in s and "/" in s:
        p_part, ar_part = s.split("/", 1)
        if _match_num_cond(p_part, base.get("pol", 0)):
            score += 20
        ar_val = hb.get("ar", base.get("ar", 0))
        if "no ar" in ar_part:
            score += 15 if ar_val == 0 else -10
        elif "2 ar" in ar_part:
            score += 15 if ar_val >= 2 else -10
        elif "ar" in ar_part:
            score += 15 if 0.5 <= ar_val < 2 else -10
        return score

    force_hb = bool(re.search(r"\bhb\b", s))
    matched_stat = False
    for abbr in sorted(ABBR_RU.keys(), key=len, reverse=True):
        if abbr == "hb" or abbr == "hm":
            continue
        if re.search(rf"(?:^|[\d\s\-<>+]){re.escape(abbr)}(?:$|[\s%.,+])", s):
            matched_stat = True
            act = gval(abbr, force_hb=force_hb)
            score += (26 if act > 0 else 14) if _match_num_cond(s, act) else -10
            break

    if not matched_stat:
        for pat, skey in [(r"mark\s*duration", "md"), (r"crit\s*power", "crp"), (r"bee\s*attack", "ba"), (r"capacity", "cap")]:
            if re.search(pat, s):
                matched_stat = True
                act = gval(skey, force_hb=force_hb)
                score += (26 if act > 0 else 14) if _match_num_cond(s, act) else -10
                break
    # Elf Cap: колонки '3.1-4', '4.1-5.5', '5.6-6.5' в таблице не имеют суффикса 'crah'
    if not matched_stat and item_key == "elfcap" and re.match(r"^[<>]?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?$", s):
        act = gval("crah", force_hb=False)
        score += (26 if act > 0 else 14) if _match_num_cond(s, act) else -10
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
        elif "convert amount" in tl:
            sb = 30 if ("ca" in base or "ca" in hb) else -10
        elif "instant red conversion" in tl:
            sb = 25 if "irc" in hb else -10
        elif "rga values" in tl:
            sb = 25 if ("rga" in base or "rp" in hb) else -12
        elif "bga values" in tl:
            sb = 25 if ("bga" in base or "bp" in hb) else -12
        elif "wga values" in tl:
            sb = 20 if ("wga" in base or "wp" in hb) else 0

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


def estimate_wax_ev(item, pot, wax_slots, unw_lo, unw_hi, stat_lo, stat_hi, turp_lo, turp_hi, missing_req=False):
    """
    Реалистичная рыночная оценка Caustic-биквипов, жёстко привязанная к себестоимости крафта
    (Replacement Cost) по цене Unwaxed из Tabby V Value List:
      - 1 Caustic Wax выживает с шансом 25% (в среднем 4 попытки → 4× Unwaxed + 4× Caustic).
      - 2 Caustic подряд: 6.25% (в среднем 16 попыток → 16× Unwaxed + 20× Caustic).
      - Покупатель НИКОГДА не заплатит дороже себестоимости крафта с нуля, а при промахе
        нужного стата (например Smiley без Honey Mark) платит рыночную долю от себестоимости
        с учётом звёзд (0–5★), оставшихся слотов под Swirled Wax и потолка предмета в таблице.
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

    # Проверяем ручной рыночный оверрайд из prices_live.json (для 1/5 Caustic)
    if caustics == 1 and used == 1:
        co = get_caustic_override(item["key"], pot)
        if co and co.get("low") is not None:
            clo = float(co["low"])
            chi = float(co.get("high", clo))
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

    if caustics == 0:
        return None

    target_lo, target_hi = _get_item_top_waxed_target(item)
    target_mid = ((target_lo + target_hi) / 2.0) if target_lo is not None else 0.0
    unw_mid = ((unw_lo + unw_hi) / 2.0) if unw_lo is not None else 0.0
    stat_mid = ((stat_lo + stat_hi) / 2.0) if stat_lo is not None else 0.0
    turp_mid = ((turp_lo + turp_hi) / 2.0) if (turp_lo is not None and turp_hi and turp_hi > 0) else 0.0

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

    # Фактор спроса: есть ли смысл крутить Swirled на этом предмете (по потолку из Tabby V)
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
        # Жёсткие рыночные потолки: никогда не дороже крафта с нуля и не выше 45% от лучшего waxed-ролла (если он не TBD)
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

    # Сценарий Б: уже выпал сильный стат/способность + ещё остались свободные слоты после Caustic (премиум сверху!)
    if stat_lo is not None and stat_mid >= 0.5:
        bonus_mult = 1.0 + (0.06 * rem * (0.6 + 0.4 * pot_frac))
        ev_lo = round(stat_lo * (1.0 + 0.03 * rem), 1 if stat_lo >= 5 else 2)
        ev_hi = round((stat_hi if stat_hi is not None else stat_lo) * bonus_mult, 1 if stat_lo >= 5 else 2)
        if CURRENT_LANG == "en":
            badge = f"🟣 {caustics}/{used} Caustic + {rem} open slots ↑"
            detail = f"Strong roll already landed with {rem} free slots left to stack more stats ({pot}★)"
        else:
            badge = f"🟣 {caustics}/{used} Caustic + {rem} своб. слот. ↑"
            detail = f"Сильный стат уже выпал, осталось {rem} свободных слотов для усиления ({pot}★)"
        return {
            "is_caustic": True,
            "caustics": caustics,
            "used": used,
            "rem": rem,
            "upgrade_pts": upgrade_pts,
            "hit_pct": min(95, 55 + rem * 10),
            "ev_lo": ev_lo,
            "ev_hi": ev_hi,
            "ev_str": fmt_signs(ev_lo, ev_hi),
            "badge": badge,
            "detail": detail,
        }
    return None


def evaluate_beequip(item, wax_mode, pot, sub_idx, row_idx, col_idx, waxes_count=None,
                     has_req_ability=True, unw_stat_idx=0, wax_slots=None):
    turp_cost = get_turp_cost()
    unw_map = item.get("unwaxed_by_pot", {})
    unw_matrix = item.get("unwaxed_matrix")
    unw_entry = None
    unw_stat_lbl = ""
    unw_stat_raw = ""

    if unw_matrix and unw_matrix.get("stats"):
        if wax_mode == "unwaxed":
            s_idx = max(0, min(unw_stat_idx, len(unw_matrix["stats"]) - 1))
            unw_stat_raw = unw_matrix["stats"][s_idx]
            unw_stat_lbl = expand_stat_readable(unw_stat_raw)
            unw_entry = unw_matrix["prices"].get((pot, s_idx))
        else:
            # В режиме waxed/partial (где селектор базового unwaxed-стата скрыт) берём минимальную базовую цену
            # для этого pot, чтобы например обычный Pinecone не брал цену godroll 15/10/AR (100-105s) как базу.
            pot_entries = [
                (v[1], v) for (p_k, _si), v in unw_matrix["prices"].items()
                if p_k == pot and v and v[1] is not None
            ]
            if pot_entries:
                pot_entries.sort(key=lambda x: x[0])
                unw_entry = pot_entries[0][1]
    if unw_entry is None:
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

    if unw_lo is not None:
        turp_lo = max(0.0, round(unw_lo - turp_cost, 2))
        turp_hi = max(0.0, round(unw_hi - turp_cost, 2))

    # ── Unwaxed (0/5) ──
    if wax_mode == "unwaxed":
        stat_suffix = f" • {unw_stat_lbl}" if unw_stat_lbl else ""
        if unw_entry and unw_entry[1] is not None:
            p_str = fmt_signs(unw_lo, unw_hi) if unw_live_note else pretty_price(unw_entry[0], unw_lo, unw_hi)
            ck = price_color_key(unw_lo, unw_hi)
            unw_sub = (
                (f"was {sheet_unw_str}" if CURRENT_LANG == "en" else f"было {sheet_unw_str}")
                if (unw_live_note and sheet_unw_str and sheet_unw_str != p_str) else ""
            )
            return {
                "stat_title": (tr("unwaxed_title") + (" • LIVE" if unw_live_note else "")),
                "stat_sub": unw_sub,
                "stat_price_str": p_str, "stat_lo": unw_lo, "stat_hi": unw_hi, "stat_color_key": ck,
                "show_turp": False, "turp_title": "", "turp_price_str": "",
                "turp_lo": None, "turp_hi": None, "turp_color_key": "MUTED", "turp_better": False,
                "wax_ev": None,
                "price_str": p_str, "lo": unw_lo, "hi": unw_hi, "color_key": ck,
                "mini_price": p_str, "trade_disp": p_str,
                "why": f"{tr('unwaxed_title')} • {pot}★{stat_suffix}",
                "extra": unw_live_note or ("Clean unwaxed beequip ready for waxing." if CURRENT_LANG == "en" else "Чистый предмет под вощение."),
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
            "extra": "Try another base stat or adjacent star rating below." if CURRENT_LANG == "en" else "Попробуйте выбрать другой базовый стат ниже или соседние звёзды.",
            "label": f"Unwaxed {pot}★",
        }

    # ── Waxed (5/5) & Partial (1–4 waxes) ──
    if CURRENT_LANG == "en":
        wax_txt = f"{waxes_count}/5 waxes" if (wax_mode == "partial" and waxes_count) else ("1–4 waxes" if wax_mode == "partial" else "5/5 waxes")
    else:
        wax_txt = f"{waxes_count}/5 восков" if (wax_mode == "partial" and waxes_count) else ("1–4 воска" if wax_mode == "partial" else "5/5 восков")
    req_rule = REQUIRED_ABILITY_RULES.get(item["key"])

    if unw_lo is not None:
        turp_formula = f"Unwaxed {pot}★ ({fmt_signs(unw_lo, unw_hi)}) − {fmt_num(turp_cost)} Turp"
        turp_price_str = fmt_signs(turp_lo, turp_hi) if turp_hi > 0 else tr("turp_unprof")
    else:
        turp_formula = ""
        turp_price_str = "—"

    stat_raw, stat_lo, stat_hi = "TBD", None, None
    readable_parts = []
    missing_req = bool(req_rule and not has_req_ability)
    waxed_live = False
    waxed_live_sub = ""
    waxed_live_note = ""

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
                for part in (expand_stat_readable(c_lbl), expand_stat_readable(r_lbl)):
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
            else:
                stat_price_str = pretty_price(stat_raw, stat_lo, stat_hi)
            if wax_mode == "partial" and stat_lo is not None and stat_lo >= 3.0:
                stat_price_str = f"{stat_price_str} ↑"
            stat_color_key = price_color_key(stat_lo, stat_hi)

    # Расчёт вероятностного EV для Caustic / частичного вощения
    wax_ev = estimate_wax_ev(
        item, pot, wax_slots, unw_lo, unw_hi, stat_lo, stat_hi, turp_lo, turp_hi, missing_req=missing_req,
    ) if wax_mode == "partial" else None

    stat_mid = ((stat_lo + stat_hi) / 2.0) if stat_lo is not None else -1.0
    turp_mid = ((turp_lo + turp_hi) / 2.0) if (turp_lo is not None and turp_hi > 0) else -1.0
    ev_mid = ((wax_ev["ev_lo"] + wax_ev["ev_hi"]) / 2.0) if wax_ev else -1.0
    turp_better = (turp_mid > 0.0) and (stat_lo is None or turp_mid > stat_mid + 0.05) and (turp_mid > ev_mid)

    turp_title = tr("turp_better", pot=pot) if turp_better else tr("turp_sub", pot=pot)
    turp_color_key = "GREEN" if turp_better else "MUTED"

    extra_parts = []
    if waxed_live_note:
        extra_parts.append(waxed_live_note)
    if turp_formula:
        extra_parts.append(turp_formula)
    if wax_mode == "partial":
        rem = (5 - waxes_count) if waxes_count else "1–4"
        extra_parts.append(
            f"Open wax slots: {rem} (overpay upside ↑)" if CURRENT_LANG == "en"
            else f"Осталось восков: {rem} (аукцион ↑)"
        )
    if missing_req:
        extra_parts.append(
            f"Enable the checkbox below if it has {req_rule[2]}." if CURRENT_LANG == "en"
            else f"Включите галочку ниже, если есть {req_rule[2]}."
        )
    extra_txt = "  •  ".join(extra_parts) if extra_parts else ("Rolled stat valuation." if CURRENT_LANG == "en" else "Оценка по статам.")

    if wax_ev and ev_mid >= max(stat_mid, turp_mid):
        best_lo, best_hi = wax_ev["ev_lo"], wax_ev["ev_hi"]
        trade_disp = wax_ev["ev_str"]
        best_color = "PURPLE"
        label = f"{pot}★ ({wax_ev['caustics']}/{wax_ev['used']} Caustic)"
        recent_price = f"{trade_disp} (Caustic)"
        mini_price = f"{_short_range(best_lo, best_hi)} (Caustic)"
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
        "stat_title": (tr("stats_title") + (" • LIVE" if waxed_live else "")),
        "stat_sub": waxed_live_sub,
        "stat_price_str": stat_price_str, "stat_lo": stat_lo, "stat_hi": stat_hi, "stat_color_key": stat_color_key,
        "show_turp": True, "turp_title": turp_title, "turp_price_str": turp_price_str,
        "turp_lo": turp_lo, "turp_hi": turp_hi, "turp_color_key": turp_color_key, "turp_better": turp_better,
        "wax_ev": wax_ev,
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
Function CountWaxesBox($bmp, $wx1, $wy1, $wx2, $wy2) {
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

    # Разбиваем слипшиеся слоты
    $slots = New-Object System.Collections.Generic.List[object]
    foreach ($sp in $spans) {
        $s1 = [int]$sp[0]; $s2 = [int]$sp[1]; $sw = $s2 - $s1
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
            if (($avgH -ge 54.5) -or ($avgS -ge 0.40 -and $avgH -ge 51.5)) {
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
    if ($mx -gt 52) {
        $sc = 52.0 / [double]$mx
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
    $rgba = New-Object byte[] ($nw * $nh * 4)
    $oi = 0
    for ($y = 0; $y -lt $nh; $y++) {
        $ro = $y * $stride
        for ($x = 0; $x -lt $nw; $x++) {
            $ii = $ro + $x * 4
            $rgba[$oi] = $raw[$ii + 2]
            $rgba[$oi + 1] = $raw[$ii + 1]
            $rgba[$oi + 2] = $raw[$ii]
            $rgba[$oi + 3] = 255
            $oi += 4
        }
    }
    Write-Output ("__THUMB__:" + $tag + "|" + $nw + "|" + $nh + "|" + [Convert]::ToBase64String($rgba))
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
    $waxBox = $null
    foreach ($line in $res.Lines) {
        $lx1 = 99999; $ly1 = 99999; $lx2 = 0; $ly2 = 0
        foreach ($wd in $line.Words) {
            $r = $wd.BoundingRect
            if ($r.X -lt $lx1) { $lx1 = $r.X }
            if ($r.Y -lt $ly1) { $ly1 = $r.Y }
            if (($r.X + $r.Width) -gt $lx2) { $lx2 = $r.X + $r.Width }
            if (($r.Y + $r.Height) -gt $ly2) { $ly2 = $r.Y + $r.Height }
            if ($wd.Text -match "Potent|P[do]t[ae]n|Pdnt|Poten") { $potRect = $r }
        }
        if ($line.Text -match "Waxes\s*Used") { $waxBox = @([int]($lx1 / $sc), [int]($ly1 / $sc), [int]($lx2 / $sc), [int]($ly2 / $sc)) }
        $isY = LineHasYellow $bmp ([int]($lx1 / $sc)) ([int]($ly1 / $sc)) ([int]($lx2 / $sc)) ([int]($ly2 / $sc))
        if ($isY) { Write-Output ("__HB__" + $line.Text) } else { Write-Output $line.Text }
    }
    $ic = DetectIconColor $bmp
    if ($ic -ne "") { Write-Output ("__ICON__:" + $ic) }
    EmitThumb $bmp "full" 0 0 $bmp.Width $bmp.Height
    if ($bmp.Width -ge 55 -and $bmp.Height -ge 75) {
        if ($null -ne $potRect) {
            $potYOrig = [int]($potRect.Y / $sc)
            if ($potYOrig -ge 28) {
                $apY1 = [int]($bmp.Height * 0.02)
                $apY2 = [Math]::Min($bmp.Height, [Math]::Max($apY1 + 16, $potYOrig - 2))
                EmitThumb $bmp "above_pot" ([int]($bmp.Width * 0.12)) $apY1 ([int]($bmp.Width * 0.88)) $apY2
                EmitThumb $bmp "above_pot_in" ([int]($bmp.Width * 0.24)) ([Math]::Min($apY2 - 12, [int]($bmp.Height * 0.05))) ([int]($bmp.Width * 0.76)) ([Math]::Max($apY1 + 14, $apY2 - 5))
            }
        }
        EmitThumb $bmp "top_center" ([int]($bmp.Width * 0.16)) ([int]($bmp.Height * 0.02)) ([int]($bmp.Width * 0.84)) ([int]($bmp.Height * 0.33))
        EmitThumb $bmp "top_center_in" ([int]($bmp.Width * 0.25)) ([int]($bmp.Height * 0.05)) ([int]($bmp.Width * 0.75)) ([int]($bmp.Height * 0.31))
        EmitThumb $bmp "top_left" ([int]($bmp.Width * 0.03)) ([int]($bmp.Height * 0.08)) ([int]($bmp.Width * 0.46)) ([int]($bmp.Height * 0.34))
        EmitThumb $bmp "top" ([int]($bmp.Width * 0.06)) ([int]($bmp.Height * 0.02)) ([int]($bmp.Width * 0.94)) ([int]($bmp.Height * 0.42))
        EmitThumb $bmp "mid" ([int]($bmp.Width * 0.04)) ([int]($bmp.Height * 0.18)) ([int]($bmp.Width * 0.96)) ([int]($bmp.Height * 0.82))
    }
    if ($null -ne $waxBox) {
        $wtStr = CountWaxesBox $bmp $waxBox[0] $waxBox[1] $waxBox[2] $waxBox[3]
        if ($wtStr -ne "") {
            $wtArr = $wtStr.Split(",")
            Write-Output ("__WAXES__:" + $wtArr.Count)
            Write-Output ("__WAX_TYPES__:" + $wtStr)
        } else {
            Write-Output "__WAXES__:0"
        }
    }
    if ($null -ne $potRect) {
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
    # Проход 2 (шапка: белый заголовок с обводкой), Проход 3 (жёлтая маска [Hive Bonus]) и Проход 4 (зелёная маска)
    # Если на мелкой карточке в жёлтой/зелёной маске попалась строка стата без цифры — мгновенный резкий до-проход (_hi)!
    foreach ($cm in @(@("header", "__HPASS__:"), @("yellow", "__YPASS__:"), @("green", "__GPASS__:"))) {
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
            timeout=18, creationflags=0x08000000, startupinfo=startup,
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


# ───────────── Оверлей выделения области мышкой (Рамка) ─────────────
class SnipOverlay:
    def __init__(self, root, theme, on_done):
        self.root = root
        self.theme = theme
        self.on_done = on_done
        self.start_x = self.start_y = 0
        self.rect_id = None
        self.size_id = None

        self.vx, self.vy, self.vw, self.vh = get_virtual_screen_rect()
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.geometry(f"{self.vw}x{self.vh}+{self.vx}+{self.vy}")
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.28)
        self.win.configure(bg="#05070a", cursor="crosshair")

        self.canvas = tk.Canvas(self.win, bg="#05070a", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)

        sw = root.winfo_screenwidth()
        self.canvas.create_text(
            sw // 2 - self.vx, 48 - self.vy,
            text=(
                "Drag around a card in Roblox or Discord  •  Esc / Right-click to cancel"
                if CURRENT_LANG == "en"
                else "Обведите мышкой карточку в Roblox или Discord  •  Esc / правый клик — отмена"
            ),
            fill=theme["GOLD"], font=(FONT, 13, "bold"),
        )

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._cancel)
        self.win.bind("<Escape>", self._cancel)
        self.win.focus_force()

    def _on_press(self, event):
        self.start_x, self.start_y = event.x_root, event.y_root
        cx, cy = event.x, event.y
        self.rect_id = self.canvas.create_rectangle(
            cx, cy, cx, cy, outline=self.theme["PRIMARY"], width=2, fill=self.theme["PRIMARY"], stipple="gray12"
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
        x1, y1 = min(self.start_x, event.x_root), min(self.start_y, event.y_root)
        x2, y2 = max(self.start_x, event.x_root), max(self.start_y, event.y_root)
        self.win.withdraw()
        self.win.update_idletasks()
        self.win.destroy()
        w, h = x2 - x1, y2 - y1
        self.on_done((x1, y1, w, h) if (w >= 25 and h >= 25) else None)

    def _cancel(self, _event=None):
        self.win.destroy()
        self.on_done(None)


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
        self.win.destroy()
        self.on_save(self.snip, self.scan)


# ───────────── Центр обновлений (GitHub + резерв Google Диск + откат) ─────────────
class UpdateDialog:
    def __init__(self, app):
        self.app = app
        T = app.T
        self.win = tk.Toplevel(app.root)
        en = (CURRENT_LANG == "en")
        self.win.title(f"{tr('upd_center')} — BSS Value Inspector v{APP_VERSION}")
        self.win.configure(bg=T["BG"])
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        self.win.transient(app.root)

        w, h = 440, 365
        x = app.root.winfo_rootx() + max(15, (app.root.winfo_width() - w) // 2)
        y = app.root.winfo_rooty() + max(15, (app.root.winfo_height() - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

        wrap = tk.Frame(self.win, bg=T["BG"], padx=14, pady=12)
        wrap.pack(fill="both", expand=True)

        tk.Label(
            wrap, text=tr("upd_center"), bg=T["BG"], fg=T["TEXT"],
            font=(FONT, 12, "bold"), anchor="w",
        ).pack(fill="x")

        cfg = app.update_cfg
        repo_lbl = cfg.get("github_repo") or ("not configured" if en else "не подключён")
        drive_lbl = ("connected" if en else "подключён") if cfg.get("fallback_link") else ("not set" if en else "не задан")
        mode_lbl = (f".exe (launcher v{LAUNCHER_VERSION})" if en else f".exe (лаунчер v{LAUNCHER_VERSION})") if IS_FROZEN else "Python (.pyw)"

        info_card = tk.Frame(wrap, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"], padx=10, pady=8)
        info_card.pack(fill="x", pady=(8, 8))
        for k, val in [
            (tr("upd_cur_ver"), f"v{APP_VERSION}  •  {mode_lbl}"),
            (tr("upd_gh"), repo_lbl),
            (tr("upd_gd"), drive_lbl),
        ]:
            row = tk.Frame(info_card, bg=T["PANEL"])
            row.pack(fill="x", pady=1)
            tk.Label(row, text=k, bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), anchor="w").pack(side="left")
            tk.Label(row, text=val, bg=T["PANEL"], fg=T["TEXT"], font=(FONT, 8), anchor="e").pack(side="right")

        self.state_var = tk.StringVar(value="")
        tk.Label(
            wrap, textvariable=self.state_var, bg=T["BG"], fg=T["PRIMARY"],
            font=(FONT, 9, "bold"), anchor="w", wraplength=410, justify="left",
        ).pack(fill="x", pady=(2, 4))

        notes_frame = tk.Frame(wrap, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        notes_frame.pack(fill="both", expand=True, pady=(0, 10))
        self.notes_txt = tk.Text(
            notes_frame, bg=T["PANEL"], fg=T["TEXT"], font=(FONT, 8),
            relief="flat", bd=0, wrap="word", padx=8, pady=6, height=6,
        )
        self.notes_txt.pack(fill="both", expand=True)

        row1 = tk.Frame(wrap, bg=T["BG"])
        row1.pack(fill="x", pady=(0, 6))
        self.btn_check = tk.Button(
            row1, text=tr("upd_check_btn"), command=self._on_check,
            bg=T["PRIMARY"], fg=T["BG"], font=(FONT, 9, "bold"),
            relief="flat", bd=0, padx=11, pady=5, cursor="hand2",
        )
        self.btn_check.pack(side="left")

        self.btn_apply = tk.Button(
            row1, text=tr("upd_apply_btn"), command=self._on_apply,
            bg=T["GREEN"], fg=T["BG"], font=(FONT, 9, "bold"),
            relief="flat", bd=0, padx=11, pady=5, cursor="hand2",
        )
        self.btn_apply.pack(side="left", padx=(6, 0))

        tk.Button(
            row1, text=tr("upd_close"), command=self.win.destroy,
            bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 9),
            relief="flat", bd=0, padx=10, pady=5, cursor="hand2",
        ).pack(side="right")

        row2 = tk.Frame(wrap, bg=T["BG"])
        row2.pack(fill="x")
        if can_rollback_core():
            bver = get_backup_version()
            rb_lbl = tr("upd_rollback", v=bver) if bver else tr("upd_rollback_b")
            tk.Button(
                row2, text=rb_lbl, command=self._on_rollback,
                bg=T["PANEL_ALT"], fg=T["GOLD"], font=(FONT, 8, "bold"),
                relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
            ).pack(side="left")

        if cfg.get("github_repo"):
            tk.Button(
                row2, text=tr("upd_open_gh"),
                command=lambda: webbrowser.open(f"https://github.com/{cfg['github_repo']}/releases"),
                bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 8),
                relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
            ).pack(side="right")
        if os.path.isfile(CRASH_LOG_PATH):
            tk.Button(
                row2, text=tr("upd_crash_log"),
                command=lambda: os.startfile(CRASH_LOG_PATH),
                bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 8),
                relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
            ).pack(side="right", padx=(0, 6))

        self.refresh_view()

    def _set_notes(self, text):
        self.notes_txt.configure(state="normal")
        self.notes_txt.delete("1.0", "end")
        self.notes_txt.insert("1.0", text)
        self.notes_txt.configure(state="disabled")

    def refresh_view(self, result=None):
        info = result or self.app.pending_update_info
        if info and info.get("kind") in ("core", "exe", "exe_manual"):
            kind = info["kind"]
            ver = info.get("version") or "?"
            src = info.get("source") or ""
            sha_tag = " • SHA-256 ✓" if info.get("sha256_verified") else ""
            if kind == "exe":
                self.state_var.set(f"Готово обновление .exe v{ver} ({src}{sha_tag})")
                self.btn_apply.configure(state="normal", text="Обновить .exe")
            elif kind == "exe_manual":
                self.state_var.set(f"Доступен новый .exe v{ver} ({src}) — папка защищена от записи")
                self.btn_apply.configure(state="normal", text="Открыть релиз")
            else:
                self.state_var.set(f"Готово обновление кода v{ver} ({src}{sha_tag})")
                self.btn_apply.configure(state="normal", text="Перезапустить и обновить")
            notes = info.get("changelog") or []
            body = "\n".join(f"• {ln}" for ln in notes) if notes else "Описание изменений не указано."
            self._set_notes(body)
        elif info and info.get("kind") == "up_to_date":
            src = info.get("source") or ""
            self.state_var.set(f"Установлена актуальная версия v{APP_VERSION} ({src})")
            self.btn_apply.configure(state="disabled", text="Обновлений нет")
            notes = info.get("changelog") or []
            body = (
                "Последние изменения:\n" + "\n".join(f"• {ln}" for ln in notes)
                if notes else "Новых обновлений пока нет. Приложение проверяет GitHub и резерв Google Диска автоматически раз в 2 часа."
            )
            self._set_notes(body)
        elif info and info.get("kind") == "error":
            self.state_var.set(f"Не удалось проверить обновления: {info.get('source', 'нет сети')}")
            self.btn_apply.configure(state="disabled", text="Нет связи")
            self._set_notes("Проверьте подключение к интернету или настройки в update_config.json.")
        else:
            self.state_var.set("Нажмите «Проверить сейчас» для ручной проверки обновлений.")
            self.btn_apply.configure(state="disabled", text="Обновлений нет")
            self._set_notes(
                "Автообновление работает через GitHub (manifest.json + SHA-256) с автоматическим резервом на Google Диск.\n"
                "• Обычные обновления кода применяются мгновенно без пересборки .exe.\n"
                "• При выходе новой версии лаунчера .exe обновится сам."
            )

    def _on_check(self):
        self.btn_check.configure(state="disabled", text="Проверяю…")
        self.state_var.set("Подключаюсь к GitHub / резервному каналу…")
        self.app._start_app_update_check(manual=True)

    def on_manual_result(self, res):
        if not self.win.winfo_exists():
            return
        self.btn_check.configure(state="normal", text="Проверить сейчас")
        self.refresh_view(res)

    def _on_apply(self):
        info = self.app.pending_update_info
        if not info:
            return
        if info.get("kind") == "exe_manual":
            url = info.get("release_url")
            if url:
                webbrowser.open(url)
            return
        self.win.destroy()
        self.app._restart_now_for_update()

    def _on_rollback(self):
        if not messagebox.askyesno(
            "Откат версии",
            "Вернуться на предыдущую рабочую версию и перезапустить программу?",
            parent=self.win,
        ):
            return
        try:
            if perform_core_rollback():
                self.win.destroy()
                restart_current_process()
                try:
                    self.app.root.destroy()
                except Exception:
                    pass
                os._exit(0)
        except Exception as err:
            messagebox.showerror("Ошибка отката", str(err), parent=self.win)


# ───────────── Главное приложение ─────────────
class BSSValueInspectorApp:
    def __init__(self, root):
        global CURRENT_LANG
        self.root = root
        self.settings = load_settings()
        CURRENT_LANG = "ru" if self.settings.get("lang") == "ru" else "en"
        self.theme_idx = int(self.settings.get("theme_idx", 0)) % len(THEMES)
        self.T = THEMES[self.theme_idx]
        self.db = ValueDatabase()
        load_live_market_cache()
        self.icon_matcher = IconMatcher()
        self.ev_queue = queue.Queue()

        self.rapid_ocr = None
        self.rapid_init_done = False
        self.ocr_busy = False
        self.snip_active = False
        self.refresh_busy = False
        self._refresh_lock = threading.Lock()
        self._shift_refresh = False
        self.update_meta = {}
        self.local_sheet_sig = ""
        self.pending_update_ver = None
        self.pending_update_info = None
        self.update_dialog = None
        self.update_dismissed = False
        self.update_countdown = 0
        self.update_timer_id = None
        self.update_check_busy = False
        self.update_cfg = resolve_update_config()
        self.effective_update_link = self.update_cfg.get("fallback_link", "")
        self.ocr_mode_name = "Быстрый OCR" if RAPID_OCR_LIBS else "Windows OCR"

        self.hover_enabled = tk.BooleanVar(value=False)
        self.hover_event = threading.Event()
        self.topmost_var = tk.BooleanVar(value=True)
        self.req_ab_var = tk.BooleanVar(value=False)

        self.active_view = "values"
        self.prev_view = "values"
        self.compact_geo = "495x695"
        self.classic_geo = "960x620"
        self.table_visible = False

        self.current_item = None
        self.current_log_meta = None
        self.current_eval = None
        self.last_ocr_bq_info = None
        self.inferred_candidates = []

        self.bq_wax_mode = "waxed"
        self.bq_waxes_num = 5
        self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
        self.bq_pot = 3
        self.bq_sub_idx = 0
        self.bq_row_idx = 0
        self.bq_col_idx = 0
        self.bq_unw_stat_idx = 0
        self._suppress_cb = False
        self.ocr_mode_name = "Fast OCR" if RAPID_OCR_LIBS else "Windows OCR"

        self.classic_entries = {}
        self.classic_history = []
        self.trade_give = []
        self.trade_get = []
        self.recent_map = {}

        self._hk_thread_id = None
        self._hk_ok_labels = []

        self._configure_root()
        self._build_ui()
        self._load_initial_db()

        self._init_log_positions()
        threading.Thread(target=self._log_watcher, daemon=True).start()
        self._start_hotkey_thread()
        threading.Thread(target=self._hover_worker, daemon=True).start()

        self.root.bind("<Control-v>", self._on_ctrl_v)
        self.root.bind("<Control-V>", self._on_ctrl_v)
        # Сообщаем лаунчеру, что текущая версия успешно запустилась (для защиты от откатов)
        globals()["BSS_APP_STARTED"] = True
        meta_patch = {}
        if self.update_cfg.get("github_repo") and self.update_meta.get("github_repo") != self.update_cfg["github_repo"]:
            meta_patch["github_repo"] = self.update_cfg["github_repo"]
            meta_patch["github_branch"] = self.update_cfg["github_branch"]
        if self.effective_update_link and self.update_meta.get("update_link") != self.effective_update_link:
            meta_patch["update_link"] = self.effective_update_link
        if self.update_cfg.get("manifest_url") and self.update_meta.get("manifest_url") != self.update_cfg["manifest_url"]:
            meta_patch["manifest_url"] = self.update_cfg["manifest_url"]
        if meta_patch:
            self.update_meta.update(meta_patch)
            patch_update_meta(meta_patch)
        self.root.after(150, self._poll_events)
        if self.update_cfg.get("github_repo"):
            self.root.after(1800, self._start_live_prices_sync)
        if LAUNCHER_ACTIVE and (self.update_cfg.get("github_repo") or self.update_cfg.get("manifest_url") or self.effective_update_link):
            self.root.after(3500, self._start_app_update_check)

    def _configure_root(self):
        self.root.title(f"BSS Value Inspector v{APP_VERSION}")
        self.root.geometry(self.compact_geo)
        self.root.minsize(435, 520)
        self.root.attributes("-topmost", True)
        self._apply_ttk_style()

    def _apply_ttk_style(self):
        T = self.T
        self.root.configure(bg=T["BG"])
        style = ttk.Style()
        style.theme_use("clam")

        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure(
            "Treeview", background=T["ROW_A"], fieldbackground=T["ROW_A"],
            foreground=T["TEXT"], rowheight=25, borderwidth=0, relief="flat", font=(FONT, 9),
        )
        style.configure(
            "Treeview.Heading", background=T["PANEL_ALT"], foreground=T["MUTED"],
            relief="flat", borderwidth=0, font=(FONT, 8, "bold"), padding=(6, 5),
        )
        style.map("Treeview", background=[("selected", T["SELECT"])], foreground=[("selected", T["PRIMARY"])])
        style.map("Treeview.Heading", background=[("active", T["SELECT"])])

        style.configure(
            "TCombobox",
            fieldbackground=T["PANEL_ALT"], background=T["SELECT"],
            foreground=T["TEXT"], arrowcolor=T["PRIMARY"],
            bordercolor=T["BORDER"], lightcolor=T["PANEL_ALT"], darkcolor=T["PANEL_ALT"],
            selectbackground=T["PANEL_ALT"], selectforeground=T["TEXT"],
            padding=(6, 4), relief="flat",
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", T["PANEL_ALT"]), ("focus", T["PANEL_ALT"])],
            foreground=[("readonly", T["TEXT"])],
            bordercolor=[("focus", T["PRIMARY"])],
            selectbackground=[("readonly", T["PANEL_ALT"])],
            selectforeground=[("readonly", T["TEXT"])],
        )

        for orient in ("Vertical", "Horizontal"):
            style.configure(
                f"{orient}.TScrollbar", background=T["SELECT"], troughcolor=T["PANEL"],
                bordercolor=T["PANEL"], lightcolor=T["SELECT"], darkcolor=T["SELECT"],
                arrowcolor=T["MUTED"], relief="flat",
            )

    def _btn(self, parent, text, cmd, accent=None, padx=9, pady=4, font_size=9, bold=False):
        T = self.T
        if accent == "primary":
            bg, fg, abg = T["PRIMARY"], T["BG"], T["PRIMARY_H"]
            bold = True
        elif accent == "gold":
            bg, fg, abg = T["GOLD"], T["BG"], T["GOLD_H"]
            bold = True
        elif accent == "ghost":
            bg, fg, abg = T["PANEL_ALT"], T["MUTED"], T["SELECT"]
        else:
            bg, fg, abg = T["SELECT"], T["TEXT"], T["BTN_H"]
        return tk.Button(
            parent, text=text, command=cmd, relief="flat", bd=0, cursor="hand2",
            font=(FONT, font_size, "bold" if bold else "normal"),
            padx=padx, pady=pady, bg=bg, fg=fg,
            activebackground=abg, activeforeground=fg,
        )

    def _build_ui(self):
        T = self.T
        snip_lbl = self.settings["snip_hotkey"]["label"]
        scan_lbl = self.settings["scan_hotkey"]["label"]

        # 1. Status bar
        self.status_bar = tk.Frame(self.root, bg=T["PANEL_ALT"])
        self.status_bar.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="Loading values…" if CURRENT_LANG == "en" else "Загрузка базы цен…")
        tk.Label(
            self.status_bar, textvariable=self.status_var, bg=T["PANEL_ALT"], fg=T["MUTED"],
            font=(FONT, 8), anchor="w", padx=10, pady=4,
        ).pack(side="left", fill="x", expand=True)
        self.btn_ver_badge = tk.Button(
            self.status_bar, text=f"v{APP_VERSION}", command=self.open_update_dialog,
            bg=T["PANEL_ALT"], fg=T["MUTED"], activebackground=T["SELECT"], activeforeground=T["PRIMARY"],
            font=(FONT, 8, "bold"), relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
        )
        self.btn_ver_badge.pack(side="right", padx=(0, 4))
        self._refresh_ver_badge()

        # 2. Top bar
        self.top_bar = tk.Frame(self.root, bg=T["BG"])
        self.top_bar.pack(side="top", fill="x", padx=10, pady=(10, 5))

        self.btn_snip = self._btn(
            self.top_bar, tr("snip", hk=snip_lbl), self.start_snip_scan,
            accent="primary", padx=9, pady=5, font_size=8,
        )
        self.btn_snip.pack(side="left", padx=(0, 4))

        self.btn_scan = self._btn(
            self.top_bar, tr("scan", hk=scan_lbl), lambda: self.trigger_scan("Scan"),
            accent="gold", padx=8, pady=5, font_size=8,
        )
        self.btn_scan.pack(side="left", padx=(0, 5))

        self.search_box = tk.Frame(self.top_bar, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        self.search_box.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            self.search_box, textvariable=self.search_var, bg=T["PANEL"], fg=T["TEXT"],
            insertbackground=T["PRIMARY"], relief="flat", bd=0, font=(FONT, 9),
        )
        self.search_entry.pack(fill="x", padx=6, pady=5)
        self.search_entry.bind("<KeyRelease>", self._on_search_change)
        self.search_entry.bind("<Return>", self._on_search_enter)
        self.search_entry.bind("<Down>", self._focus_suggest)
        self._set_search_placeholder()
        self.search_entry.bind("<FocusIn>", self._clear_search_placeholder)
        self.search_entry.bind("<FocusOut>", self._restore_search_placeholder)

        self.btn_settings = self._btn(self.top_bar, "⚙", self._open_settings_menu, accent="ghost", padx=7, pady=5, font_size=9)
        self.btn_settings.pack(side="right", padx=(2, 0))
        self.btn_refresh = self._btn(self.top_bar, "↻", self._on_refresh_click, accent="ghost", padx=6, pady=5, font_size=9)
        self.btn_refresh.bind("<Button-1>", self._capture_refresh_shift)
        self.btn_refresh.pack(side="right", padx=(2, 0))
        if self.refresh_busy:
            self.btn_refresh.configure(state="disabled")

        # 3. Navigation bar
        self.nav_bar = tk.Frame(self.root, bg=T["BG"])
        self.nav_bar.pack(side="top", fill="x", padx=10, pady=(0, 7))

        self.nav_btns = {}
        for vid, lbl in [
            ("values", tr("tab_values")),
            ("trade", tr("tab_trade")),
            ("classic", tr("tab_classic")),
        ]:
            b = self._btn(self.nav_bar, lbl, lambda v=vid: self.switch_view(v), padx=9, pady=3, font_size=8)
            b.pack(side="left", padx=(0, 4))
            self.nav_btns[vid] = b

        self._btn(self.nav_bar, tr("mini"), self.toggle_mini_mode, accent="ghost", padx=8, pady=3, font_size=8).pack(side="right")

        tk.Checkbutton(
            self.nav_bar, text=tr("on_top"), variable=self.topmost_var, command=self._toggle_topmost,
            bg=T["BG"], fg=T["MUTED"], selectcolor=T["PANEL_ALT"], activebackground=T["BG"],
            activeforeground=T["PRIMARY"], font=(FONT, 8), bd=0, highlightthickness=0, cursor="hand2",
        ).pack(side="right", padx=(0, 4))

        tk.Checkbutton(
            self.nav_bar, text=tr("hover"), variable=self.hover_enabled, command=self._toggle_hover,
            bg=T["BG"], fg=T["MUTED"], selectcolor=T["PANEL_ALT"], activebackground=T["BG"],
            activeforeground=T["PRIMARY"], font=(FONT, 8), bd=0, highlightthickness=0, cursor="hand2",
        ).pack(side="right", padx=(0, 4))

        # 3.5. Auto-update bar
        self.update_bar = tk.Frame(
            self.root, bg=T["EXPLAIN_BG"], highlightthickness=1, highlightbackground=T["GREEN"],
        )
        self.update_msg_var = tk.StringVar(value="")
        tk.Label(
            self.update_bar, textvariable=self.update_msg_var,
            bg=T["EXPLAIN_BG"], fg=T["TEXT"], font=(FONT, 8, "bold"), anchor="w", padx=8, pady=5,
        ).pack(side="left", fill="x", expand=True)
        self.btn_upd_later = tk.Button(
            self.update_bar, text=tr("upd_later"), command=self._defer_update_restart,
            relief="flat", bd=0, cursor="hand2", font=(FONT, 8, "bold"),
            padx=8, pady=3, bg=T["PANEL_ALT"], fg=T["MUTED"],
            activebackground=T["SELECT"], activeforeground=T["TEXT"],
        )
        self.btn_upd_later.pack(side="right", padx=(4, 6), pady=4)
        self.btn_upd_info = tk.Button(
            self.update_bar, text=tr("upd_details"), command=self._open_update_details_from_bar,
            relief="flat", bd=0, cursor="hand2", font=(FONT, 8, "bold"),
            padx=8, pady=3, bg=T["SELECT"], fg=T["TEXT"],
            activebackground=T["BTN_H"], activeforeground=T["TEXT"],
        )
        self.btn_upd_info.pack(side="right", padx=(4, 0), pady=4)
        self.btn_do_update = tk.Button(
            self.update_bar, text=tr("upd_now"), command=self._restart_now_for_update,
            relief="flat", bd=0, cursor="hand2", font=(FONT, 8, "bold"),
            padx=8, pady=3, bg=T["GREEN"], fg=T["BG"],
            activebackground=T["PRIMARY"], activeforeground=T["BG"],
        )
        self.btn_do_update.pack(side="right", padx=(4, 0), pady=4)

        # 4. Тело приложения
        self.body = tk.Frame(self.root, bg=T["BG"])
        self.body.pack(side="top", fill="both", expand=True)

        self.view_values = tk.Frame(self.body, bg=T["BG"])
        self.view_classic = tk.Frame(self.body, bg=T["BG"])
        self.view_trade = tk.Frame(self.body, bg=T["BG"])

        self._build_values_view()
        self._build_classic_view()
        self._build_trade_view()
        self._build_mini_view()

        self.suggest_list = tk.Listbox(
            self.root, bg=T["PANEL_ALT"], fg=T["TEXT"], selectbackground=T["SELECT"],
            selectforeground=T["PRIMARY"], relief="flat", bd=0, highlightthickness=1,
            highlightbackground=T["PRIMARY"], font=(FONT, 9), height=7,
        )
        self.suggest_list.bind("<<ListboxSelect>>", self._on_suggest_click)
        self.suggest_list.bind("<Return>", self._on_suggest_click)
        self.suggest_items = []

        self.switch_view("values")

    def _set_search_placeholder(self):
        self._has_placeholder = True
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, tr("search_ph"))
        self.search_entry.configure(fg=self.T["MUTED"])

    def _clear_search_placeholder(self, _e=None):
        if getattr(self, "_has_placeholder", False):
            self._has_placeholder = False
            self.search_entry.delete(0, "end")
            self.search_entry.configure(fg=self.T["TEXT"])

    def _restore_search_placeholder(self, _e=None):
        if not self.search_entry.get().strip():
            self._set_search_placeholder()

    # ───────────── ЭКРАН 1: ЧИСТЫЙ КОМПАКТНЫЙ ЦЕННИК ─────────────
    def _build_values_view(self):
        T = self.T
        v = self.view_values

        # Панель быстрого выбора кандидата (появляется ТОЛЬКО когда карточка в Discord была без названия и есть 2+ похожих биквипа)
        self.cand_bar = tk.Frame(v, bg=T["EXPLAIN_BG"], highlightthickness=1, highlightbackground=T["PRIMARY"])
        self.cand_inner = tk.Frame(self.cand_bar, bg=T["EXPLAIN_BG"])
        self.cand_inner.pack(fill="x", padx=8, pady=5)

        # ГЛАВНАЯ КАРТОЧКА ЦЕНЫ
        self.main_card = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        self.main_card.pack(fill="x", padx=10, pady=(0, 8))

        top_r = tk.Frame(self.main_card, bg=T["PANEL"])
        top_r.pack(fill="x", padx=14, pady=(10, 0))
        snip_lbl = self.settings["snip_hotkey"]["label"]
        self.c_cat = tk.StringVar(value=tr("hero_hint", hk=snip_lbl))
        tk.Label(top_r, textvariable=self.c_cat, bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold")).pack(side="left")
        self.c_badges = tk.StringVar(value="")
        tk.Label(top_r, textvariable=self.c_badges, bg=T["PANEL"], fg=T["GOLD"], font=(FONT, 8, "bold")).pack(side="right")

        self.c_name = tk.StringVar(value=tr("ready"))
        tk.Label(self.main_card, textvariable=self.c_name, bg=T["PANEL"], fg=T["TEXT"],
                 font=(FONT, 16, "bold"), anchor="w").pack(fill="x", padx=14, pady=(2, 0))

        self.pr_row = tk.Frame(self.main_card, bg=T["PANEL"])
        self.pr_row.pack(fill="x", padx=14, pady=(4, 6))

        # Left block: primary value (Stats / Unwaxed / Live Market)
        self.stat_price_box = tk.Frame(self.pr_row, bg=T["PANEL"])
        self.stat_price_box.pack(side="left", fill="x", expand=True)
        self.c_stat_title = tk.StringVar(value="")
        self.c_stat_title_lbl = tk.Label(
            self.stat_price_box, textvariable=self.c_stat_title,
            bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 7, "bold"), anchor="w",
        )
        self.c_price = tk.StringVar(value="—")
        self.c_price_lbl = tk.Label(
            self.stat_price_box, textvariable=self.c_price,
            bg=T["PANEL"], fg=T["GOLD"], font=(FONT, 22, "bold"), anchor="w",
        )
        self.c_price_lbl.pack(fill="x")

        # Right block (waxed beequips): Turpentine valuation
        self.turp_box = tk.Frame(
            self.pr_row, bg=T["PANEL_ALT"], highlightthickness=1, highlightbackground=T["BORDER"],
        )
        self.c_turp_title = tk.StringVar(value="")
        self.c_turp_title_lbl = tk.Label(
            self.turp_box, textvariable=self.c_turp_title,
            bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 7, "bold"), anchor="w",
        )
        self.c_turp_title_lbl.pack(fill="x", padx=9, pady=(4, 0))
        self.c_turp_price = tk.StringVar(value="—")
        self.c_turp_price_lbl = tk.Label(
            self.turp_box, textvariable=self.c_turp_price,
            bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 14, "bold"), anchor="w",
        )
        self.c_turp_price_lbl.pack(fill="x", padx=9, pady=(0, 4))

        # Demand / Trend (for non-beequips)
        self.c_demand = tk.StringVar(value="")
        self.c_demand_lbl = tk.Label(self.pr_row, textvariable=self.c_demand, bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 9, "bold"))
        self.c_demand_lbl.pack(side="right", pady=(9, 0))

        # Caustic / Partial Wax Probability EV callout (auto-shown when Caustic Wax + open slots)
        self.ev_box = tk.Frame(
            self.main_card, bg=T["EXPLAIN_BG"], highlightthickness=1, highlightbackground=T["PURPLE"],
        )
        ev_top = tk.Frame(self.ev_box, bg=T["EXPLAIN_BG"])
        ev_top.pack(fill="x", padx=10, pady=(5, 1))
        self.c_ev_badge = tk.StringVar(value="")
        tk.Label(ev_top, textvariable=self.c_ev_badge, bg=T["EXPLAIN_BG"], fg=T["PURPLE"], font=(FONT, 8, "bold"), anchor="w").pack(side="left")
        self.c_ev_price = tk.StringVar(value="")
        tk.Label(ev_top, textvariable=self.c_ev_price, bg=T["EXPLAIN_BG"], fg=T["PURPLE"], font=(FONT, 11, "bold"), anchor="e").pack(side="right")
        self.c_ev_detail = tk.StringVar(value="")
        tk.Label(
            self.ev_box, textvariable=self.c_ev_detail, bg=T["EXPLAIN_BG"], fg=T["TEXT"],
            font=(FONT, 8), anchor="w", justify="left", wraplength=430,
        ).pack(fill="x", padx=10, pady=(0, 5))

        self.why_box = tk.Frame(self.main_card, bg=T["EXPLAIN_BG"], highlightthickness=1, highlightbackground=T["BORDER"])
        self.why_box.pack(fill="x", padx=14, pady=(0, 9))
        tk.Label(self.why_box, text=tr("why_hdr"), bg=T["EXPLAIN_BG"], fg=T["PRIMARY"],
                 font=(FONT, 7, "bold"), anchor="w").pack(fill="x", padx=10, pady=(6, 1))
        self.c_why = tk.StringVar(value=tr("why_init", hk=snip_lbl))
        self.c_why_lbl = tk.Label(self.why_box, textvariable=self.c_why, bg=T["EXPLAIN_BG"], fg=T["TEXT"],
                                  font=(FONT, 9, "bold"), anchor="w", justify="left", wraplength=435)
        self.c_why_lbl.pack(fill="x", padx=10)
        self.c_extra = tk.StringVar(value=tr("extra_init"))
        tk.Label(self.why_box, textvariable=self.c_extra, bg=T["EXPLAIN_BG"], fg=T["MUTED"],
                 font=(FONT, 8), anchor="w", justify="left", wraplength=435).pack(fill="x", padx=10, pady=(2, 7))

        act = tk.Frame(self.main_card, bg=T["PANEL"])
        act.pack(fill="x", padx=14, pady=(0, 10))
        self._btn(act, tr("btn_give"), lambda: self.add_current_to_trade("give"), padx=9, pady=4, font_size=8).pack(side="left", padx=(0, 4))
        self._btn(act, tr("btn_get"), lambda: self.add_current_to_trade("get"), accent="gold", padx=9, pady=4, font_size=8).pack(side="left", padx=(0, 4))
        self._btn(act, tr("btn_copy"), self.copy_current_for_discord, accent="ghost", padx=8, pady=4, font_size=8).pack(side="left", padx=(0, 4))
        self.btn_toggle_tbl = self._btn(act, tr("btn_tbl_show"), self.toggle_raw_table, accent="ghost", padx=9, pady=4, font_size=8)
        self.btn_toggle_tbl.pack(side="right")

        # ── BEEQUIP CONFIGURATOR (Potential + 5 Interactive Wax Slots) ──
        self.bq_panel = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])

        self.req_ab_frame = tk.Frame(self.bq_panel, bg=T["EXPLAIN_BG"])
        self.req_ab_chk = tk.Checkbutton(
            self.req_ab_frame, text="", variable=self.req_ab_var, command=self._on_req_ab_toggle,
            bg=T["EXPLAIN_BG"], fg=T["GOLD"], selectcolor=T["PANEL_ALT"],
            activebackground=T["EXPLAIN_BG"], activeforeground=T["GOLD"],
            font=(FONT, 9, "bold"), bd=0, highlightthickness=0, cursor="hand2", anchor="w",
        )
        self.req_ab_chk.pack(fill="x", padx=10, pady=5)

        r_pot = tk.Frame(self.bq_panel, bg=T["PANEL"])
        r_pot.pack(fill="x", padx=12, pady=(8, 5))
        tk.Label(r_pot, text=tr("lbl_pot"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.pot_btns = {}
        for p in range(6):
            b = tk.Button(r_pot, text=f"{p}★", relief="flat", bd=0, cursor="hand2",
                          font=(FONT, 9, "bold"), width=4, pady=3, command=lambda pv=p: self._set_pot(pv))
            b.pack(side="left", padx=(0, 4))
            self.pot_btns[p] = b

        # Quick Wax Presets + 5 Interactive Wax Slots
        r_wax = tk.Frame(self.bq_panel, bg=T["PANEL"])
        r_wax.pack(fill="x", padx=12, pady=(0, 4))
        tk.Label(r_wax, text=tr("lbl_waxes"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.wax_btns = {}
        for wk, wlbl, wcmd in [
            ("unwaxed", tr("wax_unw"), lambda: self._set_wax_preset("unwaxed")),
            ("partial", tr("wax_1c"), lambda: self._set_wax_preset("1caustic")),
            ("waxed", tr("wax_5"), lambda: self._set_wax_preset("waxed")),
        ]:
            b = tk.Button(r_wax, text=wlbl, relief="flat", bd=0, cursor="hand2",
                          font=(FONT, 8, "bold"), padx=7, pady=3, command=wcmd)
            b.pack(side="left", padx=(0, 4))
            self.wax_btns[wk] = b

        r_slots = tk.Frame(self.bq_panel, bg=T["PANEL"])
        r_slots.pack(fill="x", padx=12, pady=(0, 7))
        tk.Label(r_slots, text="", bg=T["PANEL"], width=9).pack(side="left")
        self.wax_slot_btns = []
        for idx in range(5):
            sb = tk.Button(
                r_slots, text="·", relief="flat", bd=0, cursor="hand2",
                font=(FONT, 8, "bold"), width=8, pady=3,
                command=lambda i=idx: self._cycle_wax_slot(i),
            )
            sb.pack(side="left", padx=(0, 3))
            self.wax_slot_btns.append(sb)

        self.stat_pickers_box = tk.Frame(self.bq_panel, bg=T["PANEL"])
        self.stat_pickers_box.pack(fill="x", padx=12, pady=(0, 9))

        self.sub_row_frame = tk.Frame(self.stat_pickers_box, bg=T["PANEL"])
        tk.Label(self.sub_row_frame, text=tr("lbl_variant"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.cb_sub = ttk.Combobox(self.sub_row_frame, state="readonly", font=(FONT, 9))
        self.cb_sub.pack(side="left", fill="x", expand=True)
        self.cb_sub.bind("<<ComboboxSelected>>", self._on_sub_select)

        self.row_pick_frame = tk.Frame(self.stat_pickers_box, bg=T["PANEL"])
        tk.Label(self.row_pick_frame, text=tr("lbl_cond"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.cb_row = ttk.Combobox(self.row_pick_frame, state="readonly", font=(FONT, 9))
        self.cb_row.pack(side="left", fill="x", expand=True)
        self.cb_row.bind("<<ComboboxSelected>>", self._on_stat_combo_change)

        self.col_pick_frame = tk.Frame(self.stat_pickers_box, bg=T["PANEL"])
        tk.Label(self.col_pick_frame, text=tr("lbl_stat"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.cb_col = ttk.Combobox(self.col_pick_frame, state="readonly", font=(FONT, 9))
        self.cb_col.pack(side="left", fill="x", expand=True)
        self.cb_col.bind("<<ComboboxSelected>>", self._on_stat_combo_change)

        self.unw_pick_frame = tk.Frame(self.bq_panel, bg=T["PANEL"])
        tk.Label(self.unw_pick_frame, text=tr("lbl_unw_stat"), bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8, "bold"), width=9, anchor="w").pack(side="left")
        self.cb_unw = ttk.Combobox(self.unw_pick_frame, state="readonly", font=(FONT, 9))
        self.cb_unw.pack(side="left", fill="x", expand=True)
        self.cb_unw.bind("<<ComboboxSelected>>", self._on_unw_stat_change)

        # ── СКРЫВАЕМАЯ ТАБЛИЦА ──
        self.raw_tbl_frame = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        tw = tk.Frame(self.raw_tbl_frame, bg=T["PANEL"])
        tw.pack(fill="both", expand=True, padx=4, pady=4)
        tw.grid_rowconfigure(0, weight=1)
        tw.grid_columnconfigure(0, weight=1)
        self.raw_tree = ttk.Treeview(tw, show="headings", height=5)
        self.raw_tree.tag_configure("even", background=T["ROW_A"])
        self.raw_tree.tag_configure("odd", background=T["ROW_B"])
        r_vsb = ttk.Scrollbar(tw, orient="vertical", command=self.raw_tree.yview)
        r_hsb = ttk.Scrollbar(tw, orient="horizontal", command=self.raw_tree.xview)
        self.raw_tree.configure(yscrollcommand=r_vsb.set, xscrollcommand=r_hsb.set)
        self.raw_tree.grid(row=0, column=0, sticky="nsew")
        r_vsb.grid(row=0, column=1, sticky="ns")
        r_hsb.grid(row=1, column=0, sticky="ew")

        # ── НЕДАВНИЕ ПРЕДМЕТЫ ──
        self.recent_frame = tk.Frame(v, bg=T["BG"])
        self.recent_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        rh = tk.Frame(self.recent_frame, bg=T["BG"])
        rh.pack(fill="x", pady=(0, 4))
        tk.Label(rh, text=tr("recent_hdr"), bg=T["BG"], fg=T["MUTED"], font=(FONT, 8, "bold")).pack(side="left")
        self._btn(rh, tr("clear"), self.clear_recent, accent="ghost", padx=8, pady=2, font_size=8).pack(side="right")
        if (not RAPID_OCR_LIBS) and (not IS_FROZEN):
            self.btn_fast_ocr = self._btn(rh, tr("fast_ocr"), self.install_rapid_ocr, accent="ghost", padx=7, pady=2, font_size=8)
            self.btn_fast_ocr.pack(side="right", padx=(0, 4))

        rw = tk.Frame(self.recent_frame, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        rw.pack(fill="both", expand=True)
        rw.grid_rowconfigure(0, weight=1)
        rw.grid_columnconfigure(0, weight=1)

        self.recent_tree = ttk.Treeview(rw, columns=("name", "price", "info"), show="headings", height=5)
        self.recent_tree.heading("name", text=tr("col_item"), anchor="w")
        self.recent_tree.heading("price", text=tr("col_price"), anchor="w")
        self.recent_tree.heading("info", text=tr("col_info"), anchor="w")
        self.recent_tree.column("name", width=145, anchor="w")
        self.recent_tree.column("price", width=115, anchor="w")
        self.recent_tree.column("info", width=185, anchor="w")
        self.recent_tree.tag_configure("even", background=T["ROW_A"])
        self.recent_tree.tag_configure("odd", background=T["ROW_B"])
        self.recent_tree.bind("<<TreeviewSelect>>", self._on_recent_select)
        self.recent_tree.bind("<Delete>", self.delete_selected_recent)

        rec_vsb = ttk.Scrollbar(rw, orient="vertical", command=self.recent_tree.yview)
        self.recent_tree.configure(yscrollcommand=rec_vsb.set)
        self.recent_tree.grid(row=0, column=0, sticky="nsew")
        rec_vsb.grid(row=0, column=1, sticky="ns")

    def _show_candidate_bar(self, candidates):
        T = self.T
        for w in self.cand_inner.winfo_children():
            w.destroy()
        if not candidates or len(candidates) <= 1:
            self.cand_bar.pack_forget()
            return
        is_vouchers = all(c.get("category") == "Ваучер" for c in candidates)
        if is_vouchers:
            hdr_txt = "Выберите нужный ваучер:"
        elif self.last_ocr_bq_info is None:
            hdr_txt = "Распознано по иконке — похожие варианты:"
        else:
            hdr_txt = "Карточка без названия — уточнить:"
        tk.Label(
            self.cand_inner, text=hdr_txt,
            bg=T["EXPLAIN_BG"], fg=T["PRIMARY"], font=(FONT, 8, "bold"), anchor="w",
        ).pack(fill="x", pady=(0, 3))

        shown = candidates[:6] if is_vouchers else candidates[:4]
        per_row = 3 if is_vouchers else 4
        for start in range(0, len(shown), per_row):
            row_f = tk.Frame(self.cand_inner, bg=T["EXPLAIN_BG"])
            row_f.pack(fill="x", pady=(0, 2))
            for cand in shown[start:start + per_row]:
                is_cur = self.current_item and cand["key"] == self.current_item["key"]
                short_nm = cand["name"].replace(" Voucher", "").replace(" (BBV)", "").replace(" (CBV)", "").replace(" (BGV)", "").replace(" (csv)", "") if is_vouchers else cand["name"]
                b = tk.Button(
                    row_f, text=short_nm, relief="flat", bd=0, cursor="hand2",
                    font=(FONT, 8, "bold" if is_cur else "normal"), padx=7, pady=2,
                    bg=T["PRIMARY"] if is_cur else T["SELECT"],
                    fg=T["BG"] if is_cur else T["TEXT"],
                    command=lambda it=cand: self._switch_inferred_candidate(it),
                )
                b.pack(side="left", padx=(0, 4))
        self.cand_bar.pack(fill="x", padx=10, pady=(0, 6), before=self.main_card)

    def _switch_inferred_candidate(self, item):
        if item.get("category") == "Ваучер":
            src = "Выбор ваучера"
        elif self.last_ocr_bq_info is None:
            src = "По иконке"
        else:
            src = "Discord (по статам)"
        self.show_item(item, source=src, bq_info=self.last_ocr_bq_info, card_open=(self.last_ocr_bq_info is not None), candidates=self.inferred_candidates)

    # ───────────── ЭКРАН 2: СТАРОЕ ОКНО ─────────────
    def _build_classic_view(self):
        T = self.T
        v = self.view_classic

        hdr = tk.Frame(v, bg=T["BG"])
        hdr.pack(fill="x", padx=14, pady=(2, 4))
        tk.Label(hdr, text=tr("classic_title"), bg=T["BG"], fg=T["GOLD"],
                 font=(FONT, 14, "bold")).pack(side="left")
        tk.Label(hdr, text=tr("classic_sub"),
                 bg=T["BG"], fg=T["MUTED"], font=(FONT, 9)).pack(side="left", pady=(4, 0))

        card = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        card.pack(fill="x", padx=14, pady=(2, 6))

        top_c = tk.Frame(card, bg=T["PANEL"])
        top_c.pack(fill="x", padx=14, pady=(10, 4))
        self.cl_title = tk.StringVar(value=tr("classic_wait"))
        tk.Label(top_c, textvariable=self.cl_title, bg=T["PANEL"], fg=T["TEXT"], font=(FONT, 14, "bold")).pack(side="left")
        self.cl_price = tk.StringVar(value="—")
        tk.Label(top_c, textvariable=self.cl_price, bg=T["PANEL"], fg=T["GOLD"], font=(FONT, 13, "bold")).pack(side="right")

        grid_f = tk.Frame(card, bg=T["PANEL"])
        grid_f.pack(fill="x", padx=14, pady=(0, 10))
        for c in range(5):
            grid_f.grid_columnconfigure(c, weight=1, uniform="clstat")

        self.cl_vars, self.cl_lbls = {}, {}
        cl_rows = [
            [("creator", "СОЗДАТЕЛЬ"), ("display", "DISPLAY NAME"), ("creator_id", "CREATOR ID"),
             ("acc_created", "АККАУНТ СОЗДАН"), ("number", "НОМЕР СТИКЕРА")],
            [("created", "ДАТА СОЗДАНИЯ"), ("trades", "ОБМЕНЫ"), ("duped", "DUPED"),
             ("locked", "LOCKED"), ("rid", "RANDOM ID")],
        ]
        for r_i, r_items in enumerate(cl_rows):
            for c_i, (k, title) in enumerate(r_items):
                box = tk.Frame(grid_f, bg=T["PANEL"])
                box.grid(row=r_i, column=c_i, sticky="nw", pady=(4, 4))
                tk.Label(box, text=title, bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 7, "bold")).pack(anchor="w")
                var = tk.StringVar(value="—")
                lbl = tk.Label(box, textvariable=var, bg=T["PANEL"], fg=T["GOLD"] if k == "creator" else T["TEXT"],
                               font=(FONT, 10, "bold"))
                lbl.pack(anchor="w")
                self.cl_vars[k], self.cl_lbls[k] = var, lbl

        tb = tk.Frame(v, bg=T["BG"])
        tb.pack(fill="x", padx=14, pady=(0, 4))
        tk.Label(tb, text=tr("classic_hist"), bg=T["BG"], fg=T["MUTED"], font=(FONT, 8, "bold")).pack(side="left")
        self._btn(tb, tr("clear"), self.classic_clear, accent="ghost", padx=8, pady=3, font_size=8).pack(side="right", padx=(5, 0))
        self._btn(tb, tr("export_csv"), self.classic_export_csv, padx=8, pady=3, font_size=8).pack(side="right", padx=(5, 0))
        self._btn(tb, tr("copy"), self.classic_copy_row, padx=8, pady=3, font_size=8).pack(side="right", padx=(5, 0))
        self._btn(tb, tr("roblox_profile"), self.classic_open_profile, accent="gold", padx=9, pady=3, font_size=8).pack(side="right", padx=(5, 0))

        tw = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        tw.pack(fill="both", expand=True, padx=14, pady=(0, 8))
        tw.grid_rowconfigure(0, weight=1)
        tw.grid_columnconfigure(0, weight=1)

        self.cl_tree = ttk.Treeview(tw, columns=[k for k, _, _ in CLASSIC_FIELDS], show="headings")
        for k, lbl, w in CLASSIC_FIELDS:
            self.cl_tree.heading(k, text=lbl, anchor="w")
            self.cl_tree.column(k, width=w, minwidth=55, anchor="w", stretch=False)
        self.cl_tree.tag_configure("even", background=T["ROW_A"])
        self.cl_tree.tag_configure("odd", background=T["ROW_B"])
        self.cl_tree.tag_configure("flagged", foreground=T["RED"])

        vsb = ttk.Scrollbar(tw, orient="vertical", command=self.cl_tree.yview)
        hsb = ttk.Scrollbar(tw, orient="horizontal", command=self.cl_tree.xview)
        self.cl_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.cl_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        self.cl_menu = tk.Menu(self.root, tearoff=0, bg=T["PANEL"], fg=T["TEXT"],
                               activebackground=T["SELECT"], activeforeground=T["PRIMARY"], bd=0, font=(FONT, 9))
        self.cl_menu.add_command(label="Копировать строку", command=self.classic_copy_row)
        self.cl_menu.add_command(label="Копировать ник создателя", command=lambda: self.classic_copy_field("creator", "ник"))
        self.cl_menu.add_command(label="Копировать Creator ID", command=lambda: self.classic_copy_field("creator_id", "Creator ID"))
        self.cl_menu.add_separator()
        self.cl_menu.add_command(label="Открыть профиль Roblox", command=self.classic_open_profile)
        self.cl_menu.add_separator()
        self.cl_menu.add_command(label="Удалить строку", command=self.classic_delete_row, foreground=T["RED"])

        self.cl_tree.bind("<Button-3>", self._classic_show_menu)
        self.cl_tree.bind("<Double-1>", lambda _e: self.classic_copy_field("creator", "ник"))
        self.cl_tree.bind("<Delete>", lambda _e: self.classic_delete_row())
        self.cl_tree.bind("<<TreeviewSelect>>", self._classic_on_select)

    # ───────────── ЭКРАН 3: КАЛЬКУЛЯТОР ТРЕЙДА ─────────────
    def _build_trade_view(self):
        T = self.T
        v = self.view_trade

        top = tk.Frame(v, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        top.pack(fill="x", padx=10, pady=(0, 8))
        self.trade_verdict = tk.StringVar(value=tr("trade_init"))
        self.trade_verdict_lbl = tk.Label(
            top, textvariable=self.trade_verdict, bg=T["PANEL"], fg=T["GOLD"],
            font=(FONT, 10, "bold"), padx=10, pady=8, anchor="w",
        )
        self.trade_verdict_lbl.pack(side="left", fill="x", expand=True)
        self._btn(top, tr("trade_reset"), self.clear_trade, accent="ghost", padx=9, pady=4, font_size=8).pack(side="right", padx=8)

        cols = tk.Frame(v, bg=T["BG"])
        cols.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        cols.grid_rowconfigure(0, weight=1)
        cols.grid_rowconfigure(1, weight=1)
        cols.grid_columnconfigure(0, weight=1)

        self.give_tree, self.give_sum_var = self._build_trade_side(cols, 0, tr("trade_give"), "give")
        self.get_tree, self.get_sum_var = self._build_trade_side(cols, 1, tr("trade_get"), "get")

    def _build_trade_side(self, parent, row_i, title, side):
        T = self.T
        box = tk.Frame(parent, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["BORDER"])
        box.grid(row=row_i, column=0, sticky="nsew", pady=(0 if row_i == 0 else 6, 0))
        hdr = tk.Frame(box, bg=T["PANEL"])
        hdr.pack(fill="x", padx=10, pady=5)
        tk.Label(hdr, text=title, bg=T["PANEL"], fg=T["RED"] if side == "give" else T["GREEN"], font=(FONT, 9, "bold")).pack(side="left")
        sum_var = tk.StringVar(value=f"{tr('trade_total')}: 0 signs")
        tk.Label(hdr, textvariable=sum_var, bg=T["PANEL"], fg=T["GOLD"], font=(FONT, 9, "bold")).pack(side="right")

        tr_w = ttk.Treeview(box, columns=("item", "price"), show="headings", height=5)
        tr_w.heading("item", text=tr("trade_col_item"), anchor="w")
        tr_w.heading("price", text="signs", anchor="e")
        tr_w.column("item", width=300, anchor="w")
        tr_w.column("price", width=110, anchor="e")
        tr_w.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        tr_w.bind("<Double-1>", lambda _e, s=side: self.remove_trade_item(s))
        tr_w.bind("<Delete>", lambda _e, s=side: self.remove_trade_item(s))
        return tr_w, sum_var

    # ───────────── MINI MODE ─────────────
    def _build_mini_view(self):
        T = self.T
        snip_lbl = self.settings["snip_hotkey"]["label"]
        self.mini_wrap = tk.Frame(self.root, bg=T["PANEL"], highlightthickness=1, highlightbackground=T["PRIMARY"])
        left = tk.Frame(self.mini_wrap, bg=T["PANEL"])
        left.pack(side="left", fill="both", expand=True, padx=10, pady=6)
        self.mini_title = tk.StringVar(value=tr("ready"))
        tk.Label(left, textvariable=self.mini_title, bg=T["PANEL"], fg=T["TEXT"], font=(FONT, 10, "bold"), anchor="w").pack(fill="x")
        self.mini_sub = tk.StringVar(value=tr("mini_sub_init", hk=snip_lbl))
        tk.Label(left, textvariable=self.mini_sub, bg=T["PANEL"], fg=T["MUTED"], font=(FONT, 8), anchor="w").pack(fill="x")

        right = tk.Frame(self.mini_wrap, bg=T["PANEL"])
        right.pack(side="right", padx=8, pady=6)
        self.mini_price = tk.StringVar(value="—")
        tk.Label(right, textvariable=self.mini_price, bg=T["PANEL"], fg=T["GOLD"], font=(FONT, 12, "bold")).pack(side="left", padx=(0, 8))
        self.btn_mini_snip = self._btn(right, f"✂ {snip_lbl}", self.start_snip_scan, accent="primary", padx=7, pady=3, font_size=8)
        self.btn_mini_snip.pack(side="left", padx=(0, 4))
        self._btn(right, tr("full"), self.toggle_mini_mode, accent="ghost", padx=7, pady=3, font_size=8).pack(side="left")

    # ───────────── Settings Menu & Language / Theme Rebuild ─────────────
    def _open_settings_menu(self):
        T = self.T
        m = tk.Menu(
            self.root, tearoff=0, bg=T["PANEL"], fg=T["TEXT"],
            activebackground=T["SELECT"], activeforeground=T["PRIMARY"], bd=0, font=(FONT, 9),
        )
        m.add_command(label=tr("menu_lang"), command=self.toggle_language)
        m.add_command(label=tr("menu_theme", name=self.T["name"]), command=self.cycle_theme)
        m.add_command(label=tr("menu_hotkeys"), command=self.open_hotkey_dialog)
        m.add_separator()
        m.add_command(label=tr("menu_live_sync"), command=lambda: self._start_live_prices_sync(manual=True))
        m.add_command(label=tr("menu_updates"), command=self.open_update_dialog)
        dbg_state = "ON" if self.settings.get("scan_debug") else "OFF"
        m.add_separator()
        m.add_command(label=tr("menu_debug", state=dbg_state), command=self.toggle_scan_debug)
        bx = self.btn_settings.winfo_rootx()
        by = self.btn_settings.winfo_rooty() + self.btn_settings.winfo_height() + 2
        m.tk_popup(bx, by)

    def toggle_language(self):
        global CURRENT_LANG
        CURRENT_LANG = "ru" if CURRENT_LANG == "en" else "en"
        self.settings["lang"] = CURRENT_LANG
        save_settings(self.settings)
        self._rebuild_ui_preserving_state("Language: English" if CURRENT_LANG == "en" else "Язык: Русский")

    def toggle_scan_debug(self):
        self.settings["scan_debug"] = not bool(self.settings.get("scan_debug", False))
        save_settings(self.settings)
        st = "ON" if self.settings["scan_debug"] else "OFF"
        self._set_status(f"Scan Debug: {st}")
        if self.current_item and self.current_item["type"] == "beequip":
            self._recalc_beequip_card()

    def _rebuild_ui_preserving_state(self, status_msg):
        saved_item = self.current_item
        saved_meta = self.current_log_meta
        saved_view = self.active_view
        saved_cands = list(self.inferred_candidates)
        saved_recent = [
            (self.recent_tree.item(iid, "values"), self.recent_map.get(iid))
            for iid in reversed(self.recent_tree.get_children())
        ]
        saved_classic = list(self.classic_history)
        saved_give = list(self.trade_give)
        saved_get = list(self.trade_get)

        for w in self.root.winfo_children():
            w.destroy()
        self.recent_map.clear()
        self.classic_entries.clear()
        self.classic_history.clear()
        self.trade_give.clear()
        self.trade_get.clear()

        self._apply_ttk_style()
        self._build_ui()

        for vals, entry in saved_recent:
            if entry:
                self._push_recent(entry["item"], vals[1], vals[2], entry.get("state"))
        for meta in saved_classic:
            self._append_classic_entry(meta)
        for rec in saved_give:
            self.trade_give.append(rec)
            self.give_tree.insert("", "end", values=(rec["name"], rec["disp"]))
        for rec in saved_get:
            self.trade_get.append(rec)
            self.get_tree.insert("", "end", values=(rec["name"], rec["disp"]))
        self._recalc_trade()

        if saved_item:
            self.show_item(saved_item, source="UI", log_meta=saved_meta, add_recent=False, preserve_state=True, candidates=saved_cands)
        if saved_view != "mini":
            self.switch_view(saved_view)
        if self.pending_update_ver and not self.update_dismissed:
            self._show_update_countdown_bar()
        self._set_status(status_msg)

    def cycle_theme(self):
        self.theme_idx = (self.theme_idx + 1) % len(THEMES)
        self.T = THEMES[self.theme_idx]
        self.settings["theme_idx"] = self.theme_idx
        save_settings(self.settings)
        self._rebuild_ui_preserving_state(f"Theme: {self.T['name']}" if CURRENT_LANG == "en" else f"Стиль: {self.T['name']}")

    # ───────────── Переключение экранов ─────────────
    def switch_view(self, view_id):
        T = self.T
        if self.active_view == "mini":
            self.toggle_mini_mode()

        if self.active_view == "classic" and view_id != "classic":
            self.classic_geo = self.root.geometry()
            self.root.minsize(435, 520)
            self.root.geometry(self.compact_geo)
        elif self.active_view != "classic" and view_id == "classic":
            self.compact_geo = self.root.geometry()
            self.root.minsize(740, 520)
            self.root.geometry(self.classic_geo)

        self.active_view = view_id
        for f in (self.view_values, self.view_classic, self.view_trade):
            f.pack_forget()
        if view_id == "values":
            self.view_values.pack(fill="both", expand=True)
        elif view_id == "classic":
            self.view_classic.pack(fill="both", expand=True)
        elif view_id == "trade":
            self.view_trade.pack(fill="both", expand=True)

        for vid, btn in self.nav_btns.items():
            if vid == view_id:
                btn.configure(bg=T["PRIMARY"], fg=T["BG"], font=(FONT, 8, "bold"))
            else:
                btn.configure(bg=T["PANEL_ALT"], fg=T["MUTED"], font=(FONT, 8, "normal"))

    def toggle_mini_mode(self):
        if self.active_view != "mini":
            self.prev_view = self.active_view
            if self.prev_view == "classic":
                self.classic_geo = self.root.geometry()
            else:
                self.compact_geo = self.root.geometry()
            self.top_bar.pack_forget()
            self.nav_bar.pack_forget()
            self.update_bar.pack_forget()
            self.body.pack_forget()
            self.status_bar.pack_forget()
            self.mini_wrap.pack(fill="both", expand=True)
            self.root.minsize(370, 58)
            self.root.geometry("465x62")
            self.root.attributes("-topmost", True)
            self.active_view = "mini"
        else:
            self.mini_wrap.pack_forget()
            self.status_bar.pack(side="bottom", fill="x")
            self.top_bar.pack(side="top", fill="x", padx=10, pady=(10, 5))
            self.nav_bar.pack(side="top", fill="x", padx=10, pady=(0, 7))
            if self.pending_update_ver and not self.update_dismissed:
                self.update_bar.pack(side="top", fill="x", padx=10, pady=(0, 7))
            self.body.pack(side="top", fill="both", expand=True)
            self.root.attributes("-topmost", self.topmost_var.get())
            self.active_view = self.prev_view
            if self.prev_view == "classic":
                self.root.minsize(740, 520)
                self.root.geometry(self.classic_geo)
            else:
                self.root.minsize(435, 520)
                self.root.geometry(self.compact_geo)
            self.switch_view(self.prev_view)

    def toggle_raw_table(self):
        self.table_visible = not self.table_visible
        if self.table_visible and self.current_item and self.current_item["type"] == "beequip":
            self.raw_tbl_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6), before=self.recent_frame)
            self.btn_toggle_tbl.configure(text=tr("btn_tbl_hide"))
        else:
            self.raw_tbl_frame.pack_forget()
            self.btn_toggle_tbl.configure(text=tr("btn_tbl_show"))
            self.table_visible = False

    # ───────────── Загрузка базы, перенос кэша и умное автообновление ─────────────
    def _capture_refresh_shift(self, event):
        self._shift_refresh = bool(event.state & 0x0001)

    def _on_refresh_click(self):
        force = self._shift_refresh
        self._shift_refresh = False
        self.start_db_refresh(force=force, auto=False)
        self._start_live_prices_sync(manual=False)

    def _start_live_prices_sync(self, manual=False):
        if not self.update_cfg.get("github_repo"):
            return
        cfg = dict(self.update_cfg)

        def worker():
            ok = fetch_and_save_live_market(cfg)
            if ok or manual:
                self.ev_queue.put(("live_prices_synced", (ok, manual)))

        threading.Thread(target=worker, daemon=True).start()
        if not manual:
            self.root.after(LIVE_PRICES_CHECK_INTERVAL * 1000, self._start_live_prices_sync)

    def _set_refresh_btn_state(self, busy):
        try:
            if hasattr(self, "btn_refresh") and self.btn_refresh.winfo_exists():
                self.btn_refresh.configure(state="disabled" if busy else "normal")
        except Exception:
            pass

    def _load_initial_db(self):
        # icon_matcher загружается лениво только при первом OCR-скане (экономит RAM и время старта)
        self._icon_matcher_loaded = False
        self.update_meta = load_update_meta()
        cache_candidates = [
            CACHE_PATH,
            os.path.join(APP_DIR, "values_cache.json"),
        ] + sorted(glob.glob(os.path.join(APP_DIR, "*_all_tabs.json")))

        loaded = False
        for cp in cache_candidates:
            if os.path.isfile(cp) and os.path.getsize(cp) > 2000:
                try:
                    with open(cp, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    mtime_ts = os.path.getmtime(cp)
                    mtime = datetime.fromtimestamp(mtime_ts).strftime("%d.%m.%Y %H:%M")
                    self.db.load_from_dict(raw, mtime)
                    self.local_sheet_sig = extract_sheet_sig_from_tabs(raw) or self.update_meta.get("sheet_sig", "")

                    # Если кэш нашли рядом со старым файлом — переносим его в AppData (чтобы при переносе .exe не качать заново)
                    if os.path.abspath(cp) != os.path.abspath(CACHE_PATH):
                        try:
                            os.makedirs(DATA_DIR, exist_ok=True)
                            with open(CACHE_PATH, "w", encoding="utf-8") as out_f:
                                json.dump(raw, out_f, ensure_ascii=False, indent=1)
                        except Exception:
                            pass
                    if not self.update_meta.get("last_full_sync"):
                        self.update_meta["last_full_sync"] = mtime_ts
                        if self.local_sheet_sig:
                            self.update_meta["sheet_sig"] = self.local_sheet_sig
                        save_update_meta(self.update_meta)

                    self._set_status()
                    loaded = True
                    break
                except Exception:
                    pass

        # Запускаем периодическую тихую автопроверку раз в 3 часа пока окно открыто
        self.root.after(AUTO_CHECK_INTERVAL * 1000, self._periodic_auto_check)

        if not loaded:
            # Первый запуск (кэша ещё нет) — качаем полную базу + иконки 1 раз
            self.start_db_refresh(force=True, auto=False)
            return

        # Если иконки ещё не скачаны — докачиваем только иконки (без перекачки всех цен)
        if len(self.icon_matcher.sigs) < 30:
            self._start_icon_only_sync()
        else:
            # Тихая проверка даты при запуске (не чаще раза в 3 часа)
            since_check = time.time() - float(self.update_meta.get("last_check", 0.0))
            if since_check >= AUTO_CHECK_INTERVAL:
                self.root.after(2000, lambda: self.start_db_refresh(force=False, auto=True))

    def _periodic_auto_check(self):
        self.start_db_refresh(force=False, auto=True)
        self.root.after(AUTO_CHECK_INTERVAL * 1000, self._periodic_auto_check)

    def _start_icon_only_sync(self):
        with self._refresh_lock:
            if self.refresh_busy or self.icon_matcher.syncing:
                return
            self.refresh_busy = True
            self.icon_matcher.syncing = True
        self._set_refresh_btn_state(True)

        def worker():
            try:
                icon_urls = {}
                url_candidates = [
                    ICON_URLS_PATH,
                    os.path.join(APP_DIR, "icon_urls_cache.json"),
                ] + sorted(glob.glob(os.path.join(APP_DIR, "*_icon_urls.json")))
                for up in url_candidates:
                    if os.path.isfile(up):
                        try:
                            with open(up, "r", encoding="utf-8") as f:
                                icon_urls = json.load(f) or {}
                            if icon_urls:
                                if os.path.abspath(up) != os.path.abspath(ICON_URLS_PATH):
                                    try:
                                        os.makedirs(DATA_DIR, exist_ok=True)
                                        with open(ICON_URLS_PATH, "w", encoding="utf-8") as out_f:
                                            json.dump(icon_urls, out_f, ensure_ascii=False, indent=1)
                                    except Exception:
                                        pass
                                break
                        except Exception:
                            icon_urls = {}
                if len(icon_urls) < 30:
                    _, icon_urls = download_all_tabs(
                        lambda msg: self.ev_queue.put(("status", msg)),
                        only_icon_tabs=True,
                    )
                cnt = self.icon_matcher.sync_from_urls(icon_urls, lambda msg: self.ev_queue.put(("status", msg)))
                self.ev_queue.put(("icons_ready", cnt))
            except Exception:
                pass
            finally:
                with self._refresh_lock:
                    self.icon_matcher.syncing = False
                    self.refresh_busy = False
                self.ev_queue.put(("refresh_done", None))

        threading.Thread(target=worker, daemon=True).start()

    def start_db_refresh(self, force=False, auto=False):
        with self._refresh_lock:
            if self.refresh_busy:
                return
            self.refresh_busy = True
        self._set_refresh_btn_state(True)

        local_sig = self.local_sheet_sig
        last_full = float(self.update_meta.get("last_full_sync", 0.0))

        def worker():
            try:
                cb = None if auto else (lambda msg: self.ev_queue.put(("status", msg)))
                status, data, icon_urls, remote_sig = smart_sync_tabs(
                    local_sig=local_sig, last_full_sync=last_full, force=force, progress_cb=cb,
                )
                now = time.time()
                self.update_meta["last_check"] = now
                if remote_sig:
                    self.update_meta["sheet_sig"] = remote_sig
                    self.local_sheet_sig = remote_sig

                if status == "up_to_date":
                    save_update_meta(self.update_meta)
                    if not auto:
                        self.ev_queue.put(("db_up_to_date", None))
                    # Докачиваем только недостающие иконки (если появились новые на обзорных вкладках)
                    if icon_urls:
                        missing_cnt = sum(
                            1 for k in icon_urls
                            if re.sub(r"[^a-z0-9_]+", "", k.lower()) not in self.icon_matcher.sigs
                        )
                        if missing_cnt > 0:
                            cnt = self.icon_matcher.sync_from_urls(icon_urls, cb)
                            self.ev_queue.put(("icons_ready", cnt))
                else:
                    self.update_meta["last_full_sync"] = now
                    save_update_meta(self.update_meta)
                    if data:
                        self.ev_queue.put(("db_loaded", (data, auto)))
                    if icon_urls:
                        cnt = self.icon_matcher.sync_from_urls(icon_urls, cb)
                        self.ev_queue.put(("icons_ready", cnt))
            except Exception:
                if not auto:
                    self.ev_queue.put(("status", "Нет сети — работаю на кэше"))
            finally:
                with self._refresh_lock:
                    self.refresh_busy = False
                self.ev_queue.put(("refresh_done", None))

        threading.Thread(target=worker, daemon=True).start()


    # ───────────── Автообновление (GitHub manifest + SHA-256 + резерв Google Диск + самообновление .exe) ─────────────
    def _refresh_ver_badge(self):
        if not (hasattr(self, "btn_ver_badge") and self.btn_ver_badge.winfo_exists()):
            return
        T = self.T
        if self.pending_update_ver:
            self.btn_ver_badge.configure(text=f"⬆ v{self.pending_update_ver}", fg=T["GREEN"])
        else:
            self.btn_ver_badge.configure(text=f"v{APP_VERSION}", fg=T["MUTED"])

    def open_update_dialog(self):
        if self.update_dialog and self.update_dialog.win.winfo_exists():
            self.update_dialog.win.lift()
            self.update_dialog.refresh_view()
            return
        self.update_dialog = UpdateDialog(self)

    def _open_update_details_from_bar(self):
        # Ставим обратный отсчёт на паузу, чтобы пользователь спокойно прочитал список изменений
        if self.update_timer_id:
            try:
                self.root.after_cancel(self.update_timer_id)
            except Exception:
                pass
            self.update_timer_id = None
        self.open_update_dialog()

    def _start_app_update_check(self, manual=False):
        has_sources = bool(
            self.update_cfg.get("github_repo")
            or self.update_cfg.get("manifest_url")
            or self.effective_update_link
        )
        if not has_sources:
            if manual:
                self.ev_queue.put(("app_update_manual_result", {
                    "kind": "error", "source": "источники обновлений не настроены",
                }))
            return
        if (not manual) and (not LAUNCHER_ACTIVE):
            return
        if self.update_check_busy:
            return
        self.update_check_busy = True
        cfg = dict(self.update_cfg)
        bad_vers = list(load_update_meta().get("bad_versions", []))

        def worker():
            res = None
            try:
                res = check_and_stage_update(
                    cfg, APP_VERSION, LAUNCHER_VERSION,
                    CORE_PATH, BACKUP_PATH, STAGING_DIR, bad_versions=bad_vers,
                )
            except Exception:
                res = {"kind": "error", "source": "ошибка проверки"}
            finally:
                self.update_check_busy = False
            if res and res.get("kind") in ("core", "exe", "exe_manual"):
                self.ev_queue.put(("app_update_ready", res))
            if manual:
                self.ev_queue.put(("app_update_manual_result", res or {"kind": "error", "source": "нет ответа"}))

        threading.Thread(target=worker, daemon=True).start()
        if not manual:
            self.root.after(APP_UPDATE_CHECK_INTERVAL * 1000, self._start_app_update_check)

    def _on_app_update_ready(self, info):
        if isinstance(info, str):
            info = {"kind": "core", "version": info, "source": ""}
        new_ver = str(info.get("version") or "").strip()
        if not new_ver:
            return
        self.pending_update_info = info
        already_same = (self.pending_update_ver == new_ver)
        self.pending_update_ver = new_ver
        self._refresh_ver_badge()
        if already_same and self.update_dismissed:
            return
        self.update_dismissed = False
        if info.get("kind") == "exe_manual":
            self.update_msg_var.set(f"Доступен новый .exe v{new_ver} — нажмите «Детали»")
            if self.active_view != "mini" and not self.update_bar.winfo_ismapped():
                self.update_bar.pack(side="top", fill="x", padx=10, pady=(0, 7), before=self.body)
            return
        self.update_countdown = 5
        self._show_update_countdown_bar()
        self._tick_update_countdown()

    def _show_update_countdown_bar(self):
        if not self.pending_update_ver or self.update_dismissed:
            return
        info = self.pending_update_info or {}
        ver = self.pending_update_ver
        sec = max(1, self.update_countdown)
        tag = ".exe " if info.get("kind") == "exe" else ""
        msg = f"Обновление {tag}v{ver} готово — перезапуск через {sec} сек…"
        self.update_msg_var.set(msg)
        if self.active_view == "mini":
            self.mini_sub.set(msg)
            return
        if not self.update_bar.winfo_ismapped():
            self.update_bar.pack(side="top", fill="x", padx=10, pady=(0, 7), before=self.body)

    def _tick_update_countdown(self):
        if self.update_dismissed or not self.pending_update_ver:
            return
        if self.update_countdown <= 0:
            # Не прерываем пользователя прямо во время выделения рамки, сканирования или чтения диалога
            dialog_open = bool(self.update_dialog and self.update_dialog.win.winfo_exists())
            if self.snip_active or self.ocr_busy or dialog_open:
                self.update_timer_id = self.root.after(1000, self._tick_update_countdown)
                return
            self._restart_now_for_update()
            return
        self._show_update_countdown_bar()
        self.update_countdown -= 1
        self.update_timer_id = self.root.after(1000, self._tick_update_countdown)

    def _defer_update_restart(self):
        self.update_dismissed = True
        if self.update_timer_id:
            try:
                self.root.after_cancel(self.update_timer_id)
            except Exception:
                pass
            self.update_timer_id = None
        self.update_bar.pack_forget()
        self._set_status(f"v{self.pending_update_ver} применится при следующем запуске")

    def _restart_now_for_update(self):
        if self.update_timer_id:
            try:
                self.root.after_cancel(self.update_timer_id)
            except Exception:
                pass
            self.update_timer_id = None
        info = self.pending_update_info or {}
        if info.get("kind") == "exe_manual":
            if info.get("release_url"):
                webbrowser.open(info["release_url"])
            return
        try:
            if info.get("kind") == "exe" and info.get("staged_path"):
                apply_staged_exe_update_and_restart(info["staged_path"])
            else:
                restart_current_process()
        except Exception as err:
            self._set_status(f"Перезапустите программу вручную ({err})")
            return
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def _set_status(self, extra=""):
        s_lbl = self.settings["snip_hotkey"]["label"]
        c_lbl = self.settings["scan_hotkey"]["label"]
        ic_cnt = len(self.icon_matcher.sigs)
        lv_cnt = get_live_override_count()
        parts = [
            f"{tr('status_db')}: {len(self.db.items)}",
            f"{tr('status_icons')}: {ic_cnt}",
        ]
        if lv_cnt > 0:
            parts.append(f"{tr('status_live')}: {lv_cnt}")
        parts.append(f"{self.ocr_mode_name}")
        parts.append(f"{tr('status_snip')}: {s_lbl} • {tr('status_scan')}: {c_lbl}")
        if extra:
            parts.append(extra)
        self.status_var.set("  •  ".join(parts))

    # ───────────── Надёжные глобальные горячие клавиши (для ноутбуков, 0% CPU) ─────────────
    def open_hotkey_dialog(self):
        HotkeyDialog(
            self.root, self.T,
            self.settings["snip_hotkey"], self.settings["scan_hotkey"],
            self._apply_new_hotkeys,
        )

    def _apply_new_hotkeys(self, new_snip, new_scan):
        self.settings["snip_hotkey"] = new_snip
        self.settings["scan_hotkey"] = new_scan
        save_settings(self.settings)
        self.btn_snip.configure(text=tr("snip", hk=new_snip["label"]))
        self.btn_scan.configure(text=tr("scan", hk=new_scan["label"]))
        if hasattr(self, "btn_mini_snip"):
            self.btn_mini_snip.configure(text=f"✂ {new_snip['label']}")
        self._restart_hotkey_thread()
        self._set_status(
            f"Hotkeys saved: {new_snip['label']} / {new_scan['label']}"
            if CURRENT_LANG == "en"
            else f"Клавиши сохранены: {new_snip['label']} / {new_scan['label']}"
        )

    def _restart_hotkey_thread(self):
        if self._hk_thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._hk_thread_id, 0x0012, 0, 0)  # WM_QUIT
            except Exception:
                pass
        self._start_hotkey_thread()

    def _start_hotkey_thread(self):
        snip_cfg = dict(self.settings["snip_hotkey"])
        scan_cfg = dict(self.settings["scan_hotkey"])
        threading.Thread(target=self._global_hotkey_loop, args=(snip_cfg, scan_cfg), daemon=True).start()

    def _global_hotkey_loop(self, snip_cfg, scan_cfg):
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        self._hk_thread_id = k32.GetCurrentThreadId()

        # Регистрируем основные клавиши (Alt+Q / Alt+X или выбранные) + запасные F2/F3 (и с Alt/Shift для ноутбуков)
        bindings = [
            (1, snip_cfg["mod"] | MOD_NOREPEAT, snip_cfg["vk"], "SNIP"),
            (2, scan_cfg["mod"] | MOD_NOREPEAT, scan_cfg["vk"], "SCAN"),
            (3, MOD_NOREPEAT, 0x72, "SNIP"),                 # F3
            (4, MOD_ALT | MOD_NOREPEAT, 0x72, "SNIP"),       # Alt+F3
            (5, MOD_SHIFT | MOD_NOREPEAT, 0x72, "SNIP"),     # Shift+F3
            (6, MOD_NOREPEAT, 0x71, "SCAN"),                 # F2
            (7, MOD_ALT | MOD_NOREPEAT, 0x71, "SCAN"),       # Alt+F2
            (8, MOD_SHIFT | MOD_NOREPEAT, 0x71, "SCAN"),     # Shift+F2
        ]
        id_to_action = {}
        for hid, mod, vk, action in bindings:
            if u32.RegisterHotKey(None, hid, mod, vk):
                id_to_action[hid] = action

        msg = MSG()
        WM_HOTKEY = 0x0312
        try:
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY and msg.wParam in id_to_action:
                    self.ev_queue.put(("hotkey", id_to_action[msg.wParam]))
        finally:
            for hid in id_to_action:
                u32.UnregisterHotKey(None, hid)

    def _toggle_hover(self):
        if self.hover_enabled.get():
            self.hover_event.set()
            self._set_status("Авто-скан ВКЛ")
        else:
            self.hover_event.clear()
            self._set_status("Авто-скан ВЫКЛ (0% нагрузки)")

    def _hover_worker(self):
        last_pos = get_cursor_pos()
        still_since = time.time()
        scanned_pos = None
        while True:
            self.hover_event.wait()
            time.sleep(0.18)
            if not self.hover_enabled.get() or self.ocr_busy or self.snip_active:
                continue
            cx, cy = get_cursor_pos()
            if abs(cx - last_pos[0]) > HOVER_RADIUS or abs(cy - last_pos[1]) > HOVER_RADIUS:
                last_pos, still_since = (cx, cy), time.time()
                continue
            if scanned_pos and abs(cx - scanned_pos[0]) <= HOVER_RADIUS and abs(cy - scanned_pos[1]) <= HOVER_RADIUS:
                continue
            if time.time() - still_since >= HOVER_DELAY:
                if "roblox" not in get_active_window_title().lower():
                    scanned_pos = (cx, cy)
                    continue
                scanned_pos = (cx, cy)
                self.trigger_scan("Авто")

    # ───────────── Ленивый RapidOCR + единая обработка OCR (Roblox + Discord) ─────────────
    def _ensure_rapid_ocr(self):
        if self.rapid_init_done:
            return self.rapid_ocr
        self.rapid_init_done = True
        if not RAPID_OCR_LIBS:
            return None
        try:
            from rapidocr_onnxruntime import RapidOCR
            self.rapid_ocr = RapidOCR()
            self.ocr_mode_name = "Быстрый OCR"
        except Exception:
            self.rapid_ocr = None
            self.ocr_mode_name = "Windows OCR"
        return self.rapid_ocr

    def install_rapid_ocr(self):
        if hasattr(self, "btn_fast_ocr"):
            self.btn_fast_ocr.configure(state="disabled", text="Установка…")
        self.status_var.set("Устанавливаю быстрый OCR (30–60 сек)…")

        def worker():
            try:
                st = subprocess.STARTUPINFO()
                st.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                p = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "rapidocr-onnxruntime", "mss", "pillow"],
                    capture_output=True, text=True, creationflags=0x08000000, startupinfo=st,
                )
                msg = "Быстрый OCR установлен! Перезапустите программу." if p.returncode == 0 else "Не удалось установить — Windows OCR работает без него."
                self.ev_queue.put(("status", msg))
            except Exception as err:
                self.ev_queue.put(("status", f"Ошибка: {err}"))
        threading.Thread(target=worker, daemon=True).start()

    def _run_rapid_on_pil(self, eng, img):
        ocr_img, sc = _prep_pil_for_ocr(img)
        res, _ = eng(ocr_img)
        lines, stars, waxes_vis = [], None, None
        for r in (res or []):
            if not r or len(r) < 2:
                continue
            t = r[1].strip()
            if not t:
                continue
            orig_box = [[p[0] / sc, p[1] / sc] for p in r[0]]
            if _line_has_yellow_pil(img, orig_box):
                lines.append("__HB__" + t)
            else:
                lines.append(t)
            tl = t.lower()
            if "potential" in tl and stars is None:
                stars = count_stars_from_pil(img, orig_box)
            if "waxes" in tl and waxes_vis is None:
                waxes_vis = count_waxes_from_pil(img, orig_box)
        yls, gls = [], []
        ym = _make_yellow_mask_pil(img)
        if ym is not None:
            yres, _ = eng(ym)
            yls = [r[1].strip() for r in (yres or []) if r and len(r) >= 2 and r[1].strip()]
        gm = _make_green_mask_pil(img)
        if gm is not None:
            gres, _ = eng(gm)
            gls = [r[1].strip() for r in (gres or []) if r and len(r) >= 2 and r[1].strip()]
        if yls or gls:
            lines = _merge_ocr_pass_lines(lines, yls, gls)
        return lines, stars, detect_icon_color_pil(img), waxes_vis, extract_query_thumbs_pil(img)

    def _ocr_box(self, x, y, w, h, app_rect=None):
        if w < 25 or h < 25:
            return [], None, None, None, {}
        eng = self._ensure_rapid_ocr()
        if eng is not None:
            import mss
            from PIL import Image, ImageDraw
            with mss.mss() as sct:
                shot = sct.grab({"left": int(x), "top": int(y), "width": int(w), "height": int(h)})
                img = Image.frombytes("RGB", shot.size, shot.rgb)
            mx, my, mw, mh = calc_mask_in_region(x, y, w, h, app_rect)
            if mw > 0 and mh > 0:
                ImageDraw.Draw(img).rectangle([mx, my, mx + mw, my + mh], fill=(0, 0, 0))
            return self._run_rapid_on_pil(eng, img)
        return run_windows_ocr_screen(x, y, w, h, app_rect)

    def _ocr_clipboard(self):
        eng = self._ensure_rapid_ocr()
        if eng is not None:
            from PIL import Image, ImageGrab
            img = ImageGrab.grabclipboard()
            if not isinstance(img, Image.Image):
                return None, None, None, None, {}
            return self._run_rapid_on_pil(eng, img.convert("RGB"))
        return run_windows_ocr_clipboard()

    def _resolve_ocr_result(self, lines, stars, icon_color, waxes_vis, thumbs, source, require_open_card=False):
        """
        Универсальный разбор OCR + визуальное сравнение по иконкам:
          1) Ищет название (официальное или Discord-сленг)
          2) Если названия нет, но есть статы — угадывает биквип по статам + сверке иконки!
          3) Если видно общее слово 'Voucher' — сверяет иконку с 6 ваучерами и сразу выбирает нужный!
          4) Если текста нет (голая иконка из Looking For / инвентаря) — ищет по всей базе иконок!
        """
        item = self.db.find_in_ocr_lines(lines)
        if item:
            if item["type"] == "beequip":
                card_open = is_beequip_card_open(lines)
                if require_open_card and not card_open:
                    return None, None, False, [], f"Откройте карточку «{item['name']}» со статами или обведите её через Рамку"
                bq_info = analyze_beequip_ocr(lines, stars, detected_waxes=waxes_vis)
                return item, bq_info, card_open, [], None
            return item, None, True, [], None

        # 2. Названия нет, но видны статы (карточка BSSTRADES / Discord) — статы + прямая сверка иконки!
        bq_info = analyze_beequip_ocr(lines, stars, detected_waxes=waxes_vis)
        if bq_info["hb_stats"] or bq_info["base_stats"] or bq_info["abilities"]:
            cands = infer_beequip_candidates_from_stats(self.db, lines, bq_info, icon_color=icon_color)
            if thumbs and self.icon_matcher.sigs:
                bq_keys = {k for k, it in self.db.items.items() if it["type"] == "beequip"}
                vis = self.icon_matcher.match_thumbs(
                    thumbs, allowed_keys=bq_keys,
                    region_order=("above_pot", "above_pot_in", "top_center", "top_center_in", "top_left", "top", "full"),
                    top_k=6,
                )
                if vis:
                    vis_map = {k: sc for sc, k in vis}
                    if cands:
                        # Переранжируем кандидатов по статам с учётом реального сходства иконки!
                        scored = []
                        for rank_i, cand in enumerate(cands):
                            vsc = vis_map.get(cand["key"], 65.0)
                            scored.append((vsc + rank_i * 2.5, cand))
                        # Если визуальный #1 уверенный (< 38) и его нет в cands, ставим его первым!
                        if vis[0][0] < 38.0 and vis[0][1] in self.db.items and all(c["key"] != vis[0][1] for c in cands):
                            scored.append((vis[0][0] - 4.0, self.db.items[vis[0][1]]))
                        scored.sort(key=lambda x: x[0])
                        cands = [it for _, it in scored[:5]]
                    elif vis[0][0] <= 48.0:
                        cands = [self.db.items[k] for _, k in vis if k in self.db.items][:5]
            if cands:
                return cands[0], bq_info, True, cands, None

        # 3. Общее слово 'Voucher' (напр. испанский UI без названия) — сверяем иконку по 6 ваучерам!
        full_low = " ".join(ln[6:] if ln.startswith("__HB__") else ln for ln in (lines or [])).lower()
        if re.search(r"\bvoucher\b|ваучер", full_low):
            vouchers = sorted(
                [it for it in self.db.items.values() if it["category"] == "Ваучер"],
                key=lambda x: -(x["low"] or 0),
            )
            if vouchers:
                if thumbs and self.icon_matcher.sigs:
                    v_keys = {v["key"] for v in vouchers}
                    vis_v = self.icon_matcher.match_thumbs(thumbs, allowed_keys=v_keys, region_order=("full", "mid", "top"), top_k=6)
                    if vis_v:
                        order = [k for _, k in vis_v]
                        vouchers.sort(key=lambda v: order.index(v["key"]) if v["key"] in order else 99)
                return vouchers[0], None, True, vouchers, None

        # 4. Голая иконка без текста (Looking For / кубы / стикеры / штампы / ваучеры)!
        if not require_open_card and thumbs and self.icon_matcher.sigs:
            vis_all = self.icon_matcher.match_thumbs(thumbs, allowed_keys=None, region_order=("full", "top", "mid"), top_k=5)
            vis_items = [(sc, self.db.items[k]) for sc, k in vis_all if k in self.db.items]
            if vis_items and vis_items[0][0] <= 54.0:
                top_item = vis_items[0][1]
                cands = [it for _, it in vis_items[:4]]
                return top_item, None, (top_item["type"] != "beequip"), cands, None

        prev = " | ".join((ln[6:] if ln.startswith("__HB__") else ln) for ln in (lines or [])[:3])[:55] or "текст не найден"
        if not self.icon_matcher.sigs:
            return None, None, False, [], f"Предмет не распознан ({prev}) • Нажмите ↻ чтобы скачать иконки"
        return None, None, False, [], f"Предмет не распознан ({prev})"

    # ── Скан 1: Рамка (скриншот области — Roblox, Discord, браузер) ──
    def start_snip_scan(self):
        if self.ocr_busy or self.snip_active:
            return
        self.snip_active = True
        self.root.withdraw()
        self.root.after(90, lambda: SnipOverlay(self.root, self.T, self._on_snip_done))

    def _on_snip_done(self, rect):
        self.snip_active = False
        self.root.deiconify()
        if not rect:
            self._set_status("Выделение отменено")
            return
        x, y, w, h = rect
        self.root.after(70, lambda: self._run_exact_region_scan(x, y, w, h, "Рамка"))

    def _run_exact_region_scan(self, x, y, w, h, source):
        if self.ocr_busy:
            return
        self.ocr_busy = True
        self.status_var.set("Распознаю выделенную область…")

        def worker():
            try:
                lines, stars, ic, wv, thumbs = self._ocr_box(x, y, w, h, app_rect=None)
                item, bq_info, card_open, cands, err_msg = self._resolve_ocr_result(lines, stars, ic, wv, thumbs, source, require_open_card=False)
                if item:
                    if cands and item["category"] == "Ваучер":
                        src = "По иконке (ваучер)"
                    elif cands and bq_info is None:
                        src = "По иконке"
                    elif cands:
                        src = "Discord (статы + иконка)"
                    else:
                        src = source
                    self.ev_queue.put(("ocr_match", (item, src, bq_info, card_open, cands)))
                else:
                    self.ev_queue.put(("status", err_msg))
            except Exception as err:
                self.ev_queue.put(("status", f"Ошибка скана: {err}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    # ── Скан 2: Вставка скриншота из буфера (Ctrl+V) ──
    def _on_ctrl_v(self, _event=None):
        if self.root.focus_get() == self.search_entry:
            try:
                if self.root.clipboard_get():
                    return
            except Exception:
                pass
        if self.ocr_busy:
            return
        self.ocr_busy = True
        self.status_var.set("Распознаю картинку из буфера обмена…")

        def worker():
            try:
                lines, stars, ic, wv, thumbs = self._ocr_clipboard()
                if lines is None:
                    self.ev_queue.put(("status", "В буфере обмена нет картинки"))
                    return
                item, bq_info, card_open, cands, err_msg = self._resolve_ocr_result(lines, stars, ic, wv, thumbs, "Буфер", require_open_card=False)
                if item:
                    if cands and item["category"] == "Ваучер":
                        src = "Буфер (ваучер)"
                    elif cands and bq_info is None:
                        src = "Буфер (по иконке)"
                    elif cands:
                        src = "Буфер (статы + иконка)"
                    else:
                        src = "Буфер"
                    self.ev_queue.put(("ocr_match", (item, src, bq_info, card_open, cands)))
                else:
                    self.ev_queue.put(("status", err_msg))
            except Exception as err:
                self.ev_queue.put(("status", f"Ошибка буфера: {err}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    # ── Скан 3: Быстрый скан (кнопка / горячая клавиша / Авто) ──
    def trigger_scan(self, source="Скан"):
        if self.ocr_busy or self.snip_active:
            return
        self.ocr_busy = True
        try:
            app_rect = (
                self.root.winfo_rootx(), self.root.winfo_rooty(),
                self.root.winfo_width(), self.root.winfo_height(),
            )
        except Exception:
            app_rect = None
        cx, cy = get_cursor_pos()
        if source != "Авто":
            self.ev_queue.put(("status", "Сканирую…"))

        def worker():
            try:
                rblx = find_roblox_rect()
                vx, vy, vw, vh = get_virtual_screen_rect()
                regions = []
                if source == "Кнопка":
                    if rblx:
                        rx, ry, rw, rh = rblx
                        regions.append((rx, ry, min(rw, 470), rh))
                        regions.append((rx, ry, rw, rh))
                    else:
                        regions.append((vx, vy, vw, vh))
                else:
                    bw, bh = 540, 480
                    bx = max(vx, min(cx - bw // 2, vx + vw - bw))
                    by = max(vy, min(cy - bh // 2, vy + vh - bh))
                    regions.append((bx, by, min(bw, vw), min(bh, vh)))
                    if rblx:
                        rx, ry, rw, rh = rblx
                        regions.append((rx, ry, min(rw, 470), rh))

                last_err = "Предмет не найден"
                for rx, ry, rw, rh in regions:
                    lines, stars, ic, wv, thumbs = self._ocr_box(rx, ry, rw, rh, app_rect)
                    item, bq_info, card_open, cands, err_msg = self._resolve_ocr_result(
                        lines, stars, ic, wv, thumbs, source, require_open_card=True
                    )
                    if item:
                        src = ("Выбор ваучера" if (cands and item["category"] == "Ваучер") else ("По статам + иконке" if cands else source))
                        self.ev_queue.put(("ocr_match", (item, src, bq_info, card_open, cands)))
                        return
                    if err_msg:
                        last_err = err_msg

                if source != "Авто":
                    self.ev_queue.put(("status", last_err))
            except Exception as err:
                if source != "Авто":
                    self.ev_queue.put(("status", f"Ошибка скана: {err}"))
            finally:
                self.ocr_busy = False

        threading.Thread(target=worker, daemon=True).start()

    # ───────────── Лёгкий наблюдатель логов Roblox ─────────────
    def _init_log_positions(self):
        if not os.path.isdir(LOG_DIR):
            return
        for path in glob.glob(os.path.join(LOG_DIR, "*.log")):
            try:
                log_pos[path] = os.path.getsize(path)
                log_bufs[path] = b""
            except OSError:
                pass

    def _log_watcher(self):
        tracked, last_glob = [], 0.0
        while True:
            time.sleep(1.0)
            if not os.path.isdir(LOG_DIR):
                continue
            now = time.time()
            if now - last_glob >= 6.0:
                last_glob = now
                files = glob.glob(os.path.join(LOG_DIR, "*.log"))
                files.sort(key=lambda p: os.path.getmtime(p) if os.path.exists(p) else 0, reverse=True)
                tracked = files[:2]
                for p in tracked:
                    if p not in log_pos:
                        log_pos[p], log_bufs[p] = 0, b""
            for path in tracked:
                try:
                    size = os.path.getsize(path)
                except OSError:
                    continue
                if size <= log_pos.get(path, 0):
                    continue
                try:
                    with open(path, "rb") as f:
                        f.seek(log_pos[path])
                        data = f.read()
                except OSError:
                    continue
                log_pos[path] += len(data)
                *lines, log_bufs[path] = (log_bufs.get(path, b"") + data).split(b"\n")
                for line in lines:
                    self._handle_log_line(path, line.decode("utf-8", "replace"))

    def _handle_log_line(self, path, line):
        m = LOG_PATTERN.search(line)
        if not m:
            return
        key = (path, m.group(0))
        now = time.time()
        if now - log_last_seen.get(key, 0) < DEDUP_SECONDS:
            return
        log_last_seen[key] = now
        sticker, sid, creator_id, creation_id, ts, rid, trades, flag1 = m.groups()
        ts = int(ts)
        created = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%d/%m/%Y %H:%M:%S")
        locked = "true" if LOCK_WINDOW_START <= ts <= LOCK_WINDOW_END else "false"
        user = get_roblox_user(int(creator_id))
        self.ev_queue.put(("log_sticker", {
            "time": datetime.now().strftime("%H:%M:%S"),
            "sticker": f"{sticker} ({sid})", "sticker_name": sticker,
            "creator": user["name"], "display": user["display"],
            "creator_id": creator_id, "acc_created": user["created"],
            "number": f"#{creation_id}", "created": created,
            "trades": trades, "duped": flag1.lower(), "locked": locked,
            "rid": rid, "client": client_label(path),
        }))

    # ───────────── Обработка событий UI ─────────────
    def _poll_events(self):
        try:
            while True:
                kind, payload = self.ev_queue.get_nowait()
                if kind == "status":
                    self.status_var.set(payload)
                elif kind == "hotkey":
                    if payload == "SNIP":
                        self.start_snip_scan()
                    elif payload == "SCAN":
                        self.trigger_scan("Клавиша")
                elif kind == "db_loaded":
                    data, is_auto = payload
                    self.db.load_from_dict(data)
                    if self.current_item:
                        fresh = self.db.items.get(self.current_item["key"])
                        if fresh:
                            self.show_item(
                                fresh, source="Обновлено", log_meta=self.current_log_meta,
                                add_recent=False, preserve_state=True, candidates=self.inferred_candidates,
                            )
                    self._set_status("Цены автообновлены!" if is_auto else "Цены обновлены!")
                elif kind == "db_up_to_date":
                    self._set_status("Цены уже актуальные (Shift+↻ — перекачать)")
                elif kind == "icons_ready":
                    self._set_status(f"Иконки готовы ({payload})")
                elif kind == "refresh_done":
                    self._set_refresh_btn_state(False)
                elif kind == "app_update_ready":
                    self._on_app_update_ready(payload)
                elif kind == "app_update_manual_result":
                    if self.update_dialog and self.update_dialog.win.winfo_exists():
                        self.update_dialog.on_manual_result(payload)
                elif kind == "live_prices_synced":
                    ok, is_manual = payload
                    if ok and self.current_item:
                        self.show_item(
                            self.current_item, source="Live", log_meta=self.current_log_meta,
                            add_recent=False, preserve_state=True, candidates=self.inferred_candidates,
                        )
                    if is_manual:
                        msg = (
                            "Live market prices synced!" if (ok and CURRENT_LANG == "en")
                            else ("Живые цены обновлены!" if ok else ("Live sync failed" if CURRENT_LANG == "en" else "Нет связи с живыми ценами"))
                        )
                        self._set_status(msg)
                    elif ok:
                        self._set_status()
                elif kind == "ocr_match":
                    item, source, bq_info, card_open, cands = payload
                    self.show_item(item, source=source, bq_info=bq_info, card_open=card_open, candidates=cands)
                    self._set_status(f"Готово ({source}): {item['name']}")
                elif kind == "log_sticker":
                    self._process_log_sticker(payload)
        except queue.Empty:
            pass
        self.root.after(150, self._poll_events)

    def _append_classic_entry(self, meta):
        self.classic_history.append(meta)
        tags = ["odd" if len(self.classic_history) % 2 else "even"]
        if meta["duped"] == "true" or meta["locked"] == "true":
            tags.append("flagged")
        iid = self.cl_tree.insert("", 0, values=[meta[k] for k, _, _ in CLASSIC_FIELDS], tags=tags)
        self.classic_entries[iid] = meta
        self.cl_tree.yview_moveto(0)
        self._classic_show_card(meta)

    def _process_log_sticker(self, meta):
        item = self.db.find_exact_or_fuzzy(meta["sticker_name"], min_score=0.68)
        meta["price"] = item["price_pretty"] if item else "Нет в прайсе"
        self._append_classic_entry(meta)
        if not item:
            item = {
                "key": norm_compact(meta["sticker_name"]), "name": meta["sticker_name"],
                "type": "sticker", "category": "Стикер",
                "price_raw": "—", "price_disp": "—", "price_pretty": "Нет в прайсе",
                "low": None, "high": None, "demand": "—", "is_per_sign": False,
                "subtables": [], "unwaxed_grid": [], "unwaxed_by_pot": {}, "unwaxed_matrix": None,
                "raw_rows": [], "notes": [], "legend": [],
            }
        self.show_item(item, source="Лог Roblox", log_meta=meta)
        self._set_status(f"Стикер: {meta['sticker']} — {meta['price']}")

    # ───────────── Отображение карточки ─────────────
    def show_item(self, item, source="Поиск", log_meta=None, bq_info=None, card_open=True, add_recent=True, preserve_state=False, candidates=None):
        T = self.T
        self.current_item = item
        self.current_log_meta = log_meta
        self.last_ocr_bq_info = bq_info
        self.inferred_candidates = candidates or []
        self._show_candidate_bar(self.inferred_candidates)

        self.c_cat.set(f"{tr_cat(item['category']).upper()}  •  {source.upper()}")
        self.c_name.set(item["name"])

        if item["type"] == "beequip":
            self.btn_toggle_tbl.configure(state="normal")
            self.bq_panel.pack(fill="x", padx=10, pady=(0, 8), before=self.recent_frame)
            if self.table_visible:
                self.raw_tbl_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6), before=self.recent_frame)

            req_rule = REQUIRED_ABILITY_RULES.get(item["key"])
            if not preserve_state:
                if bq_info:
                    w = bq_info.get("waxes")
                    wtypes = list(bq_info.get("wax_types") or [])
                    if w == 0:
                        self.bq_wax_mode, self.bq_waxes_num = "unwaxed", 0
                        self.bq_wax_slots = ["", "", "", "", ""]
                    elif w is not None and 1 <= w <= 4:
                        self.bq_wax_mode, self.bq_waxes_num = "partial", w
                        filled = (wtypes + ["hard"] * 5)[:w]
                        self.bq_wax_slots = filled + [""] * (5 - w)
                    else:
                        self.bq_wax_mode, self.bq_waxes_num = "waxed", 5
                        self.bq_wax_slots = (wtypes + ["hard"] * 5)[:5]
                    self.bq_pot = bq_info["pot"] if bq_info.get("pot") is not None else 3
                    si, ri, ci = find_best_cell_for_ocr(item, bq_info)
                    self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx = si, ri, ci
                    self.bq_unw_stat_idx = find_best_unwaxed_stat_for_ocr(item, bq_info)
                    self.req_ab_var.set(check_required_ability(req_rule[0], bq_info["abilities"]) if req_rule else True)
                else:
                    self.bq_wax_mode, self.bq_waxes_num = "waxed", 5
                    self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
                    self.bq_pot = 3
                    self.bq_sub_idx = self.bq_row_idx = self.bq_col_idx = self.bq_unw_stat_idx = 0
                    self.req_ab_var.set(False if req_rule else True)

            if req_rule:
                self.req_ab_chk.configure(text=req_rule[1])
                self.req_ab_frame.pack(fill="x", padx=10, pady=(8, 0), before=self.bq_panel.winfo_children()[1])
            else:
                self.req_ab_frame.pack_forget()

            self._populate_beequip_controls(item)
            self._fill_raw_table(item)
            warn = None if card_open else (
                "Stats not visible in screenshot — pick them manually below."
                if CURRENT_LANG == "en"
                else "На скрине не видны статы — выберите их вручную ниже."
            )
            self._recalc_beequip_card(ocr_tags=(bq_info["tags"] if bq_info else None), extra_warn=warn)
            if add_recent and self.current_eval:
                state = {
                    "wax_mode": self.bq_wax_mode, "waxes_num": self.bq_waxes_num,
                    "wax_slots": list(self.bq_wax_slots),
                    "pot": self.bq_pot, "sub": self.bq_sub_idx,
                    "row": self.bq_row_idx, "col": self.bq_col_idx,
                    "unw_stat": self.bq_unw_stat_idx,
                    "req_ab": self.req_ab_var.get(),
                }
                self._push_recent(item, self.current_eval["price_str"], self.current_eval["label"], state)
        else:
            self.bq_panel.pack_forget()
            self.raw_tbl_frame.pack_forget()
            self.ev_box.pack_forget()
            self.table_visible = False
            self.btn_toggle_tbl.configure(text=tr("btn_tbl_show"), state="disabled")

            # Check Live Market Override (prices_live.json) vs Google Sheet price
            ov = get_live_override(item["key"])
            disp_lo, disp_hi = item["low"], item["high"]
            disp_price = item["price_pretty"]
            disp_dem = item["demand"]
            trend_badge = ""
            live_note = ""
            if ov and ov.get("low") is not None:
                disp_lo = float(ov["low"])
                disp_hi = float(ov.get("high", disp_lo))
                disp_price = fmt_signs(disp_lo, disp_hi)
                if ov.get("demand"):
                    disp_dem = str(ov["demand"])
                t_dir = str(ov.get("trend") or "").lower()
                if t_dir == "down":
                    trend_badge = tr("trend_down")
                elif t_dir == "up":
                    trend_badge = tr("trend_up")
                elif t_dir == "stable":
                    trend_badge = tr("trend_stable")
                live_note = str(ov.get("note") or "")
                self.c_stat_title.set(f"{tr('live_market_title')}  ({tr('sheet_ref')}: {item['price_pretty']})")
                self.c_stat_title_lbl.pack(fill="x", before=self.c_price_lbl)
            else:
                self.c_stat_title_lbl.pack_forget()

            self.c_badges.set(trend_badge)
            self.turp_box.pack_forget()
            self.c_price_lbl.configure(font=(FONT, 22, "bold"), fg=T[price_color_key(disp_lo, disp_hi)])
            self.c_price.set(disp_price)
            dem_txt, dem_ck = pretty_demand(disp_dem)
            self.c_demand.set(f"{tr('demand')}: {dem_txt}" if dem_txt != "—" else "")
            self.c_demand_lbl.configure(fg=T[dem_ck])
            self.c_demand_lbl.pack(side="right", pady=(9, 0))

            self.current_eval = {
                "price_str": disp_price,
                "trade_disp": disp_price,
                "lo": disp_lo, "hi": disp_hi,
                "label": item["name"],
            }

            if log_meta:
                fl = []
                if log_meta["duped"] == "true":
                    fl.append("DUPED!")
                if log_meta["locked"] == "true":
                    fl.append("LOCKED!")
                clean_tag = "Clean sticker" if CURRENT_LANG == "en" else "Чистый стикер"
                self.c_why.set(f"Creator: {log_meta['creator']} • Trades: {log_meta['trades']}" + (f" • {' '.join(fl)}" if fl else f" • {clean_tag}"))
                self.c_why_lbl.configure(fg=T["RED"] if fl else T["GREEN"])
                self.c_extra.set(f"Created: {log_meta['created']} UTC" + (f" • {live_note}" if live_note else ""))
                self.mini_sub.set(self.c_why.get())
            else:
                cat_disp = tr_cat(item["category"])
                if ov and ov.get("low") is not None:
                    self.c_why.set(f"{cat_disp} — {tr('live_market_title')}: {disp_price} ({tr('sheet_ref')}: {item['price_pretty']})")
                else:
                    self.c_why.set(f"{cat_disp} — {disp_price}")
                self.c_why_lbl.configure(fg=T["TEXT"])
                self.c_extra.set(
                    live_note or (
                        "Click a sticker in Roblox to inspect creator, trades & Duped/Locked flags."
                        if CURRENT_LANG == "en"
                        else "Кликните на стикер в игре, чтобы проверить создателя и флаги Duped / Locked."
                    )
                )
                self.mini_sub.set(f"{cat_disp} • {dem_txt}")

            self.mini_title.set(item["name"])
            self.mini_price.set(disp_price)
            if add_recent:
                self._push_recent(item, disp_price, tr_cat(item["category"]))

    def _populate_beequip_controls(self, item):
        self._suppress_cb = True
        subs = item.get("subtables", [])
        if len(subs) > 1:
            self.cb_sub["values"] = [s["title"] for s in subs]
            self.bq_sub_idx = min(self.bq_sub_idx, len(subs) - 1)
            self.cb_sub.current(self.bq_sub_idx)
            self.sub_row_frame.pack(fill="x", pady=(0, 4))
        else:
            self.sub_row_frame.pack_forget()
            self.bq_sub_idx = 0
        self._populate_row_col_combos(item)
        um = item.get("unwaxed_matrix")
        if um and um.get("stats"):
            u_vals = [expand_stat_readable(s) for s in um["stats"]]
            self.cb_unw["values"] = u_vals
            self.bq_unw_stat_idx = min(self.bq_unw_stat_idx, len(u_vals) - 1)
            self.cb_unw.current(self.bq_unw_stat_idx)
        else:
            self.cb_unw["values"] = []
            self.bq_unw_stat_idx = 0
        self._suppress_cb = False

    def _populate_row_col_combos(self, item):
        subs = item.get("subtables", [])
        if not subs:
            self.row_pick_frame.pack_forget()
            self.col_pick_frame.pack_forget()
            return
        sub = subs[min(self.bq_sub_idx, len(subs) - 1)]
        r_vals = [expand_stat_readable(r[0]) for r in sub["rows"]]
        c_vals = [expand_stat_readable(c) for c in sub["cols"]]

        if len(r_vals) > 1:
            self.cb_row["values"] = r_vals
            self.bq_row_idx = min(self.bq_row_idx, len(r_vals) - 1)
            self.cb_row.current(self.bq_row_idx)
            self.row_pick_frame.pack(fill="x", pady=(0, 4))
        else:
            self.bq_row_idx = 0
            self.row_pick_frame.pack_forget()

        if len(c_vals) > 1:
            self.cb_col["values"] = c_vals
            self.bq_col_idx = min(self.bq_col_idx, len(c_vals) - 1)
            self.cb_col.current(self.bq_col_idx)
            self.col_pick_frame.pack(fill="x", pady=(0, 0))
        else:
            self.bq_col_idx = 0
            self.col_pick_frame.pack_forget()

    def _sync_wax_mode_from_slots(self):
        used = sum(1 for s in self.bq_wax_slots if s)
        self.bq_waxes_num = used
        if used == 0:
            self.bq_wax_mode = "unwaxed"
        elif used >= 5:
            self.bq_wax_mode = "waxed"
        else:
            self.bq_wax_mode = "partial"

    def _refresh_bq_buttons(self):
        T = self.T
        for wk, b in self.wax_btns.items():
            b.configure(bg=T["GOLD"] if wk == self.bq_wax_mode else T["PANEL_ALT"],
                        fg=T["BG"] if wk == self.bq_wax_mode else T["MUTED"])
        for p, b in self.pot_btns.items():
            b.configure(bg=T["PRIMARY"] if p == self.bq_pot else T["PANEL_ALT"],
                        fg=T["BG"] if p == self.bq_pot else T["MUTED"])

        # Style 5 interactive wax slot buttons by wax type
        slot_styles = {
            "": ("·", T["PANEL_ALT"], T["MUTED"]),
            "caustic": ("🟣 Caustic", T["PURPLE"], T["BG"]),
            "hard": ("🟠 Hard", "#d97706", T["BG"]),
            "soft": ("🟡 Soft", T["GOLD"], T["BG"]),
            "swirled": ("🔵 Swirl", T["PRIMARY"], T["BG"]),
            "other": ("🟢 Wax", T["GREEN"], T["BG"]),
        }
        for i, sb in enumerate(self.wax_slot_btns):
            wt = self.bq_wax_slots[i] if i < len(self.bq_wax_slots) else ""
            lbl, bg, fg = slot_styles.get(wt, slot_styles["other"])
            sb.configure(text=lbl, bg=bg, fg=fg)

        has_unw_stats = bool(self.current_item and self.current_item.get("unwaxed_matrix") and self.current_item["unwaxed_matrix"].get("stats"))
        if self.bq_wax_mode == "unwaxed":
            self.stat_pickers_box.pack_forget()
            if has_unw_stats:
                self.unw_pick_frame.pack(fill="x", padx=12, pady=(0, 9))
            else:
                self.unw_pick_frame.pack_forget()
        else:
            self.unw_pick_frame.pack_forget()
            self.stat_pickers_box.pack(fill="x", padx=12, pady=(0, 9))

    def _set_wax_preset(self, preset):
        if preset == "unwaxed":
            self.bq_wax_slots = ["", "", "", "", ""]
        elif preset == "1caustic":
            self.bq_wax_slots = ["caustic", "", "", "", ""]
        else:
            self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
        self._sync_wax_mode_from_slots()
        self._recalc_beequip_card()

    def _cycle_wax_slot(self, idx):
        order = ["", "caustic", "hard", "soft", "swirled"]
        cur = self.bq_wax_slots[idx] if idx < len(self.bq_wax_slots) else ""
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else ""
        self.bq_wax_slots[idx] = nxt
        self._sync_wax_mode_from_slots()
        self._recalc_beequip_card()

    def _set_wax_mode(self, mode):
        self._set_wax_preset("1caustic" if mode == "partial" else mode)

    def copy_current_for_discord(self):
        if not self.current_item or not self.current_eval:
            return
        it = self.current_item
        ev = self.current_eval
        if it["type"] == "beequip":
            used = sum(1 for s in self.bq_wax_slots if s)
            c_cnt = sum(1 for s in self.bq_wax_slots if s == "caustic")
            wax_desc = "0/5 Unwaxed" if used == 0 else (f"{used}/5 ({c_cnt} Caustic)" if c_cnt else f"{used}/5 Waxed")
            line = f"{it['name']} • {self.bq_pot}★ • {wax_desc} • Est: {ev['trade_disp']}"
            if ev.get("wax_ev"):
                line += f" ({ev['wax_ev']['rem']} open slots)"
        else:
            line = f"{it['name']} • Est: {ev['trade_disp']}"
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(line)
            self._set_status(tr("copied"))
        except Exception:
            pass

    def _set_pot(self, p):
        self.bq_pot = p
        self._recalc_beequip_card()

    def _on_req_ab_toggle(self):
        self._recalc_beequip_card()

    def _on_sub_select(self, _e=None):
        self.cb_sub.selection_clear()
        if self._suppress_cb or not self.current_item:
            return
        self.bq_sub_idx = max(0, self.cb_sub.current())
        self.bq_row_idx = self.bq_col_idx = 0
        self._suppress_cb = True
        self._populate_row_col_combos(self.current_item)
        self._suppress_cb = False
        self._recalc_beequip_card()

    def _on_stat_combo_change(self, _e=None):
        self.cb_row.selection_clear()
        self.cb_col.selection_clear()
        if self._suppress_cb or not self.current_item:
            return
        if self.cb_row["values"]:
            self.bq_row_idx = max(0, self.cb_row.current())
        if self.cb_col["values"]:
            self.bq_col_idx = max(0, self.cb_col.current())
        self._recalc_beequip_card()

    def _on_unw_stat_change(self, _e=None):
        self.cb_unw.selection_clear()
        if self._suppress_cb or not self.current_item:
            return
        if self.cb_unw["values"]:
            self.bq_unw_stat_idx = max(0, self.cb_unw.current())
        self._recalc_beequip_card()

    def _recalc_beequip_card(self, ocr_tags=None, extra_warn=None):
        if not self.current_item or self.current_item["type"] != "beequip":
            return
        T = self.T
        self._refresh_bq_buttons()
        ev = evaluate_beequip(
            self.current_item, self.bq_wax_mode, self.bq_pot,
            self.bq_sub_idx, self.bq_row_idx, self.bq_col_idx,
            waxes_count=self.bq_waxes_num, has_req_ability=self.req_ab_var.get(),
            unw_stat_idx=self.bq_unw_stat_idx, wax_slots=self.bq_wax_slots,
        )
        self.current_eval = ev

        stars = "★" * self.bq_pot + "☆" * (5 - self.bq_pot)
        wb = "0/5" if self.bq_wax_mode == "unwaxed" else ("5/5" if self.bq_wax_mode == "waxed" else f"{self.bq_waxes_num}/5")
        c_cnt = sum(1 for s in self.bq_wax_slots if s == "caustic")
        w_lbl = "Waxes" if CURRENT_LANG == "en" else "Воски"
        c_sfx = f" ({c_cnt}C)" if c_cnt > 0 else ""
        self.c_badges.set(f"{stars}  •  {w_lbl} {wb}{c_sfx}")

        self.c_demand_lbl.pack_forget()
        self.c_demand.set("")

        # Left block: primary value (Stats / Unwaxed)
        self.c_stat_title.set(ev["stat_title"])
        self.c_stat_title_lbl.pack(fill="x", before=self.c_price_lbl)
        self.c_price.set(ev["stat_price_str"])
        self.c_price_lbl.configure(
            font=(FONT, 19 if ev["show_turp"] else 22, "bold"),
            fg=T[ev["stat_color_key"]],
        )

        # Right block: Turpentine value
        if ev["show_turp"]:
            self.c_turp_title.set(ev["turp_title"])
            self.c_turp_price.set(ev["turp_price_str"])
            t_fg = T[ev["turp_color_key"]]
            self.c_turp_title_lbl.configure(fg=T["GREEN"] if ev["turp_better"] else T["MUTED"])
            self.c_turp_price_lbl.configure(fg=t_fg)
            self.turp_box.configure(highlightbackground=T["GREEN"] if ev["turp_better"] else T["BORDER"])
            self.turp_box.pack(side="right", padx=(8, 0), pady=(1, 1))
        else:
            self.turp_box.pack_forget()

        # Caustic / Gamble EV callout box
        wev = ev.get("wax_ev")
        if wev:
            self.c_ev_badge.set(wev["badge"])
            self.c_ev_price.set(wev["ev_str"])
            self.c_ev_detail.set(wev["detail"])
            if not self.ev_box.winfo_ismapped():
                self.ev_box.pack(fill="x", padx=14, pady=(0, 8), before=self.why_box)
        else:
            self.ev_box.pack_forget()

        self.c_why.set(ev["why"])
        self.c_why_lbl.configure(fg=T["TEXT"])
        extra_lines = [ev["extra"]]
        if extra_warn:
            extra_lines.append(extra_warn)
        elif ocr_tags:
            extra_lines.append("OCR: " + " • ".join(ocr_tags))
        if self.settings.get("scan_debug") and self.last_ocr_bq_info:
            dbg = self.last_ocr_bq_info
            extra_lines.append(
                f"[DEBUG] pot={dbg.get('pot')} waxes={dbg.get('waxes')} types={dbg.get('wax_types')} "
                f"hb={dbg.get('hb_stats')} abs={sorted(dbg.get('abilities') or [])}"
            )
        self.c_extra.set("\n".join(extra_lines))

        self.mini_title.set(f"{self.current_item['name']} ({self.bq_pot}★)")
        self.mini_price.set(ev["mini_price"])
        self.mini_sub.set(wev["badge"] if wev else ev["why"])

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
            self.raw_tree.column(cid, width=max(62, min(140, len(ht) * 8 + 14)), minwidth=48, anchor="w", stretch=False)
        for idx, r in enumerate(rows[1:], start=1):
            self.raw_tree.insert("", "end", values=r + [""] * (max_c - len(r)), tags=("odd" if idx % 2 else "even",))

    # ───────────── Недавние предметы ─────────────
    def _push_recent(self, item, price_str, info_str, state=None):
        children = self.recent_tree.get_children()
        if children:
            top = self.recent_map.get(children[0])
            if top and top["item"]["key"] == item["key"]:
                self.recent_tree.item(children[0], values=(item["name"], price_str, info_str))
                top["state"] = state
                return
        stripe = "odd" if len(children) % 2 else "even"
        iid = self.recent_tree.insert("", 0, values=(item["name"], price_str, info_str), tags=(stripe,))
        self.recent_map[iid] = {"item": item, "state": state}
        if len(children) >= 25:
            old = children[-1]
            self.recent_tree.delete(old)
            self.recent_map.pop(old, None)

    def _on_recent_select(self, _e=None):
        sel = self.recent_tree.selection()
        if not sel or sel[0] not in self.recent_map:
            return
        rec = self.recent_map[sel[0]]
        st = rec.get("state")
        if st and rec["item"]["type"] == "beequip":
            self.bq_wax_mode = st["wax_mode"]
            self.bq_waxes_num = st["waxes_num"]
            if st.get("wax_slots"):
                self.bq_wax_slots = list(st["wax_slots"])[:5]
            else:
                self.bq_wax_slots = ["hard"] * self.bq_waxes_num + [""] * max(0, 5 - self.bq_waxes_num)
            self.bq_pot = st["pot"]
            self.bq_sub_idx = st["sub"]
            self.bq_row_idx = st["row"]
            self.bq_col_idx = st["col"]
            self.bq_unw_stat_idx = st.get("unw_stat", 0)
            self.req_ab_var.set(st["req_ab"])
            self.show_item(rec["item"], source="Recent", add_recent=False, preserve_state=True)
        else:
            self.show_item(rec["item"], source="Recent", add_recent=False)

    def delete_selected_recent(self, _e=None):
        sel = [i for i in self.recent_tree.selection() if i in self.recent_map]
        for iid in sel:
            self.recent_tree.delete(iid)
            self.recent_map.pop(iid, None)
        if sel:
            self._set_status("Удалено из недавних")

    def clear_recent(self):
        self.recent_tree.delete(*self.recent_tree.get_children())
        self.recent_map.clear()
        self._set_status("Список недавних предметов очищен")

    # ───────────── Поиск ─────────────
    def _on_search_change(self, _e=None):
        if getattr(self, "_has_placeholder", False):
            return
        q = self.search_var.get().strip()
        if not q:
            self.suggest_list.place_forget()
            return
        matches = self.db.search_list(q, limit=8)
        self.suggest_items = matches
        self.suggest_list.delete(0, "end")
        if not matches:
            self.suggest_list.place_forget()
            return
        for it in matches:
            self.suggest_list.insert("end", f"{it['name']}  [{it['category']}]  •  {it['price_pretty']}")
        x = self.search_box.winfo_rootx() - self.root.winfo_rootx()
        y = self.search_box.winfo_rooty() - self.root.winfo_rooty() + self.search_box.winfo_height() + 2
        self.suggest_list.place(x=max(10, x - 90), y=y, width=min(440, max(290, self.search_box.winfo_width() + 160)))
        self.suggest_list.lift()

    def _on_search_enter(self, _e=None):
        if self.suggest_items:
            self._pick_suggest(0)

    def _focus_suggest(self, _e=None):
        if self.suggest_items:
            self.suggest_list.focus_set()
            self.suggest_list.selection_set(0)

    def _on_suggest_click(self, _e=None):
        sel = self.suggest_list.curselection()
        if sel:
            self._pick_suggest(sel[0])

    def _pick_suggest(self, idx):
        item = self.suggest_items[idx]
        self.suggest_list.place_forget()
        self._has_placeholder = False
        self.search_entry.configure(fg=self.T["TEXT"])
        self.search_var.set(item["name"])
        if self.active_view != "values":
            self.switch_view("values")
        self.show_item(item, source="Поиск")

    # ───────────── Методы Старого окна ─────────────
    def _classic_show_card(self, e):
        T = self.T
        self.cl_title.set(e["sticker"])
        self.cl_price.set(e.get("price", "—"))
        for k, var in self.cl_vars.items():
            var.set(e.get(k, "—"))
        for fk in ("duped", "locked"):
            self.cl_lbls[fk].configure(fg=T["RED"] if e.get(fk) == "true" else T["GREEN"])

    def _classic_current(self):
        sel = self.cl_tree.selection()
        if sel and sel[0] in self.classic_entries:
            return self.classic_entries[sel[0]]
        return self.classic_history[-1] if self.classic_history else None

    def _classic_on_select(self, _e=None):
        e = self._classic_current()
        if e:
            self._classic_show_card(e)

    def _classic_show_menu(self, event):
        iid = self.cl_tree.identify_row(event.y)
        if not iid:
            return
        if iid not in self.cl_tree.selection():
            self.cl_tree.selection_set(iid)
        self.cl_tree.focus(iid)
        try:
            self.cl_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.cl_menu.grab_release()

    def classic_copy_row(self):
        e = self._classic_current()
        if not e:
            return
        txt = "\n".join(f"{lbl}: {e.get(k, '—')}" for k, lbl, _ in CLASSIC_FIELDS)
        self.root.clipboard_clear()
        self.root.clipboard_append(txt)
        self._set_status("Строка скопирована")

    def classic_copy_field(self, key, label):
        e = self._classic_current()
        if not e:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(str(e.get(key, "")))
        self._set_status(f"Скопирован {label}")

    def classic_open_profile(self):
        e = self._classic_current()
        if e and str(e.get("creator_id", "")).isdigit():
            webbrowser.open(f"https://www.roblox.com/users/{int(e['creator_id'])}/profile")

    def classic_delete_row(self):
        sel = [i for i in self.cl_tree.selection() if i in self.classic_entries]
        for iid in sel:
            e = self.classic_entries.pop(iid)
            self.classic_history[:] = [h for h in self.classic_history if h is not e]
            self.cl_tree.delete(iid)
        if self.classic_history:
            self._classic_show_card(self.classic_history[-1])
        else:
            self.cl_title.set("Ожидание клика по стикеру…")
            self.cl_price.set("—")
            for v in self.cl_vars.values():
                v.set("—")

    def classic_clear(self):
        self.cl_tree.delete(*self.cl_tree.get_children())
        self.classic_entries.clear()
        self.classic_history.clear()
        self.cl_title.set("Ожидание клика по стикеру…")
        self.cl_price.set("—")
        for v in self.cl_vars.values():
            v.set("—")

    def classic_export_csv(self):
        if not self.classic_history:
            self._set_status("История стикеров пуста")
            return
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".csv",
            initialfile=f"stickers_{datetime.now().strftime('%Y-%m-%d_%H-%M')}.csv",
            filetypes=[("CSV файл", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([lbl for _, lbl, _ in CLASSIC_FIELDS])
            for e in self.classic_history:
                w.writerow([e.get(k, "") for k, _, _ in CLASSIC_FIELDS])
        self._set_status(f"Экспортировано: {len(self.classic_history)}")

    # ───────────── Калькулятор трейда ─────────────
    def add_current_to_trade(self, side):
        if not self.current_item or not self.current_eval:
            return
        ev, it = self.current_eval, self.current_item
        name = f"{it['name']} ({ev['label']})" if it["type"] == "beequip" else it["name"]
        lo = ev["lo"] if ev["lo"] is not None else 0.0
        hi = ev["hi"] if ev["hi"] is not None else lo
        disp = ev.get("trade_disp") or ev["price_str"]
        rec = {"name": name, "disp": disp, "low": lo, "high": hi}
        if side == "give":
            self.trade_give.append(rec)
            self.give_tree.insert("", "end", values=(name, disp))
        else:
            self.trade_get.append(rec)
            self.get_tree.insert("", "end", values=(name, disp))
        self._recalc_trade()
        self._set_status(f"+ {'Отдаю' if side == 'give' else 'Получаю'}: {name}")

    def remove_trade_item(self, side):
        tree = self.give_tree if side == "give" else self.get_tree
        arr = self.trade_give if side == "give" else self.trade_get
        sel = tree.selection()
        if not sel:
            return
        idx = tree.index(sel[0])
        tree.delete(sel[0])
        if 0 <= idx < len(arr):
            arr.pop(idx)
        self._recalc_trade()

    def clear_trade(self):
        self.trade_give.clear()
        self.trade_get.clear()
        self.give_tree.delete(*self.give_tree.get_children())
        self.get_tree.delete(*self.get_tree.get_children())
        self._recalc_trade()

    def _recalc_trade(self):
        T = self.T
        g_lo, g_hi = sum(x["low"] for x in self.trade_give), sum(x["high"] for x in self.trade_give)
        r_lo, r_hi = sum(x["low"] for x in self.trade_get), sum(x["high"] for x in self.trade_get)
        self.give_sum_var.set(f"{tr('trade_total')}: {fmt_signs(g_lo, g_hi)}")
        self.get_sum_var.set(f"{tr('trade_total')}: {fmt_signs(r_lo, r_hi)}")
        if not self.trade_give and not self.trade_get:
            self.trade_verdict.set(tr("trade_init"))
            self.trade_verdict_lbl.configure(fg=T["GOLD"])
            return
        g_mid, r_mid = (g_lo + g_hi) / 2, (r_lo + r_hi) / 2
        diff = r_mid - g_mid
        pct = (diff / g_mid * 100) if g_mid > 0 else 0
        if abs(diff) <= max(0.25, g_mid * 0.05):
            v, c = ("FAIR — Even trade" if CURRENT_LANG == "en" else "FAIR — Ровный трейд"), T["GOLD"]
        elif diff > 0:
            v, c = f"WIN (+{fmt_num(diff)} signs / +{pct:.0f}%)", T["GREEN"]
        else:
            v, c = f"LOSE ({fmt_num(diff)} signs / {pct:.0f}%)", T["RED"]
        self.trade_verdict.set(("Verdict: " if CURRENT_LANG == "en" else "Итог: ") + v)
        self.trade_verdict_lbl.configure(fg=c)

    def _toggle_topmost(self):
        self.root.attributes("-topmost", self.topmost_var.get())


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


# ───────────── Мгновенный нативный Win32 оверлей выделения области (0ms латентность, без конфликта с WebView2) ─────────────
def run_native_snip_overlay(hint_text="Drag around a card in Roblox or Discord  •  Esc / Right-click to cancel"):
    """
    Создаёт полупрозрачное полноэкранное Win32-окно поверх всех мониторов (в текущем потоке).
    Возвращает (x, y, w, h) в экранных координатах или None при отмене.
    """
    u32 = ctypes.windll.user32
    g32 = ctypes.windll.gdi32
    k32 = ctypes.windll.kernel32

    WNDPROC = ctypes.WINFUNCTYPE(
        ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t
    )

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint), ("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC),
            ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", ctypes.c_void_p),
            ("hIcon", ctypes.c_void_p), ("hCursor", ctypes.c_void_p), ("hbrBackground", ctypes.c_void_p),
            ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p), ("hIconSm", ctypes.c_void_p),
        ]

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [
            ("hdc", ctypes.c_void_p), ("fErase", ctypes.c_int), ("rcPaint", RECT),
            ("fRestore", ctypes.c_int), ("fIncUpdate", ctypes.c_int), ("rgbReserved", ctypes.c_byte * 32),
        ]

    u32.DefWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    u32.DefWindowProcW.restype = ctypes.c_ssize_t
    u32.CreateWindowExW.argtypes = [
        ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
    ]
    u32.CreateWindowExW.restype = ctypes.c_void_p
    u32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    u32.RegisterClassExW.restype = ctypes.c_ushort
    u32.UnregisterClassW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p]
    u32.BeginPaint.argtypes = [ctypes.c_void_p, ctypes.POINTER(PAINTSTRUCT)]
    u32.BeginPaint.restype = ctypes.c_void_p
    u32.EndPaint.argtypes = [ctypes.c_void_p, ctypes.POINTER(PAINTSTRUCT)]
    u32.FillRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(RECT), ctypes.c_void_p]
    u32.InvalidateRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
    u32.SetLayeredWindowAttributes.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_ubyte, ctypes.c_uint]
    u32.SetCapture.argtypes = [ctypes.c_void_p]
    u32.DestroyWindow.argtypes = [ctypes.c_void_p]
    u32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
    u32.LoadCursorW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u32.LoadCursorW.restype = ctypes.c_void_p
    k32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    k32.GetModuleHandleW.restype = ctypes.c_void_p
    g32.CreateSolidBrush.argtypes = [ctypes.c_uint]
    g32.CreateSolidBrush.restype = ctypes.c_void_p
    g32.CreatePen.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    g32.CreatePen.restype = ctypes.c_void_p
    g32.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    g32.SelectObject.restype = ctypes.c_void_p
    g32.DeleteObject.argtypes = [ctypes.c_void_p]
    g32.GetStockObject.argtypes = [ctypes.c_int]
    g32.GetStockObject.restype = ctypes.c_void_p
    g32.Rectangle.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    g32.SetBkMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
    g32.SetTextColor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    g32.TextOutW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_wchar_p, ctypes.c_int]
    g32.CreateFontW.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
        ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_wchar_p,
    ]
    g32.CreateFontW.restype = ctypes.c_void_p

    vx, vy, vw, vh = get_virtual_screen_rect()
    prim_w = u32.GetSystemMetrics(0)
    hinst = k32.GetModuleHandleW(None)
    cls_name = f"BSSSnipOverlay_{os.getpid()}_{threading.get_ident()}"

    state = {"down": False, "x0": 0, "y0": 0, "x1": 0, "y1": 0, "result": None}
    bg_brush = g32.CreateSolidBrush(0x0014100D)  # BGR dark slate
    fill_brush = g32.CreateSolidBrush(0x00F26558)  # BGR Blurple (#5865f2)
    pen = g32.CreatePen(0, 3, 0x0042B9F5)  # BGR Gold (#f5b942)
    font = g32.CreateFontW(-20, 0, 0, 0, 700, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")

    def _xy(lparam):
        x = ctypes.c_short(lparam & 0xFFFF).value
        y = ctypes.c_short((lparam >> 16) & 0xFFFF).value
        return x, y

    def wnd_proc(hwnd, msg, wparam, lparam):
        if msg == 0x0201:  # WM_LBUTTONDOWN
            x, y = _xy(lparam)
            state["down"] = True
            state["x0"] = state["x1"] = x
            state["y0"] = state["y1"] = y
            u32.SetCapture(hwnd)
            u32.InvalidateRect(hwnd, None, 1)
            return 0
        elif msg == 0x0200 and state["down"]:  # WM_MOUSEMOVE
            x, y = _xy(lparam)
            state["x1"], state["y1"] = x, y
            u32.InvalidateRect(hwnd, None, 1)
            return 0
        elif msg == 0x0202 and state["down"]:  # WM_LBUTTONUP
            x, y = _xy(lparam)
            state["down"] = False
            u32.ReleaseCapture()
            rx1, ry1 = min(state["x0"], x), min(state["y0"], y)
            rx2, ry2 = max(state["x0"], x), max(state["y0"], y)
            rw, rh = rx2 - rx1, ry2 - ry1
            if rw >= 24 and rh >= 24:
                state["result"] = (vx + rx1, vy + ry1, rw, rh)
            u32.DestroyWindow(hwnd)
            return 0
        elif msg == 0x0204 or (msg == 0x0100 and wparam == 0x1B):  # WM_RBUTTONDOWN / ESC
            state["result"] = None
            u32.DestroyWindow(hwnd)
            return 0
        elif msg == 0x000F:  # WM_PAINT
            ps = PAINTSTRUCT()
            hdc = u32.BeginPaint(hwnd, ctypes.byref(ps))
            rc = RECT(0, 0, vw, vh)
            u32.FillRect(hdc, ctypes.byref(rc), bg_brush)
            old_f = g32.SelectObject(hdc, font)
            g32.SetBkMode(hdc, 1)  # TRANSPARENT
            g32.SetTextColor(hdc, 0x0042B9F5)  # Gold
            hx = max(20, (prim_w // 2) - vx - 280)
            hy = max(20, 42 - vy)
            g32.TextOutW(hdc, hx, hy, hint_text, len(hint_text))
            if state["down"]:
                rx1, ry1 = min(state["x0"], state["x1"]), min(state["y0"], state["y1"])
                rx2, ry2 = max(state["x0"], state["x1"]), max(state["y0"], state["y1"])
                sel_rc = RECT(rx1, ry1, rx2, ry2)
                u32.FillRect(hdc, ctypes.byref(sel_rc), fill_brush)
                old_p = g32.SelectObject(hdc, pen)
                old_b = g32.SelectObject(hdc, g32.GetStockObject(5))  # NULL_BRUSH
                g32.Rectangle(hdc, rx1, ry1, rx2, ry2)
                g32.SelectObject(hdc, old_b)
                g32.SelectObject(hdc, old_p)
                sz_txt = f"{rx2 - rx1} × {ry2 - ry1}"
                g32.SetTextColor(hdc, 0x00FFFFFF)
                g32.TextOutW(hdc, rx1 + 6, max(4, ry1 - 24), sz_txt, len(sz_txt))
            g32.SelectObject(hdc, old_f)
            u32.EndPaint(hwnd, ctypes.byref(ps))
            return 0
        elif msg == 0x0002:  # WM_DESTROY
            u32.PostQuitMessage(0)
            return 0
        return u32.DefWindowProcW(hwnd, msg, wparam, lparam)

    proc_ref = WNDPROC(wnd_proc)
    wc = WNDCLASSEXW()
    wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
    wc.lpfnWndProc = proc_ref
    wc.hInstance = hinst
    wc.hCursor = u32.LoadCursorW(None, ctypes.c_void_p(32515))  # IDC_CROSS
    wc.hbrBackground = bg_brush
    wc.lpszClassName = cls_name

    if not u32.RegisterClassExW(ctypes.byref(wc)):
        g32.DeleteObject(bg_brush); g32.DeleteObject(fill_brush); g32.DeleteObject(pen); g32.DeleteObject(font)
        return None

    hwnd = u32.CreateWindowExW(
        0x00080088,  # WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW
        cls_name, "BSS Snip", 0x80000000,  # WS_POPUP
        vx, vy, vw, vh, None, None, hinst, None,
    )
    try:
        if hwnd:
            u32.SetLayeredWindowAttributes(hwnd, 0, 92, 0x2)  # LWA_ALPHA
            u32.ShowWindow(hwnd, 5)
            u32.SetForegroundWindow(hwnd)
            m = MSG()
            while u32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
                u32.TranslateMessage(ctypes.byref(m))
                u32.DispatchMessageW(ctypes.byref(m))
    finally:
        u32.UnregisterClassW(cls_name, hinst)
        g32.DeleteObject(bg_brush)
        g32.DeleteObject(fill_brush)
        g32.DeleteObject(pen)
        g32.DeleteObject(font)
    return state["result"]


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

        self.on_top = True
        self.hover_enabled = False
        self.hover_event = threading.Event()
        self.active_tab = "inspector"
        self.is_mini = False
        self._normal_geo = "630x750"
        self.raw_tbl_open = False
        self.settings_win = None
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
        self.bq_req_ab = False

        self.recent_list = []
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

        self.root.after(150, self._poll_events)
        if self.update_cfg.get("github_repo"):
            self.root.after(1600, self._start_live_prices_sync)
        if LAUNCHER_ACTIVE and (self.update_cfg.get("github_repo") or self.update_cfg.get("manifest_url") or self.effective_update_link):
            self.root.after(3500, self._start_app_update_check)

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
        self.root.minsize(600, 600)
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
            foreground=P["TEXT"], rowheight=24, borderwidth=0, relief="flat", font=(FONT, 9),
        )
        st.configure(
            "Treeview.Heading", background=P["CARD_ALT"], foreground=P["MUTED"],
            relief="flat", borderwidth=0, font=(FONT, 8, "bold"), padding=(6, 4),
        )
        st.map("Treeview", background=[("selected", P["HOVER"])], foreground=[("selected", P["GOLD"])])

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
        if nk in BEEQUIP_ICON_KEYS:
            repo = (self.update_cfg.get("github_repo") or GITHUB_REPO or "").strip()
            br = (self.update_cfg.get("github_branch") or GITHUB_BRANCH or "main").strip()
            if repo:
                return f"https://raw.githubusercontent.com/{repo}/{br}/assets/icons/{nk}.png"
        # 3. Стикеры, кубы, ваучеры и скины ульев
        return self.icon_url_map.get(nk, "")

    def _request_item_icon_async(self, item_key, url):
        if not url:
            return
        if item_key in self._img_cache:
            self._apply_hero_img(self._img_cache[item_key])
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
                    return
                if item_key in BEEQUIP_ICON_KEYS:
                    try:
                        os.makedirs(ICONS_CACHE_DIR, exist_ok=True)
                        with open(os.path.join(ICONS_CACHE_DIR, f"{item_key}.png"), "wb") as f:
                            f.write(raw)
                    except Exception:
                        pass
                im = Image.open(io.BytesIO(raw)).convert("RGBA")
                self.ev_queue.put(("icon_img_ready", (item_key, im)))
            except Exception:
                pass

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

        self.rail = ctk.CTkFrame(ws, fg_color=P["RAIL"], width=62, corner_radius=0)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)

        self.rail_btns = {}
        nav_items = [
            ("inspector", "🔍\nCheck" if en else "🔍\nПоиск"),
            ("trade", "🤝\nTrade" if en else "🤝\nТрейд"),
            ("market", "📈\nMarket" if en else "📈\nРынок"),
            ("log", "📜\nLogs" if en else "📜\nЛоги"),
        ]
        for tid, lbl in nav_items:
            b = ctk.CTkButton(
                self.rail, text=lbl, width=50, height=46, corner_radius=12,
                fg_color=P["CARD"], hover_color=P["BLURPLE"], text_color=P["TEXT"],
                font=(FONT, 10, "bold"), command=lambda k=tid: self.switch_tab(k),
            )
            b.pack(pady=(8, 0))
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

        # Command bar (pinned at top — right-side buttons packed FIRST so they never clip)
        cmd = ctk.CTkFrame(wrap, fg_color=P["BG"], corner_radius=0)
        cmd.pack(fill="x", padx=12, pady=(10, 6))

        self.btn_mini = ctk.CTkButton(
            cmd, text="◱", height=34, width=34, corner_radius=9,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 13),
            command=lambda: self.toggle_mini_mode(True),
        )
        self.btn_mini.pack(side="right")
        self._add_tooltip(
            self.btn_mini,
            "Mini mode — compact floating bar" if en else "Мини-режим — компактная полоска поверх экрана",
        )

        self.btn_ontop = ctk.CTkButton(
            cmd, text="📌", height=34, width=34, corner_radius=9,
            fg_color=P["BLURPLE"] if self.on_top else P["CARD"], hover_color=P["BLURPLE_H"],
            text_color="#fff" if self.on_top else P["MUTED"], font=(FONT, 13),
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
            cmd, text="↻", height=34, width=34, corner_radius=9,
            fg_color=P["CARD"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 14, "bold"),
            command=self._on_refresh_click,
        )
        self.btn_refresh.pack(side="right", padx=(0, 4))
        self._add_tooltip(
            self.btn_refresh,
            "Refresh prices & live market" if en else "Обновить цены и живой рынок",
        )

        self.btn_scan = ctk.CTkButton(
            cmd, text="⚡ Quick Scan" if en else "⚡ Скан", height=34, width=90 if en else 78, corner_radius=9,
            fg_color=P["GOLD"], hover_color="#e0a62e", text_color="#111214", font=(FONT, 12, "bold"),
            command=lambda: self.trigger_scan("Scan"),
        )
        self.btn_scan.pack(side="right", padx=(0, 5))
        self._add_tooltip(
            self.btn_scan,
            f"Quickly scan around your mouse cursor ({scan_lbl})" if en else f"Быстро просканировать область вокруг курсора ({scan_lbl})",
        )

        self.btn_snip = ctk.CTkButton(
            cmd, text=f"Scan Area ({snip_lbl})" if en else f"Выделить ({snip_lbl})",
            height=34, width=128, corner_radius=9,
            fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], text_color="#fff", font=(FONT, 12, "bold"),
            command=self.start_snip_scan,
        )
        self.btn_snip.pack(side="right", padx=(0, 5))
        self._add_tooltip(
            self.btn_snip,
            "Drag a box around any item card on screen" if en else "Обвести мышкой любую карточку предмета на экране",
        )

        self.search_entry = ctk.CTkEntry(
            cmd, height=34, corner_radius=9,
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

        # Welcome Onboarding Card
        self.welcome_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=14)
        self.welcome_card.pack(fill="x", padx=6, pady=(2, 8))
        wh = ctk.CTkFrame(self.welcome_card, fg_color="transparent")
        wh.pack(fill="x", padx=14, pady=(14, 10))
        if self._logo_img:
            ctk.CTkLabel(wh, image=self._logo_img, text="").pack(side="left", padx=(0, 12))
        wt = ctk.CTkFrame(wh, fg_color="transparent")
        wt.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            wt, text="Ready to inspect values" if en else "Готов к оценке предметов",
            text_color=P["TEXT"], font=(FONT, 16, "bold"), anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            wt, text="Check Beequip, Sticker & Cub values from Roblox or Discord" if en else "Узнай цены биквипов, стикеров и кубов из Roblox или Discord",
            text_color=P["MUTED"], font=(FONT, 11), anchor="w",
        ).pack(fill="x")

        tiles = ctk.CTkFrame(self.welcome_card, fg_color="transparent")
        tiles.pack(fill="x", padx=14, pady=(0, 10))
        for ci, (ttl, sub, fn) in enumerate([
            (f"Scan Area ({snip_lbl})" if en else f"Выделить ({snip_lbl})", "Highlight any item on screen" if en else "Выдели предмет на экране", self.start_snip_scan),
            ("Paste (Ctrl+V)" if en else "Вставить (Ctrl+V)", "Paste screenshot or text" if en else "Вставь скрин или текст", self._on_ctrl_v),
            ("Search" if en else "Поиск", "Type any item name above" if en else "Введи название выше", lambda: self.search_entry.focus_set()),
        ]):
            tiles.grid_columnconfigure(ci, weight=1, uniform="ob")
            tcard = ctk.CTkButton(
                tiles, text=f"{ttl}\n{sub}", height=60, corner_radius=10,
                fg_color=P["SIDEBAR"], hover_color=P["HOVER"], border_width=1, border_color=P["BORDER"],
                text_color=P["TEXT"], font=(FONT, 11, "bold"), command=fn,
            )
            tcard.grid(row=0, column=ci, sticky="ew", padx=(0 if ci == 0 else 6, 0))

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
        self.why_main_var = tk.StringVar(value="")
        self.why_main_lbl = ctk.CTkLabel(self.why_strip, textvariable=self.why_main_var, text_color=P["TEXT"], font=(FONT, 11, "bold"), anchor="w", justify="left", wraplength=440)
        self.why_main_lbl.pack(fill="x", padx=10, pady=(6, 1))
        self.why_extra_var = tk.StringVar(value="")
        ctk.CTkLabel(self.why_strip, textvariable=self.why_extra_var, text_color=P["MUTED"], font=(FONT, 10), anchor="w", justify="left", wraplength=440).pack(fill="x", padx=10, pady=(0, 6))

        # Action row
        arow = ctk.CTkFrame(hero, fg_color="transparent")
        arow.pack(fill="x")
        ctk.CTkButton(arow, text=tr("btn_give"), height=28, width=76, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"), command=lambda: self.add_current_to_trade("give")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(arow, text=tr("btn_get"), height=28, width=76, corner_radius=7, fg_color=P["GOLD"], hover_color="#e0a62e", text_color="#111214", font=(FONT, 11, "bold"), command=lambda: self.add_current_to_trade("get")).pack(side="left", padx=(0, 5))
        ctk.CTkButton(arow, text=tr("btn_copy"), height=28, width=82, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"), command=self.copy_current_for_discord).pack(side="left")
        self.btn_tbl = ctk.CTkButton(arow, text=tr("btn_tbl_show"), height=28, width=86, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 11, "bold"), command=self.toggle_raw_table)
        self.btn_tbl.pack(side="right")

        # Raw Table (collapsible inside hero)
        self.raw_tbl_wrap = ctk.CTkFrame(hero, fg_color=P["SIDEBAR"], border_width=1, border_color=P["BORDER"], corner_radius=8, height=160)
        self.raw_tbl_wrap.pack_propagate(False)
        self.raw_tree = ttk.Treeview(self.raw_tbl_wrap, show="headings", height=5)
        r_vsb = ttk.Scrollbar(self.raw_tbl_wrap, orient="vertical", command=self.raw_tree.yview)
        r_hsb = ttk.Scrollbar(self.raw_tbl_wrap, orient="horizontal", command=self.raw_tree.xview)
        self.raw_tree.configure(yscrollcommand=r_vsb.set, xscrollcommand=r_hsb.set)
        r_vsb.pack(side="right", fill="y")
        r_hsb.pack(side="bottom", fill="x")
        self.raw_tree.pack(fill="both", expand=True, padx=3, pady=3)

        # ── BEEQUIP CONFIGURATOR CARD ──
        self.bq_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)

        self.req_ab_var = tk.BooleanVar(value=False)
        self.req_ab_bar = ctk.CTkFrame(self.bq_card, fg_color=P["GOLD_BG"], corner_radius=8)
        self.req_ab_chk = ctk.CTkCheckBox(
            self.req_ab_bar, text="", variable=self.req_ab_var, command=self._recalc_beequip,
            fg_color=P["GOLD"], hover_color="#e0a62e", checkmark_color="#111", text_color=P["GOLD"], font=(FONT, 11, "bold"),
        )
        self.req_ab_chk.pack(anchor="w", padx=10, pady=6)

        # Potential Stars row
        r_pot = ctk.CTkFrame(self.bq_card, fg_color="transparent")
        r_pot.pack(fill="x", padx=12, pady=(10, 6))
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
        r_pre = ctk.CTkFrame(self.bq_card, fg_color="transparent")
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
        r_sl = ctk.CTkFrame(self.bq_card, fg_color="transparent")
        r_sl.pack(fill="x", padx=12, pady=(0, 8))
        ctk.CTkLabel(r_sl, text="Click slot" if en else "Слоты", text_color=P["MUTED"], font=(FONT, 10), width=74, anchor="w").pack(side="left")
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
        self.stat_box = ctk.CTkFrame(self.bq_card, fg_color="transparent")
        self.stat_box.pack(fill="x", padx=12, pady=(0, 10))
        self.opt_rows = {}
        for key_id, lbl_k, cb_fn in [
            ("sub", "lbl_variant", self._on_sub_opt),
            ("row", "lbl_cond", self._on_row_opt),
            ("col", "lbl_stat", self._on_col_opt),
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

        # ── RECENT ITEMS CARD ──
        rec_card = ctk.CTkFrame(body, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        rec_card.pack(fill="x", padx=6, pady=(6, 8))
        self.rec_card = rec_card
        rh = ctk.CTkFrame(rec_card, fg_color="transparent")
        rh.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(rh, text=tr("recent_hdr"), text_color=P["MUTED"], font=(FONT, 10, "bold")).pack(side="left")
        ctk.CTkButton(rh, text=tr("clear"), width=56, height=22, corner_radius=6, fg_color=P["SIDEBAR"], hover_color=P["HOVER"], text_color=P["MUTED"], font=(FONT, 10, "bold"), command=self._clear_recent).pack(side="right")
        self.recent_box = ctk.CTkFrame(rec_card, fg_color="transparent")
        self.recent_box.pack(fill="x", padx=10, pady=(0, 8))
        self._render_recent()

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
        self.trade_verdict_var = tk.StringVar(value="Add items below to compare trade" if en else "Добавьте предметы ниже для расчёта")
        self.trade_verdict_lbl = ctk.CTkLabel(tr1, textvariable=self.trade_verdict_var, text_color=P["GOLD"], font=(FONT, 14, "bold"), anchor="w")
        self.trade_verdict_lbl.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(tr1, text="📋 Copy" if en else "📋 Копировать", width=86, height=28, corner_radius=7, fg_color=P["CARD_ALT"], hover_color=P["HOVER"], font=(FONT, 11, "bold"), command=self.copy_trade_summary).pack(side="right", padx=(6, 0))
        ctk.CTkButton(tr1, text=tr("trade_reset"), width=62, height=28, corner_radius=7, fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fca5a5", font=(FONT, 11, "bold"), command=self.clear_trade).pack(side="right")

        self.trade_prog = ctk.CTkProgressBar(top, height=9, corner_radius=5, fg_color=P["RED_BG"], progress_color=P["GOLD"])
        self.trade_prog.set(0.5)
        self.trade_prog.pack(fill="x", padx=12, pady=(0, 10))

        # Built-in Quick-Add Search Bar right inside Trade Calculator
        tbar = ctk.CTkFrame(v, fg_color="transparent")
        tbar.pack(fill="x", padx=12, pady=(0, 8))
        self.trade_search_entry = ctk.CTkEntry(
            tbar, height=34, corner_radius=9,
            fg_color=P["SIDEBAR"], border_color=P["BORDER"], border_width=1,
            text_color=P["TEXT"], placeholder_text_color=P["MUTED"],
            placeholder_text="Search item to add (Bear Bee, Robo Cub, Smiley)…" if en else "Найти предмет (Bear Bee, Robo Cub, Smiley)…",
            font=(FONT, 12),
        )
        self.trade_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.trade_search_entry.bind("<KeyRelease>", self._on_trade_search_change)
        self.trade_search_entry.bind("<Escape>", lambda _e: self._hide_trade_suggest())
        self.trade_search_entry.bind("<Return>", lambda _e: self._quick_add_trade_top("give"))

        ctk.CTkButton(
            tbar, text="+ Give" if en else "+ Отдаю", width=72, height=34, corner_radius=9,
            fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 11, "bold"),
            command=lambda: self._quick_add_trade_top("give"),
        ).pack(side="left", padx=(0, 4))
        ctk.CTkButton(
            tbar, text="+ Get" if en else "+ Получаю", width=72, height=34, corner_radius=9,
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
        self.give_box = self._make_trade_col(cols, 0, "YOU GIVE" if en else "ВЫ ОТДАЁТЕ", P["RED"], self.give_sum_var)
        self.get_box = self._make_trade_col(cols, 1, "YOU GET" if en else "ВЫ ПОЛУЧАЕТЕ", P["GREEN"], self.get_sum_var)
        self._render_trade()

    def _make_trade_col(self, parent, col_i, title, accent, sum_var):
        ctk = self.ctk
        P = self.P
        card = ctk.CTkFrame(parent, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        card.grid(row=0, column=col_i, sticky="nsew", padx=(0 if col_i == 0 else 6, 0))
        ctk.CTkFrame(card, fg_color=accent, height=3, corner_radius=2).pack(fill="x", padx=10, pady=(6, 0))
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=10, pady=(6, 4))
        ctk.CTkLabel(hdr, text=title, text_color=accent, font=(FONT, 11, "bold")).pack(side="left")
        ctk.CTkLabel(hdr, textvariable=sum_var, text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="right")
        sf = ctk.CTkScrollableFrame(card, fg_color="transparent")
        sf.pack(fill="both", expand=True, padx=6, pady=(0, 8))
        return sf

    def _build_market_view(self):
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        v = ctk.CTkFrame(self.screen_area, fg_color=P["BG"], corner_radius=0)
        self.views["market"] = v

        hdr = ctk.CTkFrame(v, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=12)
        hdr.pack(fill="x", padx=12, pady=(10, 8))
        hl = ctk.CTkFrame(hdr, fg_color="transparent")
        hl.pack(side="left", padx=12, pady=10, fill="x", expand=True)
        ctk.CTkLabel(hl, text="Live Market Watch" if en else "Живой рынок (Market Watch)", text_color=P["TEXT"], font=(FONT, 15, "bold"), anchor="w").pack(fill="x")
        self.mw_sub_var = tk.StringVar(value="")
        ctk.CTkLabel(hl, textvariable=self.mw_sub_var, text_color=P["MUTED"], font=(FONT, 11), anchor="w").pack(fill="x")
        ctk.CTkButton(hdr, text="↻ Sync Live" if en else "↻ Обновить", width=96, height=30, corner_radius=8, fg_color=P["BLURPLE"], hover_color=P["BLURPLE_H"], font=(FONT, 11, "bold"), command=lambda: self._start_live_prices_sync(manual=True)).pack(side="right", padx=12)

        self.mw_scroll = ctk.CTkScrollableFrame(v, fg_color="transparent")
        self.mw_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._render_market_watch()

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
        if tab == "market":
            self._render_market_watch()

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
            self.root.minsize(600, 600)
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
        if self.settings_win and self.settings_win.winfo_exists():
            self.settings_win.destroy()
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
        ctk.CTkLabel(self.quick_wrap, text="POPULAR ITEMS" if CURRENT_LANG == "en" else "ПОПУЛЯРНЫЕ ПРЕДМЕТЫ", text_color=P["MUTED"], font=(FONT, 9, "bold"), anchor="w").pack(fill="x", pady=(0, 4))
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
        q = self.search_entry.get().strip()
        if not q:
            self._hide_suggest()
            return
        res = self.db.search_list(q, limit=8)
        self.suggest_items = res
        if not res:
            self._hide_suggest()
            return
        for w in self.suggest_frame.winfo_children():
            w.destroy()
        P = self.P
        ctk = self.ctk
        for it in res:
            pr = it["price_pretty"] if it["type"] != "beequip" else "Beequip"
            ov = get_live_override(it["key"])
            if ov and ov.get("low") is not None:
                pr = fmt_signs(float(ov["low"]), float(ov.get("high", ov["low"])))
            b = ctk.CTkButton(
                self.suggest_frame, text=f"{it['name']}   •   {tr_cat(it['category'])}   ({pr})",
                height=30, corner_radius=6, anchor="w",
                fg_color="transparent", hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"),
                command=lambda item=it: self._pick_suggest(item),
            )
            b.pack(fill="x", padx=4, pady=1)
        x = self.search_entry.winfo_rootx() - self.root.winfo_rootx()
        y = self.search_entry.winfo_rooty() - self.root.winfo_rooty() + self.search_entry.winfo_height() + 4
        w = max(280, self.search_entry.winfo_width())
        self.suggest_frame.configure(width=w)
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

        # Item icon
        self.hero_img_lbl.configure(image=None, text="🐝")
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
                    self.bq_unw_stat_idx = find_best_unwaxed_stat_for_ocr(item, bq_info)
                    self.bq_req_ab = check_required_ability(req_rule[0], bq_info["abilities"]) if req_rule else True
                else:
                    self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
                    self._sync_wax_mode()
                    self.bq_pot = 3
                    self.bq_sub_idx = self.bq_row_idx = self.bq_col_idx = self.bq_unw_stat_idx = 0
                    self.bq_req_ab = False if req_rule else True
                self.req_ab_var.set(self.bq_req_ab)

            if req_rule:
                self.req_ab_chk.configure(text=req_rule[1])
                if self.req_ab_bar.winfo_manager() != "pack":
                    self.req_ab_bar.pack(fill="x", padx=12, pady=(10, 0), before=self.r_pot)
            else:
                self.req_ab_bar.pack_forget()

            self._populate_beequip_dropdowns(item)
            self._fill_raw_table(item)
            self._recalc_beequip()
            if add_recent and self.current_eval:
                st = {
                    "pot": self.bq_pot, "wax_slots": list(self.bq_wax_slots),
                    "sub": self.bq_sub_idx, "row": self.bq_row_idx, "col": self.bq_col_idx,
                    "unw_stat": self.bq_unw_stat_idx, "req_ab": self.req_ab_var.get(),
                }
                self._push_recent(item, self.current_eval["price_str"], self.current_eval["label"], st)
        else:
            self.bq_card.pack_forget()
            self.ev_card.pack_forget()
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

    def _set_pot(self, p):
        self.bq_pot = p
        self._recalc_beequip()

    def _set_wax_preset(self, pre):
        if pre == "unwaxed":
            self.bq_wax_slots = ["", "", "", "", ""]
        elif pre == "1caustic":
            self.bq_wax_slots = ["caustic", "", "", "", ""]
        else:
            self.bq_wax_slots = ["hard", "hard", "hard", "hard", "hard"]
        self._sync_wax_mode()
        self._recalc_beequip()

    def _cycle_wax_slot(self, idx):
        order = ["", "caustic", "hard", "soft", "swirled"]
        cur = self.bq_wax_slots[idx]
        self.bq_wax_slots[idx] = order[(order.index(cur) + 1) % len(order)] if cur in order else ""
        self._sync_wax_mode()
        self._recalc_beequip()

    def _clear_wax_slot(self, idx):
        self.bq_wax_slots[idx] = ""
        self._sync_wax_mode()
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
        self._unw_vals = [expand_stat_readable(s) for s in um["stats"]] if (um and um.get("stats")) else []
        if self._unw_vals:
            self.bq_unw_stat_idx = min(self.bq_unw_stat_idx, len(self._unw_vals) - 1)
            self.opt_rows["unw"][1].configure(values=self._unw_vals)
            self.opt_rows["unw"][1].set(self._unw_vals[self.bq_unw_stat_idx])

    def _populate_row_col_opts(self, item):
        subs = item.get("subtables", [])
        self._row_vals, self._col_vals = [], []
        if subs:
            sub = subs[min(self.bq_sub_idx, len(subs) - 1)]
            self._row_vals = [expand_stat_readable(r[0]) for r in sub["rows"]]
            self._col_vals = [expand_stat_readable(c) for c in sub["cols"]]
            if len(self._row_vals) > 1:
                self.bq_row_idx = min(self.bq_row_idx, len(self._row_vals) - 1)
                self.opt_rows["row"][1].configure(values=self._row_vals)
                self.opt_rows["row"][1].set(self._row_vals[self.bq_row_idx])
            else:
                self.bq_row_idx = 0
            if len(self._col_vals) > 1:
                self.bq_col_idx = min(self.bq_col_idx, len(self._col_vals) - 1)
                self.opt_rows["col"][1].configure(values=self._col_vals)
                self.opt_rows["col"][1].set(self._col_vals[self.bq_col_idx])
            else:
                self.bq_col_idx = 0

    def _on_sub_opt(self, val):
        if val in self._sub_vals:
            self.bq_sub_idx = self._sub_vals.index(val)
            self.bq_row_idx = self.bq_col_idx = 0
            self._populate_row_col_opts(self.current_item)
            self._recalc_beequip()

    def _on_row_opt(self, val):
        if val in self._row_vals:
            self.bq_row_idx = self._row_vals.index(val)
            self._recalc_beequip()

    def _on_col_opt(self, val):
        if val in self._col_vals:
            self.bq_col_idx = self._col_vals.index(val)
            self._recalc_beequip()

    def _on_unw_opt(self, val):
        if val in self._unw_vals:
            self.bq_unw_stat_idx = self._unw_vals.index(val)
            self._recalc_beequip()

    def _refresh_bq_visuals(self):
        P = self.P
        self.star_zero_btn.configure(fg_color=P["BLURPLE"] if self.bq_pot == 0 else P["SIDEBAR"], text_color="#fff" if self.bq_pot == 0 else P["MUTED"])
        for i, sb in enumerate(self.star_btns, start=1):
            lit = (i <= self.bq_pot)
            sb.configure(fg_color=P["GOLD_BG"] if lit else P["SIDEBAR"], text_color=P["GOLD"] if lit else "#4b5563")
        self.pot_readout.set(f"{self.bq_pot}/5★")

        for pk, pb in self.preset_btns.items():
            act = (pk == self.bq_wax_mode)
            bg = (P["PURPLE"] if pk == "partial" else P["GOLD"]) if act else P["SIDEBAR"]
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
            lbl, bg, brd, fg = styles[wt]
            wimg = self._wax_ctk_imgs.get(wt) if wt else None
            wb.configure(
                text=lbl, image=wimg, compound="left",
                fg_color=bg, border_color=brd, text_color=fg,
            )

        is_unw = (self.bq_wax_mode == "unwaxed")
        for k, show in [
            ("sub", (not is_unw) and len(getattr(self, "_sub_vals", [])) > 1),
            ("row", (not is_unw) and len(getattr(self, "_row_vals", [])) > 1),
            ("col", (not is_unw) and len(getattr(self, "_col_vals", [])) > 1),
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
            self.t2_sub_var.set(f"Turp: {fmt_num(get_turp_cost())}s")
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

    def toggle_raw_table(self):
        self.raw_tbl_open = not self.raw_tbl_open
        if self.raw_tbl_open:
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
        for w in self.recent_box.winfo_children():
            w.destroy()
        ctk = self.ctk
        P = self.P
        if not self.recent_list:
            ctk.CTkLabel(self.recent_box, text="No recent scans yet." if CURRENT_LANG == "en" else "Пока нет недавних сканов.", text_color=P["MUTED"], font=(FONT, 11)).pack(anchor="w", padx=4, pady=4)
            return
        for idx, rec in enumerate(self.recent_list):
            row = ctk.CTkFrame(self.recent_box, fg_color=P["SIDEBAR"], corner_radius=8, height=30)
            row.pack(fill="x", pady=2)
            # Pack ✕ and price FIRST on the right so long item names never clip them
            ctk.CTkButton(row, text="✕", width=24, height=24, corner_radius=6, fg_color="transparent", hover_color=P["RED_BG"], text_color=P["MUTED"], font=(FONT, 10), command=lambda i=idx: self._del_recent(i)).pack(side="right", padx=3)
            ctk.CTkLabel(row, text=rec["price"], text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="right", padx=6)
            lbl_txt = f"{rec['item']['name']}  •  {rec['info']}"
            if len(lbl_txt) > 46:
                lbl_txt = lbl_txt[:45] + "…"
            ctk.CTkButton(
                row, text=lbl_txt, anchor="w", height=28, corner_radius=7,
                fg_color="transparent", hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 11, "bold"),
                command=lambda i=idx: self._select_recent(i),
            ).pack(side="left", fill="x", expand=True, padx=(4, 2))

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

    def add_current_to_trade(self, side):
        if not self.current_item or not self.current_eval:
            return
        ev = self.current_eval
        lo = ev["lo"] if ev["lo"] is not None else 0.0
        hi = ev["hi"] if ev["hi"] is not None else lo
        nm = f"{self.current_item['name']} ({ev['label']})" if self.current_item["type"] == "beequip" else self.current_item["name"]
        (self.trade_give if side == "give" else self.trade_get).append({"name": nm, "low": lo, "high": hi, "disp": ev["trade_disp"]})
        self._render_trade()
        self._set_status(("Added to Give" if side == "give" else "Added to Get") if CURRENT_LANG == "en" else ("Добавлено в Отдаю" if side == "give" else "Добавлено в Получаю"))

    def _rm_trade(self, side, idx):
        arr = self.trade_give if side == "give" else self.trade_get
        if 0 <= idx < len(arr):
            arr.pop(idx)
            self._render_trade()

    def clear_trade(self):
        self.trade_give.clear()
        self.trade_get.clear()
        self._render_trade()

    def copy_trade_summary(self):
        g = ", ".join(f"{x['name']} ({x['disp']})" for x in self.trade_give) or "Nothing"
        r = ", ".join(f"{x['name']} ({x['disp']})" for x in self.trade_get) or "Nothing"
        if self._copy_text(f"Give [{self.give_sum_var.get()}]: {g}  ⇄  Get [{self.get_sum_var.get()}]: {r}  |  {self.trade_verdict_var.get()}"):
            self._set_status("Trade copied!" if CURRENT_LANG == "en" else "Трейд скопирован!")

    def _hide_trade_suggest(self):
        try:
            self.trade_suggest_frame.place_forget()
        except Exception:
            pass

    def _item_quick_trade_vals(self, item):
        if item["type"] == "beequip":
            ev = evaluate_beequip(item, "unwaxed", 5, 0, 0, 0)
            if ev["lo"] is None:
                ev = evaluate_beequip(item, "waxed", 5, 0, 0, 0)
            lo = ev["lo"] if ev["lo"] is not None else 0.0
            hi = ev["hi"] if ev["hi"] is not None else lo
            return f"{item['name']} (5★ Unw)", lo, hi, ev["trade_disp"]
        ov = get_live_override(item["key"])
        if ov and ov.get("low") is not None:
            lo = float(ov["low"])
            hi = float(ov.get("high", lo))
            return item["name"], lo, hi, fmt_signs(lo, hi)
        lo = item["low"] if item["low"] is not None else 0.0
        hi = item["high"] if item["high"] is not None else lo
        return item["name"], lo, hi, item["price_pretty"]

    def _add_item_direct_to_trade(self, item, side):
        nm, lo, hi, disp = self._item_quick_trade_vals(item)
        (self.trade_give if side == "give" else self.trade_get).append({"name": nm, "low": lo, "high": hi, "disp": disp})
        self._hide_trade_suggest()
        try:
            self.trade_search_entry.delete(0, "end")
        except Exception:
            pass
        self._render_trade()
        self._set_status(("Added to Give" if side == "give" else "Added to Get") if CURRENT_LANG == "en" else ("Добавлено в Отдаю" if side == "give" else "Добавлено в Получаю"))

    def _quick_add_trade_top(self, side):
        q = self.trade_search_entry.get().strip()
        if not q:
            return
        res = self.trade_suggest_items or self.db.search_list(q, limit=5)
        if res:
            self._add_item_direct_to_trade(res[0], side)

    def _on_trade_search_change(self, _e=None):
        q = self.trade_search_entry.get().strip()
        if not q:
            self._hide_trade_suggest()
            return
        res = self.db.search_list(q, limit=7)
        self.trade_suggest_items = res
        if not res:
            self._hide_trade_suggest()
            return
        for w in self.trade_suggest_frame.winfo_children():
            w.destroy()
        P = self.P
        ctk = self.ctk
        en = (CURRENT_LANG == "en")
        for it in res:
            _, _, _, pr = self._item_quick_trade_vals(it)
            row = ctk.CTkFrame(self.trade_suggest_frame, fg_color="transparent")
            row.pack(fill="x", padx=4, pady=2)
            ctk.CTkLabel(row, text=f"{it['name']}  •  {pr}", text_color=P["TEXT"], font=(FONT, 11, "bold"), anchor="w").pack(side="left", fill="x", expand=True, padx=6)
            ctk.CTkButton(
                row, text="+ Give" if en else "+ Отд.", width=54, height=24, corner_radius=6,
                fg_color=P["RED_BG"], hover_color=P["RED"], text_color="#fecaca", font=(FONT, 10, "bold"),
                command=lambda item=it: self._add_item_direct_to_trade(item, "give"),
            ).pack(side="left", padx=(4, 3))
            ctk.CTkButton(
                row, text="+ Get" if en else "+ Пол.", width=54, height=24, corner_radius=6,
                fg_color=P["GREEN_BG"], hover_color=P["GREEN"], text_color="#bbf7d0", font=(FONT, 10, "bold"),
                command=lambda item=it: self._add_item_direct_to_trade(item, "get"),
            ).pack(side="left")
        x = self.trade_search_entry.winfo_rootx() - self.root.winfo_rootx()
        y = self.trade_search_entry.winfo_rooty() - self.root.winfo_rooty() + self.trade_search_entry.winfo_height() + 4
        w = max(360, self.trade_search_entry.winfo_width() + 140)
        self.trade_suggest_frame.configure(width=w)
        self.trade_suggest_frame.place(x=x, y=y)
        self.trade_suggest_frame.lift()

    def _render_trade(self):
        P = self.P
        ctk = self.ctk
        en = (CURRENT_LANG == "en")
        g_lo, g_hi = sum(x["low"] for x in self.trade_give), sum(x["high"] for x in self.trade_give)
        r_lo, r_hi = sum(x["low"] for x in self.trade_get), sum(x["high"] for x in self.trade_get)
        self.give_sum_var.set(fmt_signs(g_lo, g_hi))
        self.get_sum_var.set(fmt_signs(r_lo, r_hi))
        g_mid, r_mid = (g_lo + g_hi) / 2.0, (r_lo + r_hi) / 2.0
        tot = g_mid + r_mid
        self.trade_prog.set(0.5 if tot <= 0.001 else max(0.05, min(0.95, r_mid / tot)))

        if not self.trade_give and not self.trade_get:
            self.trade_verdict_var.set("Add items below to compare trade" if en else "Добавьте предметы ниже для расчёта")
            self.trade_verdict_lbl.configure(text_color=P["GOLD"])
            self.trade_prog.configure(progress_color=P["GOLD"])
        else:
            diff = r_mid - g_mid
            pct = (diff / g_mid * 100.0) if g_mid > 0 else 0.0
            if abs(diff) <= max(0.25, g_mid * 0.05):
                self.trade_verdict_var.set("FAIR — Even trade" if en else "FAIR — Ровный трейд")
                self.trade_verdict_lbl.configure(text_color=P["GOLD"])
                self.trade_prog.configure(progress_color=P["GOLD"])
            elif diff > 0:
                self.trade_verdict_var.set(f"WIN (+{fmt_num(diff)} signs / +{pct:.0f}%)")
                self.trade_verdict_lbl.configure(text_color=P["GREEN"])
                self.trade_prog.configure(progress_color=P["GREEN"])
            else:
                self.trade_verdict_var.set(f"LOSE ({fmt_num(diff)} signs / {pct:.0f}%)")
                self.trade_verdict_lbl.configure(text_color=P["RED"])
                self.trade_prog.configure(progress_color=P["RED"])

        for box, arr, side in [(self.give_box, self.trade_give, "give"), (self.get_box, self.trade_get, "get")]:
            for w in box.winfo_children():
                w.destroy()
            if not arr:
                hint = (
                    "No items yet.\nSearch above or click '+ Give' on any item." if (side == "give" and en)
                    else ("No items yet.\nSearch above or click '+ Get' on any item." if en
                          else ("Пока пусто.\nНайдите предмет выше или нажмите «+ Отдаю»." if side == "give"
                                else "Пока пусто.\nНайдите предмет выше или нажмите «+ Получаю»."))
                )
                ctk.CTkLabel(box, text=hint, text_color=P["MUTED"], font=(FONT, 11), justify="center", wraplength=210).pack(expand=True, pady=36)
                continue
            for i, x in enumerate(arr):
                r = ctk.CTkFrame(box, fg_color=P["SIDEBAR"], corner_radius=7)
                r.pack(fill="x", pady=2)
                ctk.CTkButton(r, text="✕", width=22, height=22, corner_radius=5, fg_color="transparent", hover_color=P["RED_BG"], text_color=P["MUTED"], font=(FONT, 10), command=lambda s=side, idx=i: self._rm_trade(s, idx)).pack(side="right", padx=3)
                ctk.CTkLabel(r, text=x["disp"], text_color=P["GOLD"], font=(FONT, 11, "bold")).pack(side="right", padx=4)
                nm_s = x["name"]
                if len(nm_s) > 26:
                    nm_s = nm_s[:25] + "…"
                ctk.CTkLabel(r, text=nm_s, text_color=P["TEXT"], font=(FONT, 11, "bold"), anchor="w", width=10).pack(side="left", padx=(8, 4), pady=5, fill="x", expand=True)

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
            self.req_ab_var.set(bool(preset_state.get("req_ab", True)))
            self.show_item(item, source="Market Watch", preserve_state=True)
        else:
            self.show_item(item, source="Market Watch")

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

    def _render_market_watch(self):
        for w in self.mw_scroll.winfo_children():
            w.destroy()
        ctk = self.ctk
        P = self.P
        en = (CURRENT_LANG == "en")
        with LIVE_MARKET_LOCK:
            ovs = dict(LIVE_MARKET.get("overrides", {}))
            uovs = dict(LIVE_MARKET.get("unwaxed_overrides", {}))
            wovs = {k: list(v) for k, v in LIVE_MARKET.get("waxed_overrides", {}).items()}
            covs = dict(LIVE_MARKET.get("caustic_overrides", {}))
            upd = LIVE_MARKET.get("updated_at", "")
        self.mw_sub_var.set(f"Turpentine: {fmt_num(get_turp_cost())} signs  •  " + (f"Updated: {upd[:16].replace('T',' ')} UTC" if upd else "Live prices"))
        rows = []
        # 1) Waxed beequip highlights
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
                rows.append((it, fmt_signs(float(rule["low"]), float(rule.get("high", rule["low"]))), sp, str(rule.get("trend") or "down"), sub_lbl, pstate))
        # 2) Unwaxed beequips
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
            rows.append((it, fmt_signs(float(uov["low"]), float(uov.get("high", uov["low"]))), sp, str(uov.get("trend") or "down"), sub_lbl, pstate))
        # 3) Cubs, vouchers, hive skins & stickers
        for k, ov in ovs.items():
            it = self.db.items.get(k)
            if it and ov.get("low") is not None:
                rows.append((it, fmt_signs(float(ov["low"]), float(ov.get("high", ov["low"]))), it["price_pretty"], str(ov.get("trend") or ""), str(ov.get("note") or tr_cat(it["category"])), None))
        # 4) Caustic overrides
        for ck, cov in covs.items():
            it = self.db.items.get(ck.split(":")[0])
            if it and cov.get("low") is not None:
                rows.append((it, fmt_signs(float(cov["low"]), float(cov.get("high", cov["low"]))), "", "up", f"1/5 Caustic • {cov.get('note') or 'Live'}", None))
        if not rows:
            ctk.CTkLabel(
                self.mw_scroll,
                text="No active live price shifts right now." if en else "Сейчас нет активных рыночных сдвигов.",
                text_color=P["MUTED"], font=(FONT, 12), wraplength=480,
            ).pack(padx=12, pady=16)
            return
        for it, lp, sp, td, note, pstate in rows:
            col = P["RED"] if td == "down" else (P["GREEN"] if td == "up" else P["GOLD"])
            arrow = "▼ " if td == "down" else ("▲ " if td == "up" else "")
            card = ctk.CTkFrame(self.mw_scroll, fg_color=P["CARD"], border_width=1, border_color=P["BORDER"], corner_radius=10)
            card.pack(fill="x", padx=4, pady=3)

            # Right price column packed first so it NEVER gets clipped!
            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=(6, 12), pady=6)
            ctk.CTkLabel(right, text=f"{arrow}{lp}", text_color=col, font=(FONT, 12, "bold"), anchor="e").pack(anchor="e")
            if sp:
                old_clean = sp.replace(" signs", "").strip()
                if old_clean != lp.replace(" signs", "").strip():
                    ctk.CTkLabel(right, text=f"was {old_clean}" if en else f"было {old_clean}", text_color=P["MUTED"], font=(FONT, 10), anchor="e").pack(anchor="e")

            # Left clickable name + subtext
            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True, padx=(10, 4), pady=5)
            open_fn = lambda _e=None, item=it, ps=pstate: self._open_market_watch_item(item, ps)
            btn_nm = ctk.CTkButton(
                left, text=it["name"], anchor="w", height=22, corner_radius=6,
                fg_color="transparent", hover_color=P["HOVER"], text_color=P["TEXT"], font=(FONT, 12, "bold"),
                command=open_fn,
            )
            btn_nm.pack(fill="x")
            if note:
                lbl_nt = ctk.CTkLabel(left, text=note, text_color=P["MUTED"], font=(FONT, 10), anchor="w")
                lbl_nt.pack(fill="x", padx=6)
                lbl_nt.bind("<Button-1>", open_fn)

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
        out = os.path.join(os.path.expanduser("~"), "Desktop", f"bss_stickers_{datetime.now().strftime('%Y%m%d_%H%M')}.csv")
        try:
            with open(out, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([lbl for _, lbl, _ in CLASSIC_FIELDS])
                for m in self.classic_history:
                    w.writerow([m.get(k, "") for k, _, _ in CLASSIC_FIELDS])
            self._set_status("Exported CSV to Desktop!" if CURRENT_LANG == "en" else "CSV сохранён на Рабочий стол!")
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
        tabs.set({"settings": t_set_lbl, "updates": t_upd_lbl, "guide": t_gde_lbl}.get(initial_tab, t_set_lbl))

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
        ctk.CTkLabel(hk_r, text=f"{hk_prefix}: {self.settings['snip_hotkey']['label']} / {self.settings['scan_hotkey']['label']}", text_color=P["MUTED"], font=(FONT, 11)).pack(side="left")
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
                ("2. 🧪 1/5 Caustic Gamble EV", "Выживший 1 Caustic Wax (шанс 25%) с 4 свободными слотами даёт доплату за реролл Swirled. Кликайте по слотам для расчёта!", P["GREEN"]),
                ("3. 📈 Живой рынок (Market)", "Отслеживает актуальные сдвиги цен каждые 20 минут. Кликните по любому предмету в списке, чтобы открыть его.", P["CYAN"]),
                ("4. 📋 Буфер и Мини-режим", "Ctrl+V сканирует скопированный скрин или текст. Мини-режим (◱) делает компактную полоску — двойной клик возвращает полное окно.", P["PURPLE"]),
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
        self.btn_snip.configure(text=f"Scan Area ({new_snip['label']})" if en else f"Выделить ({new_snip['label']})")
        self.btn_mini_snip.configure(text=f"Scan {new_snip['label']}" if en else f"Скан {new_snip['label']}")
        if self._hk_thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(self._hk_thread_id, 0x0012, 0, 0)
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
    def start_snip_scan(self):
        if self.snip_active or self.ocr_busy:
            return
        self.snip_active = True
        self.root.withdraw()
        self.root.update()
        P = self.P
        th = {"PRIMARY": P["BLURPLE"], "GOLD": P["GOLD"]}
        SnipOverlay(self.root, th, self._on_snip_done)

    def _restore_window_smooth(self):
        try:
            self.root.attributes("-alpha", 0.0)
        except Exception:
            pass
        self.root.deiconify()
        try:
            self.root.update_idletasks()
        except Exception:
            pass
        self.root.after(25, self._fade_in_window)

    def _fade_in_window(self):
        try:
            self.root.attributes("-alpha", 1.0)
        except Exception:
            pass

    def _on_snip_done(self, rect):
        self.snip_active = False
        if not rect:
            self._restore_window_smooth()
            return
        # Ждём 95 мс, чтобы Windows DWM полностью убрал тёмную шторку SnipOverlay,
        # снимаем чистый кадр ДО возврата главного окна (исчезает белая вспышка и синяя тень на кадре!)
        self.root.update_idletasks()
        self.root.after(95, lambda r=rect: self._capture_after_snip(r))

    def _capture_after_snip(self, rect):
        x, y, w, h = rect
        pre_img = None
        try:
            from PIL import ImageGrab
            pre_img = ImageGrab.grab(bbox=(int(x), int(y), int(x + w), int(y + h)), all_screens=True).convert("RGB")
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
                self.icon_matcher.load()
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
        if bq_info["hb_stats"] or bq_info["base_stats"] or bq_info["abilities"]:
            cands = infer_beequip_candidates_from_stats(self.db, lines, bq_info, icon_color=icon_color)
            if thumbs and self.icon_matcher.sigs:
                bq_keys = {k for k, it in self.db.items.items() if it["type"] == "beequip"}
                vis = self.icon_matcher.match_thumbs(
                    thumbs, allowed_keys=bq_keys,
                    region_order=("above_pot", "above_pot_in", "top_center", "top_center_in", "top_left", "top", "full"),
                    top_k=6,
                )
                if vis:
                    vm = {k: sc for sc, k in vis}
                    if cands:
                        scored = [(vm.get(c["key"], 65.0) + i * 2.5, c) for i, c in enumerate(cands)]
                        if vis[0][0] < 38.0 and vis[0][1] in self.db.items and all(c["key"] != vis[0][1] for c in cands):
                            scored.append((vis[0][0] - 4.0, self.db.items[vis[0][1]]))
                        scored.sort(key=lambda x: x[0])
                        cands = [it for _, it in scored[:5]]
                    elif vis[0][0] <= 48.0:
                        cands = [self.db.items[k] for _, k in vis if k in self.db.items][:5]
            if cands:
                return cands[0], bq_info, True, cands, None
        full_low = " ".join(ln[6:] if ln.startswith("__HB__") else ln for ln in (lines or [])).lower()
        if re.search(r"\bvoucher\b|ваучер", full_low):
            vs = sorted([it for it in self.db.items.values() if it["category"] == "Ваучер"], key=lambda x: -(x["low"] or 0))
            if thumbs and self.icon_matcher.sigs:
                vis = self.icon_matcher.match_thumbs(thumbs, allowed_keys={v["key"] for v in vs}, region_order=("mid", "top_center", "top", "full"), top_k=6)
                if vis:
                    vs = [self.db.items[k] for _, k in vis if k in self.db.items]
            if vs:
                return vs[0], None, True, vs[:6], None
        if thumbs and self.icon_matcher.sigs:
            vis = self.icon_matcher.match_thumbs(
                thumbs, allowed_keys=set(self.db.items.keys()),
                region_order=("above_pot", "above_pot_in", "top_center", "top_center_in", "top_left", "top", "full", "mid"),
                top_k=6,
            )
            if vis and vis[0][0] <= 48.0:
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
                lines, stars, ic, wv, thumbs = self._ocr_box(x, y, w, h, app_rect=None, pre_img=pre_img)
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
        if foc == self.search_entry._entry or (hasattr(self, "trade_search_entry") and foc == self.trade_search_entry._entry):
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
                lines, stars, ic, wv, thumbs = run_windows_ocr_clipboard()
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

        threading.Thread(target=loop, daemon=True).start()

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
            time.sleep(1.2 if (time.time() - last_activity) < 15.0 else 3.0)

    def _on_log_match(self, path, m):
        name, num, cid, _crid, ctime, rid, trades, flag1 = m.groups()
        key = (name, num, cid, rid)
        now = time.time()
        if now - log_last_seen.get(key, 0) < DEDUP_SECONDS:
            return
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
                    for k, u in icon_urls.items():
                        nk = re.sub(r"[^a-z0-9_]+", "", str(k).lower())
                        if nk and isinstance(u, str) and u.startswith("http"):
                            self.icon_url_map[nk] = u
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
            ok = fetch_and_save_live_market(cfg)
            if ok or manual:
                self.ev_queue.put(("live_synced", (ok, manual)))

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
                        if self.current_item and self.current_item["key"] in self.db.items:
                            self.show_item(self.db.items[self.current_item["key"]], source="Updated", log_meta=self.current_log_meta, add_recent=False, preserve_state=True)
                        self._set_status("Values updated!" if not auto else "Values auto-updated")
                    elif kind == "live_synced":
                        ok, is_manual = payload
                        if ok:
                            self._render_market_watch()
                            if self.current_item:
                                self.show_item(self.current_item, source="Live", log_meta=self.current_log_meta, add_recent=False, preserve_state=True)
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
                    elif kind == "ocr_match":
                        it, src, bq, co, cands = payload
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
                self.root.after(100 if (had_ev or self.ocr_busy) else 300, self._poll_events)


def run_best_ui():
    try:
        import customtkinter as ctk
        root = ctk.CTk()
        BSSPhoenixCTkApp(root)
        root.mainloop()
        return
    except Exception:
        pass
    root = tk.Tk()
    BSSValueInspectorApp(root)
    root.mainloop()


if __name__ == "__main__":
    run_best_ui()
