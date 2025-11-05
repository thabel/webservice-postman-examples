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
            
            # Référence (SKU)
            reference_element = soup.find('p', string=re.compile(r'Référence:', re.IGNORECASE))
            if reference_element:
                product_data['reference'] = reference_element.get_text(strip=True).replace('Référence:', '').strip()
            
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
            
            # Description courte
            short_desc_element = soup.find('div', class_='woocommerce-product-details__short-description')
            if short_desc_element:
                product_data['short_description'] = short_desc_element.get_text(strip=True)
            
            # Images
            product_data['images'] = self.extract_images(soup)
            
            # Spécifications techniques
            product_data['specifications'] = self.extract_specifications(soup)
            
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
        return list(set(images))
    
    def extract_specifications(self, soup):
        """Extrait les spécifications techniques"""
        specs = {}
        
        # Section spécifications
        specs_section = soup.find('section', class_='duga-product-description')
        if specs_section:
            # Recherche des tables de spécifications
            tables = specs_section.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['th', 'td'])
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True)
                        value = cells[1].get_text(strip=True)
                        if key and value:
                            specs[key] = value
        
        # Section fiche technique
        tech_specs_section = soup.find('section', id='specifications')
        if tech_specs_section:
            attributes = tech_specs_section.find_all('li', class_='duga-product-specs-attribute')
            for attr in attributes:
                h6 = attr.find('h6')
                if h6:
                    key = h6.get_text(strip=True)
                    values = []
                    ul = attr.find('ul')
                    if ul:
                        li_items = ul.find_all('li')
                        for li in li_items:
                            values.append(li.get_text(strip=True))
                    if values:
                        specs[key] = values if len(values) > 1 else values[0]
        
        return specs
    
    def extract_description(self, soup):
        """Extrait la description complète du produit"""
        description_parts = []
        
        # Description courte
        short_desc = soup.find('div', class_='woocommerce-product-details__short-description')
        if short_desc:
            description_parts.append(short_desc.get_text(strip=True))
        
        # Section "À propos du produit"
        about_section = soup.find('section', class_='duga-product-description')
        if about_section:
            # Prendre le texte des différentes sections
            feature_icons = about_section.find('div', id='ccs-feature-icons')
            if feature_icons:
                description_parts.append(feature_icons.get_text(strip=True))
            
            inline_content = about_section.find('div', id='ccs-inline-content')
            if inline_content:
                description_parts.append(inline_content.get_text(strip=True))
        
        return '\n\n'.join(description_parts)
    
    def scrape_multiple_products(self, urls, output_file='products_data.json'):
        """Scrape plusieurs produits et sauvegarde dans un fichier JSON"""
        products = []
        
        for url in urls:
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
    
    # Liste des URLs à scraper (vous pouvez modifier cette liste)
    urls = [
        "https://duga.ma/pc-portable/ordinateur-portable-hp-15-dw3019nk-i3-11th-2r0n2ea/",
        # Ajoutez d'autres URLs ici
    ]
    
    # Scraping des produits
    products = scraper.scrape_multiple_products(urls)
    
    print(f"Scraping terminé. {len(products)} produits sauvegardés.")

if __name__ == "__main__":
    main()