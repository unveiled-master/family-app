from rest_framework import serializers
from app_1.models import *

class MemberSignupSerializer(serializers.ModelSerializer):
  class Meta:
    model = Member = Member
    fields = [
        "first_name",
        "last_name",
        "other_names",
        "date_of_birth",
        "gender",
        "address",
        "phone_number",
        "email",
        "education",
        "occupation",
        "marital_status",
    ]

  def validate_email(self, value):
    if Member.objects.filter(email=value).exists():
      raise serializers.ValidationError("Email already registered.")
    return value