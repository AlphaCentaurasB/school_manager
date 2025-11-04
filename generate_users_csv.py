import csv
import random
import string

# Define the user roles you have in your system
ROLES = ["student", "teacher", "accountant", "principal", "ceo"]

# Simple name pools
FIRST_NAMES = [
    "John", "Mary", "James", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Susan", "Joseph", "Karen", "Daniel", "Nancy",
    "Paul", "Lisa", "Mark", "Sarah", "George", "Grace", "Peter", "Jane", "Charles"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia",
    "Rodriguez", "Wilson", "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez",
    "Moore", "Martin", "Jackson", "Thompson", "White", "Lopez", "Lee", "Gonzalez"
]

def random_username(first, last):
    """Generate a simple username like jsmith32"""
    suffix = str(random.randint(10, 99))
    return (first[0] + last).lower() + suffix

def generate_users_csv(filename="users.csv", total_users=100):
    """Generate a CSV file with random users"""
    with open(filename, mode="w", newline='', encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["username", "email", "first_name", "last_name", "role", "password"])

        for i in range(total_users):
            first = random.choice(FIRST_NAMES)
            last = random.choice(LAST_NAMES)
            username = random_username(first, last)
            email = f"{username}@school.org"
            role = random.choice(ROLES)

            # Password = username (as per your rule)
            password = username

            writer.writerow([username, email, first, last, role, password])

    print(f"✅ Successfully generated {total_users} random users in '{filename}'")

if __name__ == "__main__":
    generate_users_csv("users.csv", total_users=100)
