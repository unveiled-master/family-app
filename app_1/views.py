from django.shortcuts import render, redirect
from django.http import HttpResponse

from .models import *

from login.decorators import login_required
from login.utils import render_page, log_user_in
# Create your views here.

import datetime

def sign_up(request, link, token):
  if not token:
    return HttpResponse('Token not found, contact Tech Support ')
  family = Family.objects.filter(link = link).first()
  email_link = EmailLink.objects.get(token = token)

  active, reason = email_link.is_active()
  if not active:
    if reason == 'used':
      return render(request, 'utils/email_link_used.html')
    if reason == 'expired':
      return render(request, 'utils/email_link_expired.html')


  if not family:
    return HttpResponse('Family not Found, request another email')
  context = {'token':email_link.token}
  return render(request, 'sign-up.html', context)

def admin_sign_up(request, link, token):
  if not token:
    return HttpResponse('Token not found, contact Tech Support ')
  family = Family.objects.filter(link = link).first()
  email_link = EmailLink.objects.get(token = token)

  if not email_link:
    return HttpResponse('A link was not created for this sign up')

  if email_link.used:
    return render(request, 'utils/email_link_used.html')

  if email_link.is_expired():
    return render(request, 'utils/email_link_expired.html')
  if not family:
    return HttpResponse('401 Access blocked')

  context = {'token':email_link.token}
  return render(request, 'sign-up.html', context)

@login_required
def home(request):
  family = Family.objects.get(id = 1)
  members = family.members.all()
  user = request.member
  context = {'members':members, 'user':user}
  return render_page(request, 'home.html', context)

def set_password(request,link, token):
  if not token:
    return HttpResponse('Token not found, contact Tech Support ')
  
  member = Member.objects.filter(link = link).first()
  if not member:
    return HttpResponse('User not found')
  
  member.is_active = True
  member.save(update_fields=['is_active'])
  email_link = EmailLink.objects.filter(token = token).first()
  if not email_link:
    return HttpResponse('Email link not found')

  if email_link.used:
    return render(request, 'utils/email_link_used.html')

  # if email_link.is_expired():
  #   return render(request, 'utils/email_link_expired.html')

  if request.method == 'POST':
    if email_link.used:
      return render(request, 'utils/email_link_used.html')
    # if email_link.is_expired():
    #   return render(request, 'utils/email_link_expired.html')

    r = request.POST
    pass_1 = r.get('pass-1')
    pass_2 = r.get('pass-2')
    if not pass_1 or not pass_2:
      return render(request, "set-password.html", {'res':{'success': False, 'message': 'Passwords field(s) empty'}})
    if pass_1 != pass_2:
      return render(request, "set-password.html", {'res':{'success': False, 'message': 'Passwords do not match'}})
    member.set_member_password(pass_1)
    email_link.used = True
    email_link.save(update_fields = ['used'])
    
    member.is_active = True
    member.status = 'verified'
    member.save(update_fields = ['is_active', 'status'])
    log_user_in(request, member)

    return redirect('dashboard')
  return render_page(request, 'set-password.html')

def check_email(request):
  return render(request, 'check_your_email.html')

