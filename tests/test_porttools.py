import socket

from dmtoolbox import portTools


def _porta_ocupada():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('127.0.0.1', 0))
    sock.listen()
    return sock, sock.getsockname()[1]


def test_porta_livre_e_ocupada(monkeypatch):
    monkeypatch.setattr(portTools, '_process_names_using_port', lambda port: [])
    sock, port = _porta_ocupada()
    try:
        assert portTools.check_port_availability(port) is False
    finally:
        sock.close()

    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    livre = sock.getsockname()[1]
    sock.close()
    assert portTools.check_port_availability(livre) is True


def test_porta_ocupada_pelo_nginx_conta_como_disponivel(monkeypatch):
    monkeypatch.setattr(portTools, '_process_names_using_port', lambda port: ['nginx.exe'])
    sock, port = _porta_ocupada()
    try:
        assert portTools.check_port_availability(port) is True
    finally:
        sock.close()


def test_find_port_usa_hostname_corretamente(monkeypatch):
    chamadas = []

    def fake_check(port, host='127.0.0.1', hostname=None):
        chamadas.append((port, hostname))
        return port == portTools.PREFERRED_PORTS[2]

    monkeypatch.setattr(portTools, 'check_port_availability', fake_check)
    assert portTools.find_port('minha_app') == portTools.PREFERRED_PORTS[2]
    assert all(isinstance(port, int) and hostname == 'minha_app' for port, hostname in chamadas)


def test_find_port_sem_porta_retorna_none(monkeypatch):
    monkeypatch.setattr(portTools, 'check_port_availability', lambda *a, **k: False)
    assert portTools.find_port() is None


def test_find_available_ports(monkeypatch):
    monkeypatch.setattr(portTools, 'check_port_availability', lambda port, *a, **k: port % 2 == 0)
    assert portTools.find_available_ports(10, 15) == [10, 12, 14]
