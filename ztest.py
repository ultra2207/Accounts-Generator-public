from faker import Faker
import random

def get_random_name():
   fake = Faker()
   base_name = fake.user_name()
   random_numbers = ''.join(str(random.randint(0,9)) for _ in range(4))
   return f"{base_name}{random_numbers}"

# Example usage:
print(get_random_name())  # Outputs something like: johndoe1234
print(get_random_name())  # Outputs something like: sarah_smith5678