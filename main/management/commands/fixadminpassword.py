from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password, check_password


class Command(BaseCommand):
    help = 'Fix admin password to s0dfh652c9f1'

    def handle(self, *args, **options):
        user = User.objects.get(username='admin')
        old_hash = user.password
        old_len = len(old_hash)
        
        new_hash = make_password('s0dfh652c9f1')
        new_len = len(new_hash)
        
        user.password = new_hash
        user.save(update_fields=['password'])
        
        verify = check_password('s0dfh652c9f1', user.password)
        
        self.stdout.write(self.style.SUCCESS(
            f'Password fixed! Old length: {old_len}, New length: {new_len}, Verified: {verify}'
        ))
