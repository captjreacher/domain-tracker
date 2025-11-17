import os
from dotenv import load_dotenv
from supabase_user_management import SupabaseUserManager

# Load environment variables from a .env file
load_dotenv()

def seed_user():
    """Seeds the database with an initial user."""
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_ANON_KEY")

    if not supabase_url or not supabase_key:
        print("Error: SUPABASE_URL and SUPABASE_ANON_KEY must be set in the environment.")
        return

    print("Connecting to Supabase...")
    user_manager = SupabaseUserManager(url=supabase_url, anon_key=supabase_key)

    email = "mike@mikerobinson.co.nz"
    password = "Welcome1"

    print(f"Attempting to sign up user: {email}")
    try:
        result = user_manager.sign_up(email, password, role_level=1)
        if hasattr(result, 'user') and result.user:
            print("Successfully signed up user.")
            print(f"User ID: {result.user.id}")
            print("Sending password reset email...")
            user_manager.reset_password(email)
            print("Password reset email sent.")
        else:
            # The supabase-py client might return an error object in the result
            error_message = getattr(result, 'error', 'An unknown error occurred.')
            print(f"Failed to sign up user. Reason: {error_message}")

    except Exception as e:
        # Catch exceptions from the client or network issues
        print(f"An exception occurred: {e}")

if __name__ == "__main__":
    seed_user()
