
import requests
import json
import time
import html
from requests.auth import HTTPBasicAuth
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
from cat import categories as categories_to_create

# --- Configuration ---
WEBSERVICE_URL = "http://localhost:8001"
WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
HOME_CATEGORY_ID = 2  # PrestaShop's default "Home" category ID

def fetch_all_categories(webservice_url, webservice_key):
    """
    Récupérer toutes les catégories avec leurs IDs et noms.
    """
    auth = HTTPBasicAuth(webservice_key, '')
    url = f"{webservice_url}/api/categories?output_format=JSON&display=full"
    print("📡 Récupération des catégories existantes...")
    try:
        response = requests.get(url, auth=auth, timeout=30)
        if response.status_code == 200:
            data = response.json()
            categories = data.get('categories', [])
            name_to_id_map = {}
            for category in categories:
                category_id = category.get('id')
                name_data = category.get('name', [])
                category_name = "Nom non trouvé"
                if isinstance(name_data, list):
                    for lang in name_data:
                        if lang.get('id') == 1:
                            category_name = lang.get('value', 'Nom non trouvé')
                            break
                name_to_id_map[category_name] = category_id
            
            with open('name_to_id_map.json', 'w', encoding='utf-8') as f:
                json.dump(name_to_id_map, f, ensure_ascii=False, indent=2)

            print(f"✅ {len(name_to_id_map)} catégories existantes chargées et sauvegardées.")
            return name_to_id_map
        else:
            print(f"❌ Erreur lors de la récupération: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Erreur de connexion: {str(e)}")
        return None

def create_category(webservice_url, auth, headers, name, parent_id, delay=1):
    """
    Créer une catégorie.
    """
    try:
        link_rewrite = name.lower().replace(' ', '-').replace('&', 'and').replace('/', '-')
        
        prestashop = ET.Element('prestashop', {'xmlns:xlink': 'http://www.w3.org/1999/xlink'})
        category = ET.SubElement(prestashop, 'category')
        
        name_elem = ET.SubElement(category, 'name')
        lang1 = ET.SubElement(name_elem, 'language', {'id': '1'})
        lang1.text = name
        
        link_rewrite_elem = ET.SubElement(category, 'link_rewrite')
        lang1_link = ET.SubElement(link_rewrite_elem, 'language', {'id': '1'})
        lang1_link.text = link_rewrite
        
        ET.SubElement(category, 'active').text = '1'
        ET.SubElement(category, 'id_parent').text = str(parent_id)
        
        xml_payload = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(prestashop, encoding='unicode')
        
        response = requests.post(
            f"{webservice_url}/api/categories",
            data=xml_payload,
            headers=headers,
            auth=auth,
            timeout=30
        )
        
        time.sleep(delay)

        if response.status_code == 201:
            print(f"  ✅ Créé: {name}")
            root = ET.fromstring(response.content)
            new_id = root.find('.//id').text
            return new_id
        else:
            print(f"  ❌ Échec: {name} - {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"  ❌ Erreur lors de la création de '{name}': {str(e)}")
        return None

def create_categories_from_structure(webservice_url, webservice_key, structure):
    """
    Créer les catégories, sous-catégories et sous-sous-catégories.
    """
    name_to_id_map = fetch_all_categories(webservice_url, webservice_key)
    if name_to_id_map is None:
        print("❌ Abandon de la création en raison d'une erreur de fetch.")
        return

    auth = HTTPBasicAuth(webservice_key, '')
    headers = {'Content-Type': 'application/xml'}

    # --- Niveau 1: Catégories principales ---
    for main_cat_name, sub_cats in structure.items():
        print(f"\nProcessing Main Category: {main_cat_name}")
        main_cat_id = name_to_id_map.get(main_cat_name)
        if not main_cat_id:
            print(f"  - Création de la catégorie principale: {main_cat_name}")
            main_cat_id = create_category(webservice_url, auth, headers, main_cat_name, HOME_CATEGORY_ID)
            if main_cat_id:
                name_to_id_map[main_cat_name] = main_cat_id
            else:
                print(f"  ❌ Impossible de créer la catégorie principale {main_cat_name}. On passe à la suite.")
                continue
        else:
            print(f"  - Existe déjà: {main_cat_name} (ID: {main_cat_id})")

        # --- Niveau 2: Sous-catégories ---
        for sub_cat_name, sub_sub_cats in sub_cats.items():
            print(f"  Processing Sub-category: {sub_cat_name}")
            sub_cat_id = name_to_id_map.get(sub_cat_name)
            if not sub_cat_id:
                print(f"    - Création de la sous-catégorie: {sub_cat_name}")
                sub_cat_id = create_category(webservice_url, auth, headers, sub_cat_name, main_cat_id)
                if sub_cat_id:
                    name_to_id_map[sub_cat_name] = sub_cat_id
                else:
                    print(f"    ❌ Impossible de créer la sous-catégorie {sub_cat_name}. On passe à la suite.")
                    continue
            else:
                print(f"    - Existe déjà: {sub_cat_name} (ID: {sub_cat_id})")

            # --- Niveau 3: Sous-sous-catégories ---
            for sub_sub_cat_name in sub_sub_cats:
                print(f"    Processing Sub-sub-category: {sub_sub_cat_name}")
                sub_sub_cat_id = name_to_id_map.get(sub_sub_cat_name)
                if not sub_sub_cat_id:
                    print(f"      - Création de la sous-sous-catégorie: {sub_sub_cat_name}")
                    new_id = create_category(webservice_url, auth, headers, sub_sub_cat_name, sub_cat_id)
                    if new_id:
                        name_to_id_map[sub_sub_cat_name] = new_id
                else:
                    print(f"      - Existe déjà: {sub_sub_cat_name} (ID: {sub_sub_cat_id})")


if __name__ == "__main__":
    print("🚀 Démarrage de la création des catégories...")
    create_categories_from_structure(WEBSERVICE_URL, WEBSERVICE_KEY, categories_to_create)
    print("\n🎉 Opération terminée!")

    
