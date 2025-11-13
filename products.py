import json
import requests
from requests.auth import HTTPBasicAuth
import time
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, SubElement, tostring
import os
import random

from ImageDownloader import ImageDownloader


class ProductImporter:
    def __init__(self, webservice_url, webservice_key):
        self.webservice_url = webservice_url
        self.webservice_key = webservice_key
        self.auth = HTTPBasicAuth(webservice_key, '')
        self.created_products = []
        self.image_downloader = ImageDownloader()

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

    def get_pc_portable_category_id(self):
        """Récupérer l'ID de la catégorie PC portable"""
        if "PC portable" in self.name_to_id_map:
            category_id = self.name_to_id_map["PC portable"]
            print(f"🎯 Catégorie trouvée: PC portable (ID: {category_id})")
            return category_id
        else:
            print("❌ Catégorie 'PC portable' non trouvée")
            return None

    def load_products_from_json(self, json_file):
        """Charger les produits depuis le fichier JSON avec vérification"""
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                products = json.load(f)

            valid_products = []
            for product in products:
                if (
                    product.get('name')
                    and product.get('images')
                    and len(product.get('images', [])) > 0
                    and product.get('price')
                    and product.get('price') > 0
                ):
                    valid_products.append(product)
                else:
                    print(f"⚠️  Produit rejeté: {product.get('name', 'Sans nom')}")

            print(f"✅ {len(valid_products)} produits valides chargés sur {len(products)} total")
            return valid_products

        except Exception as e:
            print(f"❌ Erreur chargement JSON: {e}")
            return []

    def download_and_upload_image(self, image_url, product_id, image_index):
        """Télécharger et uploader une image"""
        try:
            if not image_url or 'http' not in image_url:
                print(f"    ❌ URL image invalide: {image_url}")
                return False

            image_data = self.image_downloader.download_image_with_retry(image_url)

            if not image_data:
                print(f"    ❌ Échec du téléchargement après plusieurs tentatives")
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
                print(f"    ✅ Image {image_index} uploadée avec succès")
                return True
            else:
                print(f"    ❌ Erreur upload ({upload_response.status_code}) : {upload_response.text[:200]}")
                return False

        except Exception as e:
            print(f"    ❌ Erreur image: {e}")
            return False

    def create_xml_product(self, product_data, category_id):
        """Créer le XML complet d'un produit PrestaShop"""
        prestashop = Element('prestashop', {
            'xmlns:xlink': 'http://www.w3.org/1999/xlink'
        })
        product = SubElement(prestashop, 'product')

        # 🔥 CHAMPS CRITIQUES POUR LA VISIBILITÉ
        # Configuration boutique
        id_shop_default = SubElement(product, 'id_shop_default')
        id_shop_default.text = '1'

        # Type de produit
        product_type = SubElement(product, 'product_type')
        product_type.text = 'standard'

        # Visibilité (both = catalogue + recherche)
        visibility = SubElement(product, 'visibility')
        visibility.text = 'both'

        # État du produit
        state = SubElement(product, 'state')
        state.text = '1'

        # 🔥 TRÈS IMPORTANT - Afficher le prix
        show_price = SubElement(product, 'show_price')
        show_price.text = '1'

        # 🔥 TRÈS IMPORTANT - Disponible à la commande
        available_for_order = SubElement(product, 'available_for_order')
        available_for_order.text = '1'

        # Condition du produit
        condition = SubElement(product, 'condition')
        condition.text = 'new'

        # Indexé pour la recherche
        indexed = SubElement(product, 'indexed')
        indexed.text = '1'

        # Produit actif
        active = SubElement(product, 'active')
        active.text = '1'

        # Type de redirection
        redirect_type = SubElement(product, 'redirect_type')
        redirect_type.text = '404'

        # Règle de taxe par défaut
        id_tax_rules_group = SubElement(product, 'id_tax_rules_group')
        id_tax_rules_group.text = '1'

        # Nom du produit
        name = SubElement(product, 'name')
        language_name = SubElement(name, 'language', {'id': '1'})
        language_name.text = product_data['name'][:128]

        # Slug/URL du produit
        link_rewrite = SubElement(product, 'link_rewrite')
        language_lr = SubElement(link_rewrite, 'language', {'id': '1'})
        slug = product_data.get('slug') or product_data['name'].lower()\
            .replace(' ', '-')\
            .replace("'", '-')\
            .replace('"', '-')\
            .replace('/', '-')\
            .replace('\\', '-')
        language_lr.text = slug[:128]

        # Description
        description = SubElement(product, 'description')
        language_desc = SubElement(description, 'language', {'id': '1'})
        desc_text = product_data.get('description', f"Description de {product_data['name']}")
        language_desc.text = desc_text[:8000]

        # Description courte
        description_short = SubElement(product, 'description_short')
        language_short = SubElement(description_short, 'language', {'id': '1'})
        language_short.text = desc_text[:400]

        # Prix
        price = SubElement(product, 'price')
        price.text = str(product_data['price'])

        # Prix de gros
        wholesale_price = SubElement(product, 'wholesale_price')
        wholesale_price.text = str(product_data.get('regular_price', product_data['price']))

        # Catégorie par défaut
        id_category_default = SubElement(product, 'id_category_default')
        id_category_default.text = str(category_id)

        # Référence
        reference = SubElement(product, 'reference')
        reference.text = product_data.get('reference', f"REF{int(time.time())}")[:32]

        # Associations
        associations = SubElement(product, 'associations')
        categories = SubElement(associations, 'categories')
        category = SubElement(categories, 'category')
        category_id_elem = SubElement(category, 'id')
        category_id_elem.text = str(category_id)

        return prestashop

    def create_stock_availability(self, product_id, quantity=10):
        """Crée ou met à jour le stock_available"""
        try:
            # Vérifier si le stock existe déjà
            check_url = f"{self.webservice_url}/api/stock_availables"
            params = {'filter[id_product]': f'[{product_id}]'}
            check_resp = requests.get(check_url, auth=self.auth, params=params, timeout=10)

            if check_resp.status_code == 200:
                root = ET.fromstring(check_resp.content)
                stock_elem = root.find('.//stock_available')
                
                if stock_elem is not None:
                    stock_id = stock_elem.find('id').text
                    # Mettre à jour le stock existant
                    return self.update_stock(stock_id, product_id, quantity)
            
            # Créer un nouveau stock
            return self.create_new_stock(product_id, quantity)
            
        except Exception as e:
            print(f"❌ Erreur gestion stock: {e}")
            return False

    def create_new_stock(self, product_id, quantity):
        """Créer un nouveau stock_available"""
        prestashop = Element('prestashop')
        stock_available = SubElement(prestashop, 'stock_available')
        
        SubElement(stock_available, 'id_product').text = str(product_id)
        SubElement(stock_available, 'id_product_attribute').text = '0'
        SubElement(stock_available, 'id_shop').text = '1'
        SubElement(stock_available, 'id_shop_group').text = '0'
        SubElement(stock_available, 'quantity').text = str(quantity)
        SubElement(stock_available, 'physical_quantity').text = str(quantity)
        SubElement(stock_available, 'reserved_quantity').text = '0'
        SubElement(stock_available, 'depends_on_stock').text = '0'
        SubElement(stock_available, 'out_of_stock').text = '2'  # 2 = autoriser commande
        SubElement(stock_available, 'location').text = ''
        
        xml_string = tostring(prestashop, encoding='utf-8')
        url = f"{self.webservice_url}/api/stock_availables"
        headers = {'Content-Type': 'application/xml'}
        
        response = requests.post(url, auth=self.auth, data=xml_string, headers=headers, timeout=20)
        
        if response.status_code == 201:
            print(f"✅ Stock créé pour produit {product_id}: {quantity}")
            return True
        else:
            print(f"❌ Erreur création stock: {response.status_code}")
            print(f"    Détails: {response.text[:200]}")
            return False

    def update_stock(self, stock_id, product_id, quantity):
        """Mettre à jour un stock_available existant"""
        prestashop = Element('prestashop')
        stock_available = SubElement(prestashop, 'stock_available')
        
        SubElement(stock_available, 'id').text = str(stock_id)
        SubElement(stock_available, 'id_product').text = str(product_id)
        SubElement(stock_available, 'id_product_attribute').text = '0'
        SubElement(stock_available, 'id_shop').text = '1'
        SubElement(stock_available, 'id_shop_group').text = '0'
        SubElement(stock_available, 'quantity').text = str(quantity)
        SubElement(stock_available, 'physical_quantity').text = str(quantity)
        SubElement(stock_available, 'reserved_quantity').text = '0'
        SubElement(stock_available, 'depends_on_stock').text = '0'
        SubElement(stock_available, 'out_of_stock').text = '2'
        
        xml_string = tostring(prestashop, encoding='utf-8')
        url = f"{self.webservice_url}/api/stock_availables/{stock_id}"
        headers = {'Content-Type': 'application/xml'}
        
        response = requests.put(url, auth=self.auth, data=xml_string, headers=headers, timeout=20)
        
        if response.status_code == 200:
            print(f"✅ Stock mis à jour (id={stock_id}) → Produit {product_id}: {quantity}")
            return True
        else:
            print(f"❌ Erreur mise à jour stock: {response.status_code}")
            print(f"    Détails: {response.text[:200]}")
            return False

    def create_product(self, product_data, category_id):
        """Créer un produit complet dans PrestaShop"""
        xml_data = self.create_xml_product(product_data, category_id)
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

                    # Créer ou mettre à jour le stock (utiliser la quantité du produit ou défaut 10)
                    quantity = product_data.get('quantity', 10)
                    stock_success = self.create_stock_availability(product_id, quantity=quantity)
                    if not stock_success:
                        print(f"⚠️  Attention: Problème avec le stock pour le produit {product_id}")

                    # Uploader les images
                    images = product_data.get('images', [])
                    if images:
                        print(f"    📸 Upload de {len(images[:3])} images...")
                        success_count = 0
                        for i, image_url in enumerate(images[:3]):
                            if self.download_and_upload_image(image_url, product_id, i):
                                success_count += 1
                            time.sleep(random.uniform(2, 4))
                        print(f"    ✅ {success_count}/{len(images[:3])} images uploadées avec succès")

                    return product_id

                except Exception as e:
                    print(f"❌ Erreur parsing réponse: {e}")
                    return None
            else:
                print(f"❌ Erreur création produit: {response.status_code}")
                print(f"    Détails: {response.text[:300]}")
                return None

        except Exception as e:
            print(f"❌ Erreur création produit: {e}")
            return None

    def import_products(self, json_file, limit=None, start_from=0):
        """Importer les produits avec gestion complète"""
        if not self.load_category_mapping():
            return

        category_id = self.get_pc_portable_category_id()
        if not category_id:
            return

        products = self.load_products_from_json(json_file)
        if not products:
            return

        if limit:
            products = products[start_from:start_from + limit]
            print(f"🚧 MODE TEST: {limit} produits à partir de {start_from}")

        print(f"🎯 Import vers catégorie: PC portable (ID: {category_id})")
        print("=" * 60)

        created_products = []
        failed_products = []

        for i, product_data in enumerate(products, 1):
            print(f"\n📦 Produit {i}/{len(products)} (Global: {start_from + i})")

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

            delay = random.uniform(3, 6)
            print(f"⏳ Pause de {delay:.1f}s...")
            time.sleep(delay)

        print("\n" + "=" * 60)
        print("✅ IMPORT TERMINÉ!")
        print("=" * 60)
        print(f"📊 Produits créés: {len(created_products)}")
        print(f"❌ Échecs: {len(failed_products)}")
        print(f"🎯 Total traités: {len(products)}")

        report = {
            'timestamp': time.time(),
            'created_products': created_products,
            'failed_products': failed_products,
            'total_processed': len(products),
            'next_start': start_from + len(products)
        }

        with open('import_report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        print("💾 Rapport sauvegardé: import_report.json")
        
        if len(products) > 0:
            print(f"➡️  Pour continuer: python products.py --start {start_from + len(products)}")


def main():
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, help='Limiter le nombre de produits')
    parser.add_argument('--start', type=int, default=0, help='Commencer à partir de')
    args = parser.parse_args()

    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"

    importer = ProductImporter(WEBSERVICE_URL, WEBSERVICE_KEY)
    json_file = "iris_products_FILTRES.json"

    if args.limit:
        importer.import_products(json_file, limit=args.limit, start_from=args.start)
    else:
        importer.import_products(json_file, start_from=args.start)


if __name__ == "__main__":
    main()