# Вечный лаунчер BSS Value Inspector v4.2 (ультра-лёгкий CustomTkinter + Pillow, ~50 МБ RAM, Single-Instance Mutex, мгновенный старт без лишнего ast.parse).
# Внутри нет паролей, токенов и ключей — только публичные настройки источников обновлений (GitHub + резерв Google Диск).
# При сбое новой версии кода на старте лаунчер пишет crash.log и сам откатывается на прошлую рабочую копию.

import ast
import base64
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import ctypes
import dataclasses
from datetime import datetime, timezone
import decimal
import difflib
import email
import functools
import gc
import glob
import gzip
import hashlib
import hmac
from html.parser import HTMLParser
import http.client
import importlib.util
import io
import itertools
import json
import logging
import math
import mimetypes
import os
import pathlib
import queue
import re
import shutil
import socket
import sqlite3
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import traceback
import typing
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
import winreg
import xml.etree.ElementTree as ET
import zipfile
import zlib

# Явные импорты для PyInstaller: ультра-лёгкий CustomTkinter + Pillow (БЕЗ тяжёлого WebView2/Chromium!)
try:
    import customtkinter as ctk  # noqa: F401
except Exception:
    ctk = None

try:
    from PIL import Image, ImageDraw, ImageGrab  # noqa: F401
except Exception:
    Image = None

LAUNCHER_VERSION = "4.2"

# Задаём AppUserModelID чтобы Windows Taskbar показывал нашу фирменную иконку
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BSSValueInspector.Desktop.1")
except Exception:
    pass

_SINGLE_INSTANCE_MUTEX = None


def _acquire_single_instance_or_focus():
    """Гарантирует, что запущена только 1 копия программы. При повторном клике поднимает уже открытое окно."""
    global _SINGLE_INSTANCE_MUTEX
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        k32.CreateMutexW.restype = ctypes.c_void_p
        k32.CloseHandle.argtypes = [ctypes.c_void_p]
        k32.CloseHandle.restype = ctypes.c_bool
        h = k32.CreateMutexW(None, True, "Local\\BSS_Value_Inspector_SingleInstance_v4")
        err = ctypes.get_last_error()
        if err == 183:  # ERROR_ALREADY_EXISTS
            if h:
                k32.CloseHandle(h)
            _focus_existing_window()
            return False
        _SINGLE_INSTANCE_MUTEX = h
    except Exception:
        pass
    return True


def _release_single_instance_mutex():
    global _SINGLE_INSTANCE_MUTEX
    if _SINGLE_INSTANCE_MUTEX:
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.ReleaseMutex.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.ReleaseMutex(_SINGLE_INSTANCE_MUTEX)
            k32.CloseHandle(_SINGLE_INSTANCE_MUTEX)
        except Exception:
            pass
        _SINGLE_INSTANCE_MUTEX = None


def _focus_existing_window():
    try:
        u32 = ctypes.windll.user32
        ENUM_PROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_ssize_t)
        buf = ctypes.create_unicode_buffer(256)

        def cb(hwnd, _lp):
            if u32.IsWindowVisible(hwnd):
                u32.GetWindowTextW(hwnd, buf, 256)
                if "BSS Value Inspector" in buf.value:
                    u32.ShowWindow(hwnd, 9)  # SW_RESTORE
                    u32.SetForegroundWindow(hwnd)
                    return False
            return True

        u32.EnumWindows(ENUM_PROC(cb), 0)
    except Exception:
        pass


IS_FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if IS_FROZEN else __file__))
BUNDLE_DIR = getattr(sys, "_MEIPASS", APP_DIR)

INSTALL_DIR = os.path.join(os.path.expanduser("~"), "BSS Value Inspector")
DATA_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "BSS_Value_Inspector",
)
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except Exception:
    DATA_DIR = APP_DIR

CORE_PATH = os.path.join(DATA_DIR, "app_core.py")
BACKUP_PATH = os.path.join(DATA_DIR, "app_core_backup.py")
UPDATE_META_PATH = os.path.join(DATA_DIR, "update_meta.json")
STAGING_DIR = os.path.join(DATA_DIR, "staging")
CRASH_LOG_PATH = os.path.join(DATA_DIR, "crash.log")
BUNDLED_CORE_PATH = os.path.join(BUNDLE_DIR, "bss_value_inspector.pyw")
ICON_ICO_PATH = os.path.join(BUNDLE_DIR, "assets", "app_icon.ico")
ICON_PNG_PATH = os.path.join(BUNDLE_DIR, "assets", "app_icon.png")
if not os.path.isfile(ICON_ICO_PATH):
    ICON_ICO_PATH = os.path.join(APP_DIR, "assets", "app_icon.ico")
if not os.path.isfile(ICON_PNG_PATH):
    ICON_PNG_PATH = os.path.join(APP_DIR, "assets", "app_icon.png")


def _load_embedded_cfg():
    cfg = {
        "github_repo": "",
        "github_branch": "main",
        "update_link": "",
        "manifest_url": "",
    }
    try:
        import launcher_cfg
        cfg["github_repo"] = str(getattr(launcher_cfg, "GITHUB_REPO", "") or "").strip()
        cfg["github_branch"] = str(getattr(launcher_cfg, "GITHUB_BRANCH", "main") or "main").strip()
        cfg["update_link"] = str(getattr(launcher_cfg, "UPDATE_LINK", "") or "").strip()
        cfg["manifest_url"] = str(getattr(launcher_cfg, "MANIFEST_URL", "") or "").strip()
    except Exception:
        pass

    if not IS_FROZEN:
        cfg_file = os.path.join(APP_DIR, "update_config.json")
        if os.path.isfile(cfg_file):
            try:
                with open(cfg_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    cfg["github_repo"] = cfg["github_repo"] or str(d.get("github_repo", "") or "").strip()
                    cfg["github_branch"] = str(d.get("github_branch") or cfg["github_branch"] or "main").strip()
                    cfg["update_link"] = cfg["update_link"] or str(d.get("fallback_link", "") or "").strip()
                    cfg["manifest_url"] = cfg["manifest_url"] or str(d.get("manifest_url", "") or "").strip()
            except Exception:
                pass
    return cfg


def _parse_ver(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v or ""))]
    return tuple(nums) if nums else (0,)


def _ver_gt(a, b):
    ta, tb = _parse_ver(a), _parse_ver(b)
    n = max(len(ta), len(tb))
    return (ta + (0,) * (n - len(ta))) > (tb + (0,) * (n - len(tb)))


def _app_ver_key(v):
    """Новая ветка версий 1.0, 1.1, 1.2... (major < 10) всегда новее legacy v10..v17."""
    t = _parse_ver(v)
    if not t or t == (0,):
        return (0, 0, 0)
    epoch = 0 if t[0] >= 10 else 1
    return (epoch,) + t + (0,) * max(0, 3 - len(t))


def _app_ver_gt(a, b):
    return _app_ver_key(a) > _app_ver_key(b)


def _get_desktop_dir():
    try:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf) == 0 and buf.value:
            return buf.value
    except Exception:
        pass
    return os.path.join(os.path.expanduser("~"), "Desktop")


def _run_uninstaller_ui(silent=False):
    """Полное, чистое удаление BSS Value Inspector (вызывается из Пуска, Параметров Windows или настроек)."""
    lang = "en"
    try:
        sp = os.path.join(DATA_DIR, "inspector_settings.json")
        if os.path.isfile(sp):
            with open(sp, "r", encoding="utf-8") as f:
                lang = str((json.load(f) or {}).get("lang", "en")).lower()
    except Exception:
        pass
    en = (lang != "ru")

    if not silent:
        try:
            r = tk.Tk()
            r.withdraw()
            r.attributes("-topmost", True)
            title = "Uninstall BSS Value Inspector" if en else "Удаление BSS Value Inspector"
            msg = (
                f"Completely remove BSS Value Inspector from your PC?\n\n"
                f"This will delete:\n"
                f"• App folder: {INSTALL_DIR}\n"
                f"• Settings & cache: {DATA_DIR}\n"
                f"• Desktop & Start Menu shortcuts + Windows Apps entry"
            ) if en else (
                f"Полностью удалить BSS Value Inspector с ПК?\n\n"
                f"Будут удалены:\n"
                f"• Папка программы: {INSTALL_DIR}\n"
                f"• Кэш и настройки: {DATA_DIR}\n"
                f"• Ярлыки (Рабочий стол, Пуск) и запись в Приложениях Windows"
            )
            ok = messagebox.askyesno(title, msg, icon="warning", parent=r)
            r.destroy()
            if not ok:
                return
        except Exception:
            pass

    # 1. Закрываем все другие запущенные копии программы (кроме нас и нашего PyInstaller-родителя)
    my_pid = os.getpid()
    my_ppid = os.getppid()
    cno = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        subprocess.run(
            ["taskkill", "/IM", "BSS_Value_Inspector.exe", "/FI", f"PID ne {my_pid}", "/FI", f"PID ne {my_ppid}", "/F"],
            creationflags=cno, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5,
        )
    except Exception:
        pass

    # 2. Удаляем ярлыки (Рабочий стол с учётом OneDrive + Меню Пуск)
    desktop_dirs = {_get_desktop_dir(), os.path.join(os.path.expanduser("~"), "Desktop")}
    start_dir = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
    for p in (
        [os.path.join(d, "BSS Value Inspector.lnk") for d in desktop_dirs if d]
        + [
            os.path.join(start_dir, "BSS Value Inspector.lnk"),
            os.path.join(start_dir, "Uninstall BSS Value Inspector.lnk"),
        ]
    ):
        if p and os.path.isfile(p):
            try:
                os.remove(p)
            except Exception:
                pass

    # 3. Удаляем запись из «Установленные приложения» (HKCU — без прав админа)
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BSSValueInspector")
    except Exception:
        pass

    # 4. Фоновый тихий PowerShell-скрипт (UTF-16LE EncodedCommand — безопасно для кириллицы, без .cmd багов)
    tmp_dir = tempfile.gettempdir()
    cur_exe = os.path.abspath(sys.executable) if IS_FROZEN else ""
    paths_to_del = [INSTALL_DIR, DATA_DIR]
    if cur_exe and os.path.isfile(cur_exe):
        low_exe = cur_exe.lower()
        if not low_exe.startswith(os.path.abspath(INSTALL_DIR).lower()) and not low_exe.startswith(os.path.abspath(DATA_DIR).lower()):
            paths_to_del.append(cur_exe)

    ps_lines = [
        "for ($i = 0; $i -lt 30; $i++) {",
        "  if (-not (Get-Process -Name 'BSS_Value_Inspector' -ErrorAction SilentlyContinue)) { break }",
        "  Start-Sleep -Milliseconds 250",
        "}",
        "Start-Sleep -Milliseconds 350",
    ]
    for p in paths_to_del:
        esc = p.replace("'", "''")
        ps_lines.append(f"Remove-Item -LiteralPath '{esc}' -Recurse -Force -ErrorAction SilentlyContinue")
    enc = base64.b64encode("\n".join(ps_lines).encode("utf-16le")).decode("ascii")
    try:
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-EncodedCommand", enc],
            cwd=tmp_dir,
            creationflags=cno | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200),
            close_fds=True,
        )
    except Exception:
        pass

    if not silent:
        try:
            r = tk.Tk()
            r.withdraw()
            r.attributes("-topmost", True)
            messagebox.showinfo(
                "BSS Value Inspector",
                "BSS Value Inspector has been completely removed." if en else "BSS Value Inspector полностью удалён с компьютера.",
                parent=r,
            )
            r.destroy()
        except Exception:
            pass
    os._exit(0)


def _extract_const(code_text, name):
    m = re.search(rf'^{re.escape(name)}\s*=\s*["\']([^"\']+)["\']', (code_text or "")[:8000], re.M)
    return m.group(1).strip() if m else ""


def _load_meta():
    if os.path.isfile(UPDATE_META_PATH):
        try:
            with open(UPDATE_META_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {}


def _patch_meta(updates):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        cur = _load_meta()
        cur.update(updates)
        tmp = UPDATE_META_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cur, f, ensure_ascii=False, indent=2)
        os.replace(tmp, UPDATE_META_PATH)
    except Exception:
        pass


def _append_crash_log(title, exc_text):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"\n=== [{ts}] {title} ===\n{exc_text.rstrip()}\n"
        existing = ""
        if os.path.isfile(CRASH_LOG_PATH):
            try:
                with open(CRASH_LOG_PATH, "r", encoding="utf-8", errors="replace") as f:
                    existing = f.read()[-200_000:]
            except Exception:
                existing = ""
        with open(CRASH_LOG_PATH, "w", encoding="utf-8") as f:
            f.write(existing + entry)
    except Exception:
        pass


def _cleanup_post_exe_update():
    if IS_FROZEN:
        for suffix in (".old", ".bak"):
            old_exe = sys.executable + suffix
            if os.path.isfile(old_exe):
                try:
                    os.remove(old_exe)
                except Exception:
                    pass
    if os.path.isdir(STAGING_DIR):
        try:
            for name in os.listdir(STAGING_DIR):
                p = os.path.join(STAGING_DIR, name)
                if os.path.isfile(p) and (name.endswith(".cmd") or name.endswith(".tmp") or name.endswith(".exe")):
                    try:
                        if time.time() - os.path.getmtime(p) > 30:
                            os.remove(p)
                    except Exception:
                        pass
        except Exception:
            pass


def _peek_core_meta(path):
    """Быстрая проверка заголовка (<0.1 мс): читает только первые 8 КБ вместо медленного ast.parse всего файла."""
    if not path or not os.path.isfile(path):
        return False, "", ""
    try:
        if os.path.getsize(path) < 10_000:
            return False, "", ""
        with open(path, "r", encoding="utf-8") as f:
            head = f.read(8000)
        ver = _extract_const(head, "APP_VERSION")
        if not ver:
            return False, "", ""
        min_lver = _extract_const(head, "MIN_LAUNCHER_VERSION")
        return True, ver, min_lver
    except Exception:
        return False, "", ""


def _read_core_text(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            txt = f.read()
        if "class BSSValueInspectorApp" not in txt:
            return None
        return txt
    except Exception:
        return None


def _build_namespace(filename_label, cfg):
    return {
        "__name__": "__main__",
        "__file__": filename_label,
        "BSS_LAUNCHER_ACTIVE": True,
        "BSS_LAUNCHER_VERSION": LAUNCHER_VERSION,
        "BSS_GITHUB_REPO": cfg["github_repo"],
        "BSS_GITHUB_BRANCH": cfg["github_branch"],
        "BSS_UPDATE_LINK": cfg["update_link"],
        "BSS_MANIFEST_URL": cfg["manifest_url"],
        "BSS_CORE_PATH": CORE_PATH,
        "BSS_BACKUP_PATH": BACKUP_PATH,
        "BSS_STAGING_DIR": STAGING_DIR,
        "BSS_CRASH_LOG_PATH": CRASH_LOG_PATH,
        "BSS_INSTALL_DIR": INSTALL_DIR,
        "BSS_APP_ICON_ICO": ICON_ICO_PATH if os.path.isfile(ICON_ICO_PATH) else "",
        "BSS_APP_ICON_PNG": ICON_PNG_PATH if os.path.isfile(ICON_PNG_PATH) else "",
        "BSS_RELEASE_MUTEX": _release_single_instance_mutex,
        "BSS_APP_STARTED": False,
    }


def _run_code(code_text, filename_label, cfg):
    ns = _build_namespace(filename_label, cfg)
    exec(compile(code_text, filename_label, "exec"), ns)
    return ns


def _mark_bad_version(ver):
    if not ver:
        return
    meta = _load_meta()
    bad = list(meta.get("bad_versions", []))
    if ver not in bad:
        bad.append(ver)
    _patch_meta({"bad_versions": bad[-20:]})


def _show_fatal_error(msg):
    try:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("BSS Value Inspector — Launch Error", msg)
        r.destroy()
    except Exception:
        pass


def main():
    if "--silent-uninstall" in sys.argv:
        _run_uninstaller_ui(silent=True)
        return
    if "--uninstall" in sys.argv:
        _run_uninstaller_ui(silent=False)
        return

    if not _acquire_single_instance_or_focus():
        return

    _cleanup_post_exe_update()

    meta = _load_meta()
    bad_vers = {str(v).strip() for v in meta.get("bad_versions", []) if v}
    cfg = _load_embedded_cfg()
    if not cfg["github_repo"]:
        cfg["github_repo"] = str(meta.get("github_repo", "") or "").strip()
    if not cfg["update_link"]:
        cfg["update_link"] = str(meta.get("update_link", "") or "").strip()
    if not cfg["manifest_url"]:
        cfg["manifest_url"] = str(meta.get("manifest_url", "") or "").strip()

    bundled_path = BUNDLED_CORE_PATH
    has_bundled, bundled_ver, _ = _peek_core_meta(bundled_path)
    if not has_bundled:
        bundled_path = os.path.join(APP_DIR, "bss_value_inspector.pyw")
        has_bundled, bundled_ver, _ = _peek_core_meta(bundled_path)

    has_core, core_ver, core_min_lver = _peek_core_meta(CORE_PATH)
    has_backup, backup_ver, backup_min_lver = _peek_core_meta(BACKUP_PATH)

    core_compatible = not (core_min_lver and _ver_gt(core_min_lver, LAUNCHER_VERSION))
    backup_compatible = not (backup_min_lver and _ver_gt(backup_min_lver, LAUNCHER_VERSION))

    prefer_core = bool(meta.get("force_use_core", False))
    if prefer_core:
        _patch_meta({"force_use_core": False})

    use_downloaded = (
        has_core
        and core_compatible
        and (core_ver not in bad_vers)
        and (prefer_core or (not has_bundled) or _app_ver_gt(core_ver, bundled_ver))
    )

    if use_downloaded:
        core_code = _read_core_text(CORE_PATH)
        if core_code:
            ns = _build_namespace(CORE_PATH, cfg)
            try:
                exec(compile(core_code, CORE_PATH, "exec"), ns)
                return
            except Exception:
                tb = traceback.format_exc()
                _append_crash_log(f"Core v{core_ver} crash (started={ns.get('BSS_APP_STARTED')})", tb)
                if not ns.get("BSS_APP_STARTED", False):
                    _mark_bad_version(core_ver)
                    backup_code = _read_core_text(BACKUP_PATH) if (has_backup and backup_compatible and backup_ver not in bad_vers) else None
                    try:
                        if backup_code:
                            shutil.copy2(BACKUP_PATH, CORE_PATH)
                        elif os.path.isfile(CORE_PATH):
                            os.remove(CORE_PATH)
                    except Exception:
                        pass
                    fallback_code = backup_code or (_read_core_text(bundled_path) if has_bundled else None)
                    fallback_path = BACKUP_PATH if backup_code else bundled_path
                    if fallback_code:
                        try:
                            _run_code(fallback_code, fallback_path, cfg)
                            return
                        except Exception:
                            tb2 = traceback.format_exc()
                            _append_crash_log("Fallback crash", tb2)
                            _show_fatal_error(
                                f"Failed to launch even after rollback.\n\nDetails written to:\n{CRASH_LOG_PATH}"
                            )
                            return
                _show_fatal_error(
                    f"Unexpected error (v{core_ver}).\n\nDetails written to:\n{CRASH_LOG_PATH}"
                )
                return

    try:
        bundled_code = _read_core_text(bundled_path) if has_bundled else None
        if bundled_code:
            _run_code(bundled_code, bundled_path, cfg)
        elif has_backup and backup_compatible:
            backup_code = _read_core_text(BACKUP_PATH)
            if backup_code:
                _run_code(backup_code, BACKUP_PATH, cfg)
            else:
                raise RuntimeError("Backup core invalid")
        else:
            msg = "bss_value_inspector.pyw was not found next to the launcher."
            _append_crash_log("Missing core", msg)
            _show_fatal_error(msg)
    except Exception:
        tb = traceback.format_exc()
        _append_crash_log(f"Bundled v{bundled_ver} crash", tb)
        _show_fatal_error(
            f"Launch error (v{bundled_ver or '?'}).\n\nDetails written to:\n{CRASH_LOG_PATH}"
        )


if __name__ == "__main__":
    main()
