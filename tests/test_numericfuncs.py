import pytest

from dmtoolbox import numericFuncs as nf


def test_mat_transpose_todos_os_metodos():
    mat = [[1, 2], [3, 4], [5, 6]]
    for method in ('np', 'map', 'zip'):
        assert nf.mat_transpose(mat, method) == [[1, 3, 5], [2, 4, 6]]
    with pytest.raises(ValueError):
        nf.mat_transpose(mat, 'outro')


def test_mult_matrizes():
    assert nf.mult_matrizes([[1, 2], [3, 4]], [[5, 6], [7, 8]]) == [[19, 22], [43, 50]]
    with pytest.raises(ValueError):
        nf.mult_matrizes([[1, 2]], [[1, 2]])


@pytest.mark.parametrize('number, places, expected', [
    (3.14159, 2, 3.14),
    (2.675, 2, 2.67),
    (-1.999, 1, -1.9),
    (1e-05, 5, 1e-05),
    (7.9, 0, 7),
])
def test_round_nf_trunc(number, places, expected):
    assert nf.round_nf(number, places, method='trunc') == expected


def test_round_nf_outros_modos():
    assert nf.round_nf(3.14159, 2) == 3.14
    assert nf.round_nf(3.14159, 2, alt='exib') == (3.14159, 3.14)
    with pytest.raises(ValueError):
        nf.round_nf(1.0, 1, alt='x')


def test_count_d_places():
    assert nf.count_d_places(3.14159) == 5
    assert nf.count_d_places(10) == 0
    assert nf.count_d_places(1e-05) == 5


def test_print_matriz_headers_string(capsys):
    nf.printMatrizNN([[1, 2], [3, 4]], headers='A B', transpose=False)
    saida = capsys.readouterr().out
    assert '| A | B |' in saida
    assert '| 3 | 4 |' in saida


def test_export_to_excel(tmp_path):
    pytest.importorskip('openpyxl')
    assert nf.export_to_excel([[1, 2], [3, 4]], path=str(tmp_path), headers=['A', 'B'], file_name='saida') is True
    assert (tmp_path / 'saida.xlsx').exists()


def test_export_to_excel_nome_padrao_usa_hora_atual(tmp_path):
    pytest.importorskip('openpyxl')
    assert nf.export_to_excel([[1]], path=str(tmp_path)) is True
    arquivos = list(tmp_path.glob('test-*.xlsx'))
    assert len(arquivos) == 1


def test_plots_nao_quebram(monkeypatch):
    matplotlib = pytest.importorskip('matplotlib')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np

    monkeypatch.setattr(plt, 'show', lambda: None)
    nf.plot_2d_function_tlwa(np.sin, np.cos, [0, 1, 2], [0, 0.8, 0.9], show_lines=True)
    nf.plot_and_compare(np.sin, (0, 3), [1, 2], [0.8, 0.9], [0.5, 0.3])
    nf.plot_and_compare(lambda x, y: np.sin(x) + y, (0, 1), [0.5], [0.5], [1.0],
                        y_range=(0, 1), z_points=[1.0])
    with pytest.raises(ValueError):
        nf.plot_and_compare(lambda: 0, (0, 1), [], [], [])
    plt.close('all')
