from .models import *
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.urls import reverse 
from django.db import transaction

from login.decorators import login_required, admin_login_required
from login.utils import render_page
from login.brevo import send_brevo_email

from app_1.utils import boolify

import uuid

@login_required
def affiliate(request):
  family = request.family
  member = request.member
  members = family.members.all()
  verified = members.filter(status = 'verified')
  
  member_requests = members.filter(was_requested = True)
  rejected = member_requests.filter(is_rejected = True)
  accepted = member_requests.filter(is_accepted = True)
  pending = member_requests.filter(is_accepted = False, is_rejected = False)
  
  subtrees = family.subtrees.all()
  active = members.filter(is_active = True)
  
  comp = Member.objects.filter(first_login=False).count()
  ncomp = Member.objects.filter(first_login=True).count()
  
  context = {'verified':verified, 'subtrees': subtrees, 'active':active, 'comp':comp, 'ncomp':ncomp, 'member_requests':member_requests, 'rejected':rejected, 'accepted':accepted, 'pending':pending}
  return render_page(request, 'dashboard/affiliate.html', context)
  
@login_required
def create_sub_tree(request):
  return render_page(request, 'dashboard/create_sub_tree.html')

@login_required
def list_sub_trees(request):
  member = request.member
  family = request.family
  subtrees = family.subtrees.all()
  
  context = {'subtrees': subtrees}
  return render_page(request, 'dashboard/list_sub_trees.html', context)

@login_required
def manage_sub_trees(request):
  member = request.member
  family = request.family
  subtrees = family.subtrees.all()
  
  context = {'subtrees': subtrees}
  return render_page(request, 'dashboard/manage_sub_trees.html', context)

@login_required
def create_member(request):
  family = request.family

  if request.method == "POST":
    r = request.POST
    f = request.FILES
    with transaction.atomic():
      member = Member.objects.create(
        family=family,
        first_name=r.get("first_name", "").strip(),
        last_name=r.get("last_name", "").strip(),
        other_names=r.get("other_names", "").strip(),
        gender=r.get("gender"),
        date_of_birth=r.get("date_of_birth"),
        address=r.get("address"),
        phone_number=r.get("phone_number"),
        email=r.get("email"),
        education=r.get("education"),
        occupation=r.get("occupation"),
        marital_status=r.get("marital_status"),
        picture=f.get("picture"),
      )
      
      member.link = uuid.uuid4()
      member.is_accepted = True
      member.save(update_fields = ['link', 'is_accepted'])
      
      perm = r.get('can_use_admin_system')
      if perm:
        member.permissions = Permissions.objects.create(can_use_admin_system = boolify())
        member.save()
      
      set_up_link = request.build_absolute_uri(reverse("set_password", args=[member.link]))
      
      send_brevo_email(3, member.email, member.name, params={
        "user_name":member.name,
        "company_name": 'Ran Inc',
        "member_id":member.member_id,
        "set_up": set_up_link
      })

      member.save()
    return redirect('create_member')
  return render_page(request, 'dashboard/create_member.html')

@login_required
def list_members(request):
  family = request.family
  members = family.members.all()
  c = {'members':members}
  return render_page(request, 'dashboard/list_members.html', c)

@login_required
def manage_members(request):
  family = request.family
  members = family.members.all()

  context = {
    "members": members
  }
  return render_page(request, 'dashboard/manage_members.html', context)

def login(request):
  return render_page(request, 'dashboard/login.html')

@login_required
def member_detail(request, member_id):
  member = Member.objects.filter(member_id = member_id).first()
  context = {"member": member}
  return render_page(request, "dashboard/member_details.html", context)

@login_required
def set_relationships(request):
  member = request.member
  family = request.family
  members = family.members.all()
  if request.method == 'POST':
    r = request.POST
    names = r.getlist('name')[1:]
    persons = r.getlist('person')[1:]
    
    for name, person in zip(names, persons):
      fam = Member.objects.get(family = family, member_id = person.split('_')[1])
      relationship = Relationship.objects.create(family = family, name = name, description = name, user = member, family_member = fam)
  context = {'members':members}
  return render_page(request, 'dashboard/set_relationships.html', context)

@login_required
def membership_requests(request):
  member = request.member
  family = request.family
  perms = request.perms 
  
  if not perms.can_view_membership_requests:
    return HttpResponse('You are not allowed access to this page')
  members = family.members.all()
  total_requests = members.filter(was_requested = True)
  approved = total_requests.filter(is_accepted = True) 
  rejected = total_requests.filter(is_rejected = False)
  pending = total_requests.filter(is_accepted = False, is_rejected = False) 
   
  
  requests = family.members.filter(is_active = False, status = 'request',)
  context = {'requests': requests,'approved': approved,'rejected': rejected,'pending': pending, 'total_requests':total_requests}
  return render_page(request, 'dashboard/membership_requests.html', context)

@login_required
def broadcast_signup(request):
  #This view is used to broadcast sign-up links so member requests can be sent to the admin 
  member = request.member #Should be an admin
  family = request.family
  messages = []
  can_broadcast = member.permissions.can_broadcast
  
  if can_broadcast == False:
    return HttpResponse('You are not allowed to access this page')
  
  if not family.link:
    family.link = uuid.uuid4()
    family.save(update_fields=["link"])
  
  if request.method == 'POST':
    r = request.POST
    emails = r.getlist('email')
    sent = 0
    failed = 0
    
    if not emails:
      message = {'type':'Error', 'message':'No emails found'}
      messages.append(message)
      return redirect("broadcast_signup")
    
    
    for email in set(emails):
      try:
        email_link = EmailLink.objects.create(email = email, type='sign-up')
        set_up = request.build_absolute_uri(reverse("sign_up", args=[family.link, email_link.token]))
        send_brevo_email(2, to_email=email, to_name=email, params={
          "family_name": family.name,
          "set_up":set_up,
          "company_name":"Ran Inc"
        })
        sent += 1
      except Exception as e:
        print(f'Error, email {email} failed', e)
        failed += 1
    return redirect('broadcast_signup')
  
  context = {'messages':messages}
  return render_page(request, 'dashboard/broadcast_signup.html',context)
