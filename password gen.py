import sqlite3
import hashlib
import secrets
import string
import base64
import os
from getpass import getpass
from cryptography.ernet import Fernet

class PasswordManager:
    def __init__(self, db_name="password_manager.db"):
        self.db_name = db_name
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.current_user = None
        self.fernet = None
        self._create_tables()

    def _create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS passwords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                service TEXT NOT NULL,
                username TEXT NOT NULL,
                encrypted_password TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        self.conn.commit()

    def _derive_key(self, master_password, salt):
        """Derive a Fernet-compatible key from master password and salt."""
        key = hashlib.pbkdf2_hmac(
            'sha256',
            master_password.encode('utf-8'),
            salt,
            iterations=100_000
        )
        return base64.urlsafe_b64encode(key)

    def _hash_password(self, password, salt=None):
        """Hash a password with PBKDF2 and return (hash, salt)."""
        if salt is None:
            salt = os.urandom(32)
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            iterations=100_000
        )
        return password_hash, salt

    def sign_up(self):
        """Register a new user."""
        username = input("Choose a username: ").strip()
        if not username:
            print("Username cannot be empty.")
            return

        master_password = getpass("Choose a master password: ")
        confirm_password = getpass("Confirm master password: ")

        if master_password != confirm_password:
            print("Passwords do not match.")
            return

        if len(master_password) < 8:
            print("Master password must be at least 8 characters.")
            return

        # Check if username already exists
        self.cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if self.cursor.fetchone():
            print("Username already exists.")
            return

        # Hash master password for authentication
        password_hash, salt = self._hash_password(master_password)

        self.cursor.execute(
            "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
            (username, password_hash.hex(), salt.hex())
        )
        self.conn.commit()
        print(f"User '{username}' created successfully!")

    def login(self):
        """Authenticate an existing user."""
        username = input("Username: ").strip()
        master_password = getpass("Master password: ")

        self.cursor.execute(
            "SELECT id, password_hash, salt FROM users WHERE username = ?",
            (username,)
        )
        row = self.cursor.fetchone()

        if not row:
            print("Invalid username or password.")
            return False

        user_id, stored_hash, salt_hex = row
        salt = bytes.fromhex(salt_hex)
        password_hash, _ = self._hash_password(master_password, salt)

        if password_hash.hex() != stored_hash:
            print("Invalid username or password.")
            return False

        # Derive encryption key for this session
        key = self._derive_key(master_password, salt)
        self.fernet = Fernet(key)
        self.current_user = {"id": user_id, "username": username}
        print(f"Welcome back, {username}!")
        return True

    def generate_password(self, length=20):
        """Generate a strong random password."""
        alphabet = string.ascii_letters + string.digits + string.punctuation
        while True:
            password = ''.join(secrets.choice(alphabet) for _ in range(length))
            if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in string.punctuation for c in password)):
                return password

    def save_password(self):
        """Save a new password entry."""
        if not self.current_user:
            print("Please login first.")
            return

        service = input("Service name: ").strip()
        username = input("Username/Email for this service: ").strip()

        if not service or not username:
            print("Service and username are required.")
            return

        # Offer to generate a password
        choice = input("Generate a strong password? (y/n): ").strip().lower()
        if choice == 'y':
            length = input("Password length (default 20): ").strip()
            length = int(length) if length.isdigit() else 20
            password = self.generate_password(length)
            print(f"Generated password: {password}")
        else:
            password = getpass("Enter the password: ")

        notes = input("Notes (optional): ").strip()

        # Encrypt the password
        encrypted = self.fernet.encrypt(password.encode('utf-8')).decode('utf-8')

        self.cursor.execute(
            """INSERT INTO passwords (user_id, service, username, encrypted_password, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (self.current_user["id"], service, username, encrypted, notes)
        )
        self.conn.commit()
        print("Password saved successfully!")

    def search_password(self):
        """Search for a saved password."""
        if not self.current_user:
            print("Please login first.")
            return

        query = input("Search by service or username: ").strip()
        if not query:
            print("Search term cannot be empty.")
            return

        self.cursor.execute(
            """SELECT id, service, username, encrypted_password, notes
               FROM passwords
               WHERE user_id = ? AND (service LIKE ? OR username LIKE ?)""",
            (self.current_user["id"], f"%{query}%", f"%{query}%")
        )
        results = self.cursor.fetchall()

        if not results:
            print("No matching entries found.")
            return

        print(f"\nFound {len(results)} result(s):\n")
        for row in results:
            entry_id, service, username, encrypted, notes = row
            decrypted = self.fernet.decrypt(encrypted.encode('utf-8')).decode('utf-8')
            print(f"  ID: {entry_id}")
            print(f"  Service: {service}")
            print(f"  Username: {username}")
            print(f"  Password: {decrypted}")
            print(f"  Notes: {notes or 'N/A'}")
            print()

    def edit_password(self):
        """Edit an existing password entry."""
        if not self.current_user:
            print("Please login first.")
            return

        entry_id = input("Enter the ID of the entry to edit: ").strip()
        if not entry_id.isdigit():
            print("Invalid ID.")
            return

        self.cursor.execute(
            """SELECT id, service, username, encrypted_password, notes
               FROM passwords WHERE id = ? AND user_id = ?""",
            (int(entry_id), self.current_user["id"])
        )
        row = self.cursor.fetchone()

        if not row:
            print("Entry not found.")
            return

        entry_id, service, username, encrypted, notes = row
        decrypted = self.fernet.decrypt(encrypted.encode('utf-8')).decode('utf-8')

        print(f"\nCurrent entry:")
        print(f"  Service: {service}")
        print(f"  Username: {username}")
        print(f"  Password: {decrypted}")
        print(f"  Notes: {notes or 'N/A'}")
        print()

        new_service = input(f"New service (leave blank to keep '{service}'): ").strip()
        new_username = input(f"New username (leave blank to keep '{username}'): ").strip()

        change_password = input("Change password? (y/n): ").strip().lower()
        if change_password == 'y':
            gen = input("Generate new password? (y/n): ").strip().lower()
            if gen == 'y':
                length = input("Password length (default 20): ").strip()
                length = int(length) if length.isdigit() else 20
                new_password = self.generate_password(length)
                print(f"Generated password: {new_password}")
            else:
                new_password = getpass("Enter new password: ")
        else:
            new_password = decrypted

        new_notes = input(f"New notes (leave blank to keep '{notes}'): ").strip()

        final_service = new_service if new_service else service
        final_username = new_username if new_username else username
        final_notes = new_notes if new_notes else notes

        # Re-encrypt if password changed
        if new_password != decrypted:
            encrypted = self.fernet.encrypt(new_password.encode('utf-8')).decode('utf-8')

        self.cursor.execute(
            "UPDATE passwords SET service = ?, username = ?, encrypted_password = ?, notes = ? WHERE id = ?",
            (final_service, final_username, encrypted, final_notes, entry_id)
        )
        self.conn.commit()
        print("Entry updated successfully!")

    def exclude_password(self):
        """Delete a password entry."""
        if not self.current_user:
            print("Please login first.")
            return

        entry_id = input("Enter the ID of the entry to delete: ").strip()
        if not entry_id.isdigit():
            print("Invalid ID.")
            return

        self.cursor.execute(
            "SELECT id, service FROM passwords WHERE id = ? AND user_id = ?",
            (int(entry_id), self.current_user["id"])
        )
        row = self.cursor.fetchone()

        if not row:
            print("Entry not found.")
            return

        confirm = input(f"Delete entry for '{row[1]}'? (y/n): ").strip().lower()
        if confirm == 'y':
            self.cursor.execute("DELETE FROM passwords WHERE id = ?", (int(entry_id),))
            self.conn.commit()
            print("Entry deleted successfully!")
        else:
            print("Deletion cancelled.")

    def list_all(self):
        """List all saved passwords for the current user."""
        if not self.current_user:
            print("Please login first.")
            return

        self.cursor.execute(
            "SELECT id, service, username, encrypted_password, notes FROM passwords WHERE user_id = ?",
            (self.current_user["id"],)
        )
        results = self.cursor.fetchall()

        if not results:
            print("No saved passwords.")
            return

        print(f"\n{'ID':<5} {'Service':<20} {'Username':<25} {'Password':<30} {'Notes'}")
        print("-" * 100)
        for row in results:
            entry_id, service, username, encrypted, notes = row
            decrypted = self.fernet.decrypt(encrypted.encode('utf-8')).decode('utf-8')
            print(f"{entry_id:<5} {service:<20} {username:<25} {decrypted:<30} {notes or ''}")

    def logout(self):
        """Logout the current user."""
        self.current_user = None
        self.fernet = None
        print("Logged out successfully.")

    def close(self):
        """Close the database connection."""
        self.conn.close()

def main():
    pm = PasswordManager()

    while True:
        if pm.current_user:
            print(f"\n=== Password Manager ({pm.current_user['username']}) ===")
            print("1. Save a password")
            print("2. Search passwords")
            print("3. Edit a password")
            print("4. Delete a password")
            print("5. List all passwords")
            print("6. Generate a password")
            print("7. Logout")
            print("8. Exit")
            choice = input("\nChoose an option: ").strip()

            if choice == '1':
                pm.save_password()
            elif choice == '2':
                pm.search_password()
            elif choice == '3':
                pm.edit_password()
            elif choice == '4':
                pm.exclude_password()
            elif choice == '5':
                pm.list_all()
            elif choice == '6':
                length = input("Password length (default 20): ").strip()
                length = int(length) if length.isdigit() else 20
                print(f"Generated password: {pm.generate_password(length)}")
            elif choice == '7':
                pm.logout()
            elif choice == '8':
                break
            else:
                print("Invalid option.")
        else:
            print("\n=== Password Manager ===")
            print("1. Sign Up")
            print("2. Login")
            print("3. Exit")
            choice = input("\nChoose an option: ").strip()

            if choice == '1':
                pm.sign_up()
            elif choice == '2':
                pm.login()
            elif choice == '3':
                break
            else:
                print("Invalid option.")

    pm.close()
    print("Goodbye!")

if __name__ == "__main__":
    main()