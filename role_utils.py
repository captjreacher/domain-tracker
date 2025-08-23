"""Utility functions for role-based UI behaviour."""

def get_user_role(config_data):
    """Return the user's role or ``'user'`` if undefined."""
    return config_data.get('user_role', 'user')


def determine_registrar_combobox(config_data):
    """Return (values, state, default) for registrar combobox based on role.

    values: list of registrar names to show.
    state:  "normal" if user is admin else "disabled".
    default: default selection value.
    """
    registrar_names = [r.get('name') for r in config_data.get('registrars', []) if r.get('name')]
    if not registrar_names:
        registrar_names = ["Default Mock", "Namecheap API"]
    elif "Namecheap API" not in registrar_names:
        registrar_names.append("Namecheap API")

    if get_user_role(config_data) == "admin":
        return registrar_names, "normal", registrar_names[0]
    default_registrar = registrar_names[0]
    return [default_registrar], "disabled", default_registrar

