import csv
from django.contrib.auth import get_user_model

def run(file_path="users.csv"):
    """
    Bulk-import users from a CSV file.
    If password is empty, it will automatically set password = username.
    """

    User = get_user_model()
    created, skipped = 0, 0

    with open(file_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            username = row["username"].strip()
            password = (row.get("password") or username).strip()
            email = row.get("email", "").strip()
            first_name = row.get("first_name", "").strip()
            last_name = row.get("last_name", "").strip()
            role = row.get("role", "student").strip()

            user, new = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": first_name,
                    "last_name": last_name,
                    "role": role,
                },
            )

            if new:
                user.set_password(password)   # Hashes password securely
                user.save()
                created += 1
            else:
                skipped += 1

    print(f"✅  {created} user(s) created")
    print(f"⚠️  {skipped} user(s) skipped (already existed)")
