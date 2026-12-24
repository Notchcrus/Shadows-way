# Qt for Python — license, corresponding sources, and replacement
Shadows way uses Qt and Qt for Python (PySide6 Essentials and Shiboken6) under the GNU LGPL version 3 option. Their copyright and licenses are separate from the Shadows Captains application license. The latter does not limit the rights granted to you by the LGPL, including modifying the library, replacing it with a compatible modified version, and reverse engineering for debugging those modifications. The application does not enforce hashes at runtime or require a signed modified library. The published hashes only check the original download.

- The GNU LGPLv3 and GPLv3 texts are in this Licenses directory.
- Qt and PySide source notices are indexed in Qt-source-notices/INDEX.json and PySide-source-notices/INDEX.json.
- Installed package versions and notices are in requirements-resolved.txt and Packages/.
- BUILD_INFO.json next to the executable includes the actual runtime Qt DLL inventory and exact upstream source checksums.

Corresponding Qt and Qt for Python source archives for this build are retained as separate assets on the official release page, https://github.com/Notchcrus/Shadows-way/releases/tag/v1.2 (for a pre-release test build, they are in the Shadows-way-Sources artifact of that same Actions run). Download both archives and SOURCE_SHA256SUMS.txt. They are not required to run the app. The archive names, upstream URLs and digests are recorded in BUILD_INFO.json. Do not use archives for a different Qt version. Official build documentation:
- https://doc.qt.io/qt-6/build-sources.html
- https://doc.qt.io/qtforpython-6/building_from_source/index.html

## Replacing shared libraries (Windows x64)
1. Close Shadows way, including its tray process. Copy the **entire portable directory** into a separate directory you own, make a backup, and work on the copy. Do not elevate the program or disable security software.
2. Build the modified Qt libraries from the corresponding source with a compatible Windows x64 compiler, Qt ABI, build configuration and dependent libraries. For a modified Qt for Python / Shiboken, build matching Python 3.12 x64 bindings against the same Qt version.
3. In the copied directory, locate the matching DLL(s) in _internal/PySide6 (paths of all original DLLs and PYDs are in BUILD_INFO.json). Replace the relevant shared files and matching plugins, dependencies or Python binding modules as required by the modified build. Preserve their relative paths. A full set of ABI-compatible libraries is necessary; an arbitrary unrelated DLL is not a compatible replacement.
4. Launch the EXE from the copied directory. Check the About dialog and the affected functionality. If startup fails, restore the backup and check versions and build configuration. The app does not require official file hashes when launching.
5. Alternatively, obtain the application source at the same Git tag, create a clean Python 3.12 x64 venv, install requirements-resolved.txt and replace the Qt/PySide packages with your modified compatible packages. Run main.py or build with build_exe.py. Build_exe.py does not require a particular Qt hash; prepare_distribution.py checks the official archives if building an official distribution. For a personally modified library build, use build_exe.py and do not label it an official release.
6. An installed copy can also be modified by replacing applicable files in its installation directory, with the same backup procedure. Future updates can replace bundled libraries; keep modified files separately.

These are practical replacement and rebuilding instructions. A full license compliance review requires checking actual artifacts, source correspondence, and applicability of all licenses. No guarantee of ABI compatibility for arbitrary modifications is given.

## Русский
Библиотеки Qt, PySide6 и Shiboken6 распространяются по собственным условиям LGPLv3, которые не ограничены лицензией Shadows Captains. Полные тексты LGPLv3 и GPLv3 включены рядом. Исходники соответствующей версии размещаются как отдельные файлы к релизу по адресу выше; для тестовой сборки доступны в артефакте Shadows-way-Sources. Пользователь может изменить и заменить динамические библиотеки и отлаживать изменения. Закройте приложение и сделайте копию всей портативной папки. В копии замените нужные DLL/PYD и согласованные зависимости в _internal совместимыми по версии, ABI и архитектуре x64. Пути указаны в BUILD_INFO.json. Не отключайте защиту Windows. При необходимости соберите приложение из исходников с собственными совместимыми библиотеками через build_exe.py. Установка Python нужна только для разработки, не для запуска готовой программы.
