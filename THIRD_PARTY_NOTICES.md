# Third-party components / Сторонние компоненты
Shadows way's own license does not change any rights under the licenses of its dependencies.

| Component | Role | License reference |
| --- | --- | --- |
| CPython | Embedded interpreter | https://docs.python.org/3.12/license.html |
| PySide6 Essentials, Shiboken6, Qt | Qt UI and bindings, LGPLv3 option | https://doc.qt.io/qtforpython-6/licenses.html ; https://www.qt.io/development/open-source-lgpl-obligations |
| openpyxl, et-xmlfile | XLSX/XML export | https://pypi.org/project/openpyxl/ ; https://pypi.org/project/et-xmlfile/ |
| PyInstaller | Bootloader/build tool | https://pyinstaller.org/en/stable/license.html |
| OpenSSL 3.x | Native TLS/crypto DLLs (version from actual DLL) | https://github.com/openssl/openssl ; Apache-2.0 |
| Mesa llvmpipe | Qt software OpenGL (opengl32sw.dll) | https://doc.qt.io/qt-6/qt-attribution-llvmpipe.html ; MIT/Boost and component notices |
| Inno Setup | Installer | https://github.com/jrsoftware/issrc/blob/main/license.txt |

The releasable bundle contains Python-LICENSE.txt, copies of installed wheel notices, relevant upstream Qt/PySide notices, the complete LGPLv3 and GPLv3 license texts, an actual dependency-version list and BUILD_INFO.json. The corresponding official source archives are provided separately with SHA-256 verification. See REPLACING_QT.md for details.

Additional notices are collected under Licenses/Native, with source URLs, checksums and detected OpenSSL versions in INDEX.json. CPython incorporated-software documentation supplements the installed Python license; the Qt Mesa attribution is from official documentation, not a confirmed Mesa binary version. Microsoft Visual C++ v14 and Windows UCRT/API-set DLLs are excluded from the distribution. Install the official Microsoft Visual C++ Redistributable x64 if needed: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist . No Microsoft runtime installer is bundled.

The Qt/PySide source version and checksums are pinned. This is an automated inventory and packaging improvement rather than a legal certification; the exact binary inventory, Qt module licenses, any compiler redistributables and source correspondence must be reviewed before public distribution. In particular, check that Microsoft runtime DLLs are absent, review other dependencies listed in BUILD_INFO.json, and the exact installed Inno Setup compiler terms. Qt and PySide copyright notices must remain intact. If changes are made to third-party code, supply the corresponding modified source rather than relying on original archives.

References for pinned upstream source checksums:
- https://download.qt.io/official_releases/qt/6.12/6.12.1/single/qt-everywhere-src-6.12.1.tar.xz.mirrorlist
- https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz.mirrorlist
