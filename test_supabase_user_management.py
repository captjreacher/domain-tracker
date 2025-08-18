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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

