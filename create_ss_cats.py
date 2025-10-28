import requests
import time
import json
from requests.auth import HTTPBasicAuth

def create_subcategories(webservice_url, webservice_key, delay=1):
    """
    Créer les sous-catégories pour votre boutique PrestaShop - VERSION CORRIGÉE
    """
    auth = HTTPBasicAuth(webservice_key, '')
    headers = {
        'Content-Type': 'application/xml',
        'Output-Format': 'JSON'
    }
    
    # Structure des sous-catégories basée sur votre HTML
    subcategories_data = {
        # Sous-catégories pour "Imprimante & Scanner" (ID: 10)
        10: [
            {
                "name": "Imprimante",
                "description": "Toutes les imprimantes et multifonctions",
                "subcategories": [
                    "Imprimante à réservoirs rechargeables",
                    "Multifonction Jet d'encre", 
                    "Imprimante Laser Couleur",
                    "Multifonction Laser Couleur",
                    "Imprimante Jet d'encre",
                    "Imprimante Laser Monochrome",
                    "Multifonction Laser Monochrome",
                    "Traceur",
                    "Imprimante A3 / A3+",
                    "Imprimante matricielle"
                ]
            },
            {
                "name": "Étiqueteuse & Imprimante de tickets",
                "description": "Étiqueteuses et imprimantes de tickets"
            },
            {
                "name": "Consommables",
                "description": "Cartouches, toners et fournitures",
                "subcategories": [
                    "Cartouche d'encre",
                    "Toner", 
                    "Bouteille d'encre",
                    "Ruban",
                    "Tête d'impression", 
                    "Papier",
                    "Cartouche et kit de maintenance"
                ]
            },
            {
                "name": "Scanner", 
                "description": "Scanners et numériseurs",
                "subcategories": [
                    "Scanner à plat avec chargeur automatique",
                    "Scanner à plat sans chargeur",
                    "Scanner à défilement", 
                    "Scanner mobile"
                ]
            }
        ],
        
        # Sous-catégories pour "Ordinateur" (ID: 11)
        11: [
            {
                "name": "PC portable",
                "description": "Ordinateurs portables et convertibles",
                "subcategories": [
                    "PC portable",
                    "PC portable gamer",
                    "PC 2-en-1 convertible tablette"
                ]
            },
            {
                "name": "PC fixe & Tout-en-un",
                "description": "Ordinateurs de bureau et tout-en-un",
                "subcategories": [
                    "Unité centrale seule",
                    "Unité centrale avec écran", 
                    "Tout-en-un",
                    "Boîtier PC Gaming"
                ]
            },
            {
                "name": "Logiciels",
                "description": "Logiciels et systèmes d'exploitation",
                "subcategories": [
                    "Système d'exploitation",
                    "Antivirus et Sécurité", 
                    "Bureautique"
                ]
            },
            {
                "name": "Sacoche et sac à dos", 
                "description": "Sacs et housses pour ordinateurs",
                "subcategories": [
                    "Sacoche PC portable",
                    "Housse et étui",
                    "Sac à dos PC Portable"
                ]
            },
            {
                "name": "Accessoires & composants",
                "description": "Composants et accessoires informatiques",
                "subcategories": [
                    "Station d'accueil et Hub USB",
                    "Câble et adaptateur",
                    "Carte graphique", 
                    "Barrette mémoire RAM PC",
                    "Extension de garantie HP",
                    "Carte mère",
                    "Processeur",
                    "Alimentation PC"
                ]
            }
        ],
        
        # Sous-catégories pour "Périphérique" (ID: 15)
        15: [
            {
                "name": "Souris & Clavier",
                "description": "Souris, claviers et packs",
                "subcategories": [
                    "Clavier avec fil",
                    "Clavier sans fil", 
                    "Pack Clavier/Souris",
                    "Souris avec fil",
                    "Souris sans fil",
                    "Tapis de souris"
                ]
            },
            {
                "name": "Stockage",
                "description": "Disques durs et solutions de stockage",
                "subcategories": [
                    "Disque dur portable",
                    "Disque dur interne SSD",
                    "Disque dur interne 2,5\"",
                    "Disque dur interne 3,5\"", 
                    "Disque dur interne NAS",
                    "Serveur NAS",
                    "Clé USB",
                    "Carte mémoire",
                    "Cartouche de données",
                    "Boîtier disque dur"
                ]
            }
        ]
    }
    
    successful_creations = []
    failed_creations = []
    
    # Créer les sous-catégories
    for parent_id, categories in subcategories_data.items():
        print(f"\n🎯 Création des sous-catégories pour Parent ID: {parent_id}")
        print("=" * 50)
        
        for category in categories:
            try:
                # Créer la catégorie principale
                link_rewrite = category["name"].lower().replace(' ', '-').replace('&', 'and').replace('/', '-')
                
                xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<prestashop xmlns:xlink="http://www.w3.org/1999/xlink">
<category>
    <name>
        <language id="1"><![CDATA[{category["name"]}]]></language>
        <language id="2"><![CDATA[{category["name"]}]]></language>
    </name>
    <link_rewrite>
        <language id="1"><![CDATA[{link_rewrite}]]></language>
        <language id="2"><![CDATA[{link_rewrite}]]></language>
    </link_rewrite>
    <description>
        <language id="1"><![CDATA[{category["description"]}]]></language>
    </description>
    <active>1</active>
    <id_parent>{parent_id}</id_parent>
</category>
</prestashop>"""
                
                response = requests.post(
                    f"{webservice_url}/api/categories",
                    data=xml_payload,
                    headers=headers,
                    auth=auth,
                    timeout=30
                )
                
                if response.status_code == 201:
                    print(f"✅ Créé: {category['name']} (Parent: {parent_id})")
                    
                    # Récupérer l'ID de la catégorie créée - CORRECTION ICI
                    try:
                        response_data = response.json()
                        # Dans PrestaShop, la réponse est différente
                        if 'category' in response_data:
                            new_category_id = response_data['category'].get('id')
                        else:
                            # Essayer de parser la réponse XML
                            import xml.etree.ElementTree as ET
                            root = ET.fromstring(response.text)
                            new_category_id = root.find('.//id').text
                            
                        print(f"   📍 ID de la nouvelle catégorie: {new_category_id}")
                        
                        if new_category_id and "subcategories" in category:
                            # Attendre un peu avant de créer les sous-sous-catégories
                            time.sleep(delay)
                            # Créer les sous-sous-catégories
                            create_subsubcategories(
                                webservice_url, webservice_key, new_category_id, 
                                category["subcategories"], delay
                            )
                            
                    except Exception as e:
                        print(f"⚠️ Impossible de récupérer l'ID pour {category['name']}: {e}")
                        print(f"   Réponse: {response.text}")
                        
                    successful_creations.append(category['name'])
                    
                else:
                    print(f"❌ Échec: {category['name']} - {response.status_code}")
                    print(f"   Erreur: {response.text}")
                    failed_creations.append(category['name'])
                
                time.sleep(delay)
                
            except Exception as e:
                print(f"❌ Erreur: {category['name']} - {str(e)}")
                failed_creations.append(category['name'])
    
    # Résumé
    print(f"\n{'='*50}")
    print("RÉSUMUM DE CRÉATION DES SOUS-CATÉGORIES")
    print(f"{'='*50}")
    print(f"✅ Réussies: {len(successful_creations)}")
    print(f"❌ Échecs: {len(failed_creations)}")
    
    return {
        'successful': successful_creations,
        'failed': failed_creations
    }

def create_subsubcategories(webservice_url, webservice_key, parent_id, subcategories, delay=1):
    """
    Créer des sous-sous-catégories (niveau 3) - VERSION CORRIGÉE
    """
    auth = HTTPBasicAuth(webservice_key, '')
    headers = {
        'Content-Type': 'application/xml',
        'Output-Format': 'JSON'
    }
    
    for subcategory_name in subcategories:
        try:
            link_rewrite = subcategory_name.lower().replace(' ', '-').replace('&', 'and').replace('/', '-')
            
            # Échapper les guillemets dans la description
            description = f"Sous-catégorie {subcategory_name}"
            
            xml_payload = f"""<?xml version="1.0" encoding="UTF-8"?>
<prestashop xmlns:xlink="http://www.w3.org/1999/xlink">
<category>
    <name>
        <language id="1"><![CDATA[{subcategory_name}]]></language>
        <language id="2"><![CDATA[{subcategory_name}]]></language>
    </name>
    <link_rewrite>
        <language id="1"><![CDATA[{link_rewrite}]]></language>
        <language id="2"><![CDATA[{link_rewrite}]]></language>
    </link_rewrite>
    <description>
        <language id="1"><![CDATA[{description}]]></language>
    </description>
    <active>1</active>
    <id_parent>{parent_id}</id_parent>
</category>
</prestashop>"""
            
            response = requests.post(
                f"{webservice_url}/api/categories",
                data=xml_payload,
                headers=headers,
                auth=auth,
                timeout=30
            )
            
            if response.status_code == 201:
                print(f"   └── ✅ Sous-catégorie: {subcategory_name}")
            else:
                print(f"   └── ❌ Échec sous-catégorie: {subcategory_name} - {response.status_code}")
                print(f"        Erreur: {response.text}")
            
            time.sleep(delay)
            
        except Exception as e:
            print(f"   └── ❌ Erreur sous-catégorie: {subcategory_name} - {str(e)}")

def debug_response_format(webservice_url, webservice_key):
    """
    Fonction de débogage pour voir le format de réponse de l'API
    """
    auth = HTTPBasicAuth(webservice_key, '')
    
    # Tester la création d'une petite catégorie pour voir le format de réponse
    test_xml = """<?xml version="1.0" encoding="UTF-8"?>
<prestashop xmlns:xlink="http://www.w3.org/1999/xlink">
<category>
    <name>
        <language id="1"><![CDATA[Test Category]]></language>
        <language id="2"><![CDATA[Test Category]]></language>
    </name>
    <link_rewrite>
        <language id="1"><![CDATA[test-category]]></language>
        <language id="2"><![CDATA[test-category]]></language>
    </link_rewrite>
    <description>
        <language id="1"><![CDATA[Test description]]></language>
    </description>
    <active>1</active>
    <id_parent>2</id_parent>
</category>
</prestashop>"""
    
    headers = {
        'Content-Type': 'application/xml',
        'Output-Format': 'JSON'
    }
    
    response = requests.post(
        f"{webservice_url}/api/categories",
        data=test_xml,
        headers=headers,
        auth=auth,
        timeout=30
    )
    
    print("🔍 FORMAT DE RÉPONSE DE L'API:")
    print(f"Status: {response.status_code}")
    print(f"Headers: {response.headers}")
    print(f"Content: {response.text}")

# Exécution
if __name__ == "__main__":
    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "XY7ZUT9B13HDJIYMWSM78Y7W72SAMQ5I"
    # D'abord, déboguer le format de réponse
    print("🔍 DÉBOGAGE DU FORMAT DE RÉPONSE...")
    debug_response_format(WEBSERVICE_URL, WEBSERVICE_KEY)
    
    print("\n🚀 DÉMARRAGE DE LA CRÉATION DES SOUS-CATÉGORIES...")
    result = create_subcategories(WEBSERVICE_URL, WEBSERVICE_KEY, delay=1)
