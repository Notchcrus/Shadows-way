# Third-party components — pre-release checklist

Shadows way uses Python, PySide6/Qt, openpyxl and PyInstaller for the Windows build. These components have their own licensing terms, separate from the Shadows Captains license.

- Python: https://docs.python.org/3/license.html
- Qt for Python / PySide6: https://doc.qt.io/qtforpython-6/licenses.html
- openpyxl: https://openpyxl.readthedocs.io/en/stable/
- PyInstaller: https://pyinstaller.org/en/stable/license.html

Before distributing a binary, review the exact installed dependencies and transitive dependencies, including their license and notice files and any applicable source, redistribution, relinking or other requirements. The PyInstaller one-file packaging has not been audited for licensing compliance. This document is an inventory/checklist, not a complete set of notices or a claim of compliance. If necessary, change the packaging and include the required license notices/source information before publishing distribution binaries.
