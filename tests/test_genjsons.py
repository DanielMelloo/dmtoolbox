import json

from dmtoolbox import genJsons


def test_file_to_json_retorna_objeto(tmp_path):
    path = tmp_path / 'dados.json'
    path.write_text(json.dumps({'a': [1, 2]}), encoding='utf-8')
    assert genJsons.file_to_json(path) == {'a': [1, 2]}


def test_save_json_cria_pasta(tmp_path):
    path = tmp_path / 'nova' / 'dados.json'
    genJsons.save_json_to_json_file({'ç': 1}, str(path))
    assert json.loads(path.read_text(encoding='utf-8')) == {'ç': 1}


def test_update_variable_declaration(tmp_path):
    json_path = tmp_path / 'dados.json'
    json_path.write_text('{"x": 1}', encoding='utf-8')
    script = tmp_path / 'script.py'
    script.write_text('CONFIG={}\nCONFIG_EXTRA = 2\nif CONFIG == 3:\n    pass\n', encoding='utf-8')

    genJsons.update_variable_declaration_in_script(str(json_path), str(script), 'CONFIG')

    assert script.read_text(encoding='utf-8') == 'CONFIG = {"x": 1}\nCONFIG_EXTRA = 2\nif CONFIG == 3:\n    pass\n'
