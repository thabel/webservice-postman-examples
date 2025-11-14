from xml.etree.ElementTree import Element
from xml.etree.ElementTree import SubElement, tostring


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
            prestashop = Element('prestashop',{
            'xmlns:xlink': 'http://www.w3.org/1999/xlink'
        })
            stock_available = SubElement(prestashop, 'stock_available')
            
            for key, value in stock_data["stock_available"].items():
                elem = SubElement(stock_available, key)
                elem.text = value
            
            xml_string = tostring(prestashop, encoding='utf-8')
            # yank xml to a file to see its structure
            f= open("debug_stock.xml", "wb")
            f.write(xml_string)
            f.close()
            # POST request
    
                
        except Exception as e:
            print(f"❌ Erreur stock: {e}")
            return False


def update_stock_availability(self, product_id, quantity=10):
    

    pass
# test 
if __name__ == "__main__":
    class Dummy:
        def __init__(self):
            self.webservice_url = "http://localhost:8001"
    
    dummy = Dummy()
    create_stock_availability(dummy, product_id=123, quantity=50)