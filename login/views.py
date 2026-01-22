from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password
from app_1.models import Member
from django.http import HttpResponse
from .utils import render_page
from django.contrib.auth.models import User
def login(request):
  
  User.objects.create_superuser("admin", "admin@email.com", "password")
  
  if request.method == 'POST':
    r = request.POST
    id = r.get('id')
    password = r.get('password')
    alerts = [] 
    
    member = Member.objects.filter(member_id = id).first()
    
    if not member or not member.is_active or not check_password(password, member.password):
      print('Pass word not correct')
      alert = {'message': 'Password or Member Id is not correct, input correct credentials'}
      return render(request, 'login.html', {'alert':alert})
    
    
    member.login(request)
    return redirect('dashboard')
  return render(request, 'login.html')

def test_auth(request):
  if request.member:
    return HttpResponse(f"Logged in as: {request.member.name}")
  return HttpResponse("Not logged in")

def create_family(request):
  return render_page(request, 'create_family.html')