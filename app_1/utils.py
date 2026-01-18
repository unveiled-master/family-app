
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

def boolify(i):
  if not i:
    return False
  if i.lower() == 'on':
    return True
  return False

def send_email(subject, email, context, email_temp):
  from_email = "yourcompany@gmail.com"
  to_email = [email]


  html_content = render_to_string(email_temp, context)
  text_content = strip_tags(html_content)  # fallback for non-HTML email clients

  email = EmailMultiAlternatives(subject, text_content, from_email, to_email)
  email.attach_alternative(html_content, "text/html")
  email.send()
  return True