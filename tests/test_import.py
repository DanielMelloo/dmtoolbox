import subprocess
import sys
import textwrap


def test_import_nao_executa_comandos_externos():
    """Importar o pacote não pode abrir processos (antes rodava netstat no import).

    Só conta chamadas feitas diretamente pelo código do dmtoolbox: no Windows com
    Python 3.10, o próprio platform.system() da biblioteca padrão roda o comando 'ver'.
    """
    code = textwrap.dedent("""
        import importlib.util
        import os
        import subprocess
        import sys

        pasta_pacote = os.path.normcase(importlib.util.find_spec('dmtoolbox').submodule_search_locations[0])

        def vigiar(original):
            def wrapper(*args, **kwargs):
                chamador = os.path.normcase(sys._getframe(1).f_code.co_filename)
                if chamador.startswith(pasta_pacote):
                    raise AssertionError(f'subprocess chamado no import por {chamador}: {args}')
                return original(*args, **kwargs)
            return wrapper

        subprocess.run = vigiar(subprocess.run)
        subprocess.check_output = vigiar(subprocess.check_output)
        os.system = vigiar(os.system)

        import dmtoolbox
        assert dmtoolbox.nginx_controller is not None
    """)
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_all_exporta_nomes_existentes():
    import dmtoolbox

    faltando = [name for name in dmtoolbox.__all__ if not hasattr(dmtoolbox, name)]
    assert faltando == []
