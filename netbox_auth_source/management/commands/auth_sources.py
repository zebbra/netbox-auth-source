from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from users.models import Token

from ...lookup import sources_for


class Command(BaseCommand):
    help = 'List users (or tokens with --tokens) with their auth source'

    def add_arguments(self, parser):
        parser.add_argument('--tokens', action='store_true', help='list the tokens and their owners')

    def handle(self, *args, **options):
        users = {u.pk: u for u in get_user_model().objects.order_by('username')}
        sources = sources_for(users)
        if options['tokens']:
            for token in Token.objects.select_related('user').order_by('user__username', 'pk'):
                s = sources[token.user_id]
                self.stdout.write(f'{token.pk:>6}  {token.user.username:30} {s.display:25} {token.description}')
            return
        for pk, user in users.items():
            s = sources[pk]
            self.stdout.write(f'{user.username:30} {s.display:25} {s.backend}')
