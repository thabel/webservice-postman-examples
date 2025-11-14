import requests
from bs4 import BeautifulSoup
import json
import re
import time
import os
from urllib.parse import urljoin
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DugaScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def extract_price(self, price_text):
        """Extrait le prix numérique d'un texte"""
        if not price_text:
            return None
        # Remove currency and non-breaking space
        price_text = price_text.replace('DH', '').replace('\xa0', '')
        # Convert format "5.709,00" to "5709.00"
        price_text = price_text.replace('.', '').replace(',', '.')
        # Find numbers with decimal points
        matches = re.findall(r'\d+\.?\d*', price_text)
        if matches:
            # Take the last price (usually the current price)
            try:
                return float(matches[-1])
            except ValueError:
                return None
        return None
    
    def extract_product_data(self, url):
        """Extrait les données du produit depuis l'URL"""
        try:
            logger.info(f"Scraping du produit: {url}")
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extraction des données principales
            product_data = {
                'url': url,
                'scraped_at': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Nom du produit
            title_element = soup.find('h1', class_='product_title')
            if title_element:
                product_data['name'] = title_element.get_text(strip=True)
            
            # Référence (SKU) - Check multiple locations
            reference_element = soup.find('p', string=re.compile(r'Référence:', re.IGNORECASE))
            if reference_element:
                product_data['reference'] = reference_element.get_text(strip=True).replace('Référence:', '').strip()
            else:
                # Try alternative location in duga-product-variations-brand
                refs_parent = soup.find('div', class_='duga-product-variations-brand')
                if refs_parent:
                    ref_p = refs_parent.find('p')
                    if ref_p:
                        product_data['reference'] = ref_p.get_text(strip=True).replace('Référence:', '').strip()
            
            # Catégorie
            category_element = soup.find('span', class_='loop-product-categories')
            if category_element:
                product_data['category'] = category_element.get_text(strip=True)
            
            # Prix
            price_element = soup.find('p', class_='price')
            if price_element:
                # Prix régulier
                regular_price_element = price_element.find('del')
                if regular_price_element:
                    product_data['regular_price'] = self.extract_price(regular_price_element.get_text())
                
                # Prix de vente
                sale_price_element = price_element.find('ins')
                if sale_price_element:
                    product_data['sale_price'] = self.extract_price(sale_price_element.get_text())
                else:
                    # Si pas de prix de vente, utiliser le prix régulier
                    current_price = price_element.find('span', class_='woocommerce-Price-amount')
                    if current_price:
                        product_data['sale_price'] = self.extract_price(current_price.get_text())
            
            # Disponibilité
            stock_element = soup.find('p', class_='stock')
            if stock_element:
                stock_text = stock_element.get_text(strip=True)
                product_data['in_stock'] = 'En stock' in stock_text
                product_data['stock_status'] = stock_text

            # Quantité - Par défaut 10, peut être extrait si disponible sur la page
            product_data['quantity'] = 10  # Valeur par défaut
            # Essayer d'extraire la quantité réelle si disponible
            qty_element = soup.find('input', class_='qty')
            if qty_element and qty_element.get('max'):
                try:
                    product_data['quantity'] = int(qty_element.get('max'))
                except (ValueError, TypeError):
                    product_data['quantity'] = 10

            # Description courte
            short_desc_element = soup.find('div', class_='woocommerce-product-details__short-description')
            if short_desc_element:
                product_data['short_description'] = short_desc_element.get_text(strip=True)
            
            # Images
            product_data['images'] = self.extract_images(soup)
            
            # Spécifications techniques - version améliorée
            product_data['specifications'] = self.extract_specifications_improved(soup)
            
            # Description complète
            product_data['description'] = self.extract_description(soup)
            
            # Marque
            brand_element = soup.find('span', class_='yith-wcbr-brands-logo')
            if brand_element:
                brand_link = brand_element.find('a')
                if brand_link:
                    product_data['brand'] = brand_link.get('title', '').replace('Liste des produits de la marque ', '')
            
            logger.info(f"Produit scrapé avec succès: {product_data.get('name', 'Unknown')}")
            return product_data
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping de {url}: {str(e)}")
            return None
    
    def extract_images(self, soup):
        """Extrait les URLs des images du produit"""
        images = []
        
        # Images principales
        gallery_elements = soup.find_all('div', class_='woocommerce-product-gallery__image')
        for element in gallery_elements:
            img = element.find('img')
            if img and img.get('data-src'):
                images.append(img['data-src'])
            elif img and img.get('src'):
                images.append(img['src'])
        
        # Éliminer les doublons
        out =  list(set(images))
        out.reverse()  # Pour garder l'ordre d'apparition
        return out
    
    def extract_specifications_improved(self, soup):
        """Extrait les spécifications techniques de la structure ul.duga-product-specs-attributes"""
        specs = {}
        
        # Recherche de la liste des spécifications
        specs_list = soup.find('ul', class_='duga-product-specs-attributes')
        
        if specs_list:
            # Parcourir chaque élément de spécification
            spec_items = specs_list.find_all('li', class_='duga-product-specs-attribute')
            
            for item in spec_items:
                # Extraire le nom de la caractéristique (h6)
                spec_name_element = item.find('h6')
                if spec_name_element:
                    spec_name = spec_name_element.get_text(strip=True)
                    
                    # Extraire les valeurs (contenu des li dans ul)
                    values = []
                    value_list = item.find('ul')
                    if value_list:
                        value_items = value_list.find_all('li')
                        for value_item in value_items:
                            # Extraire le texte de chaque valeur
                            value_text = value_item.get_text(strip=True)
                            if value_text:
                                values.append(value_text)
                    
                    # Stocker dans le dictionnaire
                    if spec_name and values:
                        if len(values) == 1:
                            specs[spec_name] = values[0]
                        else:
                            specs[spec_name] = values
        
        return specs
    
    def extract_specifications(self, soup):
        """Ancienne méthode pour compatibilité"""
        return self.extract_specifications_improved(soup)
    
    def extract_description(self, soup):
        """Extrait la description complète du produit"""
        description_parts = []

        # 1. Description courte WooCommerce
        short_desc = soup.find('div', class_='woocommerce-product-details__short-description')
        if short_desc:
            short_text = short_desc.get_text(strip=True)
            if short_text:
                description_parts.append(short_text)

        # 2. Section "À propos du produit" - Duga specific
        about_section = soup.find('section', class_='duga-product-description')
        if about_section:
            # Feature icons section
            feature_icons = about_section.find('div', id='ccs-feature-icons')
            if feature_icons:
                feature_text = feature_icons.get_text(strip=True)
                if feature_text:
                    description_parts.append(feature_text)

            # Inline content section
            inline_content = about_section.find('div', id='ccs-inline-content')
            if inline_content:
                # Extract all text content including paragraphs
                for p in inline_content.find_all(['p', 'div']):
                    p_text = p.get_text(strip=True)
                    if p_text and p_text not in description_parts:
                        description_parts.append(p_text)

        # 3. Fallback: Extract from product tabs or additional sections
        if len(description_parts) == 0:
            # Try to find description in tabs or other sections
            desc_tab = soup.find('div', class_='tab-content')
            if desc_tab:
                tab_text = desc_tab.get_text(strip=True)
                if tab_text:
                    description_parts.append(tab_text)

        # Join all parts with double newline for readability
        full_description = '\n\n'.join(description_parts)

        # Clean up extra whitespace
        full_description = '\n\n'.join([line.strip() for line in full_description.split('\n\n') if line.strip()])

        return full_description if full_description else "Produit non disponible"
    
    def scrape_multiple_products(self, urls, output_file='products_data.json'):
        """Scrape plusieurs produits et sauvegarde dans un fichier JSON"""
        products = []
        
        for i, url in enumerate(urls, 1):
            logger.info(f"Scraping du produit {i}/{len(urls)}")
            product_data = self.extract_product_data(url)
            if product_data:
                products.append(product_data)
            # Pause pour éviter de surcharger le serveur
            time.sleep(2)
        
        # Sauvegarde dans le fichier JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        
        logger.info(f"{len(products)} produits sauvegardés dans {output_file}")
        return products

def main():
    scraper = DugaScraper()
    
    # Liste des URLs à scraper
    urls = [
        # "https://duga.ma/pc-portable/ordinateur-portable-hp-15-dw3019nk-i3-11th-2r0n2ea/",
        # Ajoutez d'autres URLs ici
        # "https://duga.ma/pc-portable/dell-ordinateur-portable-pro-16-pc16250-intel-core-5-120u-8-go-512-go-ssd-ubuntu-gris-36m-dp16-c5-fd/"
    # "https://duga.ma/pc-portable/lenovo-ordinateur-portable-thinkpad-x1-carbon-14-ultra-7-32gb-1tb-ssd-w11p-21kc001sfe/"
    # "https://duga.ma/pc-portable/asus-ordinateur-portable-zenbook-duo-ux8406ca-14-u9-oled-wqxga-32go-2to-ssd-w11h-double-ecran-tactile-et-clavier-detachable-90nb14x1-m003a0/"
    
    # "https://duga.ma/ordinateurs/pc-de-bureau/dell-ordinateur-tout-en-un-pro-24-qc24251-intel-i5-14500t-8go-512-go-ssd-wifi-bluetooth-ubuntu-noir-36m-dl-qc24251-aio/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/lenovo-ordinateur-tout-en-un-thinkcentre-neo-50a-24-aio-gen-5-intel-5-16gb-512-gb-ssd-freedos-12sc000qfm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-lenovo-thinkcentre-neo-50t-gen-5-i5-14th-12ud00byfm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-plus-ebt2250-tour-ultra-7-s2-dl-ebt2250-rtx8gb/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-hp-pro-400-g9-tour-ecran-hp-p22v-99q96et/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-vostro-3030-mt-14th-i5-vostrodt3030-i5-fd/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-lenovo-thinkcentre-neo-50t-gen-5-i7-14th-12ud009xfm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-lenovo-thinkcentre-neo-50t-gen-5-i5-13th-12ud00bufm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-vostro-dt-3888-i5-10th-n603vd3888emea01/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-vostro-3030-mt-14th-i7-n2016vdt3030mt_ubu/"
#  "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-gaming-msi-mag-shield-m301-i5-14th-ecran-msi-mp223-22-fhd-bu_msi3013/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-gaming-msi-mag-shield-m301-i7-14th-ecran-msi-mp223-22-fhd-bu_msi3012/"
    # "https://duga.ma/ordinateurs/serveurs/serveur-dell-poweredge-r760xs-emea_per760xs1flexi_/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-lenovo-thinkcentre-neo-50q-gen-4-tiny-12ln005sfm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-hp-pro-290-g9-tour-ecran-hp-p22v-g5-a55a1et/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-hp-pro-400-g9-tour-ecran-hp-p22v-99n22et/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-optiplex-7020-mt-14th-i7-dl-op7020plus-i7-fd/",
# "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-dell-vostro-3910-12th-i7-tour-n7610vdt3910emea_ubu/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-lenovo-thinkcentre-neo-50t-g5-12ud0095fm/"
    # "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-hp-pro-tower-400-g9-i7-13th-99q83et/",
    # "https://duga.ma/ordinateurs/moniteur-asus-34-led-rog-strix-xg349c-4711081024064/", 

    "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-gaming-razer-tomahawk-atk-i7-14th-bu_msi3080/",
    "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-hp-pro-tour-290-g9-ecran-hp-p22v-22-6u6x1es/",
    "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-gaming-msi-mag-shield-m301-i5-14th-bu_msi3013/",
    "https://duga.ma/ordinateurs/pc-de-bureau/unite-central/ordinateur-de-bureau-gaming-msi-mag-shield-m301-i7-14th-bu_msi3012/",
    "https://duga.ma/ordinateurs/pc-de-bureau/unite-centrale-avec-ecran/ordinateur-de-bureau-hp-pro-400-g9-mt-5j324es/",

    ]
    
    # Scraping des produits
    products = scraper.scrape_multiple_products(urls)
    
    # Afficher un résumé
    print(f"\nScraping terminé. {len(products)} produits sauvegardés.")
    
    if products:
        print(f"\nExemple de données extraites pour le premier produit:")
        first_product = products[0]
        print(f"Nom: {first_product.get('name', 'N/A')}")
        print(f"Référence: {first_product.get('reference', 'N/A')}")
        print(f"Prix: {first_product.get('sale_price', 'N/A')} DH")
        print(f"Spécifications extraites: {len(first_product.get('specifications', {}))}")
        
        # Afficher quelques spécifications
        specs = first_product.get('specifications', {})
        if specs:
            print("\nQuelques spécifications:")
            for i, (key, value) in enumerate(list(specs.items())[:5]):
                print(f"  {key}: {value}")

if __name__ == "__main__":
    main()