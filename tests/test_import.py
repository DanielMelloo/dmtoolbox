import subprocess
import sys
import textwrap


def test_import_nao_executa_comandos_externos():
    """Importar o pacote não pode abrir processos (antes rodava netstat no import)."""
    code = textwrap.dedent("""
        import subprocess

        def bloqueado(*args, **kwargs):
            raise AssertionError(f'subprocess chamado no import: {args}')

        subprocess.run = subprocess.Popen = subprocess.check_output = bloqueado
        import dmtoolbox
        assert dmtoolbox.nginx_controller is not None
    """)
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_all_exporta_nomes_existentes():
    import dmtoolbox

    faltando = [name for name in dmtoolbox.__all__ if not hasattr(dmtoolbox, name)]
    assert faltando == []
