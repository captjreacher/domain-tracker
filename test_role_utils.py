import unittest

from role_utils import determine_registrar_combobox, get_user_role

class TestRoleUtils(unittest.TestCase):
    def test_admin_role_shows_all_registrars(self):
        config = {
            "user_role": "admin",
            "registrars": [{"name": "Reg1"}, {"name": "Reg2"}]
        }
        values, state, default = determine_registrar_combobox(config)
        self.assertEqual(state, "normal")
        self.assertIn("Reg1", values)
        self.assertIn("Reg2", values)
        self.assertEqual(default, "Reg1")

    def test_get_user_role_defaults_to_user(self):
        self.assertEqual(get_user_role({}), "user")

    def test_user_role_locks_first_registrar(self):
        config = {
            "user_role": "user",
            "registrars": [{"name": "Reg1"}, {"name": "Reg2"}]
        }
        values, state, default = determine_registrar_combobox(config)
        self.assertEqual(state, "disabled")
        self.assertEqual(values, ["Reg1"])
        self.assertEqual(default, "Reg1")

if __name__ == '__main__':
    unittest.main()

