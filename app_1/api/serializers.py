from rest_framework import serializers
from app_1.models import *

class MemberSerializer(serializers.ModelSerializer):
  class Meta:
    model = Member
    fields = ['name', 'address', 'member_id']
