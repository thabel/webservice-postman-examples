import requests
import json
from requests.auth import HTTPBasicAuth

def fetch_all_categories(webservice_url, webservice_key):
    """
    Récupérer toutes les catégories avec leurs IDs et noms - VERSION AMÉLIORÉE
    """
    auth = HTTPBasicAuth(webservice_key, '')
    
    url = f"{webservice_url}/api/categories?output_format=JSON&display=full"
    
    try:
        response = requests.get(url, auth=auth, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            categories = data.get('categories', [])
            
            print("📋 CATÉGORIES EXISTANTES AVEC LEURS IDs")
            print("=" * 60)
            
            category_map = {}
            name_to_id_map = {}  # Nouveau: mapping nom -> ID
            print("categories", categories)
            for category in categories:
                category_id = category.get('id')
                parent_id = category.get('id_parent')
                
                # Extraire le nom (format PrestaShop avec multiples langues)
                name_data = category.get('name')
                category_name = "Nom non trouvé"
                pass
                if isinstance(name_data, list):
                    # Format: [{"id": 1, "value": "Nom"}, {"id": 2, "value": "Nom"}]
                    for lang in name_data:
                        if lang.get('id') == 1:  # Français
                            category_name = lang.get('value', 'Nom non trouvé')
                            break
                elif isinstance(name_data, str):
                    category_name = name_data
                elif isinstance(name_data, dict):
                    # Autre format possible
                    category_name = str(name_data)
                elif not name_data:
                    category_name = "Nom non trouvé"
                category_map[category_id] = {
                    'name': category_name.lower().strip(),
                    'parent_id': parent_id
                }
                
                # Ajouter au mapping nom -> ID
                name_to_id_map[category_name] = category_id
                
                print(f"ID: {category_id:3} | Parent: {parent_id:3} | Nom: {category_name}")
            
            # Sauvegarder dans des fichiers JSON pour le script suivant
            with open('categories_map.json', 'w', encoding='utf-8') as f:
                json.dump(category_map, f, ensure_ascii=False, indent=2)
            
            with open('name_to_id_map.json', 'w', encoding='utf-8') as f:
                json.dump(name_to_id_map, f, ensure_ascii=False, indent=2)
            
            print(f"\n💾 Carte des catégories sauvegardée dans 'categories_map.json'")
            print(f"💾 Mapping nom->ID sauvegardé dans 'name_to_id_map.json'")
            
            return category_map, name_to_id_map
            
        else:
            print(f"❌ Erreur: {response.status_code} - {response.text}")
            return None, None
            
    except Exception as e:
        print(f"❌ Erreur lors de la récupération: {str(e)}")
        return None, None

# Exécution
if __name__ == "__main__":
    WEBSERVICE_URL = "https://laboiteatech.ma/"
    WEBSERVICE_KEY = "CLEWEBSERVICE123ADMIN&LAB&MA&TH!"
    
    category_map, name_to_id_map = fetch_all_categories(WEBSERVICE_URL, WEBSERVICE_KEY)
    
    if category_map:
        print(f"\n🔍 STATISTIQUES:")
        print(f"Total catégories: {len(category_map)}")
        print(f"Mapping nom->ID: {len(name_to_id_map)} entrées")