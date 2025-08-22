import os
import sys
import requests
from dotenv import load_dotenv

def check_env_vars():
    """Check required environment variables."""
    required_vars = [
        'GOOGLE_CLIENT_ID',
        'GOOGLE_CLIENT_SECRET',
        'JWT_SECRET',
        'REACT_APP_GOOGLE_CLIENT_ID'
    ]
    
    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    return missing

def check_services():
    """Check if services are responding."""
    services = {
        'Backend API': 'http://localhost:8000/health',
        'Frontend': 'http://localhost:3000',
    }
    
    results = {}
    for name, url in services.items():
        try:
            response = requests.get(url)
            results[name] = response.status_code == 200
        except requests.RequestException:
            results[name] = False
    
    return results

def main():
    print("Verifying Rhino setup...")
    print("\nChecking environment variables...")
    
    # Load .env file
    load_dotenv()
    
    # Check environment variables
    missing_vars = check_env_vars()
    if missing_vars:
        print("❌ Missing required environment variables:")
        for var in missing_vars:
            print(f"  - {var}")
    else:
        print("✅ All required environment variables are set")
    
    # Check Google OAuth configuration
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    react_client_id = os.getenv('REACT_APP_GOOGLE_CLIENT_ID')
    if client_id != react_client_id:
        print("❌ GOOGLE_CLIENT_ID and REACT_APP_GOOGLE_CLIENT_ID do not match")
    
    # Check services
    print("\nChecking services...")
    service_status = check_services()
    for service, is_running in service_status.items():
        status = "✅" if is_running else "❌"
        print(f"{status} {service}")
    
    # Print summary
    print("\nSetup verification complete!")
    if all([
        not missing_vars,
        client_id == react_client_id,
        all(service_status.values())
    ]):
        print("✅ All checks passed! Your setup looks good.")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        sys.exit(1)

if __name__ == '__main__':
    main()


