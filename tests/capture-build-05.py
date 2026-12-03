#!/usr/bin/env python3
"""Record real Qt windows in the running isolated One Shell session."""
import importlib.util
from pathlib import Path
import sys

from PyQt6.QtCore import QDate
from PyQt6.QtTest import QTest


root = Path(__file__).resolve().parents[1]
source = root / 'branding' / 'one-ui.py'
sys.path.insert(0, str(source.parent))
spec = importlib.util.spec_from_file_location('one_ui', source)
ui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ui)
output = Path(sys.argv[1])
output.mkdir(parents=True, exist_ok=True)


def capture(name, window, wait=250):
    window.show()
    window.raise_()
    window.activateWindow()
    window.move(310, 108)
    QTest.qWait(wait)
    if not ui.app.primaryScreen().grabWindow(0).save(str(output / f'{name}.png')):
        raise RuntimeError(f'Could not save screenshot {name}')


settings = ui.Settings()
for index, section in enumerate(settings.sections, 1):
    settings.select_section(section)
    capture(f'settings-{index:02}-{section.lower().replace(" ", "-")}', settings)
settings.close()

store = ui.StoreWindow()
capture('store-explore', store, 1000)
store.store.category.setCurrentIndex(2)
capture('store-category-design', store, 800)
store.store.view.setCurrentIndex(store.store.view.findData('search'))
store.store.query.setText('firefox')
capture('store-search-firefox', store, 1200)
store.store.view.setCurrentIndex(store.store.view.findData('library'))
capture('store-installed-library', store, 850)
store.close()

for key, window in (
    ('files', ui.Files()), ('launcher', ui.Launcher()), ('search', ui.Search()),
    ('control-center', ui.Controls()), ('welcome', ui.Welcome()), ('about', ui.About()),
    ('notes', ui.ProductivityWindow('One Notes', ui.Notes(), (720, 505))),
    ('calendar', ui.ProductivityWindow('One Calendar', ui.Calendar(), (620, 510))),
    ('calculator', ui.ProductivityWindow('One Calculator', ui.Calculator(ui.calculation), (380, 390))),
    ('monitor', ui.ProductivityWindow('One Monitor', ui.Monitor(), (730, 560))),
    ('clock', ui.ProductivityWindow('One Clock', ui.Clock(), (465, 484))),
    ('tasks', ui.ProductivityWindow('One Tasks', ui.Tasks(), (600, 500))),
    ('help', ui.ProductivityWindow('One Help', ui.Help(), (790, 605))),
):
    if key == 'search':
        window.query.setText('24 * 7')
    if key == 'calendar':
        window.panel.calendar.setSelectedDate(QDate.currentDate())
    if key == 'calculator':
        window.panel.expression.setText('(24 + 18) / 6')
        window.panel.evaluate()
    capture(key, window, 2300 if key == 'monitor' else 320)
    window.close()
print(f'Saved {len(list(output.glob("*.png")))} real desktop captures to {output}.')
