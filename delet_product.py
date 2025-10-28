import requests
import base64

API_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
BASE_URL = "http://localhost:8001/api"

# Loop over the range of product IDs you want to delete
for product_id in range(20, 50000):
    url = f"{BASE_URL}/products/{product_id}"
    headers = {
        "Authorization": f"Basic {base64.b64encode(f'{API_KEY}:'.encode()).decode()}"
    }

    response = requests.delete(url, headers=headers)
    print(f"Deleting product {product_id}: {response.status_code}")
