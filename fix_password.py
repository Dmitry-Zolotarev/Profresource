import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password, check_password

user = User.objects.get(username='admin')
current_len = len(user.password)
current_hash = user.password[:50]

new_hash = make_password('s0dfh652c9f1')
new_len = len(new_hash)

user.password = new_hash
user.save(update_fields=['password'])

verify = check_password('s0dfh652c9f1', user.password)

with open('C:/Users/Дмитрий/Documents/Profresource/fix_result.txt', 'w', encoding='utf-8') as f:
    f.write(f"Current hash length: {current_len}\n")
    f.write(f"Current hash: {current_hash}...\n")
    f.write(f"New hash length: {new_len}\n")
    f.write(f"New hash: {new_hash}\n")
    f.write(f"Password updated: YES\n")
    f.write(f"Verification result: {verify}\n")

print("DONE")
