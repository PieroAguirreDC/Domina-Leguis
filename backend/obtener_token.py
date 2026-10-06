import sys
from supabase import create_client
from app.config import settings

cliente = create_client(settings.supabase_url, settings.supabase_publishable_key)
sesion = cliente.auth.sign_in_with_password({"email": sys.argv[1], "password": sys.argv[2]})
print(sesion.session.access_token)