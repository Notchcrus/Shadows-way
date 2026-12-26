<p align="center">
  <img src="assets/logo.webp" alt="Shadows way logo" width="180">
</p>

<h1 align="center">Shadows way</h1>

<p align="center">
  <strong>Scan. Find. Organize.</strong><br>
  A free Windows utility for creating file lists and working with folders.
</p>

<p align="center">
  <a href="https://github.com/Notchcrus/Shadows-way/releases/latest"><img src="https://img.shields.io/badge/Download-Latest_release-C62828?style=for-the-badge&logo=github&logoColor=white" alt="Download latest release"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/github/v/release/Notchcrus/Shadows-way?label=Version&color=C62828" alt="Latest release">
  <img src="https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-146EB4" alt="Windows 10 and 11 x64">
  <img src="https://img.shields.io/badge/Interface-9%20languages-BA8D35" alt="9 languages">
  <img src="https://img.shields.io/badge/Price-Free-27804B" alt="Free to use">
</p>

<p align="center">
  <a href="#download">Download</a> ·
  <a href="#features">Features</a> ·
  <a href="#whats-new-in-122">What's new</a> ·
  <a href="#languages">Languages</a>
</p>

---

## About

**Shadows way** is a free desktop utility developed by Andrii Lanko at **Shadows Captains**. Create structured lists of files, filter results, compare folders, find duplicates and rename files in batches — without using Excel.

The first public release, **1.2**, is available for Windows 10 and 11 (64-bit). The source code is available under the project's custom license.

## Download

Choose a package on the [official release page](https://github.com/Notchcrus/Shadows-way/releases/latest).

| Edition | Description |
| --- | --- |
| [Windows installer (v1.2.2)](https://github.com/Notchcrus/Shadows-way/releases/download/v1.2.2/Shadows_way_1.2.2_Setup.exe) | Standard installation with Start menu and optional desktop shortcuts. |
| [Portable ZIP (v1.2.2)](https://github.com/Notchcrus/Shadows-way/releases/download/v1.2.2/Shadows_way_1.2.2_Portable.zip) | Extract into a new folder, then launch the EXE. No app installation required. |
| [Source code](https://github.com/Notchcrus/Shadows-way/tree/v1.2.2) | Browse and modify the project's source code under its license. |

### System requirements

- Windows 10 or 11, x64.
- Microsoft Visual C++ Redistributable x64 **14.44.35211.0 or newer** for release 1.2. If needed, download the [official x64 runtime](https://aka.ms/vc14/vc_redist.x64.exe) from Microsoft.
- **Python and Excel are not required** to run the released application.

The installer checks the runtime and offers Microsoft's official page if it is missing or too old. For the portable edition, extract the entire ZIP into a new folder. Keep the EXE, `_internal`, and `Licenses` together. See `START_HERE.txt` for the exact runtime requirement of a build.

The release is not digitally signed, so Windows may display a SmartScreen warning. Download only from the official repository and verify the provided SHA-256 checksums.

## Features

| Feature | Description |
| --- | --- |
| File lists | Scan folders and subfolders; sort results; display sizes in B, KB, MB or GB. |
| Search and filters | Filter by name, multiple extensions, size and date; save named filter sets. |
| Copy and export | Copy names, paths or other supported fields; export TXT, CSV, XLSX, HTML, JSON and XML. |
| Folder comparison | Compare two folders and identify differences. |
| Duplicate detection | Identify identical files using size and SHA-256 content hashes. |
| Batch renaming | Preview changes, rename selected files and undo the last successful batch. |
| Workspace | Independent tabs, customizable columns, quick search, periodic automatic refresh. |
| Personalization | Light, dark and system themes; global configurable shortcuts, tray and mini-assistant. |
| Windows integration | Explorer context menu, optional startup, always-on-top mode. |
| Settings | Scan history, saved folders, named filters and import/export of supported settings. |
| Updates | Check for new releases and download verified Windows packages directly in the app. |

## What's new in 1.2.2

- Corrected premature text truncation in duplicate search and other file tool tables.
- Duplicate search shows checked and matched file counts, progress and confirmed rows while the scan is still running.
- The duplicate results size column uses the file size unit selected in Appearance settings.
- Download updates directly in the app, with progress, cancellation and SHA-256 validation. Installed editions receive the installer; portable editions receive a ZIP archive.
- Check for updates directly from Settings → Updates.

## What's new in 1.2

- Configurable columns (visibility, order and widths)
- Persistent undo for the last successful batch rename
- Quick search within results without rescanning
- Independent tabs for separate folder scans
- Automatic periodic refresh
- Windows installer and portable package
- Integrated update checks

## Languages

| | | |
| --- | --- | --- |
| English | Українська | Русский |
| Français | Deutsch | Español |
| 简体中文 | हिन्दी | 日本語 |

## Getting started

1. Download and launch Shadows way.
2. Select a folder and configure filters if needed.
3. Start scanning.
4. Copy results with **Ctrl+C**, or export them to a file.
5. Open Tools for folder comparison, duplicates, batch renaming and history.

For valuable files, review the rename preview and keep a backup. Undo is limited to the last successful batch.

## Build from source

The ready-to-use binaries do not require Python; building from source does.

- Install Python 3.12 x64 and Inno Setup 6.3+ if building the installer.
- Run `build.bat` to build the application or `build_release.bat` to build the release package.
- The [Windows build workflow](.github/workflows/windows-build.yml) runs tests, prepares license materials and stages release assets.

See [build and release instructions](GITHUB_SETUP.md), the [Windows checklist](WINDOWS_CHECKLIST.md) and [Qt replacement instructions](REPLACING_QT.md).

## Support

- [Report a bug or suggest a feature](https://github.com/Notchcrus/Shadows-way/issues)
- [All releases](https://github.com/Notchcrus/Shadows-way/releases)

## License

Shadows way is **free to use**, with source code available under the custom [Shadows Captains License](LICENSE.md). Free redistribution and modification are permitted subject to its terms; resale requires permission. This is a source-available license, not an OSI open-source license.

Third-party components retain their own licenses. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), the `Licenses` folder in the distribution and corresponding source archives in Releases.

---

## Руководство на русском

**Shadows way 1.2** — бесплатная программа для Windows для работы со списками файлов, сравнения папок, поиска дубликатов и массового переименования без Excel. [Скачать актуальную версию](https://github.com/Notchcrus/Shadows-way/releases/latest).

<details>
<summary><strong>Подробная инструкция, сборка и ограничения</strong></summary>

### Использование

- «Все файлы» (по умолчанию) сканирует файлы любого расширения, в том числе неизвестные и без расширения. Глубина 0 — только текущая папка, -1 — все подпапки. Поиск по части имени и расширениям регистронезависим.
- «Форматы…» открывает библиотеку распространённых форматов с категориями. Отметьте нужные расширения; целые категории можно выбирать одним щелчком. Редактор позволяет добавлять/удалять категории и расширения. Это не исчерпывающий список всех форматов. Пользовательский фильтр принимает значения через пробел, запятую или точку с запятой.
- «Сохранить набор…» запоминает глубину, режим, расширения и часть имени под выбранным названием. Выбор набора восстанавливает параметры; набор можно заменить или удалить. Избранные папки сохраняются отдельно.
- Ctrl+C в таблице копирует выделенные строки или все видимые строки, если выделения нет. Ctrl+A выделяет все строки. В полях ввода сохраняется обычное текстовое копирование. Двойной щелчок по имени открывает файл, по пути — родительскую папку.
- Экспорт TXT (табличный текст), CSV, XLSX, HTML, JSON, XML сохраняет видимую после быстрого поиска часть текущего списка в порядке отображения. Если поиск ещё идёт, экспортируется текущий частичный результат. CSV защищает текстовые поля с начальным знаком формулы апострофом; XLSX сохраняет такие поля как текст.
- Мини-помощник скрывает таблицу, расширенные параметры и экспорт, оставляет выбор папки, запуск/паузу/остановку и копирование видимых результатов. Кнопка ↗ возвращает полное окно. Поиск использует текущие фильтры.
- Шестерёнка: три темы, 9 языков, автозапуск, закрытие в трей или выход, поверх окон, мини-режим, горячие клавиши, сброс. Настройки хранятся в %APPDATA%\Shadows Captains\Shadows way\settings.json. Сброс очищает также наборы, библиотеку, избранное и историю.
- Горячие клавиши: Ctrl+Shift+S — восстановить окно, Ctrl+Shift+F — открыть окно и начать поиск с текущими параметрами, Ctrl+Shift+P — пауза/продолжение. В настройках можно изменить или очистить комбинацию. Допустимы Ctrl/Alt/Shift/Win + латинская буква, цифра, F1–F24 (F12 зарезервирована Windows). Проверяются дубликаты и конфликт регистрации. На Windows применяется RegisterHotKey (не глобальный перехват клавиатуры); на других системах только локальные сочетания.
- Трей: открыть, мини-помощник, настройки, выход. Если трей недоступен, приложение завершится при закрытии.
- Обычный поиск, сравнение и поиск дубликатов не изменяют найденные файлы; каталоговые символические ссылки и точки повторной обработки Windows пропускаются, чтобы избегать циклов. Ошибки доступа учитываются в счётчике. Экспорт создаёт файл только по выбранному пользователем пути.

Размер файла: в настройках → «Внешний вид» выберите Б, КБ, МБ или ГБ. По умолчанию байты. Единицы десятичные (1 МБ = 1 000 000 байт). При выборе другой единицы результаты обновляются без сканирования, сортировка использует точный размер, а экспорт сохраняет байты.

### Новое в 1.2

- **Настройка столбцов:** нажмите «Столбцы» рядом с быстрым поиском или в меню «Инструменты». Отметьте видимые столбцы (минимум один), передвиньте кнопками «Выше/Ниже» либо перетащите заголовки. Добавлены два необязательных столбца: расширение и относительный путь. Порядок, ширина и видимость сохраняются для всех вкладок. Экспорт по-прежнему содержит стандартные пять полей и точный размер в байтах.
- **Отмена переименования:** после успешной операции 1.2 записывает последний пакет изменений в локальный файл `rename_undo.json` рядом с settings.json. В меню «Инструменты → Отменить переименование» отображается обратный список и требуется подтверждение. Все пути проверяются повторно: файл должен иметь прежний идентификатор, размер и время изменения, а исходный путь должен быть свободен. Отменяется только последний успешный пакет, даже после перезапуска. Переименования из 1.1 не восстановить через эту функцию, поскольку старая версия не вела журнал. Не запускайте одновременно несколько экземпляров программы. Если остался `rename_undo.pending.json`, вероятно, запись прервалась или откат был неполным: программа блокирует новый пакет и отмену, чтобы не потерять сведения. Проверьте сохранённые пары путей и состояние файлов вручную, создайте резервную копию журнала и только после разрешения ситуации уберите pending-файл. Не удаляйте его вслепую.
- **Быстрый поиск:** в поле «Быстрый поиск по результатам» введите часть имени, пути, расширения, даты или размера в байтах. Все введённые через пробел слова должны встретиться в строке. Поиск работает без повторного доступа к диску, без учёта регистра, и отдельно на каждой вкладке. Ctrl+C, экспорт и поиск дубликатов используют видимые результаты; при выделении копируются только выбранные строки. Массовое переименование по-прежнему требует выделения.
- **Вкладки:** «Новая вкладка» или Ctrl+T, закрытие через × или Ctrl+W. Папка, фильтры, режим копирования, быстрый поиск, сортировка, автообновление и результаты независимы. Можно одновременно выполнять поиск в разных вкладках; пауза и остановка управляют текущей. Закрытие активной вкладки требует подтверждения. При выходе состояние последней активной вкладки (параметры, не сами результаты) сохраняется; остальные вкладки и результаты не восстанавливаются после перезапуска.
- **Автообновление:** включите флажок в нужной вкладке и выполните обычный поиск. После его завершения примерно через 15 секунд программа повторит последний поиск с теми же фильтрами в фоновом потоке. Новый снимок заменяет старый только при завершении без ошибок. При ошибке или отмене предыдущий список сохраняется. Изменённые, добавленные и удалённые файлы отражаются на следующем успешном цикле. Это периодическое повторное сканирование, а не Watcher мгновенных файловых событий; большие каталоги могут обновляться дольше. Автоматические обновления не создают записи истории; выключите флажок, чтобы прекратить циклы. Для избежания нагрузки выполняется не более одного автоматического обхода одновременно; пока открыт диалог, новые автоматические обходы не запускаются.
- **Установщик:** установите Python 3.12 x64 и Inno Setup 6.3+ (https://jrsoftware.org/isdl.php). Запустите `build_release.bat` из распакованной папки проекта. После успешной сборки получите папку `dist\Shadows way 1.2`, установщик `release\Shadows_way_1.2_Setup.exe` и готовые файлы `release-assets` (Portable.zip, Setup.exe, BUILD_INFO.json, контрольные суммы); соответствующие исходники Qt/PySide6 находятся отдельно в `release-sources`. Если Inno Setup установлен в нестандартное место, задайте переменную ISCC_PATH с полным путём к ISCC.exe. Setup устанавливает приложение для текущего пользователя без прав администратора, создаёт ярлык в меню Пуск, опционально на рабочем столе. Удаление сохраняет AppData, историю, журнал отмены и пользовательские файлы. Установленный бинарник называется Shadows way.exe — стабильное имя для последующих обновлений. Языки мастера установки: английский и русский; приложение поддерживает девять. Setup и бинарник не подписаны; цифровая подпись не добавлена.
- **Проверка обновлений:** кнопка «Проверить обновления» на вкладке «Обновления» в настройках, меню «Инструменты → Проверить обновления» или автоматическая проверка при запуске (если включена в настройках). При обнаружении новой стабильной версии программа показывает описание и кнопку «Обновить». После нажатия скачивает установщик EXE для установленной версии или ZIP для портативной, показывает прогресс и сверяет размер и SHA-256 с файлами релиза. Проверенный пакет сохраняется в папке «Загрузки». Для установщика доступна кнопка запуска установки, для ZIP — открытие папки загрузки. При отмене или ошибке незавершённая загрузка удаляется. По умолчанию используется официальный репозиторий Shadows way; явно заданный доверенный репозиторий сохраняется при обновлении настроек.
- **GitHub:** workflow `.github/workflows/windows-build.yml` запускает тесты, собирает портативный ZIP и Setup, записывает лицензии и фактические версии, сохраняет бинарный артефакт Shadows-way-Windows и исходный артефакт Shadows-way-Sources. Ручной запуск не публикует релиз. Отправка тега `v1.2` (точное соответствие VERSION) запускает ту же сборку и, после успешной проверки контрольных сумм бинарных файлов и архивов исходников, публикацию в официальном репозитории. Подробности в [GITHUB_SETUP.md](GITHUB_SETUP.md). Релиз v1.2 опубликован владельцем репозитория. Не публикуйте секреты и личные настройки.

### Новое в 1.1

- **Сравнение двух папок:** «Инструменты → Сравнение папок». Укажите A и B, сопоставьте рекурсивно по относительным путям или именам (без учёта регистра). Результаты: только A/B, несколько совпадений, равный размер, различия либо одинаковое содержимое при включённом SHA-256. Равный размер не доказывает тождество. Ошибки доступа и отмена делают результат неполным. Копирование и экспорт отчёта CSV.
- **Дубликаты:** сначала выполните основной поиск. «Инструменты → Поиск дубликатов» группирует текущий список по имени, размеру либо SHA-256 содержимого. В режиме содержимого проверяются только кандидаты с одинаковым размером. По мере проверки отображаются прогресс, число проверенных файлов и найденных дубликатов, а подтверждённые совпадения сразу появляются в таблице. Результаты можно копировать и экспортировать CSV. Удаление не предусмотрено.
- **Расширенное копирование:** список режимов под таблицей: имена с расширениями, полные пути, имена без последнего расширения, относительные пути от папки последнего сканирования, только последнее расширение без точки, уникальные имена (точные совпадения без повторов). Ctrl+C использует выбранный режим; выделение либо весь список.
- **Размер и дата:** кнопка «Размер и дата…» рядом с фильтрами. Минимум/максимум в десятичных МБ, даты от/до в YYYY-MM-DD включительно, выбор даты создания или изменения. Пустое поле снимает границу. Действует при следующем поиске, сохраняется в именованных наборах.
- **Массовое переименование:** выделите строки в таблице, откройте инструмент, задайте замену текста, префикс, суффикс, нумерацию (при необходимости включите расширение). Предпросмотр обязательный; изменения выполняются только после подтверждения. Запрещены существующие цели, повторяющиеся имена, зарезервированные в Windows имена, смена только регистра и обмен именами. Содержимое не изменяется. При ошибке выполняется попытка отката ранее выполненных операций. Если откат неполный, программа сообщает проблемные пути; список очищается. Не изменяйте одновременно выбранные файлы в других программах. Для массовой операции с ценными файлами сначала сделайте резервную копию. После успеха повторное сканирование обновит результаты фильтра.
- **Контекстное меню:** в настройках → «Поведение» включите пункт Windows. В правом меню папки или пустого пространства внутри папки появится команда «Сканировать в Shadows way» (Windows 11: возможно, в «Показать дополнительные параметры»). Регистрация только в HKCU, без прав администратора, по умолчанию выключена. Команда открывает экземпляр программы и сканирует папку с последними фильтрами. Для избежания конкуренции за глобальные горячие клавиши и настройки перед запуском из проводника закройте другой экземпляр приложения. Если переместили EXE, пересохраните настройку. Отключите пункт перед удалением EXE.
- **История:** хранит до 100 последних обычных поисков, включая остановленные, дату, папку, количество, статус и параметры фильтра. «История сканирования» → двойной щелчок или «Восстановить параметры». Затем можно снова начать поиск. Историю можно очистить.
- **Резервное копирование:** «Инструменты → Экспорт настроек» — JSON со всеми текущими параметрами и наборами, кроме истории. Импорт с подтверждением обновляет внешний вид, язык, фильтры, библиотеку, избранное и наборы; не меняет горячие клавиши, автозапуск, пункт Windows и историю, чтобы исключить неожиданные системные изменения. Файл экспорта может содержать локальные пути к папкам.
- **Языки:** русский, украинский, английский, французский, немецкий, китайский (упрощённый), хинди, испанский, японский. После сохранения язык меняется без повторного сканирования.

### Локализация

`languages/{ru,uk,en,fr,de,zh,hi,es,ja}.json` — одинаковые ключи локализации, включая категории, таблицу, настройки, трей, уведомления и авторский текст «О программе». Язык применяется сразу после сохранения. Названия пользовательских наборов/файлов не переводятся. Стандартные элементы диалогов Qt переводятся каталогами qtbase, если они установлены и включены в сборку; при отсутствии каталога отдельные стандартные надписи могут быть английскими. Технические сообщения ОС/библиотек могут оставаться на исходном языке.

### Исходники

- main.py — интерфейс и управление поиском
- scanner.py — обход папок, отмена и фильтрация
- exporter.py — экспорт
- settings.py — настройки и библиотека
- i18n.py / languages — локализация
- hotkeys.py — парсер и регистрация Win32
- file_tools.py — фильтрация, копирование, сравнение, SHA-256, безопасное переименование
- tools_ui.py — новые диалоги
- windows_integration.py — контекстное меню проводника
- build_exe.py / build.bat — сборка
- features12.py — поиск, настройки столбцов, проверка обновлений
- undo12.py — сохраняемый журнал отмены
- installer.iss / build_installer.py / build_release.bat — установщик
- tests — автоматические проверки

### Установка и портативная версия

Для обычного использования скачайте Setup.exe или Portable.zip. Портативный ZIP следует распаковать **полностью**: EXE и папку _internal нельзя разделять. Папка Licenses содержит условия сторонних компонентов, инструкции и ссылки на точные архивы исходников. Для запуска Python не нужен. Требуется системный Microsoft Visual C++ Redistributable x64 версии, указанной в START_HERE.txt / BUILD_INFO.json, или новее. Установщик проверяет наличие компонента; если его нет, предлагает официальный сайт Microsoft и прекращает установку. Для Portable распаковывайте в новую папку. Официальный x64 Runtime: https://aka.ms/vc14/vc_redist.x64.exe . Microsoft DLL не включаются в комплект. Отдельные исходные архивы нужны только для изучения/замены библиотек.

Новые релизы включают архивы Qt и PySide из проверенных upstream-источников; SHA-256 и фактический инвентарь сборки в BUILD_INFO.json. Эта проверка не является подтверждением юридического соответствия всех компонентов: перед публичным распространением проверяйте фактический список DLL, notices, compiler redistributables и соответствие исходников бинарным файлам.

### Обновление с 1.0 или 1.1

Закройте предыдущую версию Shadows way, в том числе в трее. Установите готовый Setup.exe или распакуйте Portable.zip в новую отдельную папку. При сборке из исходников используйте build.bat или build_release.bat. Путь к настройкам не изменён: существующие настройки, избранное и наборы автоматически подхватываются; новые поля получают значения по умолчанию. Не удаляйте старую папку до успешного запуска новой версии. Если был включён автозапуск, отключите его в старой версии до закрытия, затем при необходимости включите в 1.2. Не запускайте обе версии одновременно: они используют общий файл настроек.

### Запуск и сборка из исходников

1. Распакуйте архив полностью.
2. Для сборки установите Python 3.12 x64 (python.org) и Python Launcher (py).
3. Запустите `build.bat`. Он создаёт виртуальное окружение, устанавливает зависимости, прогоняет тесты и вызывает PyInstaller.
4. Исполняемый файл после **успешной** сборки: `dist\Shadows way 1.2\Shadows way 1.2.exe`. На компьютере, где запускается готовый EXE, Python не требуется.
5. Для редактирования: `.venv-release\Scripts\activate`, затем `python main.py`. Для повторной сборки — снова `build.bat`.

Сборке нужен доступ к PyPI, download.qt.io и достаточно свободного места. Qt Essentials 6.12.1, Shiboken6 6.12.1, openpyxl 3.1.5, et-xmlfile 2.0.0 и PyInstaller 6.22.3 закреплены в requirements.txt; точный список установленного окружения записывается в requirements-resolved.txt. В сборке с отдельными библиотеками скачиваются проверенные по SHA-256 исходники Qt и PySide6 (около 450 МБ). В исходном архиве нет готового EXE или Setup.exe; готовые файлы доступны в Releases. Владелец подтвердил успешную итоговую Windows-сборку и запуск. Файлы не подписаны цифровой подписью; возможны предупреждения SmartScreen.

### Проверка и ограничения

Последняя локальная проверка: 34 автоматических теста прошли. Владелец подтвердил успешную итоговую сборку GitHub Actions и запуск на Windows. Проверен инвентарь DLL и архив Licenses; исключены 53 DLL Microsoft. Точные версии Mesa и компилятора Inno Setup в метаданных не установлены. Проверка не является полной юридической сертификацией. Не все сценарии Windows (в том числе установка без подходящего Runtime в чистой среде) независимо проверены.

`python -m unittest discover -s tests -v` — тесты ядра и упаковки. `python tests/smoke_gui.py` — дополнительный тест интерфейса.

### Лицензия

Утверждённые владельцем условия распространения Shadows Captains находятся в [LICENSE.md](LICENSE.md). Программа бесплатна; разрешено редактирование и бесплатное распространение с сохранением авторства. Перепродажа запрещена по этим условиям. Это пользовательская лицензия с ограничением продаж, а не стандартная open-source лицензия. Условия компонентов сторонних разработчиков действуют независимо; см. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

</details>

---

<p align="center">
  <strong>Created by Andrii Lanko · Shadows Captains</strong><br>
  © 2026 Shadows Captains
</p>
