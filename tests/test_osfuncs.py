from dmtoolbox import osFuncs


def test_write_file_append_cria_arquivo(tmp_path):
    path = tmp_path / 'log.txt'
    osFuncs.write_file('a', str(path), overwrite=False)
    osFuncs.write_file('b', str(path), overwrite=False)
    assert path.read_text(encoding='utf-8') == 'ab'
    osFuncs.write_file('c', str(path))
    assert path.read_text(encoding='utf-8') == 'c'


def test_copy_file_com_novo_nome(tmp_path):
    origem = tmp_path / 'origem.txt'
    origem.write_text('oi')
    osFuncs.copy_file(str(origem), str(tmp_path / 'destino'), 'novo.txt')
    assert (tmp_path / 'destino' / 'novo.txt').read_text() == 'oi'


def test_verify_dependencies():
    assert osFuncs.verify_dependencies(['json', 'os']) is True
    assert osFuncs.verify_dependencies(['modulo_que_nao_existe_123']) is False
    assert osFuncs.verify_dependencies() is True


def test_is_admin_retorna_bool():
    assert isinstance(osFuncs.is_admin(), bool)


def test_run_command_retorna_resultado():
    result = osFuncs.run_command('echo ola')
    assert result.returncode == 0
    assert 'ola' in result.stdout
