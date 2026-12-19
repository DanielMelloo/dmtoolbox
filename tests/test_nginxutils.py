import pytest

from dmtoolbox import nginxUtils
from dmtoolbox.nginxDefaults import NGINX_WIN_DEFAULT


CONTENT = """
server {
    listen 80;
    server_name meusite.com;
    location / {
        proxy_pass http://127.0.0.1:5000;
    }
}
"""

DIRECTIVES = {
    'listen': '80',
    'server_name': 'meusite.com',
    'proxy_pass': lambda value: value.startswith('http://127.0.0.1:'),
}


class _SemProcessos:
    """Substitui start/stop/is_running para não chamar o sistema."""
    running = False

    def start_nginx(self, noconsole=True):
        self.running = True

    def stop_nginx(self, noconsole=True):
        self.running = False

    def is_nginx_running(self):
        return self.running


class FakeWindows(_SemProcessos, nginxUtils.WindowsNginxController):
    pass


class FakeLinux(_SemProcessos, nginxUtils.LinuxNginxController):
    pass


@pytest.fixture
def windows(tmp_path):
    controller = FakeWindows()
    controller.NGINX_ROOT_PATH = str(tmp_path)
    controller.NGINX_CONF_PATH = str(tmp_path / 'conf' / 'nginx.conf')
    return controller


@pytest.fixture
def linux(tmp_path):
    controller = FakeLinux()
    controller.NGINX_SITES_PATH = str(tmp_path)
    controller.set_conf_name('default')
    return controller


def test_diretivas_padrao_sem_chaves_repetidas():
    assert len(nginxUtils.DEFAULT_DIRECTIVES_IP) == 5
    assert nginxUtils.DEFAULT_DIRECTIVES_IP['proxy_set_header X-Real-IP'] == '$remote_addr'


def test_windows_setup_em_pasta_vazia(windows):
    windows.setup_nginx(DIRECTIVES, CONTENT)

    texto = open(windows.NGINX_CONF_PATH, encoding='utf-8').read()
    assert texto.startswith(NGINX_WIN_DEFAULT.split('http {')[0])
    assert texto.count(nginxUtils.TAG_INIT) == 1
    assert texto.rstrip().endswith('}')
    assert windows.is_nginx_configured(DIRECTIVES)
    assert windows.is_nginx_running()


def test_windows_update_substitui_bloco(windows):
    windows.setup_nginx(DIRECTIVES, CONTENT)
    novo = CONTENT.replace('meusite.com', 'outro.com')
    windows.setup_nginx({'server_name': 'outro.com'}, novo)

    texto = open(windows.NGINX_CONF_PATH, encoding='utf-8').read()
    assert texto.count(nginxUtils.TAG_INIT) == 1
    assert texto.count(nginxUtils.TAG_END) == 1
    assert 'meusite.com' not in texto
    assert windows.check_nginx_config({'server_name': 'outro.com'}) == {'server_name': True}


def test_windows_preserva_config_do_usuario(windows):
    windows.create_default_nginx_config()
    with open(windows.NGINX_CONF_PATH, 'a', encoding='utf-8') as f:
        f.write('# comentario do usuario\n')

    windows.setup_nginx(DIRECTIVES, CONTENT)
    texto = open(windows.NGINX_CONF_PATH, encoding='utf-8').read()
    assert '# comentario do usuario' in texto
    assert windows.is_nginx_configured(DIRECTIVES)


def test_linux_setup_usa_conteudo_e_nao_nome_de_arquivo(linux, tmp_path):
    linux.setup_nginx(DIRECTIVES, CONTENT)

    assert sorted(p.name for p in tmp_path.iterdir()) == ['default']
    assert linux.is_nginx_configured(DIRECTIVES)


def test_linux_update_e_conf_name(linux, tmp_path):
    linux.setup_nginx(DIRECTIVES, CONTENT)
    linux.setup_nginx({'server_name': 'outro.com'}, CONTENT.replace('meusite.com', 'outro.com'))
    texto = (tmp_path / 'default').read_text(encoding='utf-8')
    assert texto.count(nginxUtils.TAG_INIT) == 1 and 'outro.com' in texto

    linux.create_nginx_config(CONTENT, conf_name='meusite')
    assert (tmp_path / 'meusite').exists()


def test_nome_antigo_do_metodo_continua_funcionando(windows):
    assert windows.is_actual_Config_iquals_expected('x', windows.NGINX_CONF_PATH) is False
