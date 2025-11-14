import json
from FeatureMatcher import FeatureMatcher
from constants import SPEC_KEY_MAPPING

product = {
     "specifications": {
      "Processeur": "Intel® Core™ i5-13500 (jusqu’à 4,8 GHz avec la technologie Intel® Turbo Boost, 24 Mo de mémoire cache L3, 14 cœurs, 20 threads)",
      "Mémoire RAM": "8 Go de mémoire DDR4-3200 MT/s (1 x 8 Go) Taux de transfert pouvant atteindre 3200 MT/s.",
      "Disque Dur": "512 GB SSD PCIe® NVMe™ TLC M.2",
      "Carte Graphique": "Intel® UHD 770",
      "Taille de l'écran": "21,45\" Full HD HP P22v G5",
      "Lecteur / Graveur": "Graveur DVD HP ultra-plat 9,5 mm",
      "Audio": "Codec Realtek ALC3867, prise jack universelle avec prise en charge de casque CTIA, ports arrière de sortie audio (3,5 mm), compatible avec la multi-diffusion",
      "Clavier": "Filaire HP 125, Français (AZERTY)",
      "Carte réseau Ethernet": "LAN GbE 10/100/1000 intégré",
      "Communication sans fil": [
        "Bluetooth® 5.3",
        "Carte sans fil Realtek RTL8852BE Wi-Fi 6 (2x2)"
      ],
      "Connectivité": [
        "2 ports DisplayPort™ 1.4",
        "2 ports USB Type-C®",
        "2 ports VGA",
        "3 connecteurs d’alimentation",
        "3 entrée auxiliaire",
        "3 ports HDMI",
        "3 ports RJ-45",
        "3 ports série",
        "3 prise combinée casque/microphone",
        "3 sortie auxiliaire",
        "6 ports USB Type-A vitesse de transfert de 10 Gbit/s",
        "7 ports USB 2.0 Type-A",
        "9 ports USB Type-A vitesse de transfert de 5 Gbit/s"
      ],
      "Périphérique de pointage": "Souris filaire HP 125",
      "Alimentation": "Adaptateur d’alimentation externe 180 W, efficacité jusqu’à 90 %, PFC actif",
      "Couleur": "Noir",
      "Dimensions": "(L x P x H) 15,5 x 30,3 x 33,7 cm",
      "Système D'exploitation": "FreeDos ( Sans Windows )",
      "Garantie": "1 an"
    },
}

class FeatureManager:
    def __init__(self):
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
        result = matcher.fuzzy_match_feature(feature_id, spec_text)
        return result
    

if __name__ == "__main__":
    feature_manager = FeatureManager()
    specifications = product.get("specifications", {})
    feature_associations = feature_manager.map_specification_to_features(specifications)