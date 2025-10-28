import requests
import base64

API_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
BASE_URL = "http://localhost:8001/api"

# Loop over the range of product IDs you want to delete
for cat in range(10, 300):
    url = f"{BASE_URL}/categories/{cat}"
    headers = {
        "Authorization": f"Basic {base64.b64encode(f'{API_KEY}:'.encode()).decode()}"
    }

    response = requests.delete(url, headers=headers)
    print(f"Deleting cat {cat}: {response.status_code}")