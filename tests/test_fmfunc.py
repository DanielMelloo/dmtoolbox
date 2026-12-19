import os

from dmtoolbox import fmfunc


def test_format_size():
    assert fmfunc.format_size(512) == '512.00 B'
    assert fmfunc.format_size(1024) == '1.00 KB'
    assert fmfunc.format_size(1024 ** 3 * 1.5) == '1.50 GB'


def test_get_folder_size(tmp_path):
    (tmp_path / 'a.txt').write_bytes(b'x' * 10)
    (tmp_path / 'sub').mkdir()
    (tmp_path / 'sub' / 'b.txt').write_bytes(b'x' * 5)
    assert fmfunc.get_folder_size(tmp_path) == 15


def test_find_style_sheet_path_sem_chamar_find_script_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(fmfunc, 'GLOBAL_SCRIPT_DIR', None)
    monkeypatch.setattr(fmfunc, 'get_script_directory', lambda: str(tmp_path))
    (tmp_path / 'style.qss').write_text('')

    assert fmfunc.find_style_sheet_path('style.qss') == os.path.join(str(tmp_path), 'style.qss')
    assert fmfunc.find_style_sheet_path('nao_existe.qss') is None
