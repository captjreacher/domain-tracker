import unittest
from unittest.mock import MagicMock, patch

from supabase_user_management import SupabaseUserManager


class TestSupabaseUserManager(unittest.TestCase):
    """Basic tests for SupabaseUserManager behaviour."""

    @patch("supabase_user_management.create_client")
    def test_role_level_validation(self, mock_create_client):
        """sign_up should raise for invalid role levels."""

        mock_create_client.return_value = MagicMock()
        manager = SupabaseUserManager("http://example.com", "key")
        with self.assertRaises(ValueError):
            manager.sign_up("user@example.com", "secret", role_level=6)

    @patch("supabase_user_management.create_client")
    def test_sign_in_and_profile_flow(self, mock_create_client):
        """Ensure helper methods delegate correctly to the Supabase client."""

        mock_client = MagicMock()
        # Chain for get_profile
        mock_table = mock_client.table.return_value
        mock_select = mock_table.select.return_value
        mock_eq = mock_select.eq.return_value
        mock_single = mock_eq.single.return_value
        mock_execute = mock_single.execute.return_value
        mock_execute.data = {"id": "123", "role_level": 2}

        mock_create_client.return_value = mock_client
        manager = SupabaseUserManager("http://example.com", "anon")

        # sign_in
        manager.sign_in("user@example.com", "pw")
        mock_client.auth.sign_in_with_password.assert_called_with({"email": "user@example.com", "password": "pw"})

        # get_profile
        profile = manager.get_profile("123")
        self.assertEqual(profile["role_level"], 2)

        # update_preferences
        manager.update_preferences("123", {"theme": "dark"})
        mock_client.table.assert_any_call("preferences")
        mock_client.table.return_value.upsert.assert_called_with({"user_id": "123", "theme": "dark"})

        # has_min_role
        self.assertTrue(manager.has_min_role("123", 1))
        self.assertFalse(manager.has_min_role("123", 3))

    @patch("supabase_user_management.create_client")
    def test_reset_password(self, mock_create_client):
        """Ensure reset_password calls the correct Supabase method."""
        mock_client = MagicMock()
        mock_create_client.return_value = mock_client
        manager = SupabaseUserManager("http://example.com", "anon")

        manager.reset_password("user@example.com")
        mock_client.auth.api.reset_password_for_email.assert_called_with("user@example.com")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

