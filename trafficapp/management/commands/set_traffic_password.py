from getpass import getpass
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from trafficapp.models import regmodel, adminreg

class Command(BaseCommand):
    help = "Reset a legacy account password or provision a new administrator from a trusted shell."

    def add_arguments(self, parser):
        parser.add_argument("role", choices=["user", "admin"])
        parser.add_argument("username")
        parser.add_argument("--create-admin", action="store_true")
        parser.add_argument("--email")

    def handle(self, *args, **options):
        role, username = options["role"], options["username"]
        if not username or len(username) > 20:
            raise CommandError("Username must be 1–20 characters.")
        model = regmodel if role == "user" else adminreg
        matches = list(model.objects.filter(uname=username)[:2])
        if len(matches) > 1:
            raise CommandError("Duplicate account names: resolve manually before resetting.")
        if options["create_admin"]:
            if role != "admin" or matches or not options["email"]:
                raise CommandError("For a new admin, provide an unused username and --email.")
            account = model(uname=username, email=options["email"])
        elif len(matches) == 1:
            account = matches[0]
        else:
            raise CommandError("Account not found.")
        password = getpass("New password: ")
        if len(password) < 12 or len(password) > 128 or password != getpass("Confirm password: "):
            raise CommandError("Passwords must match and contain 12–128 characters.")
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc
        account.password = make_password(password)
        account.full_clean()
        account.save()
        self.stdout.write(self.style.SUCCESS("Password saved securely."))
