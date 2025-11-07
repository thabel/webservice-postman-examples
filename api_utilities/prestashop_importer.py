#!/usr/bin/env python3
import json
import requests
from requests.auth import HTTPBasicAuth
import time
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, SubElement, tostring
import os
import random
import re

class FeatureManager:
    def __init__(self, webservice_url, webservice_key):
        self.webservice_url = webservice_url
        self.webservice_key = webservice_key
        self.auth = HTTPBasicAuth(webservice_key, '')
        self.features_data = self.load_features_data()
    
    def load_features_data(self):
        """Charger les données des features depuis le fichier JSON"""
        try:
            with open('features.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print("❌ Fichier features.json non trouvé")
            return {"features": {}, "feature_values": {}}
    
    def map_specification_to_features(self, specifications):
        """Mapper les spécifications du produit vers les features PrestaShop"""
        feature_associations = []
        
        # Mapping des clés de spécifications vers les IDs de features
        feature_mapping = {
            "Processeur": "9",
            "Mémoire RAM": "10", 
            "Type de disques durs": "11",
            "Disque Dur": "11",  # Alias
            "Carte Graphique": "12",
            "Carte graphique": "12",  # Alias
            "Connecteurs": "13",
            "Connectivité": "13",  # Alias
            "Connecteurs FILTER": "13",  # Alias
            "Clavier": "14",
            "Audio": "15",
            "Écran": "16",
            "Ecran": "16",  # Alias
            "Ecran tactile": "17",
            "Taille écran": "18",
            "Taille Écran": "18",  # Alias
            "Couleurs": "19",
            "Ethernet": "20",
            "Wifi": "21",
            "Bluetooth": "21"  # Même feature que Wifi
        }
        
        for spec_key, spec_value in specifications.items():
            feature_id = feature_mapping.get(spec_key)
            
            if feature_id and feature_id in self.features_data["feature_values"]:
                # Trouver la valeur de feature correspondante
                feature_value_id = self.find_feature_value_id(feature_id, spec_value)
                
                if feature_value_id:
                    feature_associations.append({
                        'id': feature_id,
                        'id_feature_value': feature_value_id
                    })
                    print(f"    ✅ Feature mappée: {spec_key} -> {spec_value}")
                else:
                    print(f"    ⚠️  Valeur non trouvée pour {spec_key}: {spec_value}")
        
        return feature_associations
    
    def find_feature_value_id(self, feature_id, spec_value):
        """Trouver l'ID de la valeur de feature correspondante"""
        if feature_id not in self.features_data["feature_values"]:
            return None
        
        feature_values = self.features_data["feature_values"][feature_id]
        spec_value_lower = str(spec_value).lower()
        
        # Recherche exacte d'abord
        for value_id, value_name in feature_values.items():
            if str(value_name).lower() in spec_value_lower or spec_value_lower in str(value_name).lower():
                return value_id
        
        # Recherche par mots-clés pour les cas spécifiques
        return self.fuzzy_match_feature(feature_id, spec_value, feature_values)
    
    def fuzzy_match_feature(self, feature_id, spec_value, feature_values):
        """Matching approximatif pour les valeurs complexes"""
        spec_text = str(spec_value).lower()
        
        if feature_id == "9":  # Processeur
            if "i3" in spec_text: return "46"
            elif "i5" in spec_text: return "43" 
            elif "i7" in spec_text: return "42"
            elif "i9" in spec_text: return "50"
            elif "ryzen 3" in spec_text: return "56"
            elif "ryzen 5" in spec_text: return "49"
            elif "ryzen 7" in spec_text: return "48"
            elif "celeron" in spec_text: return "47"
            elif "m2" in spec_text: return "54"
            elif "m3" in spec_text: return "52"
            elif "ultra 7" in spec_text: return "44"
            elif "ultra 5" in spec_text: return "45"
            elif "ultra 9" in spec_text: return "51"
            elif "core 5" in spec_text: return "55"
        
        elif feature_id == "10":  # RAM
            if "4 go" in spec_text: return "59"
            elif "8 go" in spec_text: return "57"
            elif "16 go" in spec_text: return "58"
            elif "32 go" in spec_text: return "60"
            elif "64 go" in spec_text: return "61"
            elif "24" in spec_text: return "62"
        
        elif feature_id == "11":  # Disque dur
            if "nvme" in spec_text: return "63"
            elif "ssd" in spec_text: return "65"
            elif "hdd" in spec_text: return "64"
        
        elif feature_id == "12":  # Carte graphique
            if "intel" in spec_text: return "66"
            elif "nvidia" in spec_text: return "67"
            elif "amd" in spec_text: return "68"
        
        elif feature_id == "13":  # Connecteurs
            if "type c" in spec_text or "usb-c" in spec_text: return "69"
            elif "hdmi" in spec_text: return "70"
            elif "display" in spec_text: return "71"
            elif "usb 2.0" in spec_text or "usb 2" in spec_text: return "72"
        
        elif feature_id == "14":  # Clavier
            if "azerty" in spec_text or "français" in spec_text: return "73"
            elif "backlit" in spec_text or "rétroéclairé" in spec_text: return "74"
        
        elif feature_id == "15":  # Audio
            if "haut-parleurs" in spec_text: return "75"
            elif "hd audio" in spec_text: return "76"
            elif "cirrus logic" in spec_text: return "77"
        
        elif feature_id == "16" or feature_id == "18":  # Écran / Taille écran
            if "14" in spec_text: return "78" if feature_id == "16" else "84"
            elif "15.6" in spec_text or "15,6" in spec_text: return "86"
            elif "15" in spec_text: return "79" if feature_id == "16" else "83"
            elif "16" in spec_text: return "80" if feature_id == "16" else "85"
            elif "13" in spec_text: return "87"
        
        elif feature_id == "17":  # Ecran tactile
            if any(word in spec_text for word in ["oui", "yes", "touch", "tactile"]): 
                return "81"
            else: 
                return "82"
        
        elif feature_id == "19":  # Couleurs
            if "silver" in spec_text or "argent" in spec_text: return "88"
            elif "noir" in spec_text: return "89"
            elif "luna grey" in spec_text: return "90"
            elif "gris arctique" in spec_text: return "92"
        
        elif feature_id == "20" or feature_id == "21":  # Ethernet/Wifi
            if any(word in spec_text for word in ["oui", "yes", "wifi", "ethernet", "lan", "sans fil"]): 
                return "93" if feature_id == "20" else "95"
            else: 
                return "94" if feature_id == "20" else "96"
        
        return None

class PrestaShopSynopsisImporter:
    def __init__(self, webservice_url, webservice_key):
        self.webservice_url = webservice_url
        self.webservice_key = webservice_key
        self.auth = HTTPBasicAuth(webservice_key, '')
        self.product_schema = self.get_product_synopsis()
        
    def get_product_synopsis(self):
        """Récupère le schéma synopsis pour les produits"""
        try:
            url = f"{self.webservice_url}/api/products?schema=synopsis"
            response = requests.get(url, auth=self.auth, timeout=10)
            
            if response.status_code == 200:
                return ET.fromstring(response.content)
            else:
                print(f"❌ Erreur récupération synopsis: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Erreur synopsis: {e}")
            return None
    
    def get_field_info(self, field_name):
        """Récupère les informations d'un champ depuis le synopsis"""
        if not self.product_schema:
            return None
            
        field = self.product_schema.find(f".//{field_name}")
        if field is not None:
            return {
                'required': field.get('required') == '1',
                'type': field.get('type', ''),
                'max_length': field.get('maxLength'),
                'values': field.get('values')
            }
        return None
    
    def create_product_from_synopsis(self, product_data, category_id):
        """Crée un produit en suivant strictement le schéma synopsis"""
        if not self.product_schema:
            print("❌ Schéma synopsis non disponible")
            return None
            
        prestashop = Element('prestashop', {
            'xmlns:xlink': 'http://www.w3.org/1999/xlink'
        })
        product = SubElement(prestashop, 'product')
        
        # 🔥 CHAMPS REQUIS selon le synopsis
        required_fields = [
            'id_shop_default', 'id_category_default', 'price', 'active',
            'available_for_order', 'show_price', 'link_rewrite', 'name'
        ]
        
        # 1. ID Shop Default (requis)
        id_shop_default = SubElement(product, 'id_shop_default')
        id_shop_default.text = '1'
        
        # 2. ID Category Default (requis)
        id_category_default = SubElement(product, 'id_category_default')
        id_category_default.text = str(category_id)
        
        # 3. Price (requis)
        price = SubElement(product, 'price')
        price.text = str(product_data['price'])
        
        # 4. Active (requis)
        active = SubElement(product, 'active')
        active.text = '1'
        
        # 5. Available for order (requis)
        available_for_order = SubElement(product, 'available_for_order')
        available_for_order.text = '1'
        
        # 6. Show price (requis)
        show_price = SubElement(product, 'show_price')
        show_price.text = '1'
        
        # 7. Link rewrite (requis) - avec structure langue
        link_rewrite = SubElement(product, 'link_rewrite')
        for lang_id in [1, 2]:  # Support français et anglais
            language = SubElement(link_rewrite, 'language', {'id': str(lang_id)})
            language.text = product_data.get('slug', 'produit')[:128]
        
        # 8. Name (requis) - avec structure langue
        name = SubElement(product, 'name')
        for lang_id in [1, 2]:
            language = SubElement(name, 'language', {'id': str(lang_id)})
            language.text = product_data['name'][:128]
        
        # 🔥 CHAMPS RECOMMANDÉS
        # Product type
        product_type = SubElement(product, 'product_type')
        product_type.text = 'standard'
        
        # Condition
        condition = SubElement(product, 'condition')
        condition.text = 'new'
        
        # State
        state = SubElement(product, 'state')
        state.text = '1'
        
        # Visibility
        visibility = SubElement(product, 'visibility')
        visibility.text = 'both'
        
        # Indexed
        indexed = SubElement(product, 'indexed')
        indexed.text = '1'
        
        # Description
        description = SubElement(product, 'description')
        for lang_id in [1, 2]:
            language = SubElement(description, 'language', {'id': str(lang_id)})
            desc_text = product_data.get('description', f"Description de {product_data['name']}")
            language.text = desc_text[:8000]
        
        # Description courte
        description_short = SubElement(product, 'description_short')
        for lang_id in [1, 2]:
            language = SubElement(description_short, 'language', {'id': str(lang_id)})
            short_desc = product_data.get('description', '')[:400]
            language.text = short_desc if short_desc else f"Produit de qualité {product_data['name']}"
        
        # Wholesale price
        wholesale_price = SubElement(product, 'wholesale_price')
        wholesale_price.text = str(product_data.get('regular_price', product_data['price']))
        
        # Reference
        reference = SubElement(product, 'reference')
        ref = product_data.get('reference', f"REF{int(time.time())}")[:32]
        reference.text = ref
        
        # Tax rules group
        id_tax_rules_group = SubElement(product, 'id_tax_rules_group')
        id_tax_rules_group.text = '1'
        
        # 🔥 ASSOCIATIONS (requises pour certaines relations)
        associations = SubElement(product, 'associations')
        
        # Catégories
        categories = SubElement(associations, 'categories')
        category = SubElement(categories, 'category')
        category_id_elem = SubElement(category, 'id')
        category_id_elem.text = str(category_id)
        
        # Stock availables
        stock_availables = SubElement(associations, 'stock_availables')
        stock_available = SubElement(stock_availables, 'stock_available')
        SubElement(stock_available, 'id')
        SubElement(stock_available, 'id_product_attribute').text = '0'
        
        # 🔥 NOUVEAU: Associations des features
        product_features = SubElement(associations, 'product_features')
        
        # Mapper les spécifications vers les features
        if hasattr(self, 'feature_manager'):
            specifications = product_data.get('specifications', {})
            feature_associations = self.feature_manager.map_specification_to_features(specifications)
            
            for feature in feature_associations:
                product_feature = SubElement(product_features, 'product_feature')
                feature_id_elem = SubElement(product_feature, 'id')
                feature_id_elem.text = feature['id']
                feature_value_id_elem = SubElement(product_feature, 'id_feature_value')
                feature_value_id_elem.text = feature['id_feature_value']
            
            print(f"    📋 {len(feature_associations)} features associées")
        
        return prestashop
    
    def validate_product_data(self, product_data):
        """Valide les données du produit selon le synopsis"""
        errors = []
        
        # Vérifier les champs requis
        if not product_data.get('name'):
            errors.append("Le nom du produit est requis")
        
        if not product_data.get('price'):
            errors.append("Le prix est requis")
        
        if not product_data.get('category'):
            errors.append("La catégorie est requise")
        
        # Vérifier les types de données
        try:
            price = float(product_data.get('price', 0))
            if price <= 0:
                errors.append("Le prix doit être supérieur à 0")
        except (ValueError, TypeError):
            errors.append("Le prix doit être un nombre valide")
        
        # Vérifier la longueur des champs
        if product_data.get('name') and len(product_data['name']) > 128:
            errors.append("Le nom ne doit pas dépasser 128 caractères")
        
        if product_data.get('reference') and len(product_data['reference']) > 32:
            errors.append("La référence ne doit pas dépasser 32 caractères")
        
        return errors

class DugaSynopsisImporter(PrestaShopSynopsisImporter):
    def __init__(self, webservice_url, webservice_key):
        super().__init__(webservice_url, webservice_key)
        self.image_downloader = ImageDownloader()
        self.feature_manager = FeatureManager(webservice_url, webservice_key)  # ← AJOUT
    
    def load_category_mapping(self):
        """Charger le mapping des catégories"""
        try:
            with open('name_to_id_map.json', 'r', encoding='utf-8') as f:
                self.name_to_id_map = json.load(f)
            print("✅ Mapping des catégories chargé")
            return True
        except FileNotFoundError:
            print("❌ Fichier de mapping non trouvé")
            return False
    
    def get_category_id(self, category_name):
        """Récupérer l'ID de la catégorie"""
        if category_name in self.name_to_id_map:
            category_id = self.name_to_id_map[category_name]
            print(f"🎯 Catégorie trouvée: {category_name} (ID: {category_id})")
            return category_id
        else:
            print(f"❌ Catégorie '{category_name}' non trouvée")
            return self.name_to_id_map.get("PC portable", 218)
    
    def load_products_from_json(self, json_file):
        """Charger les produits depuis le fichier JSON"""
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                products = json.load(f)

            valid_products = []
            for product in products:
                # Valider selon le synopsis
                formatted_product = self.format_product_data(product)
                validation_errors = self.validate_product_data(formatted_product)
                
                if not validation_errors:
                    valid_products.append(formatted_product)
                else:
                    print(f"⚠️  Produit rejeté: {product.get('name', 'Sans nom')}")
                    for error in validation_errors:
                        print(f"    - {error}")

            print(f"✅ {len(valid_products)} produits valides chargés sur {len(products)} total")
            return valid_products

        except Exception as e:
            print(f"❌ Erreur chargement JSON: {e}")
            return []
    
    def format_product_data(self, product_data):
        """Formater les données Duga pour PrestaShop"""
        formatted = {
            'name': product_data.get('name', ''),
            'price': product_data.get('sale_price', 0),
            'regular_price': product_data.get('regular_price', product_data.get('sale_price', 0)),
            'images': product_data.get('images', []),
            'reference': product_data.get('reference', ''),
            'category': product_data.get('category', 'PC portable'),
            'description': self.create_description(product_data),
            'slug': self.generate_slug(product_data.get('name', '')),
            'specifications': self.clean_specifications(product_data.get('specifications', {}))  # ← AJOUT
        }
        
        # S'assurer que le prix est un float
        formatted['price'] = float(formatted['price'])
        formatted['regular_price'] = float(formatted['regular_price'])
        
        return formatted
    
    def clean_specifications(self, specifications):
        """Nettoyer et normaliser les spécifications"""
        cleaned = {}
        
        for key, value in specifications.items():
            # Normaliser les clés
            clean_key = key.strip()
            
            # Gérer les différents types de valeurs
            if isinstance(value, list):
                cleaned[clean_key] = ', '.join(str(v) for v in value)
            else:
                cleaned[clean_key] = str(value)
        
        return cleaned
    
    def create_description(self, product_data):
        """Créer une description complète"""
        description_parts = []
        
        if product_data.get('short_description'):
            description_parts.append(f"<h3>Description</h3><p>{product_data['short_description']}</p>")
        
        if product_data.get('specifications'):
            description_parts.append("<h3>Caractéristiques techniques</h3>")
            specs = product_data['specifications']
            if isinstance(specs, dict):
                for key, value in specs.items():
                    if isinstance(value, list):
                        value_str = ', '.join(str(v) for v in value)
                    else:
                        value_str = str(value)
                    description_parts.append(f"<p><strong>{key}:</strong> {value_str}</p>")
        
        return '<br/>'.join(description_parts)
    
    def generate_slug(self, name):
        """Générer un slug"""
        slug = re.sub(r'[^a-zA-Z0-9\s-]', '', name)
        slug = re.sub(r'[\s-]+', '-', slug)
        slug = slug.lower().strip('-')
        return slug[:128]
    
    def download_and_upload_image(self, image_url, product_id, image_index):
        """Télécharger et uploader une image"""
        try:
            if not image_url or 'http' not in image_url:
                print(f"    ❌ URL image invalide: {image_url}")
                return False

            image_data = self.image_downloader.download_image_with_retry(image_url)

            if not image_data:
                print(f"    ❌ Échec du téléchargement")
                return False

            filename = f"temp_image_{product_id}_{image_index}.jpg"
            with open(filename, 'wb') as f:
                f.write(image_data)

            upload_url = f"{self.webservice_url}/api/images/products/{product_id}"
            with open(filename, 'rb') as f:
                files = {'image': f}
                upload_response = requests.post(upload_url, auth=self.auth, files=files, timeout=30)

            os.remove(filename)

            if upload_response.status_code in (200, 201):
                print(f"    ✅ Image {image_index} uploadée")
                return True
            else:
                print(f"    ❌ Erreur upload ({upload_response.status_code})")
                return False

        except Exception as e:
            print(f"    ❌ Erreur image: {e}")
            return False
    
    def create_stock_availability(self, product_id, quantity=10):
        """Créer le stock pour le produit"""
        try:
            stock_data = {
                "stock_available": {
                    "id_product": str(product_id),
                    "id_product_attribute": "0",
                    "id_shop": "1",
                    "id_shop_group": "0",
                    "quantity": str(quantity),
                    "physical_quantity": str(quantity),
                    "reserved_quantity": "0",
                    "depends_on_stock": "0",
                    "out_of_stock": "2",
                    "location": ""
                }
            }
            
            # Convertir en XML
            prestashop = Element('prestashop')
            stock_available = SubElement(prestashop, 'stock_available')
            
            for key, value in stock_data["stock_available"].items():
                elem = SubElement(stock_available, key)
                elem.text = value
            
            xml_string = tostring(prestashop, encoding='utf-8')
            url = f"{self.webservice_url}/api/stock_availables"
            headers = {'Content-Type': 'application/xml'}
            
            response = requests.post(url, auth=self.auth, data=xml_string, headers=headers, timeout=20)
            
            if response.status_code == 201:
                print(f"✅ Stock créé: {quantity} unités")
                return True
            else:
                print(f"❌ Erreur création stock: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Erreur stock: {e}")
            return False
    
    def create_product(self, product_data, category_id):
        """Créer un produit avec validation synopsis"""
        # Valider une dernière fois
        validation_errors = self.validate_product_data(product_data)
        if validation_errors:
            print(f"❌ Données invalides: {validation_errors}")
            return None
        
        # Créer le XML selon le synopsis
        xml_data = self.create_product_from_synopsis(product_data, category_id)
        if not xml_data:
            return None
            
        xml_string = tostring(xml_data, encoding='utf-8', method='xml')
        
        url = f"{self.webservice_url}/api/products"
        headers = {'Content-Type': 'application/xml'}

        try:
            print(f"🔄 Création: {product_data['name'][:50]}...")
            response = requests.post(url, auth=self.auth, data=xml_string, headers=headers, timeout=30)

            if response.status_code == 201:
                try:
                    root = ET.fromstring(response.content)
                    product_id = root.find('product/id').text
                    print(f"✅ Produit créé: ID {product_id}")

                    # Créer le stock
                    stock_success = self.create_stock_availability(product_id)
                    if not stock_success:
                        print(f"⚠️  Problème avec le stock")

                    # Uploader les images
                    images = product_data.get('images', [])
                    if images:
                        print(f"    📸 Upload de {len(images)} images...")
                        success_count = 0
                        for i, image_url in enumerate(images):
                            if self.download_and_upload_image(image_url, product_id, i):
                                success_count += 1
                            time.sleep(random.uniform(2, 4))
                        print(f"    ✅ {success_count} images uploadées")

                    return product_id

                except Exception as e:
                    print(f"❌ Erreur parsing réponse: {e}")
                    return None
            else:
                print(f"❌ Erreur création produit: {response.status_code}")
                print(f"    Détails: {response.text[:500]}")
                return None

        except Exception as e:
            print(f"❌ Erreur création produit: {e}")
            return None
    
    def import_products(self, json_file, limit=None, start_from=0):
        """Importer les produits"""
        if not self.load_category_mapping():
            return

        products = self.load_products_from_json(json_file)
        if not products:
            return

        if limit:
            products = products[start_from:start_from + limit]
            print(f"🚧 MODE TEST: {limit} produits")

        print(f"🎯 Import de {len(products)} produits")
        print("=" * 60)

        created_products = []
        failed_products = []

        for i, product_data in enumerate(products, 1):
            print(f"\n📦 Produit {i}/{len(products)}")
            
            category_name = product_data.get('category', 'PC portable')
            category_id = self.get_category_id(category_name)
            
            if not category_id:
                failed_products.append({
                    'name': product_data['name'],
                    'error': 'Catégorie non trouvée'
                })
                continue

            product_id = self.create_product(product_data, category_id)
            if product_id:
                created_products.append({
                    'id': product_id,
                    'name': product_data['name'],
                    'reference': product_data.get('reference', '')
                })
            else:
                failed_products.append({
                    'name': product_data['name'],
                    'reference': product_data.get('reference', '')
                })

            time.sleep(random.uniform(2, 4))

        print("\n" + "=" * 60)
        print("✅ IMPORT TERMINÉ!")
        print(f"📊 Produits créés: {len(created_products)}")
        print(f"❌ Échecs: {len(failed_products)}")

class ImageDownloader:
    def download_image_with_retry(self, image_url, max_retries=3):
        """Télécharger une image avec retry"""
        for attempt in range(max_retries):
            try:
                headers = {'User-Agent': 'Mozilla/5.0'}
                response = requests.get(image_url, headers=headers, timeout=30)
                response.raise_for_status()
                
                if 'image' in response.headers.get('content-type', ''):
                    return response.content
                else:
                    print(f"    ⚠️ URL pas une image: {image_url}")
                    
            except Exception as e:
                print(f"    ⚠️ Tentative {attempt + 1} échouée: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
        
        return None

def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, help='Limiter le nombre de produits')
    parser.add_argument('--start', type=int, default=0, help='Commencer à partir de')
    args = parser.parse_args()

    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"

    importer = DugaSynopsisImporter(WEBSERVICE_URL, WEBSERVICE_KEY)
    json_file = "products_data.json"

    if args.limit:
        importer.import_products(json_file, limit=args.limit, start_from=args.start)
    else:
        importer.import_products(json_file, start_from=args.start)

if __name__ == "__main__":
    main()