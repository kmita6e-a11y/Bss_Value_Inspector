"""
Утилита сборки и выпуска обновлений для BSS Value Inspector.

Команды:
  py release_tool.py configure [--repo owner/repo] [--branch main] [--fallback URL]
  py release_tool.py manifest [--bump 14.1] [--notes "Пункт 1; Пункт 2"] [--interactive]
  py release_tool.py build [--non-interactive]
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CORE_FILE = os.path.join(ROOT, "bss_value_inspector.pyw")
LAUNCHER_FILE = os.path.join(ROOT, "launcher.pyw")
CONFIG_FILE = os.path.join(ROOT, "update_config.json")
MANIFEST_FILE = os.path.join(ROOT, "manifest.json")
LAUNCHER_CFG_FILE = os.path.join(ROOT, "launcher_cfg.py")
LEGACY_LINK_FILE = os.path.join(ROOT, "update_link.txt")
EXE_FILE = os.path.join(ROOT, "BSS_Value_Inspector.exe")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def extract_const(path, name, default=""):
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        head = f.read(8000)
    m = re.search(rf'^{re.escape(name)}\s*=\s*["\']([^"\']+)["\']', head, re.M)
    return m.group(1).strip() if m else default


def set_app_version(new_ver):
    new_ver = str(new_ver).lstrip("vV").strip()
    if not new_ver:
        return
    with open(CORE_FILE, "r", encoding="utf-8") as f:
        txt = f.read()
    updated, cnt = re.subn(
        r'^(APP_VERSION\s*=\s*)["\'][^"\']+["\']',
        rf'\g<1>"{new_ver}"',
        txt,
        count=1,
        flags=re.M,
    )
    if cnt != 1:
        raise RuntimeError("Не удалось найти APP_VERSION в bss_value_inspector.pyw")
    with open(CORE_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(updated)
    print(f"[OK] APP_VERSION обновлён -> {new_ver}")


def normalize_repo(val):
    s = str(val or "").strip()
    if not s:
        return ""
    m = re.search(r"github\.com[:/]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", s, re.I)
    if m:
        s = m.group(1)
    s = s.strip("/")
    if s.lower().endswith(".git"):
        s = s[:-4]
    return s


def load_config():
    cfg = {
        "github_repo": "",
        "github_branch": "main",
        "fallback_link": "",
        "manifest_url": "",
    }
    if os.path.isfile(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                cfg.update(d)
        except Exception:
            pass
    if not cfg.get("fallback_link") and os.path.isfile(LEGACY_LINK_FILE):
        try:
            with open(LEGACY_LINK_FILE, "r", encoding="utf-8") as f:
                cfg["fallback_link"] = f.read().strip()
        except Exception:
            pass
    cfg["github_repo"] = normalize_repo(cfg.get("github_repo", ""))
    cfg["github_branch"] = str(cfg.get("github_branch") or "main").strip()
    cfg["fallback_link"] = str(cfg.get("fallback_link") or "").strip()
    cfg["manifest_url"] = str(cfg.get("manifest_url") or "").strip()
    return cfg


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_launcher_cfg(cfg):
    lines = [
        "# Автоматически сгенерировано release_tool.py — не хранит секретов.\n",
        f"GITHUB_REPO = {json.dumps(cfg.get('github_repo', ''))}\n",
        f"GITHUB_BRANCH = {json.dumps(cfg.get('github_branch', 'main'))}\n",
        f"UPDATE_LINK = {json.dumps(cfg.get('fallback_link', ''))}\n",
        f"MANIFEST_URL = {json.dumps(cfg.get('manifest_url', ''))}\n",
    ]
    with open(LAUNCHER_CFG_FILE, "w", encoding="utf-8") as f:
        f.writelines(lines)


def update_manifest(changelog=None, include_exe=True):
    app_ver = extract_const(CORE_FILE, "APP_VERSION", "14.0")
    min_lver = extract_const(CORE_FILE, "MIN_LAUNCHER_VERSION", "1.0")
    launcher_ver = extract_const(LAUNCHER_FILE, "LAUNCHER_VERSION", "2.0")

    prev = {}
    if os.path.isfile(MANIFEST_FILE):
        try:
            with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
                prev = json.load(f)
        except Exception:
            prev = {}

    if changelog is None:
        changelog = prev.get("changelog") or [f"Обновление v{app_ver}"]

    core_sha = sha256_file(CORE_FILE)
    core_size = os.path.getsize(CORE_FILE)

    exe_block = dict(prev.get("exe") or {"file": "BSS_Value_Inspector.exe", "sha256": "", "size": 0, "url": ""})
    if include_exe and os.path.isfile(EXE_FILE):
        exe_block["file"] = "BSS_Value_Inspector.exe"
        exe_block["sha256"] = sha256_file(EXE_FILE)
        exe_block["size"] = os.path.getsize(EXE_FILE)

    manifest = {
        "schema_version": 2,
        "app_version": app_ver,
        "launcher_version": launcher_ver,
        "min_launcher_version": min_lver,
        "released_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "changelog": changelog,
        "core": {
            "file": "bss_value_inspector.pyw",
            "sha256": core_sha,
            "size": core_size,
            "url": str((prev.get("core") or {}).get("url") or ""),
        },
        "exe": exe_block,
    }
    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"[OK] manifest.json обновлён: app v{app_ver}, launcher v{launcher_ver}")
    print(f"     core sha256: {core_sha} ({core_size} байт)")
    if exe_block.get("sha256"):
        print(f"     exe  sha256: {exe_block['sha256']} ({exe_block['size']} байт)")
    return manifest


def cmd_configure(args):
    cfg = load_config()
    if args.repo is not None:
        cfg["github_repo"] = normalize_repo(args.repo)
    if args.branch is not None:
        cfg["github_branch"] = args.branch.strip() or "main"
    if args.fallback is not None:
        cfg["fallback_link"] = args.fallback.strip()
    if args.manifest_url is not None:
        cfg["manifest_url"] = args.manifest_url.strip()

    if args.interactive:
        print("=== Настройка каналов обновлений (Enter — оставить текущее) ===")
        cur_repo = cfg["github_repo"] or "(не задан)"
        v = input(f"GitHub репозиторий (owner/repo или URL) [{cur_repo}]: ").strip()
        if v:
            cfg["github_repo"] = normalize_repo(v)

        cur_br = cfg["github_branch"] or "main"
        v = input(f"Ветка GitHub [{cur_br}]: ").strip()
        if v:
            cfg["github_branch"] = v

        cur_fb = cfg["fallback_link"] or "(не задан)"
        v = input(f"Резервная ссылка Google Диска [{cur_fb}]: ").strip()
        if v:
            cfg["fallback_link"] = v

    save_config(cfg)
    print(f"[OK] update_config.json сохранён: GitHub={cfg['github_repo'] or '(нет)'}, fallback={'OK' if cfg['fallback_link'] else '(нет)'}")


def cmd_manifest(args):
    notes = None
    if args.bump:
        set_app_version(args.bump)
    if args.notes:
        notes = [x.strip() for x in re.split(r"[;\n]+", args.notes) if x.strip()]

    if args.interactive:
        cur = extract_const(CORE_FILE, "APP_VERSION", "14.0")
        print(f"Текущая APP_VERSION: {cur}")
        nv = input(f"Новая версия (Enter — оставить {cur}): ").strip()
        if nv:
            set_app_version(nv)
        print("Введите пункты списка изменений (по одному на строку, пустая строка — завершить):")
        entered = []
        while True:
            ln = input("  • ").strip()
            if not ln:
                break
            entered.append(ln)
        if entered:
            notes = entered

    update_manifest(changelog=notes, include_exe=not args.no_exe)


def cmd_build(args):
    cfg = load_config()
    if not args.non_interactive:
        print("=== Проверка настроек обновлений перед сборкой .exe ===")
        print(f"  GitHub repo  : {cfg['github_repo'] or '(не задан — будет работать резерв Google Диска)'}")
        print(f"  GitHub branch: {cfg['github_branch']}")
        print(f"  Fallback link: {cfg['fallback_link'] or '(не задан)'}")
        ans = input("Изменить настройки перед сборкой? [y/N]: ").strip().lower()
        if ans in ("y", "yes", "д", "да"):
            cmd_configure(argparse.Namespace(repo=None, branch=None, fallback=None, manifest_url=None, interactive=True))
            cfg = load_config()

    # Проверяем PyInstaller
    chk = subprocess.run([sys.executable, "-m", "pip", "show", "pyinstaller"], capture_output=True)
    if chk.returncode != 0:
        print("[INFO] Устанавливаю PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])

    write_launcher_cfg(cfg)
    try:
        print("[INFO] Собираю BSS_Value_Inspector.exe (30–60 сек)...")
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--onefile", "--windowed", "--clean",
            "--paths", ROOT,
            "--name", "BSS_Value_Inspector",
            "--add-data", f"{CORE_FILE};.",
            "--collect-all", "customtkinter",
            "--hidden-import", "PIL.Image",
            "--hidden-import", "PIL.ImageDraw",
            "--hidden-import", "PIL.ImageGrab",
            "--exclude-module", "webview",
            "--exclude-module", "pythonnet",
            "--exclude-module", "clr_loader",
        ]
        ico_file = os.path.join(ROOT, "assets", "app_icon.ico")
        png_file = os.path.join(ROOT, "assets", "app_icon.png")
        if os.path.isfile(ico_file):
            cmd += ["--icon", ico_file, "--add-data", f"{ico_file};assets"]
        if os.path.isfile(png_file):
            cmd += ["--add-data", f"{png_file};assets"]
        icons_dir = os.path.join(ROOT, "assets", "icons")
        if os.path.isdir(icons_dir):
            cmd += ["--add-data", f"{icons_dir};assets/icons"]
        icon_bank = os.path.join(ROOT, "assets", "icon_bank_v2.zlib")
        if os.path.isfile(icon_bank):
            cmd += ["--add-data", f"{icon_bank};assets"]
        cmd.append(LAUNCHER_FILE)
        subprocess.check_call(cmd, cwd=ROOT)
        built = os.path.join(ROOT, "dist", "BSS_Value_Inspector.exe")
        if not os.path.isfile(built):
            raise RuntimeError("dist/BSS_Value_Inspector.exe не создан")
        shutil.copy2(built, EXE_FILE)
        print(f"[DONE] Готово: {EXE_FILE} ({os.path.getsize(EXE_FILE):,} байт)")
    finally:
        for p in (
            os.path.join(ROOT, "build"),
            os.path.join(ROOT, "dist"),
            os.path.join(ROOT, "BSS_Value_Inspector.spec"),
            LAUNCHER_CFG_FILE,
        ):
            try:
                if os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
                elif os.path.isfile(p):
                    os.remove(p)
            except Exception:
                pass

    update_manifest(include_exe=True)


def main():
    p = argparse.ArgumentParser(description="BSS Value Inspector release & build tool")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_cfg = sub.add_parser("configure", help="Настроить GitHub и резерв Google Диска")
    p_cfg.add_argument("--repo", default=None)
    p_cfg.add_argument("--branch", default=None)
    p_cfg.add_argument("--fallback", default=None)
    p_cfg.add_argument("--manifest-url", dest="manifest_url", default=None)
    p_cfg.add_argument("--interactive", action="store_true")

    p_man = sub.add_parser("manifest", help="Обновить APP_VERSION и manifest.json с SHA-256")
    p_man.add_argument("--bump", default="")
    p_man.add_argument("--notes", default="")
    p_man.add_argument("--no-exe", action="store_true")
    p_man.add_argument("--interactive", action="store_true")

    p_bld = sub.add_parser("build", help="Собрать BSS_Value_Inspector.exe и обновить manifest.json")
    p_bld.add_argument("--non-interactive", action="store_true")

    args = p.parse_args()
    if args.cmd == "configure":
        cmd_configure(args)
    elif args.cmd == "manifest":
        cmd_manifest(args)
    elif args.cmd == "build":
        cmd_build(args)


if __name__ == "__main__":
    main()
