"""Supabase-backed user management utilities.

This module provides a thin wrapper around the Supabase Python client to
handle common user-management tasks for the application.  It supports
creation of users with role levels (up to five), retrieval and update of
profiles and preferences, and basic role checks.

The module assumes the existence of the following tables in Supabase:

```
profiles:   { id (uuid), role_level (int), ... }
preferences:{ user_id (uuid), <preference fields> }
```

Only minimal error handling is included; callers are expected to handle
Supabase exceptions as needed.
"""

from typing import Any, Dict

try:  # pragma: no cover - behaviour tested via patching in unit tests
    from supabase import Client, create_client
except Exception:  # If the supabase library isn't installed
    Client = Any  # type: ignore

    def create_client(*args, **kwargs):  # type: ignore
        raise ModuleNotFoundError("supabase package is not installed")


MAX_ROLE_LEVEL = 5


class SupabaseUserManager:
    """Simple wrapper around Supabase for role-based user management."""

    def __init__(self, url: str, anon_key: str) -> None:
        """Initialise the Supabase client with the given project credentials."""

        self.client: Client = create_client(url, anon_key)

    # ------------------------------------------------------------------
    # Authentication helpers
    # ------------------------------------------------------------------
    def sign_up(self, email: str, password: str, role_level: int = 1) -> Any:
        """Register a new user and create a profile entry.

        Parameters
        ----------
        email: str
            User e-mail address.
        password: str
            Plain text password for initial sign up.
        role_level: int
            Level of access for the user (1-5).
        """

        if not 1 <= role_level <= MAX_ROLE_LEVEL:
            raise ValueError(f"role_level must be between 1 and {MAX_ROLE_LEVEL}")

        result = self.client.auth.sign_up({"email": email, "password": password})
        user = getattr(result, "user", None)
        if user:
            profile_data = {"id": user.id, "role_level": role_level}
            # `upsert` ensures idempotency if the profile already exists
            self.client.table("profiles").upsert(profile_data).execute()
        return result

    def sign_in(self, email: str, password: str) -> Any:
        """Authenticate an existing user."""

        return self.client.auth.sign_in_with_password(
            {"email": email, "password": password}
        )

    def reset_password(self, email: str) -> Any:
        """Send a password reset email to the user."""
        return self.client.auth.api.reset_password_for_email(email)

    # ------------------------------------------------------------------
    # Profile & preference helpers
    # ------------------------------------------------------------------
    def get_profile(self, user_id: str) -> Dict[str, Any]:
        """Return the profile record for the given user id."""

        response = (
            self.client.table("profiles")
            .select("*")
            .eq("id", user_id)
            .single()
            .execute()
        )
        return response.data if response else {}

    def update_preferences(self, user_id: str, preferences: Dict[str, Any]) -> Any:
        """Upsert user preference data."""

        data = {"user_id": user_id}
        data.update(preferences)
        return self.client.table("preferences").upsert(data).execute()

    def get_preferences(self, user_id: str) -> Dict[str, Any]:
        """Fetch preference data for the given user."""

        response = (
            self.client.table("preferences")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        return response.data if response else {}

    # ------------------------------------------------------------------
    # Role utilities
    # ------------------------------------------------------------------
    def has_min_role(self, user_id: str, minimum_level: int) -> bool:
        """Check whether the user has at least `minimum_level` access."""

        profile = self.get_profile(user_id)
        return profile.get("role_level", 0) >= minimum_level


__all__ = ["SupabaseUserManager"]

