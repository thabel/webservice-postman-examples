"""
Test file for PrestaShop Product Creation via Webservice API
Tests product insertion with realistic sample data
"""

import requests
from requests.auth import HTTPBasicAuth
import xml.etree.ElementTree as ET
from xml.etree.ElementTree import Element, SubElement, tostring
import time
import json
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

# ============================================================================
# TEST DATA GENERATION
# ============================================================================

@dataclass
class TestProduct:
    """Test product data structure"""
    name: str
    reference: str
    price: float
    regular_price: float
    category_id: int
    description: str
    short_description: str
    slug: Optional[str] = None
    quantity: int = 10
    tax_rules_group_id: int = 1
    id_shop_default: int = 1
    condition: str = "new"
    visibility: str = "both"
    active: bool = True
    is_indexed: bool = True


class TestDataFactory:
    """Factory to generate test products"""

    @staticmethod
    def create_laptop_products() -> List[TestProduct]:
        """Generate test laptop products"""
        return [
            TestProduct(
                name="HP Pavilion 15-dw3000 | Laptop Intel Core i5 11th Gen",
                reference="HP-PAV-15-DW3000",
                price=4999.99,
                regular_price=5999.99,
                category_id=1,  # PC Portable
                description="Powerful laptop with Intel Core i5 11th generation processor, 8GB RAM, 512GB SSD. Perfect for daily work and entertainment.",
                short_description="HP Pavilion 15 - Intel i5 11th Gen",
                quantity=5
            ),
            TestProduct(
                name="Dell XPS 13 Plus | Ultrabook 13.3 FHD Display",
                reference="DELL-XPS-13-PLUS",
                price=8499.00,
                regular_price=9999.00,
                category_id=1,
                description="Ultra-thin ultrabook with FHD display, Intel Core i7, 16GB RAM, 512GB NVMe SSD. Premium design and performance.",
                short_description="Dell XPS 13 Plus Ultrabook",
                quantity=3
            ),
            TestProduct(
                name="Lenovo ThinkPad E15 | Business Laptop Intel i7",
                reference="LENOVO-TP-E15",
                price=6499.50,
                regular_price=7500.00,
                category_id=1,
                description="Professional business laptop with long battery life, Intel Core i7 11th Gen, 16GB RAM, 512GB SSD. Ideal for professionals.",
                short_description="Lenovo ThinkPad E15 Business",
                quantity=7
            ),
            TestProduct(
                name="ASUS ROG Gaming Laptop | RTX 3060 | 16GB RAM",
                reference="ASUS-ROG-GAMING",
                price=12999.99,
                regular_price=14999.99,
                category_id=1,
                description="High-performance gaming laptop with NVIDIA RTX 3060, Intel i7-11800H, 16GB RAM, 1TB SSD, 144Hz display. Next-level gaming.",
                short_description="ASUS ROG Gaming - RTX 3060",
                quantity=2
            ),
            TestProduct(
                name="Apple MacBook Pro 14\" | M1 Pro Chip",
                reference="APPLE-MBP-14-M1",
                price=16999.00,
                regular_price=18999.00,
                category_id=1,
                description="Premium MacBook with M1 Pro chip, 16GB unified memory, 512GB SSD, 14.2\" display. Professional-grade performance.",
                short_description="MacBook Pro 14\" M1 Pro",
                quantity=1
            ),
        ]

    @staticmethod
    def create_custom_product(
        name: str,
        reference: str,
        price: float,
        regular_price: float,
        description: str,
        category_id: int = 1
    ) -> TestProduct:
        """Create a single custom test product"""
        return TestProduct(
            name=name,
            reference=reference,
            price=price,
            regular_price=regular_price,
            category_id=category_id,
            description=description,
            short_description=description[:100] + "..." if len(description) > 100 else description,
            quantity=10
        )


# ============================================================================
# PRESTASHOP API CLIENT
# ============================================================================

class PrestaShopAPIClient:
    """Client for PrestaShop Webservice API"""

    def __init__(self, base_url: str, api_key: str):
        """
        Initialize PrestaShop API client

        Args:
            base_url: Base URL of PrestaShop store (e.g., http://localhost:8001)
            api_key: PrestaShop webservice API key
        """
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.auth = HTTPBasicAuth(api_key, '')
        self.session = requests.Session()
        self.session.auth = self.auth
        self.session.headers.update({'Content-Type': 'application/xml'})

    def create_product_xml(self, product: TestProduct) -> bytes:
        """
        Create XML product structure for PrestaShop

        Args:
            product: TestProduct instance

        Returns:
            XML bytes ready to send to API
        """
        prestashop = Element('prestashop', {
            'xmlns:xlink': 'http://www.w3.org/1999/xlink'
        })
        prod = SubElement(prestashop, 'product')

        # Essential fields for visibility
        SubElement(prod, 'id_shop_default').text = str(product.id_shop_default)
        SubElement(prod, 'product_type').text = 'standard'
        SubElement(prod, 'visibility').text = product.visibility
        SubElement(prod, 'state').text = '1'
        SubElement(prod, 'show_price').text = '1'
        SubElement(prod, 'available_for_order').text = '1'
        SubElement(prod, 'condition').text = product.condition
        SubElement(prod, 'indexed').text = '1' if product.is_indexed else '0'
        SubElement(prod, 'active').text = '1' if product.active else '0'
        SubElement(prod, 'redirect_type').text = '404'
        SubElement(prod, 'id_tax_rules_group').text = str(product.tax_rules_group_id)

        # Product name (multilingual)
        name_elem = SubElement(prod, 'name')
        name_lang = SubElement(name_elem, 'language', {'id': '1'})
        name_lang.text = product.name[:128]

        # Product slug (URL-friendly)
        link_rewrite = SubElement(prod, 'link_rewrite')
        link_lang = SubElement(link_rewrite, 'language', {'id': '1'})
        slug = product.slug or product.name.lower().replace(' ', '-').replace('|', '-')
        link_lang.text = slug[:128]

        # Description
        description = SubElement(prod, 'description')
        desc_lang = SubElement(description, 'language', {'id': '1'})
        desc_lang.text = product.description[:8000]

        # Short description
        short_desc = SubElement(prod, 'description_short')
        short_lang = SubElement(short_desc, 'language', {'id': '1'})
        short_lang.text = product.short_description[:400]

        # Prices
        SubElement(prod, 'price').text = str(product.price)
        SubElement(prod, 'wholesale_price').text = str(product.regular_price)

        # Category
        SubElement(prod, 'id_category_default').text = str(product.category_id)

        # Reference/SKU
        SubElement(prod, 'reference').text = product.reference[:32]

        # Associations (category)
        associations = SubElement(prod, 'associations')
        categories = SubElement(associations, 'categories')
        category = SubElement(categories, 'category')
        category_id = SubElement(category, 'id')
        category_id.text = str(product.category_id)

        return tostring(prestashop, encoding='utf-8')

    def create_stock_xml(self, product_id: int, quantity: int) -> bytes:
        """Create stock_available XML"""
        prestashop = Element('prestashop')
        stock = SubElement(prestashop, 'stock_available')

        SubElement(stock, 'id_product').text = str(product_id)
        SubElement(stock, 'id_product_attribute').text = '0'
        SubElement(stock, 'id_shop').text = '1'
        SubElement(stock, 'id_shop_group').text = '0'
        SubElement(stock, 'quantity').text = str(quantity)
        SubElement(stock, 'physical_quantity').text = str(quantity)
        SubElement(stock, 'reserved_quantity').text = '0'
        SubElement(stock, 'depends_on_stock').text = '0'
        SubElement(stock, 'out_of_stock').text = '2'

        return tostring(prestashop, encoding='utf-8')

    def create_product(self, product: TestProduct) -> Optional[int]:
        """
        Create a product in PrestaShop

        Args:
            product: TestProduct instance

        Returns:
            Product ID if successful, None otherwise
        """
        try:
            xml_data = self.create_product_xml(product)
            url = f"{self.base_url}/api/products"

            print(f"📦 Creating: {product.name[:50]}...")
            print(f"   Reference: {product.reference}")
            print(f"   Price: {product.price} DH")

            response = self.session.post(url, data=xml_data, timeout=30)

            if response.status_code == 201:
                try:
                    root = ET.fromstring(response.content)
                    product_id = root.find('product/id').text
                    print(f"✅ Product created successfully! ID: {product_id}")

                    # Create stock
                    if self.create_stock(int(product_id), product.quantity):
                        print(f"✅ Stock created: {product.quantity} units")

                    return int(product_id)
                except Exception as e:
                    print(f"❌ Error parsing response: {e}")
                    return None
            else:
                print(f"❌ Error creating product: {response.status_code}")
                print(f"   Response: {response.text[:300]}")
                return None

        except Exception as e:
            print(f"❌ Error: {e}")
            return None

    def create_stock(self, product_id: int, quantity: int) -> bool:
        """Create stock_available for product"""
        try:
            xml_data = self.create_stock_xml(product_id, quantity)
            url = f"{self.base_url}/api/stock_availables"

            response = self.session.post(url, data=xml_data, timeout=20)

            if response.status_code == 201:
                return True
            else:
                print(f"⚠️  Stock creation failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"⚠️  Stock error: {e}")
            return False

    def get_product(self, product_id: int) -> Optional[Dict]:
        """Get product details"""
        try:
            url = f"{self.base_url}/api/products/{product_id}"
            response = self.session.get(url, timeout=10)

            if response.status_code == 200:
                root = ET.fromstring(response.content)
                product = root.find('product')

                data = {
                    'id': product.find('id').text,
                    'name': product.find('name/language').text,
                    'reference': product.find('reference').text,
                    'price': product.find('price').text,
                }
                return data
            return None
        except Exception as e:
            print(f"Error fetching product: {e}")
            return None

    def test_connection(self) -> bool:
        """Test connection to PrestaShop API"""
        try:
            url = f"{self.base_url}/api/products"
            print(f"🔌 Testing connection to: {url}")

            response = self.session.get(url, timeout=10, params={'limit': 1})

            if response.status_code in (200, 400):  # 400 might mean auth is OK but params wrong
                print("✅ Connected to PrestaShop API successfully!")
                return True
            else:
                print(f"❌ Connection failed: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print(f"❌ Cannot reach {self.base_url}")
            return False
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False


# ============================================================================
# TEST RUNNER
# ============================================================================

def test_single_product():
    """Test creating a single product"""
    print("\n" + "="*70)
    print("TEST 1: CREATE SINGLE PRODUCT")
    print("="*70 + "\n")

    # Configuration
    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"

    client = PrestaShopAPIClient(WEBSERVICE_URL, WEBSERVICE_KEY)

    # Test connection
    if not client.test_connection():
        print("\n⚠️  Cannot connect to PrestaShop. Check URL and credentials.")
        return

    print("\n")

    # Create test product
    test_product = TestDataFactory.create_custom_product(
        name="Test Product - HP Laptop 15 inch",
        reference="TEST-LAPTOP-001",
        price=3999.99,
        regular_price=4999.99,
        description="This is a test product created via PrestaShop API. It features a 15-inch display with Full HD resolution, Intel Core i5 processor, 8GB RAM, and 256GB SSD storage.",
        category_id=1
    )

    # Attempt to create product
    product_id = client.create_product(test_product)

    if product_id:
        print("\n✅ Test completed successfully!")
        time.sleep(2)

        # Verify by fetching the product
        print("\n📋 Verifying created product...")
        product_data = client.get_product(product_id)
        if product_data:
            print(f"✅ Verification successful:")
            for key, value in product_data.items():
                print(f"   {key}: {value}")
    else:
        print("\n❌ Test failed!")


def test_multiple_products():
    """Test creating multiple products"""
    print("\n" + "="*70)
    print("TEST 2: CREATE MULTIPLE PRODUCTS")
    print("="*70 + "\n")

    WEBSERVICE_URL = "http://localhost:8001"
    WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"

    client = PrestaShopAPIClient(WEBSERVICE_URL, WEBSERVICE_KEY)

    # Test connection
    if not client.test_connection():
        print("\n⚠️  Cannot connect to PrestaShop. Check URL and credentials.")
        return

    print("\n")

    # Get test products
    products = TestDataFactory.create_laptop_products()

    created_products = []
    failed_products = []

    for i, product in enumerate(products, 1):
        print(f"\n[{i}/{len(products)}]")
        product_id = client.create_product(product)

        if product_id:
            created_products.append({
                'id': product_id,
                'name': product.name,
                'reference': product.reference
            })
        else:
            failed_products.append({
                'name': product.name,
                'reference': product.reference
            })

        # Delay between requests
        if i < len(products):
            time.sleep(2)

    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"✅ Created: {len(created_products)}")
    print(f"❌ Failed: {len(failed_products)}")
    print(f"📊 Total: {len(products)}")

    if created_products:
        print("\n✅ Created Products:")
        for prod in created_products:
            print(f"   - ID {prod['id']}: {prod['name']}")

    if failed_products:
        print("\n❌ Failed Products:")
        for prod in failed_products:
            print(f"   - {prod['name']}")


def test_xml_generation():
    """Test XML generation without API call"""
    print("\n" + "="*70)
    print("TEST 3: XML GENERATION")
    print("="*70 + "\n")

    client = PrestaShopAPIClient("http://localhost:8001", "TEST_KEY")

    product = TestDataFactory.create_custom_product(
        name="Test XML Product",
        reference="XML-TEST-001",
        price=999.99,
        regular_price=1299.99,
        description="This is a test product XML structure",
        category_id=1
    )

    # Generate XML
    xml_data = client.create_product_xml(product)

    # Pretty print XML
    print("Generated Product XML:\n")
    print(xml_data.decode('utf-8'))

    print("\n✅ XML generation successful!")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import sys

    print("\n" + "="*70)
    print("PrestaShop Product Creation Test Suite")
    print("="*70)

    print("\nAvailable tests:")
    print("  1. Test single product creation")
    print("  2. Test multiple product creation")
    print("  3. Test XML generation (no API call)")
    print("  all. Run all tests\n")

    choice = input("Select test (1-3 or 'all'): ").strip().lower()

    if choice in ('1', 'single'):
        test_single_product()
    elif choice in ('2', 'multiple'):
        test_multiple_products()
    elif choice in ('3', 'xml'):
        test_xml_generation()
    elif choice == 'all':
        test_xml_generation()
        test_single_product()
        test_multiple_products()
    else:
        print("❌ Invalid choice")
        sys.exit(1)

    print("\n" + "="*70 + "\n")
