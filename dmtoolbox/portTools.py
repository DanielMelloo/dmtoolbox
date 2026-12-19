import platform
import random
import shutil
import socket
import subprocess

from colorama import Fore, Style, just_fix_windows_console


# Functions
__all__ = ['check_port_availability', 'find_available_ports', 'find_port', 'setup_available_port']

# Variables
__all__ += ['PREFERRED_PORTS', 'AVAILABLE_PORT']


PREFERRED_PORTS = [
    49200,
    49300,
    49400,
    49500,
    49600,
    49700,
    49800,
    49900,
    50100,
    50200
]

AVAILABLE_PORT = PREFERRED_PORTS[0]

DEFAULT_HOSTNAME = 'teste_de_aplicação'

# Faixa de portas dinâmicas/privadas (IANA)
DYNAMIC_PORT_RANGE = range(49152, 65536)


def _can_bind(port, host='127.0.0.1'):
    """
    Tenta abrir (bind) a porta no host informado. Retorna True se a porta estiver livre.
    """
    family = socket.AF_INET6 if ':' in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as sock:
        if platform.system() != 'Windows':
            # Em sistemas POSIX, ignora conexões em TIME_WAIT. No Windows esta opção
            # permitiria "roubar" uma porta em uso, por isso não é usada lá.
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def _process_names_using_port(port):
    """
    Retorna os nomes (em minúsculas) dos processos que estão escutando na porta.
    Retorna uma lista vazia se não for possível descobrir.
    """
    names = []
    try:
        if platform.system() == 'Windows':
            netstat = subprocess.run(['netstat', '-aon'], capture_output=True, text=True)
            pids = set()
            for line in netstat.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 4 and parts[1].endswith(f':{port}'):
                    pids.add(parts[-1])
            for pid in pids:
                tasklist = subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                                          capture_output=True, text=True)
                for line in tasklist.stdout.splitlines():
                    if line.startswith('"'):
                        names.append(line.split('","')[0].strip('"').lower())
        elif shutil.which('lsof'):
            lsof = subprocess.run(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN', '-Fc'],
                                  capture_output=True, text=True)
            names = [line[1:].lower() for line in lsof.stdout.splitlines() if line.startswith('c')]
    except OSError:
        pass
    return names


def check_port_availability(port, host='127.0.0.1', hostname=DEFAULT_HOSTNAME):
    """
    Verifica a disponibilidade de uma porta em um determinado host.

    Parâmetros:
    -----------
    - port: int
        - O número da porta a ser verificado.
    - host: str (opcional, padrão='127.0.0.1')
        - O endereço IP do host onde a porta será verificada.
    - hostname: str (opcional, padrão='teste_de_aplicação')
        - Nome do processo da aplicação. Se a porta estiver ocupada por ele (ou pelo nginx),
          ela é considerada disponível para uso.

    Retorno:
    --------
    - bool
        - True se a porta estiver livre ou ocupada pelo nginx/hostname, False caso contrário.

    Exemplo:
    --------
    >>> check_port_availability(80)
    False
    >>> check_port_availability(5000, 'localhost')
    True

    Nota:
    -----
    A verificação tenta abrir a porta diretamente (funciona em qualquer sistema operacional).
    Se a porta estiver ocupada, identifica o processo dono usando 'netstat'/'tasklist' no Windows
    ou 'lsof' no Linux/macOS (quando disponível).
    A disponibilidade da porta pode mudar logo após a verificação.
    """
    if _can_bind(port, host):
        return True

    hostname = (hostname or '').lower()
    for name in _process_names_using_port(port):
        if 'nginx' in name or (hostname and hostname in name):
            return True

    return False


def find_available_ports(start_port, end_port, host='127.0.0.1', hostname=DEFAULT_HOSTNAME):
    """
    Encontra portas disponíveis em um dado range.

    Parâmetros:
    -----------
    - start_port: int
        - Início do intervalo de portas a ser verificado.
    - end_port: int
        - Fim do intervalo de portas a ser verificado (inclusivo).
    - host: str (opcional, padrão='127.0.0.1')
        - Endereço IP para verificar a disponibilidade das portas.
    - hostname: str (opcional, padrão='teste_de_aplicação')
        - Nome do processo da aplicação (veja check_port_availability).

    Retorno:
    --------
    - list
        - Lista de portas disponíveis no intervalo especificado.

    Exemplo:
    --------
    >>> find_available_ports(49152, 49155)
    [49152, 49153, 49154]
    """
    return [port for port in range(start_port, end_port + 1)
            if check_port_availability(port, host, hostname)]


def find_port_internal(preferred_ports=PREFERRED_PORTS, hostname=DEFAULT_HOSTNAME, host='127.0.0.1'):
    """
    Encontra uma porta disponível, tentando as portas preferidas primeiro.

    Parâmetros:
    -----------
    - preferred_ports: list (opcional, padrão=PREFERRED_PORTS)
        - Lista de portas preferidas a serem verificadas primeiro.
    - hostname: str (opcional, padrão='teste_de_aplicação')
        - Nome do processo da aplicação (veja check_port_availability).
    - host: str (opcional, padrão='127.0.0.1')
        - Endereço IP para verificar a disponibilidade das portas.

    Retorno:
    --------
    - int
        - A porta disponível encontrada.

    Levanta:
    --------
    - RuntimeError
        - Se não for possível encontrar uma porta disponível.

    Nota:
    -----
    Verifica primeiro as portas preferidas, depois 100 portas aleatórias no intervalo
    49152-65535 e, por fim, todas as portas desse intervalo.
    """
    for port in preferred_ports:
        if check_port_availability(port, host, hostname):
            return port

    for port in random.sample(DYNAMIC_PORT_RANGE, 100):
        if check_port_availability(port, host, hostname):
            return port

    for port in DYNAMIC_PORT_RANGE:
        if check_port_availability(port, host, hostname):
            return port

    raise RuntimeError("Não foi possível encontrar uma porta disponível. Verifique a configuração da rede.")


def find_port(hostname=DEFAULT_HOSTNAME):
    """
    Encontra uma porta disponível.

    Parâmetros:
    -----------
    - hostname: str (opcional, padrão='teste_de_aplicação')
        - Nome do processo da aplicação (veja check_port_availability).

    Retorno:
    --------
    - int ou None
        - A porta encontrada, ou None se nenhuma estiver disponível (o erro é exibido em vermelho).
    """
    try:
        return find_port_internal(hostname=hostname)
    except RuntimeError as e:
        just_fix_windows_console()
        print(Fore.RED + f"Erro: {e}" + Style.RESET_ALL)
        return None


def setup_available_port(hostname=DEFAULT_HOSTNAME):
    """
    Configura uma porta disponível.

    Parâmetros:
    -----------
    - hostname: str (opcional, padrão='teste_de_aplicação')
        - Nome do processo da aplicação (veja check_port_availability).

    Retorno:
    --------
    - int
        - A porta disponível configurada.
    """
    return find_port_internal(PREFERRED_PORTS, hostname)


if __name__ == '__main__':
    pass
