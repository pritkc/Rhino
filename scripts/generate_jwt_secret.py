import secrets
import base64

# Generate a secure random secret
secret = secrets.token_bytes(32)
secret_b64 = base64.b64encode(secret).decode('utf-8')

print("Generated JWT Secret:")
print(secret_b64)
