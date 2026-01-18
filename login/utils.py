from django.shortcuts import render

def render_page(request, temp, context = None,):
  context_1 = {
    'member': request.member,
    'family': request.family,
    'perms': request.perms
  }
  if context:
    context_1.update(context)
    
  return render(request, temp, context_1)
