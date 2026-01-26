from django.contrib.auth.hashers import check_password
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.core.files.base import ContentFile

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from login.api.serializers import *
from login.brevo import send_brevo_email

from app_1.models import *

from chat.models import *

from PIL import Image
from io import BytesIO
from uuid import uuid4
from datetime import timedelta

from django.contrib.auth.models import User
User.objects.create_superuser(
  username="admin",
  email="randyawidi10@gmail.com",
  password="password"
)

def resize_image(image_file, max_width=500, max_height=500):
  """
  Resize the image while keeping aspect ratio.
  Returns a Django-friendly ContentFile.
  """
  img = Image.open(image_file)
  img.thumbnail((max_width, max_height))  # maintains aspect ratio

  # Save the resized image to memory
  img_io = BytesIO()
  img_format = img.format if img.format else 'PNG'
  img.save(img_io, format=img_format)
  img_content = ContentFile(img_io.getvalue(), name=image_file.name)

  return img_content

@api_view(['POST'])
def sign_up(request,link, token):
  r = request.data
  f = request.FILES
  family = Family.objects.filter(link = link).first()
  email_link = EmailLink.objects.get(token = token)
  
  if email_link.used:
    return Response({'type': 'Error', 'message': 'Email Link has already been used'})
  
  if email_link.is_expired():
    return Response({'type': 'Error', 'message': 'Email Link is expired, kindly request another'})
  
  if not family:
    return Response({'type': 'Error', 'message': 'Family not found'})
  
  member = None
  with transaction.atomic():
    member = Member.objects.create(
      family = family,
      first_name = r.get('first_name'),
      last_name = r.get('last_name'),
      other_names = r.get('other_names'),
      email = r.get('email'),
      date_of_birth = r.get('date_of_birth'),
      address = r.get('address'),
      gender = r.get('gender'),
      phone_number = r.get('phone_number'),
      education = r.get('education'),
      occupation = r.get('occupation'),
      marital_status = r.get('marital_status'),
      link = str(uuid4()),
    )
    
    if 'admin' in request.META.get('HTTP_REFERER'):
      permissions = Permissions.objects.create(is_admin = True)
      chat = Chat.objects.create(is_group = True, family=family, admin = member, is_main_family_group_chat = True, name=f'{family.name} and Allied Families')
      mes = Mes.objects.create(chat = chat, type='system', message='Welcome to the family')
      chat.users.add(member)
      member.permissions = permissions
      member.is_accepted = True
      member.was_requested = False
      
      member.save(update_fields=['permissions', 'is_accepted', 'was_requested'])
    else:
      permissions = Permissions.objects.create()
      chat = Chat.objects.get(family = family, is_main_family_group_chat = True)
      chat.users.add(member)
      member.permissions = permissions
      member.status = 'request'
      member.was_requested = True
      member.save(update_fields=['permissions','was_requested','status'])

    email_link.used = True
    email_link.save(update_fields=['used'])
    
    picture = f.get('picture')
    if picture:
      try:
        member.picture = resize_image(picture)
        member.save()
      except Exception as e:
        print('There was an error with the photo you uploaded, ', e)
    
    if member.permissions.is_admin:
      email_link_2 = EmailLink.objects.create(email = member.email)
      set_up = request.build_absolute_uri(reverse('set-password', args= [member.link, email_link_2.token]))
      send_brevo_email(3, member.email, member.name, params={
        "user_name":member.name,
        "comapany_name":"Ran Inc",
        "member_id":member.member_id,
        "set_up":set_up
      })
      return Response({'type':'Alert', 'message': 'Admin request recieved'})
  
  send_brevo_email(4, member.email, member.name, params={
    "family_name":family.name,
    "user_name":member.name
  })
  
  return Response({'type':'Alert', 'message': 'Membership recieved'})

@api_view(['GET'])
def log_out(request):
  del request.session['member_id']
  return Response({'':''})

# for member in Member.objects.all():
#   member.set_member_password('pass')

@api_view(['POST'])
def admin_login(request):
  r = request.data
  
  admin_id = r.get('admin_id')
  password = r.get('password')
  
  admin = Member.objects.get(member_id = admin_id)
  if not check_password(password, admin.password):
    return Response({'type':'error', 'message':'Incorrect Credentials'})
  
  if not admin.permissions.can_use_admin_system:
    return Response({'type': 'error', 'message': 'You have no access to this page', 'status':False})
  request.session['admin_id'] = admin_id
  return Response({"":""})

@api_view(['POST'])
def create_family(request):
  r = request.data
  family_name = r.get('family-name')
  description = r.get('family-description')
  email = r.get('email')
  
  if family_name.strip() == '' or description.strip() == '' or email.strip() == '' or not '@' in email:
    return Response({'success': False, 'message':'Kindly fill in all required fields properly'}, status=status.HTTP_400_BAD_REQUEST)
  
  with transaction.atomic():
    try:
      family = Family.objects.create(name = family_name, description='description', link = uuid4())
      
      
      email_link = EmailLink.objects.create(email = email, type='admin-sign-up')
      
      
      set_up = request.build_absolute_uri(reverse('admin-sign-up',args= [family.link, email_link.token ]))
      
      send_brevo_email(1, email, family.name, params={
        "family_name":family.name,
        "set_up":set_up
      })
      
    except Exception as e:
      print('Error, could not create family, ', e)
      return Response({'success': False, 'message': f'Error, \n {str(e)}'}, status=status.HTTP_502_BAD_GATEWAY)
    
  return Response({'type':'Alert', 'message': 'You have successfully created a family. Kindly check your email for a link to set up your admin profile.'})

@api_view(['POST'])
def set_password(request, member_id):
  r = request.data
  member = Member.objects.filter(member_id = member_id).first()
  family = member.family
  perms = request.perms
  
  if not perms.can_activate_links:
    return Response({'type':'Error', 'message':'Haha, real funny'})
  if not member:
    return Response({'type':'Error', 'message':'Member not found'})
  
  
  email_link = EmailLink.objects.create(email = member.email, type='set-password', expires_at = timezone.now() + timedelta(minutes = 10))
  
  set_up_link = request.build_absolute_uri(reverse('set-password', args =[member.link, email_link.token]))
  
  send_brevo_email(3, member.email, member.name, params={
    "user_name":member.name,
    "company_name":"Ran Inc",
    "member_id":member.member_id,
    "set_up":set_up_link
  })
  return Response({'success':True, 'message':'Successfully created link', 'set_up_link':set_up_link}, status=status.HTTP_200_OK)