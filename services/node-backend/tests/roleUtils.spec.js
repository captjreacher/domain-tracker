import { determineRegistrarCombobox, getUserRole } from '../src/services/roleUtils.js';

describe('role utils', () => {
  test('admin role sees all registrars', () => {
    const config = {
      user_role: 'admin',
      registrars: [{ name: 'Reg1' }, { name: 'Reg2' }]
    };
    const [values, state, defaultValue] = determineRegistrarCombobox(config);
    expect(state).toBe('normal');
    expect(values).toEqual(expect.arrayContaining(['Reg1', 'Reg2']));
    expect(defaultValue).toBe('Reg1');
  });

  test('getUserRole defaults to user', () => {
    expect(getUserRole({})).toBe('user');
  });

  test('non-admin only sees first registrar', () => {
    const config = {
      user_role: 'user',
      registrars: [{ name: 'Reg1' }, { name: 'Reg2' }]
    };
    const [values, state, defaultValue] = determineRegistrarCombobox(config);
    expect(state).toBe('disabled');
    expect(values).toEqual(['Reg1']);
    expect(defaultValue).toBe('Reg1');
  });
});
