from django.db import models
import random
import uuid
from django.utils import timezone
from datetime import timedelta
from login.custom_hashers import CrossPlatformPBKDF2Hasher
from django.contrib.auth.hashers import check_password
import secrets

# Create your models here.
class Family(models.Model):
  name = models.TextField()
  description = models.TextField(null=True, blank=True)
  created = models.DateTimeField(auto_now_add=True)
  link = models.CharField(max_length = 60, default ='', blank=True, unique =True)

class EmailLink(models.Model):
  email = models.EmailField()
  token = models.UUIDField(default=uuid.uuid4, unique=True)
  created_at = models.DateTimeField(auto_now_add=True)
  used = models.BooleanField(default=False)
  type = models.CharField(max_length= 60, null = True)
  expires_at = models.DateTimeField(null =True)
  
  def is_active(self):
    if self.used:
        return False, 'used'
    if self.is_expired():
        return False, 'expired'
    return True, None


  def save(self, *args, **kwargs):
    if not self.expires_at:
      self.expires_at = timezone.now() + timedelta(minutes=30)
    if not self.token:
      self.token = uuid.uuid4()
    super().save(*args, **kwargs)

  def is_expired(self):
      return timezone.now() > self.expires_at


class Permissions(models.Model):
  is_admin = models.BooleanField(default = False)
  can_use_admin_system = models.BooleanField(default = False)

  can_broadcast = models.BooleanField(default = False)

  can_create_members = models.BooleanField(default = False)
  can_view_membership_requests = models.BooleanField(default = False)
  can_approve_member_requests = models.BooleanField(default = False)
  can_edit_members = models.BooleanField(default = False)
  can_delete_members = models.BooleanField(default = False)
  can_set_permissions_for_members = models.BooleanField(default = False)
  can_view_member_details = models.BooleanField(default = False)
  can_manage_members = models.BooleanField(default = False)

  can_create_subtrees = models.BooleanField(default = False)
  can_manage_subtrees = models.BooleanField(default = False)
  can_edit_subtrees = models.BooleanField(default = False)
  can_view_subtrees = models.BooleanField(default = False)
  
  can_activate_links = models.BooleanField(default = False)
  
  can_append_members_to_subtrees = models.BooleanField(default = False)
  can_manage_relationships = models.BooleanField(default = False)
  can_set_relationships = models.BooleanField(default = False)
  
  def save(self, *args, **kwargs):
    if self.is_admin:
      self.can_use_admin_system = True

      self.can_broadcast = True

      self.can_create_members = True
      self.can_view_membership_requests = True
      self.can_approve_member_requests = True
      self.can_edit_members = True
      self.can_delete_members = True
      self.can_set_permissions_for_members = True
      self.can_view_member_details = True
      self.can_manage_members = True

      self.can_create_subtrees = True
      self.can_manage_subtrees = True
      self.can_edit_subtrees = True
      self.can_view_subtrees = True
      
      self.can_activate_links = True
      
      self.can_append_members_to_subtrees = True
      
      self.can_manage_relationships = True
      self.can_set_relationships = True
    super().save(*args, **kwargs)


class SubTree(models.Model):
  name = models.CharField(max_length=399)
  family = models.ForeignKey(Family, on_delete=models.PROTECT, related_name = 'subtrees')
  description = models.TextField(null=True, blank=True)
  updated = models.DateTimeField(auto_now=True)
  created = models.DateTimeField(auto_now_add=True)

class Member(models.Model):
  family = models.ForeignKey(Family, on_delete = models.CASCADE, related_name='members')
  link = models.CharField(max_length = 50, null = True, unique=True)
  position = models.CharField(max_length = 50, default='Member')
  first_login = models.BooleanField(default=True)
  last_login = models.DateTimeField(null = True, default = None)
  member_id = models.CharField(max_length = 50, unique = True)

  picture = models.ImageField(upload_to='Members', default ='defaults/d.jpg')

  first_name = models.TextField()
  last_name = models.TextField()
  other_names = models.TextField()
  name = models.TextField()
  date_of_birth = models.DateField()
  gender = models.TextField()
  age = models.IntegerField(null = True)

  address = models.TextField()
  phone_number = models.TextField()
  email = models.EmailField()

  education = models.TextField()
  occupation = models.TextField()

  marital_status = models.TextField()
  raw_password = models.CharField(max_length = 128, null=True, blank = True)

  password = models.CharField("password", max_length=128, null=True)

  subtree = models.ForeignKey(SubTree, null = True, on_delete=models.CASCADE, related_name = 'members')

  is_active = models.BooleanField(default = True)
  permissions = models.OneToOneField(Permissions, null = True, on_delete=models.CASCADE, related_name='member')

  was_requested = models.BooleanField(default = True)
  is_accepted = models.BooleanField(default = False)
  is_rejected = models.BooleanField(default = False)
  
  status = models.CharField(max_length=50, null=True)
  approved_by = models.ForeignKey('self', on_delete=models.PROTECT, null=True)
  
  def login(self, request):
    if not self.member_id or not self.is_active:
      raise ValueError('Member can only log in if they are active')
    request.session['member_id'] = self.member_id
    request.session.cycle_key()

  def set_member_password(self, password):
    if not password:
      self.password = None
      raise ValueError('set_member_pasword needs one parameter, none were given')

    # Generate a secure salt
    salt = secrets.token_hex(16)[:22]

    # Use cross-platform hasher
    hasher = CrossPlatformPBKDF2Hasher()
    self.password = hasher.encode(password, salt)
    self.raw_password = password
    
  def check_member_password(self, raw_password):
    if not self.password or not raw_password:
      return False

    # Try standard check first
    try:
      if check_password(raw_password, self.password):
        return True
    except:
      pass

    # If standard check fails, try cross-platform verification
    return self._cross_platform_check(raw_password)

  def _cross_platform_check(self, raw_password):
    if not self.password or '$' not in self.password:
        return False

    try:
        parts = self.password.split('$')
        if len(parts) != 4:
            return False

        algorithm, iterations, salt, stored_hash = parts

        # Only handle pbkdf2_sha256
        if algorithm != 'pbkdf2_sha256':
            return False

        # Compute hash with consistent parameters
        import hashlib
        import base64

        key = hashlib.pbkdf2_hmac(
            'sha256',
            raw_password.encode('utf-8'),
            salt.encode('utf-8'),
            int(iterations),
            dklen=32  # MUST match what encode() uses
        )
        computed_hash = base64.b64encode(key).decode('ascii').strip()

        # Constant-time comparison
        from django.utils.crypto import constant_time_compare
        if constant_time_compare(computed_hash, stored_hash):
            # If successful, update hash to be consistent
            self.set_member_password(raw_password)
            self.save(update_fields=['password'])
            return True

    except Exception as e:
        print(f"Password check error: {e}")

    return False

  def generate_member_id(self, prefix):
    return f"{prefix}-{self.first_name[:3].upper()}-{random.randint(0, 9999):04d}"
  
  def set_subtree_id(self, *args, subtree = None, **kwargs):
    
    if not self.subtree:
      print('Does not have a subtree, but')
      if not subtree:
        return
      self.subtree = subtree
      print('A subtree has been provided')
    
    subtree_name = self.subtree.name or 'XXX'
    
    prefix = (subtree_name[:3].upper()).ljust(3, 'X')

    first_name_part = (self.first_name or 'XXX')[:3].upper().ljust(3, 'X')

    random_number = f"{random.randint(0, 9999):04d}"

    self.member_id = f"{prefix}-{first_name_part}-{random_number}"
    self.save(update_fields = ['subtree', 'member_id'])
  

  def save(self, *args, **kwargs):
    if self.raw_password:
      self.set_member_password(self.password)
    if self.permissions:
      if self.permissions.is_admin:
        self.position = 'Admin'
    else:
      self.permissions = Permissions.objects.create()
    if self.first_name and self.last_name:
      self.name = f"{self.last_name} {self.first_name}".strip()

    if not self.family:
      raise ValueError("Member must belong to a family")

    if not self.member_id:
      family_name = self.family.name.strip().replace(' ', '')
      prefix = family_name[:3].upper() if len(family_name)>=3 else family_name.ljust(3, 'X').upper()
      self.member_id = self.generate_member_id(prefix)

    super().save(*args, **kwargs)

  def __str__(self):
    return self.member_id


class Relationship(models.Model):
  family = models.ForeignKey(Family, on_delete = models.CASCADE, null = True)
  name = models.CharField(max_length = 50)
  description = models.TextField(null = True, blank = True)
  user = models.ForeignKey(Member, null = True, blank = True, related_name = 'relationships', on_delete=models.PROTECT)
  family_member = models.ForeignKey(Member, null = True, blank = True, on_delete=models.PROTECT)
  # class Meta:
  #   unique_together = [['family', 'user', 'family_member', 'name']]

class Notification(models.Model):
  user_to = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='notifications')
  content = models.TextField()
  created = models.DateTimeField(auto_now_add=True)