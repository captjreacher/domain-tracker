from . import mock_registrar, namecheap, godaddy

REGISTRAR_MAP = {
    "Default Mock": mock_registrar,
    "Namecheap API": namecheap,
    "GoDaddy": godaddy,
}


def get_registrar(name: str):
    return REGISTRAR_MAP.get(name, mock_registrar)
