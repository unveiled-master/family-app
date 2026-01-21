from django.urls import reverse
from django.db import transaction
from django.db.models import Q

from rest_framework.decorators import api_view
from rest_framework.response import Response

from app_1.api.serializers import *
from app_1.models import *
from app_1.views import *
from app_1.utils import boolify

from login.brevo import send_brevo_email

import uuid




@api_view(['POST'])
def create_sub_tree(request):
  r = request.data
  member = request.member
  family = member.family
  if not family:
    return Response({"type":'Error', 'message':'No family found'})
  
  subtree = SubTree.objects.create(name = r.get('name'), description = r.get('desc'), family = family)
  
  return Response({"type":'Alert', 'message':'Sub Tree Successfully Created'})

@api_view(['GET'])
def get_members(request):
  members = request.family.members.all()
  s = MemberSerializer(members, many =True)
  return Response(s.data)

@api_view(['POST'])
def approve_requests(request):
  member = request.member
  family = member.family
  members = family.members.all()
  perms = request.perms
  
  if not perms.can_approve_member_requests:
    return Response({'type': 'Error', 'message':'You cannot point to this end point'})
  
  r = request.data
  approval = r.get('approve')
  
  if approval != 'APPROVE':
    return Response({"type":"Error", "message":"Type in 'APPROVE' "})
  
  raw_links = r.getlist('request-link')
  
  if not raw_links:
    return Response({'type': 'Error', 'message':'No request links found'})
  
  request_links = [link.strip() for link in raw_links if link.strip()!='']
      
  
  requests = members.filter(status='request',is_active=False,link__in=request_links)
  
  
  approved = []
  email_errs = []
  try:
    with transaction.atomic():
      for re in requests:
        email_link = EmailLink.objects.create(email = re.email, type='set-password')
        re.link = str(uuid.uuid4())
        re.save(update_fields=['link'])
        approved.append(re)
        
        
        set_up = request.build_absolute_uri(reverse('set-password', args=[re.link, email_link.token]))
        
        send_brevo_email(3, re.email, re.name, params={
          "user_name":re.name,
          "company_name":"Ran Inc",
          "member_id": re.member_id,
          "set_up":set_up
        })
  except Exception as e:
    return Response({'type':'Error', 'message':str(e)})
      
  serializers = MemberSerializer(approved, many=True)
    
  
  return Response({'type':'Alert', 'approved': serializers.data, 'message':'Successful approval', 'email-errors':email_errs})

@api_view(['POST'])
def get_members_without_subtrees(request):
  r = request.data
  member = request.member
  family =member.family
  perms = request.perms
  
  if not perms.can_append_members_to_subtrees:
    return Response({'success':False, 'message':'Haha Real Funny'})
  
  search = (r.get('search') or '').strip()
  
  items = family.members.filter(
        status='verified',
        subtree__isnull=True
    ).exclude(id=member.id)
  
  if search:
    terms = search.split()
    
    q = Q()
    for term in terms:
      q &= Q(name__icontains = term)
    items = items.filter(q)
  
  serializer = MemberSerializer(items[:15], many = True)
  return Response({'success':True , 'members':serializer.data})

@api_view(['POST'])
def add_members_to_subtree(request):
  perms = request.perms
  r = request.data
  subtree = SubTree.objects.get(id = r.get('subtree-id'))
  member_ids = r.getlist('member_id')
  if not perms.can_append_members_to_subtrees:
    return Response({'success':False, 'message':'Haha Real Funny'})
  for id in member_ids:
    member = Member.objects.get(member_id = id)
    member.set_subtree_id(subtree = subtree)
    
      
  return Response({'success':True, 'message':'Members successfully added'})

@api_view(['POST'])
def set_perms(request):
  r = request.data
  member = Member.objects.get(member_id = r.get('member_id'))
  perms = member.permissions
  admin_perms = request.perms
  
  if not admin_perms.can_edit_members:
    return Response({'success':False, 'message':'Haha real funny'})
  
  permission_fields = [
    'is_admin',
    'can_use_admin_system',
    'can_broadcast',

    'manages_members',
    'can_create_members',
    'can_view_membership_requests',
    'can_approve_member_requests',
    'can_edit_members',
    'can_delete_members',
    'can_set_permissions_for_members',
    'can_view_member_details',
    'can_manage_members',

    'manages_subtrees',
    'can_create_subtrees',
    'can_manage_subtrees',
    'can_edit_subtrees',
    'can_view_subtrees',

    'can_activate_links',
    'can_append_members_to_subtrees',
  ]

  # Update fields
  for field in permission_fields:
    setattr(perms,field,boolify(r.get(field)) or False)

  perms.save()
  return Response({'success':True, 'message':'Members successfully added'})

