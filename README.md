# BSS Value Inspector

Инспектор цен Bee Swarm Simulator с **умным автообновлением** через **GitHub** (+ резерв через **Google Диск**) и **самообновлением `.exe`**.

---

## Как устроено автообновление

1. **Основной канал — GitHub (`manifest.json` + SHA-256 + GitHub Releases):**
   - Приложение раз в 2 часа (и через 3.5 сек после запуска) скачивает лёгкий файл `manifest.json` (~1 КБ) из GitHub.
   - **Обычное обновление кода** (`bss_value_inspector.pyw`) — проверяется контрольная сумма `SHA-256`, синтаксис Python и версия; старая версия сохраняется в `app_core_backup.py`, новая применяется за секунду без пересборки `.exe`.
   - **Обновление самого `.exe`** — если вышла новая версия лаунчера (`launcher_version` или `min_launcher_version`), `.exe` сам скачивает новый `BSS_Value_Inspector.exe` из GitHub Releases, проверяет `SHA-256`, аккуратно заменяет себя после закрытия и перезапускается (при ошибке возвращает старый `.exe`).
2. **Резервный канал — Google Диск:**
   - Если GitHub недоступен или ещё не указан в `update_config.json`, программа автоматически проверяет резервную ссылку на Google Диск.
3. **Защита от сбоев и «Центр обновлений» в программе:**
   - В правом нижнем углу окна кликабельная кнопка версии (`v14.0` / `⬆ v14.1`) открывает **Центр обновлений**: ручная проверка в 1 клик, список изменений (Changelog), ручной откат на прошлую версию и доступ к `crash.log`.
   - Если новое обновление упадёт при запуске, лаунчер `v2.0` сам запишет `crash.log`, добавит версию в чёрный список `bad_versions` и откатится на предыдущую рабочую копию.

---

## Первичная настройка GitHub (делается 1 раз)

1. Создай **публичный** репозиторий на GitHub (например `ТвойНик/Bss_Value_Inspector`).
2. Пропиши его в `update_config.json` (или запусти `py release_tool.py configure --interactive`):
   ```json
   {
     "github_repo": "ТвойНик/Bss_Value_Inspector",
     "github_branch": "main",
     "fallback_link": "https://drive.google.com/file/d/1EAXxBvvCeUd4qJOpWzRVwhGiSXbuvrTD/view?usp=sharing",
     "manifest_url": ""
   }
   ```
3. Запусти **`build_exe.bat`** — он вшит `update_config.json` в `BSS_Value_Inspector.exe` и обновит `manifest.json`.
4. Раздай друзьям собранный **`BSS_Value_Inspector.exe`** (один раз!).

---

## Как выкатывать обновления дальше

### Вариант 1 — Быстрое обновление кода (99% случаев, БЕЗ пересборки `.exe`)
1. Внеси правки в `bss_value_inspector.pyw`.
2. Запусти **`prepare_update.bat`** — введи новую версию (например `14.1`) и список изменений. Скрипт сам обновит `APP_VERSION` и пересчитает `SHA-256` в `manifest.json`.
3. Залей обновлённые **`bss_value_inspector.pyw`** и **`manifest.json`** в свой репозиторий на GitHub (через веб-интерфейс GitHub или `git push`).
4. *(По желанию, чтобы резерв тоже был свежим)* Загрузи `bss_value_inspector.pyw` в Google Диск через **⋮ → Управление версиями → Загрузить новую версию**.

У всех пользователей через 3.5 сек при следующем запуске (или в течение 2 часов) появится баннер обновления с кнопкой «Детали» и автоперезапуском!

### Вариант 2 — Обновление самого `.exe` (если изменился `launcher.pyw` или добавились новые библиотеки)
1. Подними `LAUNCHER_VERSION` в `launcher.pyw` (и при необходимости `MIN_LAUNCHER_VERSION` в `bss_value_inspector.pyw`).
2. **Автоматически через GitHub Actions:** просто создай тег `v14.2` (или запусти workflow `Build & Publish Release` вручную во вкладке Actions на GitHub) — GitHub сам соберёт `BSS_Value_Inspector.exe`, посчитает `SHA-256` и опубликует Release!
3. **Или локально:** запусти `build_exe.bat` и прикрепи `BSS_Value_Inspector.exe`, `bss_value_inspector.pyw` и `manifest.json` к новому GitHub Release.

У всех пользователей `.exe` **сам скачает и обновит себя**!
