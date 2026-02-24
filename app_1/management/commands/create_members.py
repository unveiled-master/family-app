from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
import random
from app_1.models import Member, Family  # change yourapp to your real app name


class Command(BaseCommand):
    help = "Create fake members"

    def add_arguments(self, parser):
        parser.add_argument(
            '--total',
            type=int,
            default=100,
            help='Number of members to create'
        )

    def handle(self, *args, **kwargs):
        fake = Faker()
        total = kwargs['total']

        # Make sure at least one Family exists
        family = Family.objects.first()
        if not family:
            self.stdout.write(self.style.ERROR("No Family found. Create one first."))
            return
        
        with transaction.atomic():

          for _ in range(total):
              is_accepted = random.choice([True, False])
              is_rejected = False if is_accepted else random.choice([True, False])

              Member.objects.create(
                  family=family,
                  first_name=fake.first_name(),
                  last_name=fake.last_name(),
                  other_names=fake.first_name(),
                  date_of_birth=fake.date_of_birth(minimum_age=18, maximum_age=80),
                  gender=random.choice(["Male", "Female"]),
                  address=fake.address(),
                  phone_number=fake.phone_number(),
                  email=fake.unique.email(),
                  education=random.choice([
                      "BSc Computer Science",
                      "Diploma",
                      "MBA",
                      "HND Engineering",
                      "BA English"
                  ]),
                  occupation=fake.job(),
                  marital_status=random.choice(["Single", "Married", "Divorced"]),
                  password="password123",
                  is_active=is_accepted,
                  was_requested=True,
                  is_accepted=is_accepted,
                  is_rejected=is_rejected
              )

          self.stdout.write(self.style.SUCCESS(f"{total} members created successfully!"))
