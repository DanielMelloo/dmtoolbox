from abc import ABC, abstractmethod
import subprocess
import platform
import os
import re

from .nginxDefaults import NGINX_WIN_DEFAULT


# Objects
__all__ = ['nginx_controller']

# Variables
__all__ += ['DEFAULT_DIRECTIVES_EX1', 'DEFAULT_DIRECTIVES_IP', 'DEFAULT_NGINX_CONTENT_IP', 'DEFAULT_NGINX_CONTENT_EX1']

# Classes
__all__ += ['NginxController', 'WindowsNginxController', 'LinuxNginxController']


DEFAULT_DIRECTIVES_EX1 = {
    'listen': '80',
    'server_name': 'localhost',
    'proxy_pass': lambda value: value.startswith('http://127.0.0.1:'),
    'proxy_set_header Host': '$host',
    'proxy_set_header X-Real-IP': '$remote_addr',
    'proxy_set_header X-Forwarded-For': '$proxy_add_x_forwarded_for',
    'proxy_set_header X-Forwarded-Proto': '$scheme',
}

DEFAULT_DIRECTIVES_IP = {
    'listen': '80',
    'proxy_pass': lambda value: value.startswith('http://localhost:'),
    'proxy_set_header Host': '$host',
    'proxy_set_header X-Real-IP': '$remote_addr',
    'proxy_set_header X-Forwarded-For': '$proxy_add_x_forwarded_for',
}

DEFAULT_NGINX_CONTENT_IP = """
    server {
        listen 80;
        server_name  189.39.241.190;

        location / {
            proxy_pass http://localhost:49200;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
"""

DEFAULT_NGINX_CONTENT_EX1 = """
    server {
        listen 80;
        server_name localhost;
        location / {
            proxy_pass http://127.0.0.1:5000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
"""

TAG_INIT = '#  Nginx DMtools Init  #'
TAG_END = '#  Nginx DMtools End  #'
_SPACER_INIT = '    # ==================== #\n'
_SPACER_END = '    # =================== #\n'


class NginxController(ABC):
    """
    Classe abstrata responsável por definir operações comuns e a interface para controle do servidor NGINX em diferentes sistemas operacionais.

    A configuração gerenciada pelo dmtoolbox fica entre as tags '#  Nginx DMtools Init  #' e
    '#  Nginx DMtools End  #' dentro do arquivo apontado por NGINX_CONF_PATH.

    Atributos:
    -----------
    - CONSOLE_OUT_ALL : bool
        - Indica se todas as saídas do console devem ser exibidas. Utilizado para depuração.
    - QUIET_NGINX : bool
        - Determina se o servidor NGINX deve operar em modo silencioso, sem logar mensagens excessivas.
    - FOUND_DIRECTIVES : dict
        - Armazena as diretivas encontradas durante a verificação da configuração do NGINX.
    - NGINX_CONF_PATH : str
        - Caminho do arquivo de configuração editado pelo controlador.
    """
    CONSOLE_OUT_ALL = False
    QUIET_NGINX = False
    FOUND_DIRECTIVES = {}
    NGINX_CONF_PATH = ''

    # ------------------------------------------------------------------ #
    #  Utilidades internas                                                #
    # ------------------------------------------------------------------ #

    def _verbose(self, noconsole):
        return not noconsole or self.CONSOLE_OUT_ALL

    @staticmethod
    def _tagged_block(config_content):
        """Retorna as linhas do bloco de configuração delimitado pelas tags do dmtoolbox."""
        content = config_content if config_content.endswith('\n') else config_content + '\n'
        return [
            _SPACER_INIT,
            f'    {TAG_INIT}\n',
            _SPACER_INIT,
            '\n',
            content,
            '\n',
            _SPACER_END,
            f'    {TAG_END}\n',
            _SPACER_END,
        ]

    @staticmethod
    def _is_spacer(line):
        return line.strip().startswith('# ===') and line.strip().endswith('#')

    def _read_lines(self):
        with open(self.NGINX_CONF_PATH, 'r', encoding='utf-8') as conf_file:
            return conf_file.readlines()

    def _write_lines(self, lines):
        os.makedirs(os.path.dirname(self.NGINX_CONF_PATH) or '.', exist_ok=True)
        with open(self.NGINX_CONF_PATH, 'w', encoding='utf-8') as conf_file:
            conf_file.writelines(lines)

    # ------------------------------------------------------------------ #
    #  Operações comuns                                                   #
    # ------------------------------------------------------------------ #

    def restart_nginx(self, noconsole=True):
        """
        Reinicia o servidor NGINX, parando e iniciando o serviço novamente.

        Parâmetros:
        -----------
        - noconsole : bool, opcional
            - Define se as saídas para o console devem ser suprimidas. O padrão é True.
        """
        if self._verbose(noconsole):
            print("Iniciando processo de reinicialização do servidor de proxy reverso...")

        if self.is_nginx_running():
            self.stop_nginx()

        self.start_nginx()

        if self._verbose(noconsole):
            print("Processo de reinicialização do servidor de proxy reverso finalizado com sucesso...")

    def is_nginx_configured(self, directives=None):
        """
        Verifica se o servidor NGINX está configurado com as diretivas especificadas.

        Parâmetros:
        -----------
        - directives : dict
            - Dicionário contendo as diretivas de configuração do NGINX e seus valores esperados ou funções de validação.

        Retorno:
        --------
        - bool
            - True se todas as diretivas especificadas estiverem corretamente configuradas, False caso contrário.
        """
        self.FOUND_DIRECTIVES = self.check_nginx_config(directives or {})
        return all(self.FOUND_DIRECTIVES.values())

    def is_actual_config_equals_expected(self, expected_config, path_file):
        """
        Compara o conteúdo atual de um arquivo de configuração do NGINX com uma configuração esperada.

        Parâmetros:
        -----------
        - expected_config : str
            - A configuração esperada como uma string.
        - path_file : str
            - O caminho para o arquivo de configuração a ser verificado.

        Retorno:
        --------
        - bool
            - True se o conteúdo do arquivo corresponder à configuração esperada, False caso contrário.
        """
        try:
            with open(path_file, 'r', encoding='utf-8') as file:
                return file.read().strip() == expected_config.strip()
        except FileNotFoundError:
            print(f"O arquivo '{path_file}' não foi encontrado.")
            return False
        except OSError as e:
            print(f"Ocorreu um erro ao ler o arquivo '{path_file}': {e}")
            return False

    # Nome antigo, mantido por compatibilidade
    is_actual_Config_iquals_expected = is_actual_config_equals_expected

    def is_nginx_blank_config(self):
        """
        Verifica se o arquivo de configuração do NGINX está vazio (ou não existe).

        Retorno:
        --------
        - bool
            - True se o arquivo de configuração estiver vazio ou não existir, False caso contrário.
        """
        try:
            with open(self.NGINX_CONF_PATH, 'r', encoding='utf-8') as conf_file:
                return not conf_file.read().strip()
        except FileNotFoundError:
            return True
        except OSError as e:
            print(f"Erro ao verificar o arquivo de configuração: {e}")
            return False

    def find_tag_indices(self, tag_init=TAG_INIT, tag_end=TAG_END):
        """
        Localiza os índices (linhas) das tags de início e fim da configuração personalizada.

        Parâmetros:
        -----------
        - tag_init : str
            - Tag que marca o início da configuração personalizada.
        - tag_end : str
            - Tag que marca o fim da configuração personalizada.

        Retorno:
        --------
        - tuple
            - (start_index, end_index), com None no lugar de uma tag que não foi encontrada.
        """
        try:
            content_lines = self._read_lines()
        except OSError:
            return None, None

        start_index = None
        end_index = None
        for i, line in enumerate(content_lines):
            if tag_init in line:
                start_index = i
            elif tag_end in line and start_index is not None:
                end_index = i
                break

        return start_index, end_index

    def update_nginx_config(self, config_content=DEFAULT_NGINX_CONTENT_EX1, noconsole=True):
        """
        Substitui o conteúdo entre as tags do dmtoolbox, mantendo o restante do arquivo intacto.

        Parâmetros:
        -----------
        - config_content : str
            - Novo conteúdo de configuração.
        - noconsole : bool, opcional
            - Define se as mensagens de console devem ser suprimidas. Por padrão, é True.

        Retorno:
        --------
        - bool
            - True se a configuração foi atualizada, False caso contrário.
        """
        start_index, end_index = self.find_tag_indices()
        if start_index is None or end_index is None:
            print("As tags de início e fim da configuração personalizada não foram encontradas.")
            return False

        try:
            lines = self._read_lines()

            # Inclui as linhas decorativas que envolvem as tags
            if start_index > 0 and self._is_spacer(lines[start_index - 1]):
                start_index -= 1
            if end_index + 1 < len(lines) and self._is_spacer(lines[end_index + 1]):
                end_index += 1

            self._write_lines(lines[:start_index] + self._tagged_block(config_content) + lines[end_index + 1:])

            if self._verbose(noconsole):
                print(f"Configuração personalizada atualizada com sucesso no arquivo '{os.path.basename(self.NGINX_CONF_PATH)}'.")
            return True
        except OSError as e:
            print(f"Erro ao modificar a configuração '{os.path.basename(self.NGINX_CONF_PATH)}': {e}")
            return False

    def check_nginx_config(self, directives=None):
        """
        Verifica se as diretivas específicas estão presentes e corretamente configuradas
        dentro do bloco do dmtoolbox no arquivo de configuração.

        Parâmetros:
        -----------
        - directives : dict
            - Diretivas a verificar, com o valor esperado ou uma função de validação.

        Retorno:
        --------
        - dict
            - Resultado por diretiva: True para configurações corretas e False para incorretas.
        """
        directives = directives or {}
        directive_results = {directive: False for directive in directives}

        if not os.path.exists(self.NGINX_CONF_PATH):
            print(f"O arquivo de configuração '{self.NGINX_CONF_PATH}' não foi encontrado.")
            return directive_results

        start_checking = False
        try:
            for line in self._read_lines():
                line = line.strip()

                if TAG_INIT in line:
                    start_checking = True
                    continue

                if TAG_END in line:
                    break

                if start_checking:
                    for directive, expected_value in directives.items():
                        match = re.search(rf'(?:^|\s){re.escape(directive)}\s+([^;]+)', line)
                        if match:
                            argument = match.group(1).strip()
                            if callable(expected_value):
                                directive_results[directive] = bool(expected_value(argument))
                            else:
                                directive_results[directive] = (argument == expected_value)
        except OSError as e:
            print(f"Erro ao ler o arquivo de configuração: {e}")

        return directive_results

    def setup_nginx(self, directives=DEFAULT_DIRECTIVES_EX1, config_content=DEFAULT_NGINX_CONTENT_EX1, noconsole=True):
        """
        Configura o servidor NGINX com diretivas específicas e o inicia.

        Se as diretivas já estiverem configuradas, apenas garante que o NGINX está rodando.
        Caso contrário, cria o bloco do dmtoolbox (ou atualiza o existente), reinicia o NGINX.

        Parâmetros:
        -----------
        - directives : dict
            - Diretivas esperadas na configuração e seus valores (ou funções de validação).
        - config_content : str
            - Conteúdo de configuração a ser escrito.
        - noconsole : bool, opcional
            - Define se as mensagens de console devem ser suprimidas. Por padrão, é True.
        """
        if not self.is_nginx_configured(directives):
            if self._verbose(noconsole):
                print("\nConfigurando servidor de proxy reverso...")

            if (self.is_nginx_blank_config()
                    or self.is_nginx_default_config()
                    or None in self.find_tag_indices()):
                self.create_nginx_config(config_content)
            else:
                self.update_nginx_config(config_content)

            self.stop_nginx()

            if self._verbose(noconsole):
                print("Servidor de proxy reverso configurado com sucesso.")

        self.start_nginx()

    # ------------------------------------------------------------------ #
    #  Operações específicas de cada sistema                              #
    # ------------------------------------------------------------------ #

    @abstractmethod
    def start_nginx(self, noconsole=True):
        """Inicia o servidor NGINX."""

    @abstractmethod
    def stop_nginx(self, noconsole=True):
        """Para o servidor NGINX."""

    @abstractmethod
    def is_nginx_running(self):
        """Retorna True se o NGINX estiver em execução."""

    @abstractmethod
    def create_nginx_config(self, config_content=DEFAULT_NGINX_CONTENT_EX1, noconsole=True):
        """Escreve o bloco de configuração do dmtoolbox no arquivo de configuração."""

    @abstractmethod
    def create_default_nginx_config(self):
        """Cria a configuração padrão do NGINX para o sistema."""

    @abstractmethod
    def is_nginx_default_config(self):
        """Retorna True se o arquivo de configuração for o padrão do sistema."""


class WindowsNginxController(NginxController):
    """
    Controlador do NGINX no Windows.

    Espera o NGINX 1.24.0 em %USERPROFILE%\\AppData\\LocalLow\\nginx-1.24.0. Para usar outra pasta,
    altere NGINX_ROOT_PATH e NGINX_CONF_PATH na instância ou na classe.
    """
    NGINX_ROOT_PATH = os.path.join(os.environ.get('USERPROFILE', os.path.expanduser('~')),
                                   'AppData', 'LocalLow', 'nginx-1.24.0')
    NGINX_CONF_PATH = os.path.join(NGINX_ROOT_PATH, 'conf', 'nginx.conf')

    def start_nginx(self, noconsole=True):
        """
        Inicia o servidor NGINX no Windows. Se o servidor já estiver rodando, não faz nada.

        Retorno:
        --------
        - bool ou None
            - True se o NGINX foi iniciado, False em caso de falha, None se já estava rodando.
        """
        if self.is_nginx_running():
            return None

        if self._verbose(noconsole):
            print("Iniciando servidor de proxy reverso...")

        nginx_exe_path = os.path.join(self.NGINX_ROOT_PATH, 'nginx.exe')
        try:
            subprocess.Popen([nginx_exe_path], cwd=self.NGINX_ROOT_PATH)
            if self._verbose(noconsole):
                print("Servidor de proxy reverso iniciado com sucesso.")
            return True
        except OSError as e:
            if self._verbose(noconsole):
                print(f"Erro ao iniciar o Nginx: {e}")
            return False

    def stop_nginx(self, noconsole=True):
        """
        Para o servidor NGINX no Windows.
        """
        if not self.is_nginx_running():
            if self._verbose(noconsole):
                print("Nginx não está rodando.")
            return

        if self._verbose(noconsole):
            print("Encerrando servidor de proxy reverso...")

        try:
            subprocess.run(['taskkill', '/F', '/IM', 'nginx.exe'], check=True, capture_output=True)
            if self._verbose(noconsole):
                print("Servidor de proxy reverso encerrado com sucesso")
        except (subprocess.CalledProcessError, OSError) as e:
            if self._verbose(noconsole):
                print(f"Erro ao encerrar o Nginx: {e}")

    def is_nginx_running(self):
        """
        Verifica se o NGINX está rodando no Windows.
        """
        try:
            output = subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq nginx.exe'], text=True)
            return 'nginx.exe' in output.lower()
        except (subprocess.CalledProcessError, OSError):
            return False

    def create_nginx_config(self, config_content=DEFAULT_NGINX_CONTENT_EX1, noconsole=True):
        """
        Insere o bloco do dmtoolbox no final do bloco 'http' do nginx.conf.
        Se o arquivo estiver vazio ou não existir, cria antes a configuração padrão.

        Parâmetros:
        -----------
        - config_content : str
            - Conteúdo de configuração (normalmente um ou mais blocos 'server').
        - noconsole : bool, opcional
            - Define se as mensagens de console devem ser suprimidas. Por padrão, é True.
        """
        if self.is_nginx_blank_config():
            self.create_default_nginx_config()

        try:
            content = self._read_lines()

            http_block_end_index = None
            for i in range(len(content) - 1, -1, -1):  # Procura de trás para frente
                if '}' in content[i]:
                    http_block_end_index = i
                    break

            if http_block_end_index is None:
                print(f"Não foi encontrado um bloco 'http' em '{os.path.basename(self.NGINX_CONF_PATH)}'.")
                return

            new_content = (content[:http_block_end_index]
                           + self._tagged_block(config_content)
                           + ['\n']
                           + content[http_block_end_index:])
            self._write_lines(new_content)

            if self._verbose(noconsole):
                print(f"Configuração personalizada adicionada com sucesso ao arquivo '{os.path.basename(self.NGINX_CONF_PATH)}' no Windows.")
        except OSError as e:
            print(f"Erro ao modificar a configuração '{os.path.basename(self.NGINX_CONF_PATH)}' no Windows: {e}")

    def create_default_nginx_config(self):
        """
        Escreve o nginx.conf padrão do NGINX para Windows.
        """
        try:
            self._write_lines([NGINX_WIN_DEFAULT])
        except OSError as e:
            print(f"Erro ao modificar a configuração '{os.path.basename(self.NGINX_CONF_PATH)}' no Windows: {e}")

    def is_nginx_default_config(self):
        """
        Verifica se o nginx.conf corresponde à configuração padrão.
        """
        return self.is_actual_config_equals_expected(NGINX_WIN_DEFAULT, self.NGINX_CONF_PATH)


class LinuxNginxController(NginxController):
    """
    Controlador do NGINX no Linux (usa systemctl).

    Por padrão edita /etc/nginx/sites-available/default. Para usar outro arquivo, chame
    set_conf_name('meusite') ou altere NGINX_CONF_PATH. Normalmente é preciso rodar como root.
    """
    NGINX_ROOT_PATH = '/etc/nginx'
    NGINX_SITES_PATH = os.path.join(NGINX_ROOT_PATH, 'sites-available')
    NGINX_CONF_PATH = os.path.join(NGINX_SITES_PATH, 'default')

    def set_conf_name(self, conf_name):
        """
        Define qual arquivo de sites-available será editado.

        Parâmetros:
        -----------
        - conf_name : str
            - Nome do arquivo (por exemplo 'default' ou 'meusite').
        """
        self.NGINX_CONF_PATH = os.path.join(self.NGINX_SITES_PATH, conf_name)

    def _systemctl(self, action, noconsole, success_msg, error_msg):
        try:
            subprocess.run(['systemctl', action, 'nginx'], check=True)
            if self._verbose(noconsole):
                print(success_msg)
        except (subprocess.CalledProcessError, OSError) as e:
            if self._verbose(noconsole):
                print(f"{error_msg}: {e}")

    def start_nginx(self, noconsole=True):
        """
        Inicia o servidor NGINX utilizando o systemctl.
        """
        if self.is_nginx_running():
            return
        if self._verbose(noconsole):
            print("Iniciando servidor de proxy reverso...")
        self._systemctl('start', noconsole, "Servidor de proxy reverso iniciado com sucesso.", "Erro ao iniciar o Nginx")

    def stop_nginx(self, noconsole=True):
        """
        Para o servidor NGINX utilizando o systemctl.
        """
        if not self.is_nginx_running():
            if self._verbose(noconsole):
                print("Nginx não está rodando.")
            return
        if self._verbose(noconsole):
            print("Encerrando servidor de proxy reverso...")
        self._systemctl('stop', noconsole, "Servidor de proxy reverso encerrado com sucesso", "Erro ao encerrar o Nginx")

    def is_nginx_running(self):
        """
        Verifica se o servidor NGINX está em execução.
        """
        try:
            return subprocess.run(['pgrep', '-x', 'nginx'], capture_output=True).returncode == 0
        except OSError:
            return False

    def create_nginx_config(self, config_content=DEFAULT_NGINX_CONTENT_EX1, noconsole=True, conf_name=None):
        """
        Escreve o arquivo de sites-available apenas com o bloco do dmtoolbox.
        Atenção: o conteúdo anterior do arquivo é substituído.

        Parâmetros:
        -----------
        - config_content : str
            - Conteúdo de configuração (normalmente um ou mais blocos 'server').
        - noconsole : bool, opcional
            - Define se as mensagens de console devem ser suprimidas. Por padrão, é True.
        - conf_name : str, opcional
            - Se informado, troca o arquivo editado antes de escrever (veja set_conf_name).
        """
        if conf_name:
            self.set_conf_name(conf_name)
        try:
            self._write_lines(self._tagged_block(config_content))
            if self._verbose(noconsole):
                print(f"Configuração personalizada adicionada com sucesso ao arquivo '{os.path.basename(self.NGINX_CONF_PATH)}' no Linux.")
        except OSError as e:
            print(f"Erro ao modificar a configuração '{os.path.basename(self.NGINX_CONF_PATH)}' no Linux: {e}")

    def create_default_nginx_config(self):
        """
        Cria um arquivo de configuração vazio em sites-available.
        """
        try:
            self._write_lines([])
        except OSError as e:
            print(f"Erro ao modificar a configuração '{os.path.basename(self.NGINX_CONF_PATH)}' no Linux: {e}")

    def is_nginx_default_config(self):
        """
        No Linux, o arquivo é considerado "padrão" quando ainda não contém o bloco do dmtoolbox.
        """
        return None in self.find_tag_indices()


if platform.system() == 'Windows':
    nginx_controller = WindowsNginxController()
else:
    nginx_controller = LinuxNginxController()


if __name__ == '__main__':
    pass
