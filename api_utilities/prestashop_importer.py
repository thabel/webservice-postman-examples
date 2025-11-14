#!/usr/bin/env python3
import json
import requests
from requests.auth import HTTPBasicAuth
import time
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, SubElement, fromstring, tostring
import os
import random
import re
from PIL import Image
import io

from FeatureMatcher import FeatureMatcher
from constants import SPEC_KEY_MAPPING

class FeatureManager:
    def __init__(self, webservice_url, webservice_key):
        self.webservice_url = webservice_url
        self.webservice_key = webservice_key
        self.auth = HTTPBasicAuth(webservice_key, '')
        self.features_data = self.load_features_data()
        self.spec_key_mapping = SPEC_KEY_MAPPING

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
        feature_mapping = self.features_data["features"]
        
        for spec_key, spec_value in specifications.items():
            normalized_key = self.spec_key_mapping.get(spec_key)
            
            if normalized_key is None and spec_key not in self.spec_key_mapping:
                normalized_key = spec_key
            
            if normalized_key is None:
                print(f"    ⏭️  Feature ignorée (non supportée): {spec_key}")
                continue
            
            feature_id = feature_mapping.get(normalized_key)
            
            if feature_id and feature_id in self.features_data["feature_values"]:
                feature_value_id = self.find_feature_value_id(feature_id, spec_value)
                
                if feature_value_id:
                    feature_associations.append({
                        'id': feature_id,
                        'id_feature_value': feature_value_id
                    })
                    print(f"    ✅ Feature mappée: {spec_key} -> {spec_value}")
                else:
                    print(f"    ⚠️  Valeur non trouvée pour {spec_key}: {spec_value}")
                    
                # Si c'est un disque dur, on essaie aussi de mapper le stockage
                if normalized_key == "Type de disques durs":
                    storage_id = feature_mapping.get("Stockage")
                    if storage_id:
                        storage_value_id = self.find_feature_value_id(storage_id, spec_value)
                        if storage_value_id:
                            feature_associations.append({
                                'id': storage_id,
                                'id_feature_value': storage_value_id
                            })
                            print(f"    ✅ Stockage mappé automatiquement: {spec_value}")
            else:
                print(f"    ⚠️  Feature non trouvée: {spec_key} → {normalized_key}")
        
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
        matcher = FeatureMatcher()
        result = matcher.fuzzy_match_feature(feature_id, spec_value)
        return result
    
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
        for lang_id in [1, 3]:  # Support français et anglais
            language = SubElement(link_rewrite, 'language', {'id': str(lang_id)})
            language.text = product_data.get('slug', 'produit')[:128]
        
        # 8. Name (requis) - avec structure langue
        name = SubElement(product, 'name')
        for lang_id in [1, 3]:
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
        for lang_id in [1, 3]:
            language = SubElement(description, 'language', {'id': str(lang_id)})
            desc_text = product_data.get('description', f"Description de {product_data['name']}")
            language.text = desc_text[:8000]
        
        # Description courte
        description_short = SubElement(product, 'description_short')
        for lang_id in [1, 3]:
            language = SubElement(description_short, 'language', {'id': str(lang_id)})
            short_desc = product_data.get('description', '')[:400]
            language.text = short_desc if short_desc else f"Produit de qualité {product_data['name']}"
        
        # Wholesale price
        wholesale_price = SubElement(product, 'wholesale_price')
        wholesale_price.text = str(product_data.get('regular_price', product_data['price']))
        
        # Reference
        reference = SubElement(product, 'reference')
        ref = product_data.get('reference')
        if not ref:
            raise ValueError("La référence du produit est requise")
           # fin d'execution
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

            # Convertir et optimiser l'image
            processed_image = self._process_image(image_data)
            if not processed_image:
                print(f"    ❌ Impossible de traiter l'image")
                return False

            filename = f"temp_image_{product_id}_{image_index}.jpg"
            with open(filename, 'wb') as f:
                f.write(processed_image)

            upload_url = f"{self.webservice_url}/api/images/products/{product_id}"
            with open(filename, 'rb') as f:
                files = {'image': (f'product_{image_index}.jpg', f, 'image/jpeg')}
                upload_response = requests.post(upload_url, auth=self.auth, files=files, timeout=30)

            os.remove(filename)

            if upload_response.status_code in (200, 201):
                print(f"    ✅ Image {image_index} uploadée")
                return True
            else:
                print(f"    ❌ Erreur upload ({upload_response.status_code}): {upload_response.text}")
                return False

        except Exception as e:
            print(f"    ❌ Erreur: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _process_image(self, image_data):
        """Convertir et optimiser l'image pour PrestaShop"""
        try:
            # Ouvrir l'image avec PIL
            img = Image.open(io.BytesIO(image_data))
            
            # Convertir en RGB (enlève l'alpha channel si présent)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Redimensionner si trop grande (max 2000px)
            max_size = 2000
            if img.width > max_size or img.height > max_size:
                img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                print(f"    🔄 Image redimensionnée: {img.size}")
            
            # Sauvegarder en JPEG optimisé
            output = io.BytesIO()
            img.save(output, format='JPEG', quality=85, optimize=True)
            output.seek(0)
            
            return output.read()
            
        except Exception as e:
            print(f"    ⚠️ Erreur traitement image: {e}")
            return None

    def get_stock_available_id(self,product_id):
        url = f"{self.webservice_url}/api/stock_availables/?filter[id_product]={product_id}"
        response = requests.get(url, auth=self.auth)
        if response.status_code != 200:
            print(f"❌ Erreur récupération stock_available ID: {response.status_code}")
            return None
        tree = fromstring(response.content)
        stock_available_element = tree.find('.//stock_available')
        stock_id = stock_available_element.attrib['id']
        return stock_id

    def update_product_quantity(self,stock_id, new_quantity):
        url = f"{self.webservice_url}/api/stock_availables/{stock_id}"
        # Get current stock_available XML
        response = requests.get(url, auth=self.auth)
        tree = fromstring(response.content)
        
        quantity_tag = tree.find('.//quantity')
        quantity_tag.text = str(new_quantity)
        
        # Convert XML to string
        updated_xml = tostring(tree, encoding='utf-8')
        
        headers = {'Content-Type': 'application/xml'}
        response = requests.put(url, auth=self.auth, data=updated_xml, headers=headers)
        return response.status_code, response.content

    def update_stock_availability(self, product_id, quantity=10):
        """Créer le stock pour le produit"""
        try:
            stock_id = self.get_stock_available_id(product_id)
            if not stock_id:
                print(f"❌ Stock disponible non trouvé pour le produit ID {product_id}")
                return False
            
            status_code, response_content = self.update_product_quantity(stock_id, quantity)
            if status_code in (200, 201):
                print(f"✅ Stock mis à jour pour le produit ID {product_id} à {quantity}")
                return True
            else:
                print(f"❌ Erreur mise à jour stock: {status_code}")
                print(f"    Détails: {response_content.decode('utf-8')}")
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
                    stock_success = self.update_stock_availability(product_id)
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
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                response = requests.get(image_url, headers=headers, timeout=30, verify=True)
                response.raise_for_status()
                
                # Vérifier que c'est bien une image
                content_type = response.headers.get('content-type', '').lower()
                if 'image' in content_type or any(ext in image_url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']):
                    print(f"    📥 Image téléchargée: {len(response.content)} bytes")
                    return response.content
                else:
                    print(f"    ⚠️ Content-Type inattendu: {content_type}")
                    
            except Exception as e:
                print(f"    ⚠️ Tentative {attempt + 1}/{max_retries} échouée: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)
        
        return None
    
def main():
    import argparse
    is_checked= input("have you checked image order ? y or n: ")
    is_category_checked= input("have you checked category mapping file name_to_id_map.json ? y or n: ")
    if is_category_checked.lower() != 'y':
        print("please check category mapping file name_to_id_map.json before running the script")
        return
    if is_checked.lower() != 'y':
        print("please check image order before running the script")
        return
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, help='Limiter le nombre de produits')
    parser.add_argument('--start', type=int, default=0, help='Commencer à partir de')
    args = parser.parse_args()

    WEBSERVICE_URL = "https://laboiteatech.ma/"
    WEBSERVICE_KEY = "CLEWEBSERVICE123ADMIN&LAB&MA&TH!"

    importer = DugaSynopsisImporter(WEBSERVICE_URL, WEBSERVICE_KEY)
    json_file = "products_data.json"

    if args.limit:
        importer.import_products(json_file, limit=args.limit, start_from=args.start)
    else:
        importer.import_products(json_file, start_from=args.start)
    # Done inserting rewrite products_data.json with empty json array .
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump([], f, ensure_ascii=False, indent=4)
    

if __name__ == "__main__":
    main()