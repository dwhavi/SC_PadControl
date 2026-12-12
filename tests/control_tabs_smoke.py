"""PC 제어창 채광/컨트롤 탭 분리 검증 (헤드리스 Tk)."""
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sc_pad_control as m

with patch.object(m, 'OverlayWindow', return_value=MagicMock()), \
     patch.object(m, 'lan_ip', return_value='127.0.0.1'), \
     patch.object(m.ControlApp, '_start_hotkeys'):
    app = m.ControlApp(dict(m.DEFAULTS, pairing_code='123456', port=65535),
                       m.ScanState({}, {}, {}, {}))
    root = app.root
    root.update()
    assert root.title() == 'SC 도우미', root.title()
    assert app._active_tab == 'mining'

    def visible(w):
        return bool(w.winfo_ismapped()) if False else w.winfo_viewable() == 1

    # 기본(채광 탭): 채광 카드 보이고 컨트롤 카드 숨김
    for c in app._mining_cards:
        assert c.winfo_viewable() == 1, c
    for c in app._control_cards:
        assert c.winfo_viewable() == 0, c
    # 잘못된 탭 이름은 무시
    app._show_tab('bogus')
    assert app._active_tab == 'mining'

    app._show_tab('control')
    root.update()
    assert app._active_tab == 'control'
    for c in app._mining_cards:
        assert c.winfo_viewable() == 0, c
    for c in app._control_cards:
        assert c.winfo_viewable() == 1, c

    app._show_tab('mining')
    root.update()
    for c in app._mining_cards:
        assert c.winfo_viewable() == 1, c
    for c in app._control_cards:
        assert c.winfo_viewable() == 0, c

    # 스크린샷 (두 탭)
    out = Path('/tmp/sc-helper-preview'); out.mkdir(exist_ok=True)
    try:
        from PIL import ImageGrab
        for name in ('mining', 'control'):
            app._show_tab(name); root.update()
            x, y = root.winfo_rootx(), root.winfo_rooty()
            w, h = root.winfo_width(), root.winfo_height()
            ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(out / f'control-{name}.png')
    except Exception as e:
        print('[shot skipped]', e)

    root.destroy()
print('control-window tabs: default mining visible/control hidden, switch works both ways, title SC 도우미')
