#!/usr/bin/env python3
import json
import requests
from lxml import etree
import os

WEBSERVICE_URL = "http://localhost:8001/api"
WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
LANG_ID = 2
BRANDS_FILE = "brands.json"

def create_manufacturer(brand):
    name = brand.get("name")
    description = brand.get("description", "")
    logo_url = brand.get("logo", "")

    if not name:
        print("[!] Skipping brand with empty name")
        return

    # Build XML with proper PrestaShop structure
    prestashop = etree.Element(
        "prestashop", 
        xmlns_xlink="http://www.w3.org/1999/xlink"
    )
    
    manufacturer = etree.SubElement(prestashop, "manufacturer")
    
    # Name (required)
    name_el = etree.SubElement(manufacturer, "name")
    name_el.text = name

    # Description (optional)
    if description:
        desc_el = etree.SubElement(manufacturer, "description")
        lang = etree.SubElement(desc_el, "language", id=str(LANG_ID))
        lang.text = description

    # Active (default to 1)
    active_el = etree.SubElement(manufacturer, "active")
    active_el.text = "1"

    # Convert to XML string
    xml_data = etree.tostring(
        etree.ElementTree(prestashop),
        pretty_print=True,
        xml_declaration=True,
        encoding="UTF-8"
    )

    print(f"XML being sent for {name}:")
    print(xml_data.decode('utf-8'))
    
    # POST request
    r = requests.post(
        f"{WEBSERVICE_URL}/manufacturers",
        auth=(WEBSERVICE_KEY, ''),
        headers={"Content-Type": "application/xml"},
        data=xml_data
    )

    if r.status_code == 201:
        print(f"[+] Manufacturer created: {name}")
        
        # Upload logo if provided
        if logo_url:
            try:
                # Extract manufacturer ID from response
                response_root = etree.fromstring(r.content)
                manu_id = response_root.find("manufacturer/id").text
                print(f"[*] Manufacturer ID: {manu_id}")
                
                # Download the logo image
                print(f"[*] Downloading logo from: {logo_url}")
                logo_response = requests.get(logo_url, timeout=30)
                logo_response.raise_for_status()
                
                # Get file extension from URL
                file_extension = os.path.splitext(logo_url)[1] or '.jpg'
                filename = f"logo{file_extension}"
                
                print(f"[*] Uploading logo for manufacturer ID: {manu_id}")
                
                # Upload logo - try different approaches
                headers = {
                    'Authorization': f'Basic {WEBSERVICE_KEY}:',
                    'Output-format': 'JSON'
                }
                
                # Try multipart form data upload
                files = {
                    'image': (filename, logo_response.content, 'image/jpeg')
                }
                
                logo_resp = requests.post(
                    f"{WEBSERVICE_URL}/images/manufacturers/{manu_id}",
                    auth=(WEBSERVICE_KEY, ''),
                    files=files,
                    headers=headers,
                    timeout=30
                )
                
                print(f"[*] Logo upload status: {logo_resp.status_code}")
                
                if logo_resp.status_code in [200, 201]:
                    print(f"[+] Logo uploaded successfully for {name}")
                else:
                    print(f"[!] Failed to upload logo for {name}")
                    print(f"Response: {logo_resp.text}")
                    
                    # Alternative approach - try PUT method
                    print("[*] Trying alternative upload method...")
                    alt_resp = requests.put(
                        f"{WEBSERVICE_URL}/images/manufacturers/{manu_id}",
                        auth=(WEBSERVICE_KEY, ''),
                        files=files,
                        headers=headers,
                        timeout=30
                    )
                    print(f"[*] Alternative method status: {alt_resp.status_code}")
                    if alt_resp.status_code in [200, 201]:
                        print(f"[+] Logo uploaded via alternative method for {name}")
                    else:
                        print(f"[!] Alternative method also failed: {alt_resp.text}")
                        
            except Exception as e:
                print(f"[!] Error processing logo for {name}: {e}")
                
    else:
        print(f"[!] Failed to create manufacturer: {name}")
        print(f"Status code: {r.status_code}")
        print(r.text)

def main():
    try:
        with open(BRANDS_FILE, "r", encoding="utf-8") as f:
            brands_data = json.load(f)

        for brand in brands_data.get("brands", []):
            create_manufacturer(brand)
    except FileNotFoundError:
        print(f"[!] File {BRANDS_FILE} not found")
    except json.JSONDecodeError:
        print(f"[!] Invalid JSON in {BRANDS_FILE}")
    except Exception as e:
        print(f"[!] Unexpected error: {e}")

if __name__ == "__main__":
    main()