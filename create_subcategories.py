import requests
import json
from requests.auth import HTTPBasicAuth
import time
import os
import re
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, SubElement, tostring

class CategoryCreator:
    def __init__(self, webservice_url, webservice_key):
        self.webservice_url = webservice_url
        self.webservice_key = webservice_key
        self.auth = HTTPBasicAuth(webservice_key, '')
        self.created_categories = {}
        self.resume_file = "creation_resume.json"
        
    def load_existing_maps(self):
        """Charger les mappings existants depuis les fichiers JSON"""
        try:
            with open('categories_map.json', 'r', encoding='utf-8') as f:
                self.category_map = json.load(f)
            with open('name_to_id_map.json', 'r', encoding='utf-8') as f:
                self.name_to_id_map = json.load(f)
            print("✅ Mappings existants chargés")
            return True
        except FileNotFoundError:
            print("❌ Fichiers de mapping non trouvés")
            return False
    
    def load_resume_data(self):
        """Charger les données de reprise si elles existent"""
        if os.path.exists(self.resume_file):
            try:
                with open(self.resume_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.created_categories = data.get('created_categories', {})
                    print(f"✅ Données de reprise chargées: {len(self.created_categories)} catégories créées")
                    return True
            except Exception as e:
                print(f"❌ Erreur lors du chargement des données de reprise: {e}")
        return False
    
    def save_resume_data(self):
        """Sauvegarder l'état actuel pour reprise"""
        try:
            data = {
                'created_categories': self.created_categories,
                'timestamp': time.time()
            }
            with open(self.resume_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ Erreur lors de la sauvegarde des données de reprise: {e}")
    
    def create_xml_category(self, name, parent_id=2, active=1):
        """Créer le XML pour une catégorie"""
        prestashop = Element('prestashop')
        category = SubElement(prestashop, 'category')
        
        # ID parent
        id_parent = SubElement(category, 'id_parent')
        id_parent.text = str(parent_id)
        
        # Nom
        name_elem = SubElement(category, 'name')
        language = SubElement(name_elem, 'language', {'id': '1'})
        language.text = str(name)
        
        # Link rewrite
        link_rewrite = SubElement(category, 'link_rewrite')
        language_link = SubElement(link_rewrite, 'language', {'id': '1'})
        language_link.text = self.slugify(name)
        
        # Active
        active_elem = SubElement(category, 'active')
        active_elem.text = str(active)
        
        return prestashop
    
    def create_category(self, name, parent_id=2, active=1):
        """Créer une catégorie dans PrestaShop en utilisant XML"""
        
        # Vérifier si la catégorie existe déjà dans le mapping nom->ID
        if name in self.name_to_id_map:
            category_id = self.name_to_id_map[name]
            print(f"⚠️ Catégorie '{name}' existe déjà (ID: {category_id})")
            return category_id
        
        # Vérifier si on a déjà créé cette catégorie dans cette session
        if name in self.created_categories:
            print(f"⚠️ Catégorie '{name}' déjà créée dans cette session (ID: {self.created_categories[name]})")
            return self.created_categories[name]
        
        # Créer le XML
        xml_data = self.create_xml_category(name, parent_id, active)
        xml_string = tostring(xml_data, encoding='utf-8', method='xml')
        
        url = f"{self.webservice_url}/api/categories"
        
        headers = {
            'Content-Type': 'application/xml'
        }
        
        try:
            print(f"🔄 Tentative de création XML: '{name}'")
            response = requests.post(url, auth=self.auth, data=xml_string, headers=headers, timeout=30)
            
            if response.status_code == 201:
                # Extraire l'ID de la réponse XML
                try:
                    root = ET.fromstring(response.content)
                    new_category_id = root.find('category/id').text
                    
                    print(f"✅ Catégorie créée: '{name}' (ID: {new_category_id}, Parent: {parent_id})")
                    
                    # Mettre à jour les mappings locaux
                    self.created_categories[name] = new_category_id
                    self.name_to_id_map[name] = new_category_id
                    
                    # Sauvegarder l'état pour reprise
                    self.save_resume_data()
                    
                    return new_category_id
                    
                except Exception as e:
                    print(f"❌ Erreur parsing réponse XML: {e}")
                    # Essayer d'extraire l'ID d'une autre manière
                    match = re.search(r'<id>(\d+)</id>', response.text)
                    if match:
                        new_category_id = match.group(1)
                        print(f"✅ Catégorie créée (regex): '{name}' (ID: {new_category_id})")
                        self.created_categories[name] = new_category_id
                        self.name_to_id_map[name] = new_category_id
                        self.save_resume_data()
                        return new_category_id
                    else:
                        raise Exception("Impossible d'extraire l'ID de la réponse")
                        
            else:
                print(f"❌ Erreur création catégorie '{name}': {response.status_code}")
                print(f"Réponse: {response.text}")
                
                # Essayer avec une méthode JSON alternative si XML échoue
                if response.status_code == 500:
                    return self.create_category_json_fallback(name, parent_id, active)
                else:
                    raise Exception(f"Erreur API: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Erreur lors de la création de '{name}': {str(e)}")
            # Essayer la méthode JSON fallback
            try:
                return self.create_category_json_fallback(name, parent_id, active)
            except Exception as e2:
                print(f"❌ Échec de la méthode fallback: {str(e2)}")
                raise
    
    def create_category_json_fallback(self, name, parent_id=2, active=1):
        """Méthode fallback utilisant JSON avec encodage spécial"""
        print(f"🔄 Utilisation de la méthode JSON fallback pour: '{name}'")
        
        # Préparer les données JSON
        category_data = {
            "category": {
                "name": {
                    "1": name
                },
                "link_rewrite": {
                    "1": self.slugify(name)
                },
                "id_parent": parent_id,
                "active": active
            }
        }
        
        url = f"{self.webservice_url}/api/categories?output_format=JSON"
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        response = requests.post(url, auth=self.auth, json=category_data, headers=headers, timeout=30)
        
        if response.status_code == 201:
            response_data = response.json()
            new_category_id = response_data['category']['id']
            
            print(f"✅ Catégorie créée (JSON fallback): '{name}' (ID: {new_category_id})")
            
            self.created_categories[name] = new_category_id
            self.name_to_id_map[name] = new_category_id
            self.save_resume_data()
            return new_category_id
        else:
            raise Exception(f"Erreur JSON fallback: {response.status_code} - {response.text}")
    
    def slugify(self, text):
        """Créer un slug à partir du nom"""
        # Convertir en minuscules et remplacer les caractères spéciaux
        slug = text.lower()
        slug = re.sub(r'[^a-z0-9\s-]', '', slug)
        slug = re.sub(r'[\s-]+', '-', slug)
        slug = slug.strip('-')
        return slug
    
    def create_category_structure(self, categories_data, parent_id=2):
        """Créer récursivement la structure des catégories"""
        
        for category_name, subcategories in categories_data.items():
            print(f"\n🎯 Traitement de: '{category_name}'")
            
            # Vérifier si cette catégorie a déjà été traitée
            if category_name in self.created_categories:
                current_id = self.created_categories[category_name]
                print(f"↩️ Reprise: '{category_name}' déjà créé (ID: {current_id})")
            else:
                # Créer la catégorie principale
                current_id = self.create_category(category_name, parent_id)
                if not current_id:
                    raise Exception(f"Impossible de créer la catégorie: {category_name}")
            
            # Traiter les sous-catégories
            if isinstance(subcategories, dict):
                # Sous-catégories avec leurs propres sous-catégories
                self.create_category_structure(subcategories, current_id)
            elif isinstance(subcategories, list):
                # Liste de sous-catégories directes
                for subcategory_name in subcategories:
                    if subcategory_name:  # Ignorer les chaînes vides
                        print(f"  ├── Sous-catégorie: '{subcategory_name}'")
                        if subcategory_name not in self.created_categories:
                            self.create_category(subcategory_name, current_id)
                        else:
                            print(f"  ╰── Déjà créé: '{subcategory_name}'")
    
    def update_mapping_files(self):
        """Mettre à jour les fichiers de mapping avec les nouvelles catégories"""
        try:
            # Mettre à jour name_to_id_map.json
            with open('name_to_id_map.json', 'w', encoding='utf-8') as f:
                json.dump(self.name_to_id_map, f, ensure_ascii=False, indent=2)
            
            print("✅ Mapping nom->ID mis à jour")
            
        except Exception as e:
            print(f"❌ Erreur lors de la mise à jour des mappings: {e}")
    
    def clean_resume_file(self):
        """Nettoyer le fichier de reprise après succès"""
        if os.path.exists(self.resume_file):
            os.remove(self.resume_file)
            print("✅ Fichier de reprise nettoyé")

def main():
    # Configuration
    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
    
    # Données des catégories à créer
    categories = {
        "Imprimante & Scanner": {
            "Imprimante": [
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
            ],
            "Étiqueteuse & Imprimante de tickets": [],
            "Consommables": [
                "Cartouche d'encre",
                "Toner",
                "Bouteille d'encre",
                "Ruban",
                "Tête d'impression",
                "Papier",
                "Cartouche et kit de maintenance"
            ],
            "Scanner": [
                "Scanner à plat avec chargeur automatique",
                "Scanner à plat sans chargeur",
                "Scanner à défilement",
                "Scanner mobile"
            ]
        },
        "Ordinateur": {
            "PC portable": [
                "PC portable",
                "PC portable gamer",
                "PC 2-en-1 convertible tablette"
            ],
            "PC fixe & Tout-en-un": [
                "Unité centrale seule",
                "Unité centrale avec écran",
                "Tout-en-un",
                "Boîtier PC Gaming"
            ],
            "Divers": [
                "Serveur",
                "Tablette tactile"
            ],
            "Logiciels": [
                "Système d'exploitation",
                "Antivirus et Sécurité",
                "Bureautique"
            ],
            "Écran PC": [],
            "Sacoche et sac à dos": [
                "Sacoche PC portable",
                "Housse et étui",
                "Sac à dos PC Portable"
            ],
            "Accessoires & composants": [
                "Station d'accueil et Hub USB",
                "Câble et adaptateur",
                "Carte graphique",
                "Barrette mémoire RAM PC",
                "Extension de garantie HP",
                "Carte mère",
                "Processeur",
                "Alimentation PC"
            ]
        },
        "Consommables": {
            "Consommables": [
                "Cartouche d'encre",
                "Toner",
                "Bouteille d'encre",
                "Ruban",
                "Tête d'impression",
                "Papier",
                "Cartouche et kit de maintenance"
            ]
        },
        "Écran/Moniteur": {},
        "Onduleur": {
            "Protection + Batterie": [
                "Onduleur Off-Line",
                "Onduleur Line-Interactive (In-Line)",
                "Onduleur On-line",
                "Onduleur Rackable",
                "Panneau Solaire",
                "Station d'Énergie",
                "Batterie de secours"
            ],
            "Protection seule": [
                "Prise parafoudre",
                "Régulateur de tension"
            ]
        },
        "Périphérique": {
            "Souris & Clavier": [
                "Clavier avec fil",
                "Clavier sans fil",
                "Pack Clavier/Souris",
                "Souris avec fil",
                "Souris sans fil",
                "Tapis de souris"
            ],
            "Stockage": [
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
            ],
            "Divers": [
                "Écran",
                "Tablette graphique",
                "Visioconférence",
                "Webcam",
                "Dispositif de présentation"
            ]
        },
        "Tablette graphique": {},
        "Image & son": {
            "Vidéoprojecteur & Écran": [
                "Vidéoprojecteur",
                "Écran de projection",
                "Accessoires vidéoprojecteur"
            ],
            "Appareil photo": [
                "Reflex & Hybride (Mirrorless)",
                "Objectifs",
                "Compact",
                "Caméscope",
                "Accessoires Photo"
            ],
            "Mur d'images et affichage": [],
            "Son": [
                "Casque & écouteur",
                "Haut-parleur",
                "Microphone",
                "Home Cinema et barre de son",
                "Enceinte Bluetooth"
            ],
            "Système de Vidéosurveillance": [
                "Caméra de surveillance IP",
                "Caméra de surveillance analogique",
                "Enregistreur vidéo réseau NVR",
                "Enregistreur vidéo DVR"
            ],
            "Téléviseur": []
        },
        "Réseaux": {
            "Switch": [
                "Switch Administrable",
                "Switch 10/100",
                "Switch Gigabit",
                "Switch SFP",
                "Switch Non Administrable"
            ],
            "Autres équipements": [
                "Système WiFi Mesh",
                "Routeur",
                "Point d'accès",
                "Modem & Routeur 4G / 5G",
                "Courants porteurs en ligne (CPL)",
                "Armoire/Baie Informatique"
            ]
        },
        "Téléphonie": {
            "Téléphonie": [
                "Téléphone portable",
                "Montre et Bracelet connectés"
            ],
            "iPhone": [
                "iPhone 16 Pro Max",
                "iPhone 16 Pro",
                "iPhone 16 Plus",
                "iPhone 16",
                "iPhone 16e"
            ],
            "Accessoires téléphone portable": [
                "Étui et protection écran",
                "Chargeur de téléphone",
                "Câble et adaptateur",
                "Accessoires Auto",
                "Power bank"
            ]
        },
        "Destructeur de papiers": {},
        "Rack informatique": {},
        "Carte cadeau": {}
    }
    
    # Initialiser le créateur de catégories
    creator = CategoryCreator(WEBSERVICE_URL, WEBSERVICE_KEY)
    
    try:
        # Charger les mappings existants
        if not creator.load_existing_maps():
            print("❌ Impossible de continuer sans les mappings existants")
            return
        
        # Charger les données de reprise si elles existent
        has_resume_data = creator.load_resume_data()
        
        if has_resume_data:
            print(f"\n🔄 REPRISE D'UNE CRÉATION PRÉCÉDENTE")
            print(f"Catégories déjà créées: {len(creator.created_categories)}")
            response = input("Voulez-vous reprendre la création? (o/n): ")
            if response.lower() != 'o':
                print("❌ Arrêt demandé par l'utilisateur")
                return
        else:
            print("\n🚀 DÉBUT D'UNE NOUVELLE CRÉATION")
        
        # Créer la structure des catégories
        print("\n" + "="*60)
        print("CRÉATION DES CATÉGORIES")
        print("="*60)
        
        creator.create_category_structure(categories)
        
        # Mettre à jour les fichiers de mapping
        creator.update_mapping_files()
        
        # Nettoyer le fichier de reprise
        creator.clean_resume_file()
        
        print(f"\n✅ CRÉATION TERMINÉE AVEC SUCCÈS!")
        print(f"Total catégories créées/traitées: {len(creator.created_categories)}")
        
    except Exception as e:
        print(f"\n❌ ERREUR CRITIQUE: {str(e)}")
        print("💾 L'état actuel a été sauvegardé pour reprise")
        print("🔄 Relancez le script pour reprendre là où il s'est arrêté")
        
    except KeyboardInterrupt:
        print(f"\n⏸️ INTERRUPTION MANUELLE")
        print("💾 L'état actuel a été sauvegardé pour reprise")
        print("🔄 Relancez le script pour reprendre là où il s'est arrêté")

if __name__ == "__main__":
    main()