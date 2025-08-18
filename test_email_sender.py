import unittest
from unittest.mock import MagicMock, patch

from backend_logic import send_email


class TestSendEmail(unittest.TestCase):
    @patch("smtplib.SMTP_SSL")
    def test_send_email_success(self, mock_smtp):
        instance = mock_smtp.return_value.__enter__.return_value
        result = send_email(
            "from@example.com",
            "pw",
            "to@example.com",
            "Sub",
            "Body",
            "smtp.example.com",
        )
        self.assertTrue(result)
        instance.login.assert_called_once_with("from@example.com", "pw")
        instance.sendmail.assert_called_once()

    @patch("smtplib.SMTP_SSL", side_effect=Exception("fail"))
    def test_send_email_failure(self, mock_smtp):
        result = send_email(
            "from@example.com",
            "pw",
            "to@example.com",
            "Sub",
            "Body",
            "smtp.example.com",
        )
        self.assertFalse(result)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
