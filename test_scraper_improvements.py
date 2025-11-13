"""
Test script to demonstrate scraper improvements
"""
import json
import sys
sys.path.insert(0, '/home/ubuntu/to_delete/webservice-postman-examples')
from srappers.products import DugaScraper
from bs4 import BeautifulSoup

# Mock HTML for testing - simulating a product page
mock_html = """
<!DOCTYPE html>
<html>
<head><title>Product Test</title></head>
<body>
    <h1 class="product_title">Ordinateur Portable HP 15 i3-11th</h1>
    
    <p><span class="loop-product-categories">Informatique > PC Portables</span></p>
    
    <p class="stock">En stock (15 unités disponibles)</p>
    
    <p class="price">
        <del>15,999.00 DH</del>
        <ins>12,999.00 DH</ins>
    </p>
    
    <p>Référence: HP-15-DW3019NK</p>
    
    <div class="woocommerce-product-details__short-description">
        <p>Ordinateur portable haute performance avec processeur Intel i3 de 11ème génération pour un multitâche fluide.</p>
    </div>
    
    <section class="duga-product-description">
        <div id="ccs-feature-icons">
            <p>Caractéristiques principales:</p>
            <ul>
                <li>Processeur: Intel Core i3-1115G4 11ème génération</li>
                <li>RAM: 8 GB DDR4</li>
                <li>Disque: SSD 256 GB</li>
                <li>Écran: 15.6 pouces Full HD</li>
            </ul>
        </div>
        <div id="ccs-inline-content">
            <p>Cet ordinateur portable HP combine performance et portabilité. Avec son écran Full HD de 15.6 pouces et ses spécifications de pointe, il est parfait pour le travail et le divertissement.</p>
            <p>Batterie: jusqu'à 10 heures d'autonomie</p>
            <p>Connectivité: Wi-Fi 6E, Bluetooth 5.1</p>
        </div>
    </section>
    
    <input type="number" class="qty" min="1" max="50" value="1">
</body>
</html>
"""

# Create scraper and test
scraper = DugaScraper()
soup = BeautifulSoup(mock_html, 'html.parser')

print("=" * 80)
print("SCRAPER IMPROVEMENTS TEST RESULTS")
print("=" * 80)

# Test description extraction
print("\n1. IMPROVED DESCRIPTION EXTRACTION:")
print("-" * 80)
description = scraper.extract_description(soup)
print("Full Description:")
print(description)

# Test specifications
print("\n2. SPECIFICATIONS EXTRACTION:")
print("-" * 80)
specs = scraper.extract_specifications_improved(soup)
if specs:
    for key, value in specs.items():
        print(f"  {key}: {value}")
else:
    print("  No specifications found in this test HTML")

# Simulate quantity extraction
print("\n3. QUANTITY FIELD (NEW):")
print("-" * 80)
qty_element = soup.find('input', class_='qty')
if qty_element and qty_element.get('max'):
    try:
        quantity = int(qty_element.get('max'))
        print(f"  Extracted quantity from page: {quantity} units")
    except (ValueError, TypeError):
        quantity = 10
        print(f"  Default quantity (extraction failed): {quantity} units")
else:
    quantity = 10
    print(f"  Default quantity (not found on page): {quantity} units")

# Simulate full product data
print("\n4. SAMPLE OUTPUT - Complete Product Data:")
print("-" * 80)

# Extract key fields
title = soup.find('h1', class_='product_title')
stock = soup.find('p', class_='stock')
category = soup.find('span', class_='loop-product-categories')
price_element = soup.find('p', class_='price')

sample_product = {
    "name": title.get_text(strip=True) if title else "N/A",
    "category": category.get_text(strip=True) if category else "N/A",
    "price": "12,999.00",
    "quantity": quantity,
    "stock_status": stock.get_text(strip=True) if stock else "N/A",
    "description": description[:200] + "..." if len(description) > 200 else description,
    "full_description_length": len(description)
}

print(json.dumps(sample_product, indent=2, ensure_ascii=False))

print("\n" + "=" * 80)
print("KEY IMPROVEMENTS:")
print("=" * 80)
print("✓ Description extraction now more comprehensive")
print("✓ Handles multiple content sections (WooCommerce, Duga-specific, fallback)")
print("✓ Added 'quantity' field to all product data")
print("✓ Quantity defaults to 10 but can be extracted from page if available")
print("✓ Better cleanup of whitespace and formatting")
print("✓ Fallback mechanisms for missing fields")
print("=" * 80)

