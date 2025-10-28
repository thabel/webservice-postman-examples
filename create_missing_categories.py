import requests
import json
import time
import html
from requests.auth import HTTPBasicAuth
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import requests
import time


def load_mappings():
    """
    Charger les mappings depuis les fichiers JSON
    """
    try:
        with open('categories_map.json', 'r', encoding='utf-8') as f:
            category_map = json.load(f)
        with open('name_to_id_map.json', 'r', encoding='utf-8') as f:
            name_to_id_map = json.load(f)
        return category_map, name_to_id_map
    except FileNotFoundError:
        print("❌ Fichiers de mapping non trouvés. Exécutez d'abord fetch_categories.py")
        return None, None

def category_exists(name_to_id_map, category_name):
    """
    Vérifier si une catégorie existe déjà
    """
    return category_name in name_to_id_map

def get_category_id(name_to_id_map, category_name):
    """
    Récupérer l'ID d'une catégorie par son nom
    """
    return name_to_id_map.get(category_name)

def escape_xml(text):
    """
    Échapper les caractères spéciaux XML
    """
    if not text:
        return text
    return html.escape(str(text))

def escape_xml(text):
    """Échapper les caractères spéciaux XML"""
    if text is None:
        return ""
    return escape(str(text))



def create_category(webservice_url, auth, headers, name, description, parent_id, delay=1):
    """
    Fonction utilitaire pour créer une catégorie - VERSION CORRIGÉE
    """
    try:
        # Nettoyer les noms pour link_rewrite
        link_rewrite = name.lower().replace(' ', '-').replace('&', 'and').replace('/', '-')
        
        # Création du XML avec ElementTree
        prestashop = ET.Element('prestashop')
        prestashop.set('xmlns:xlink', 'http://www.w3.org/1999/xlink')
        
        category = ET.SubElement(prestashop, 'category')
        
        # Nom - SANS CDATA
        name_elem = ET.SubElement(category, 'name')
        
        lang1 = ET.SubElement(name_elem, 'language')
        lang1.set('id', '1')
        lang1.text = name  # Direct text, no CDATA
        
        lang2 = ET.SubElement(name_elem, 'language')
        lang2.set('id', '2')
        lang2.text = name  # Direct text, no CDATA
        
        # Link rewrite - SANS CDATA
        link_rewrite_elem = ET.SubElement(category, 'link_rewrite')
        
        lang1_link = ET.SubElement(link_rewrite_elem, 'language')
        lang1_link.set('id', '1')
        lang1_link.text = link_rewrite
        
        lang2_link = ET.SubElement(link_rewrite_elem, 'language')
        lang2_link.set('id', '2')
        lang2_link.text = link_rewrite
        
        # Description - pour les deux langues
        description_elem = ET.SubElement(category, 'description')
        
        lang1_desc = ET.SubElement(description_elem, 'language')
        lang1_desc.set('id', '1')
        lang1_desc.text = description if description else ""
        
        lang2_desc = ET.SubElement(description_elem, 'language')
        lang2_desc.set('id', '2')
        lang2_desc.text = description if description else ""
        
        # Active
        active_elem = ET.SubElement(category, 'active')
        active_elem.text = '1'
        
        # Parent ID
        id_parent_elem = ET.SubElement(category, 'id_parent')
        id_parent_elem.text = str(parent_id)
        
        # Convertir en XML
        xml_payload = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(prestashop, encoding='unicode')
        
        # Debug: Afficher le XML complet
        print(f"   XML envoyé:\n{xml_payload}")
        
        response = requests.post(
            f"{webservice_url}/api/categories",
            data=xml_payload,
            headers=headers,
            auth=auth,
            timeout=30
        )
        
        if response.status_code == 201:
            print(f"✅ Créé: {name}")
            
            # Essayer de récupérer l'ID de la réponse
            try:
                # La réponse Prestashop est généralement en XML
                root = ET.fromstring(response.content)
                id_elem = root.find('.//id')
                if id_elem is not None:
                    category_id = id_elem.text
                    print(f"   ID de la catégorie: {category_id}")
                    return category_id
            except Exception as parse_error:
                print(f"   Note: Impossible de parser l'ID - {parse_error}")
            
            return "created_but_id_unknown"
            
        else:
            print(f"❌ Échec: {name} - {response.status_code}")
            print(f"   Erreur: {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Erreur: {name} - {str(e)}")
        return None
    
    finally:
        time.sleep(delay)
def create_missing_categories_fixed(webservice_url, webservice_key, delay=1):
    """
    Créer uniquement les catégories manquantes - VERSION CORRIGÉE
    """
    # Charger les mappings
    category_map, name_to_id_map = load_mappings()
    if not category_map or not name_to_id_map:
        return
    
    auth = HTTPBasicAuth(webservice_key, '')
    headers = {
        'Content-Type': 'application/xml',
        'Output-Format': 'JSON'
    }
    
    # STRUCTURE SIMPLIFIÉE POUR TEST
    simple_structure = {
        "Imprimante & Scanner": {
            "parent_id": get_category_id(name_to_id_map, "Imprimante & Scanner"),
            "subcategories": [
                {
                    "name": "Imprimante à réservoirs rechargeables",
                    "description": "Imprimantes avec réservoirs d'encre rechargeables"
                },
                {
                    "name": "Multifonction Jet d'encre", 
                    "description": "Imprimantes multifonctions jet d'encre"
                },
                {
                    "name": "Imprimante Laser Couleur",
                    "description": "Imprimantes laser couleur"
                }
            ]
        },
        "Ordinateurs": {
            "parent_id": get_category_id(name_to_id_map, "Ordinateur"),
            "subcategories": [
                {
                    "name": "PC portable",
                    "description": "Ordinateurs portables pour gaming"
                }
            ]
        },
        "Périphérique": {
            "parent_id": get_category_id(name_to_id_map, "Périphérique"),
            "subcategories": [
                {
                    "name": "Clavier avec fil",
                    "description": "Claviers filaires"
                },
                {
                    "name": "Clavier sans fil", 
                    "description": "Claviers sans fil"
                }
            ]
        }
    }
    
    created_categories = []
    skipped_categories = []
    failed_categories = []
    
    print("🚀 DÉMARRAGE DE LA CRÉATION DES CATÉGORIES MANQUANTES (VERSION CORRIGÉE)")
    print("=" * 70)
    
    # Créer les catégories manquantes
    for main_cat_name, main_cat_data in simple_structure.items():
        if not main_cat_data["parent_id"]:
            print(f"❌ Catégorie principale '{main_cat_name}' non trouvée")
            
            continue
            
        print(f"\n🎯 TRAITEMENT DE: {main_cat_name} (ID: {main_cat_data['parent_id']})")
        print("-" * 50)
        
        for subcat in main_cat_data["subcategories"]:
            category_name = subcat["name"]
            category_desc = subcat["description"]
            
            # Vérifier si la catégorie existe déjà
            if category_exists(name_to_id_map, category_name):
                category_id = get_category_id(name_to_id_map, category_name)
                print(f"⏩ Existe déjà: {category_name} (ID: {category_id})")
                skipped_categories.append(f"{main_cat_name} > {category_name}")
            else:
                # Créer la catégorie
                print(f"📝 Création: {category_name}")
                new_category_id = create_category(webservice_url, auth, headers, 
                                               category_name, category_desc, 
                                               main_cat_data["parent_id"], delay)
                
                if new_category_id:
                    created_categories.append(f"{main_cat_name} > {category_name}")
                    # Mettre à jour le mapping
                    if new_category_id != "created_but_id_unknown":
                        name_to_id_map[category_name] = new_category_id
                else:
                    failed_categories.append(f"{main_cat_name} > {category_name}")
    
    # Résumé final
    print(f"\n{'='*70}")
    print("📊 RÉSUMUM FINAL")
    print(f"{'='*70}")
    print(f"✅ Créées: {len(created_categories)}")
    print(f"⏩ Déjà existantes: {len(skipped_categories)}")
    print(f"❌ Échecs: {len(failed_categories)}")
    
    if created_categories:
        print(f"\n📋 Nouvelles catégories créées:")
        for cat in created_categories:
            print(f"   ✓ {cat}")
    
    if failed_categories:
        print(f"\n❌ Catégories en échec:")
        for cat in failed_categories:
            print(f"   ✗ {cat}")
    
    return {
        'created': created_categories,
        'skipped': skipped_categories,
        'failed': failed_categories
    }

# Test de création d'une seule catégorie pour debug
def test_single_category(webservice_url, webservice_key):
    """
    Tester la création d'une seule catégorie simple
    """
    auth = HTTPBasicAuth(webservice_key, '')
    headers = {
        'Content-Type': 'application/xml',
        'Output-Format': 'JSON'
    }
    
    # Catégorie très simple pour test
    test_category = {
        "name": "I",
        "description": "Tous types d'ordinateurs",
        "parent_id": 2  # Home
    }
    
    print("🧪 TEST DE CRÉATION D'UNE CATÉGORIE SIMPLE")
    print("=" * 50)
    
    result = create_category(webservice_url, auth, headers, 
                           test_category["name"], test_category["description"], 
                           test_category["parent_id"], 1)
    
    if result:
        print(f"✅ TEST RÉUSSI: Catégorie créée")
    else:
        print(f"❌ TEST ÉCHOUÉ")

# Exécution
if __name__ == "__main__":
    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
    
    print("🔧 DÉBOGAGE DU PROBLÈME XML...")
    
    # D'abord tester avec une catégorie très simple
    test_single_category(WEBSERVICE_URL, WEBSERVICE_KEY)
    
    print(f"\n{'='*70}")
    exit(0)
    # Ensuite essayer la création des catégories manquantes
    result = create_missing_categories_fixed(WEBSERVICE_URL, WEBSERVICE_KEY, delay=1)