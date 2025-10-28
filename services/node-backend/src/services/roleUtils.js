export function getUserRole(config) {
  return config?.user_role ?? 'user';
}

export function determineRegistrarCombobox(config) {
  const registrars = Array.isArray(config?.registrars) ? config.registrars : [];
  let registrarNames = registrars
    .map((item) => item?.name)
    .filter((name) => typeof name === 'string' && name.trim().length > 0);
  if (registrarNames.length === 0) {
    registrarNames = ['Default Mock', 'Namecheap API'];
  } else if (!registrarNames.includes('Namecheap API')) {
    registrarNames = [...registrarNames, 'Namecheap API'];
  }

  if (getUserRole(config) === 'admin') {
    return [registrarNames, 'normal', registrarNames[0]];
  }
  const defaultRegistrar = registrarNames[0];
  return [[defaultRegistrar], 'disabled', defaultRegistrar];
}

export default {
  getUserRole,
  determineRegistrarCombobox
};
