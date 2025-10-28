import json
import glob
import os
import re
from collections import OrderedDict

def merge_all_products(input_folder="produits_pc_portables", output_file="iris_products_FILTRES.json"):
    """Fusionner tous les fichiers JSON en filtrant les produits sans nom et sans images"""
    
    # Pattern pour trouver les fichiers
    pattern = os.path.join(input_folder, "iris_products_page_*.json")
    files = glob.glob(pattern)
    
    if not files:
        print(f"❌ Aucun fichier trouvé avec le pattern: {pattern}")
        return
    
    print(f"📁 Dossier: {input_folder}")
    print(f"📊 Fichiers trouvés: {len(files)}")
    
    # Fonction pour extraire le numéro de page
    def extract_page_number(filename):
        try:
            match = re.search(r'page_(\d+)_', filename)
            return int(match.group(1)) if match else 0
        except:
            return 0
    
    # Trier par numéro de page
    files.sort(key=extract_page_number)
    
    all_products = []
    seen_references = set()
    seen_names = set()
    
    print("\n🔄 Fusion et filtrage des fichiers...")
    print("-" * 60)
    
    for file in files:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                products = json.load(f)
            
            page_num = extract_page_number(file)
            valid_products = 0
            rejected_no_name = 0
            rejected_no_images = 0
            rejected_duplicate = 0
            
            # Filtrer et ajouter les produits valides
            for product in products:
                name = product.get('name', '').strip()
                images = product.get('images', [])
                ref = product.get('reference', '')
                
                # Vérifier les critères de rejet
                if not name:
                    rejected_no_name += 1
                    continue
                    
                if not images or len(images) == 0:
                    rejected_no_images += 1
                    continue
                
                # Vérifier les images valides (doivent contenir "http")
                valid_images = [img for img in images if img and 'http' in img]
                if not valid_images:
                    rejected_no_images += 1
                    continue
                
                # Vérifier les doublons
                if ref in seen_references or name in seen_names:
                    rejected_duplicate += 1
                    continue
                
                # Produit VALIDE - mettre à jour les images filtrées
                product['images'] = valid_images
                seen_references.add(ref)
                seen_names.add(name)
                all_products.append(product)
                valid_products += 1
            
            print(f"✅ Page {page_num:2d}: {len(products):3d} produits")
            print(f"   🟢 Acceptés: {valid_products:3d}")
            print(f"   🔴 Rejetés - Sans nom: {rejected_no_name:2d}, Sans images: {rejected_no_images:2d}, Doublons: {rejected_duplicate:2d}")
            
        except Exception as e:
            print(f"❌ Erreur avec {os.path.basename(file)}: {e}")
    
    # Statistiques finales
    total_original = sum(len(json.load(open(f, 'r', encoding='utf-8'))) for f in files)
    total_rejected = total_original - len(all_products)
    
    print("-" * 60)
    print(f"\n📊 STATISTIQUES FINALES:")
    print(f"📁 Fichiers traités: {len(files)}")
    print(f"📦 Produits originaux: {total_original}")
    print(f"✅ Produits valides: {len(all_products)}")
    print(f"❌ Produits rejetés: {total_rejected}")
    print(f"📈 Taux de réussite: {(len(all_products)/total_original*100):.1f}%")
    
    # Sauvegarder le fichier fusionné FILTRÉ
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_products, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Fichier sauvegardé: {output_file}")
    
    # Afficher un échantillon des produits valides
    if all_products:
        print(f"\n🔍 ÉCHANTILLON DES PRODUITS VALIDES (5 premiers):")
        for i, product in enumerate(all_products[:5]):
            print(f"  {i+1}. {product['name'][:60]}...")
            print(f"     💰 Prix: {product.get('price', 0)} DH")
            print(f"     📸 Images: {len(product['images'])}")
            print(f"     🔗 Ref: {product.get('reference', 'N/A')}")
    
    return all_products

def verify_filtered_products(json_file):
    """Vérifier la qualité des données après filtrage"""
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            products = json.load(f)
        
        print(f"\n🔍 VÉRIFICATION DU FICHIER FILTRÉ: {json_file}")
        print(f"📊 Total produits: {len(products)}")
        
        # Vérifications de qualité
        products_without_name = [p for p in products if not p.get('name')]
        products_without_images = [p for p in products if not p.get('images') or len(p.get('images', [])) == 0]
        products_without_price = [p for p in products if not p.get('price') or p.get('price') == 0]
        products_with_invalid_images = [p for p in products if any('http' not in img for img in p.get('images', []))]
        
        print(f"✅ Sans nom: {len(products_without_name)}")
        print(f"✅ Sans images: {len(products_without_images)}")
        print(f"💰 Sans prix: {len(products_without_price)}")
        print(f"🖼️ Images invalides: {len(products_with_invalid_images)}")
        
        if len(products_without_name) == 0 and len(products_without_images) == 0:
            print("🎉 TOUS LES PRODUITS ONT UN NOM ET DES IMAGES!")
        else:
            print("⚠️  Il reste des produits invalides!")
        
        return products
        
    except Exception as e:
        print(f"❌ Erreur vérification: {e}")
        return []

if __name__ == "__main__":
    # Fusionner avec filtrage
    products = merge_all_products()
    
    # Vérifier la qualité
    if products:
        verify_filtered_products("iris_products_FILTRES.json")
        
    print(f"\n🚀 Prochaine étape: Exécutez l'importation vers PrestaShop!")