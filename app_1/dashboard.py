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
        link = str(uuid.uuid4()),
        is_accepted = True
      )
      
      # set_up_link = request.build_absolute_uri(reverse("set_password", args=[member.link]))
      
      # send_brevo_email(3, member.email, member.name, params={
      #   "user_name":member.name,
      #   "company_name": 'Ran Inc',
      #   "member_id":member.member_id,
      #   "set_up": set_up_link
      # })
    return render_page(request, 'dashboard/create_member.html', {'res':{'success':True, 'message':'Member successsfully created'}})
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

# SECTION USED TO SET RELATIONSHIPS AND INVERSE RALATIONSHIPS
RELATIONSHIP_MAP = {
  'GrandParent':'GrandChild',
  'GrandChild': 'GrandParent',
  
  'Parent':'Child',
  'Child': 'Parent',
  
  'Step-Parent': 'Step-Child',
  'Step-Child': 'Step-Parent',
  
  'Aunt': 'nephew/niece',
  'Uncle': 'nephew/niece',
  
  'Nephew': 'aunt/uncle',
  'Niece': 'aunt/uncle',
  
  'Spouse':'Spouse',
  'Cousin': 'Cousin',
  'Sibling': 'Sibling',
}

GENDER_RULES = {
    'Aunt': 'female',
    'Niece': 'female',
    'Uncle': 'male',
    'Nephew': 'male',
}

def resolve_inverse_relationship(name, member_gender, fam_gender):
  inverse = RELATIONSHIP_MAP.get(name)

  if inverse == 'aunt/uncle':
    return 'Uncle' if member_gender == 'male' else 'Aunt'

  if inverse == 'nephew/niece':
    return 'Nephew' if fam_gender == 'male' else 'Niece'

  return inverse

  
@login_required
def set_relationships(request):
  member = request.member
  family = request.family
  members = family.members.all().exclude(member_id = member.member_id)
  perms = request.perms
  
  if request.method != 'POST':
    return render_page(request, 'dashboard/set_relationships.html', {'members': members})
  
  if not perms.can_set_relationships:
    return render(request, 'error_pages/401.html')

  r = request.POST
  names = r.getlist('name')
  persons = r.getlist('person')
  
  if not names or not persons:
    return render_page(request, '...', {
      'res': {'success': False, 'message': 'No relationships provided'}
    })

  if len(names) != len(persons):
    return render_page(request, '...', {
      'res': {'success': False, 'message': 'Invalid form data'}
    })

  if len(names) > 100:
    return render_page(request, '...', {
      'res': {'success': False, 'message': 'Too many relationships at once'}
    })
  
  family_members = { #Creates a key value pair(member_id:member) for family members you want to set relationships with.
      str(m.member_id): m
      for m in Member.objects.filter(family=family, member_id__in = persons)
    }
    
  relationships_to_create = []
  
  existing_relationships = set( #Checks for existing relationships between users and stores them as a tuple(member_id, name)
    Relationship.objects.filter(
        family=family,
        user=member
    ).values_list('family_member_id', 'name')
  )
  
  skipped_duplicates = []
  
  with transaction.atomic():
    for name, person in zip(names, persons):
      if person == member.member_id:
        print('Member added him/herself as a relationship')
        continue
      
      fam = family_members.get(person)
      
      if not fam:
        message = 'Family member not found'
        return render_page(request, 'dashboard/set_relationships.html', {'res':{'success':False, 'message': message}, 'members':members})
      
      if (person, name) in existing_relationships:
        print('Existing relationships', {er for er in existing_relationships})
        skipped_duplicates.append({
            'relationship': name,
            'member': fam.name,
            'member_id': person
          }
        )
        continue
      
      required_gender = GENDER_RULES.get(name)
      #Validate Uncs and Aunts as Male and Female respectively
      if required_gender and fam.gender.lower() != required_gender:
        message = f"Your {name} cannot be a {fam.gender}"
        print('Gender mismatch for aunt/uncle, neohew/niece')
        return render_page(request, 'dashboard/set_relationships.html', {'res':{'success':False, 'message': message}, 'members':members})
      
      inverse = resolve_inverse_relationship(name, member.gender.lower(), fam.gender.lower())
      
      if not inverse:
        print(f'An inverse does not exist for {name}')
        return render_page(request, 'dashboard/set_relationships.html', {'res': {'success': False, 'message': 'Invalid relationship'},'members': members})
      
      relationships_to_create.extend([
        Relationship(
          name=name,
          user=member,
          family=family,
          family_member=fam
        ),
        Relationship(
          name=inverse,
          user=fam,
          family=family,
          family_member=member
        )
      ])
      
    Relationship.objects.bulk_create(relationships_to_create, batch_size=500)
    created_count = len(relationships_to_create) // 2
    if created_count == 0 and skipped_duplicates:
      message = f'0 Relationships created with {len(skipped_duplicates)} skipped duplicates'
      success = False
    elif created_count == 0:
      message = 'Could not create relationships'
      success = False
    elif created_count>0 and skipped_duplicates:
      message = f"Successfully created {created_count} relationship{'s' if created_count>1 else ''} with {len(skipped_duplicates)} skipped duplicate{'s' if len(skipped_duplicates)>1 else ''}"
      success = True
    elif created_count > 0:
      message = f"Successfully created {created_count} relationship{'s' if created_count>1 else ''}"
      success = True
    
    else:
      message = 'No relationships created'
      
  context = {'res':{'success':success, 'message': message, 'skipped_duplicates':skipped_duplicates}, 'members':members}
  
  return render_page(request, 'dashboard/set_relationships.html', context)

def my_relationships(request):
  context = {}
  return render_page(request, 'dashboard/my_relationships.html', context)

@login_required
def membership_requests(request):
  member = request.member
  family = request.family
  perms = request.perms 
  
  if not perms.can_view_membership_requests:
    return HttpResponse('You are not allowed access to this page')
  members = family.members.all()
  total_requests = members.filter(was_requested = True)
  approved = total_requests.filter(is_accepted = True, was_requested=True) 
  rejected = total_requests.filter(is_rejected = False)
  
  pending = total_requests.filter(is_accepted = False, is_rejected = False) 
   
  
  #requests = family.members.filter(is_active = False, status = 'request',)
  context = {'approved': approved,'rejected': rejected,'pending': pending, 'total_requests':total_requests}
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

@login_required
def manage_relationships(request):
  member = request.member
  family = request.family
  
  relationships = Relationship.objects.filter(family = family)
  context = {'relationships': relationships}
  return render_page(request, 'dashboard/manage_relationships.html', context)
