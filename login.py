"""
Automated EVE Online SSO Login Helper

This script automates the authentication process by:
1. Getting the authorization URL from the API
2. Automatically opening it in your browser
3. Waiting for you to complete the OAuth flow
4. Displaying your character information
"""
import asyncio
import httpx
import webbrowser
import time


async def automated_login():
    """Automated login flow"""
    api_url = "http://localhost:8000"

    print("=" * 60)
    print("EVE Online SSO - Automated Login")
    print("=" * 60)
    print()

    # Step 1: Get authorization URL
    print("Step 1: Getting authorization URL from API...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{api_url}/auth/login")
            response.raise_for_status()
            data = response.json()

            auth_url = data.get("authorization_url")

            if not auth_url or "your_client_id_here" in auth_url:
                print()
                print("ERROR: EVE SSO credentials not configured!")
                print("Please add your EVE_CLIENT_ID and EVE_CLIENT_SECRET to .env file")
                print()
                print("See SETUP_AUTH.md for instructions")
                return

            print("[OK] Authorization URL received")
            print()

        except Exception as e:
            print(f"ERROR: Could not connect to API: {e}")
            print("Make sure the server is running at http://localhost:8000")
            return

    # Step 2: Open browser
    print("Step 2: Opening browser for authentication...")
    print()
    print("Authorization URL:")
    print(auth_url)
    print()

    try:
        webbrowser.open(auth_url)
        print("[OK] Browser opened")
    except Exception as e:
        print(f"Could not open browser automatically: {e}")
        print("Please copy the URL above and paste it into your browser")

    print()
    print("=" * 60)
    print("NEXT STEPS:")
    print("=" * 60)
    print("1. Login with your EVE Online account in the browser")
    print("2. Make sure you're using the character with access to F7C-H0")
    print("3. Click 'Authorize' to grant permissions")
    print("4. You'll be redirected to a success page")
    print("5. Copy your CHARACTER ID from the success page")
    print()
    print("=" * 60)
    print("Waiting for you to complete authentication...")
    print("=" * 60)
    print()

    # Step 3: Wait and check for authentication
    max_wait = 300  # 5 minutes
    check_interval = 2  # 2 seconds
    elapsed = 0

    while elapsed < max_wait:
        await asyncio.sleep(check_interval)
        elapsed += check_interval

        # Check if user is authenticated
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{api_url}/auth/status")
                if response.status_code == 200:
                    data = response.json()
                    if data.get("authenticated"):
                        print()
                        print("=" * 60)
                        print("[SUCCESS] AUTHENTICATION SUCCESSFUL!")
                        print("=" * 60)
                        print()
                        print(f"Active Characters: {data.get('active_characters')}")
                        print(f"Character IDs: {data.get('character_ids')}")
                        print()

                        character_ids = data.get('character_ids', [])
                        if character_ids:
                            char_id = character_ids[0]
                            print("=" * 60)
                            print("YOUR CHARACTER ID:")
                            print("=" * 60)
                            print(f"  {char_id}")
                            print()
                            print("Save this ID! You'll need it for API requests.")
                            print()
                            print("=" * 60)
                            print("READY TO ANALYZE F7C-H0 MARKET!")
                            print("=" * 60)
                            print()
                            print("You can now use:")
                            print(f"  python analyze.py {char_id}")
                            print()
                            print("Or visit the API documentation:")
                            print("  http://localhost:8000/docs")
                            print()

                            # Save character ID to file for convenience
                            with open("character_id.txt", "w") as f:
                                f.write(char_id)
                            print("(Character ID saved to character_id.txt)")
                            print()

                        return
        except:
            pass

        # Show progress
        if elapsed % 10 == 0:
            print(f"  Still waiting... ({elapsed}s elapsed)")

    print()
    print("Timeout: Authentication not completed within 5 minutes")
    print("You can check your auth status manually:")
    print("  http://localhost:8000/auth/status")
    print()


def main():
    """Main entry point"""
    try:
        asyncio.run(automated_login())
    except KeyboardInterrupt:
        print()
        print("Authentication cancelled by user")
        print()


if __name__ == "__main__":
    main()
