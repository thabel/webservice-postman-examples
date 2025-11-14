import requests
from lxml import etree

WEBSERVICE_URL = "https://laboiteatech.ma/api"
WEBSERVICE_KEY = "CLEWEBSERVICE123ADMIN&LAB&MA&TH!"
    
LANG_ID = "3"

# Caractéristiques et valeurs
features = {
    "Processeur": [
        "Intel Core i7", "Intel Core i5", "Intel Core Ultra 7", "Intel Core Ultra 5",
        "Intel Core i3", "Intel Celeron", "AMD Ryzen 7", "AMD Ryzen 5",
        "Intel Core i9", "Intel Core Ultra 9", "Apple M3", "Intel série N",
        "Apple M2", "Intel Core 5", "AMD Ryzen 3"
    ],
    "Mémoire RAM": [
        "8 Go", "16 Go", "4 Go", "32 Go", "64 Go", "24Go"
    ],
    "Type de disques durs": [
        "SSD Nvme", "HDD SATA", "SSD"
    ],
    "Carte graphique": [
        "Intel", "Nvidia", "AMD"
    ],
    "Système d'exploitation": [
        "Windows", "FreeDos (Sans Windows)", "Windows 11 Pro", "Linux",
        "Windows 11", "Windows 11 Home", "Linux UBUNTU", "UBUNTU",
        "macOS Sequoia", "macOS", "Windows 10", "Ubuntu Linux 20.04",
        "Windows 10 Pro", "Windows 10 Famille 64"
    ],
    "Connecteurs": [
        "USB Type C",
        "HDMI",
        "DISPLAY",
        "USB 2.0"
    ],
    "Clavier": [
        "Clavier AZERTY Français",
        "Backlit"
    ],
    "Audio": [
        "Doubles haut-parleurs",
        "High Definition (HD) Audio",
        "Cirrus Logic® CS42L43"
    ],
    "Ecran": [
        "14\" pouces",
        "15 pouces",
        "16\""
    ],
    "Ecran tactile": [
        "Oui",
        "Non"
    ],
    "Taille écran": [
        "15 pouces",
        "14 pouces", 
        "16 pouces",
        "15.6 pouce",
        "13 pouces"
    ],
    "Couleurs": [
        "Silver",
        "Noir",
        "Luna Grey",
        "Argent",
        "Gris arctique"
    ],
    "Ethernet": [
        "Oui",
        "Non"
    ],
    "Wifi": [
        "Oui",
        "Non"
    ],
}

NSMAP = {"xlink": "http://www.w3.org/1999/xlink"}

def build_feature_xml(feature_name):
    """Créer XML pour une seule caractéristique"""
    prestashop = etree.Element("prestashop", nsmap=NSMAP)
    feature_el = etree.SubElement(prestashop, "product_feature")

    # Position (optionnel)
    position_el = etree.SubElement(feature_el, "position", format="isInt")
    position_el.text = "0"

    # Nom
    name_el = etree.SubElement(feature_el, "name", required="true", maxSize="128", format="isGenericName")
    lang_el = etree.SubElement(name_el, "language", id=LANG_ID, format="isUnsignedId")
    lang_el.set("{http://www.w3.org/1999/xlink}href", f"{WEBSERVICE_URL}/languages/{LANG_ID}")
    lang_el.text = etree.CDATA(feature_name)

    return etree.tostring(prestashop, encoding="UTF-8", xml_declaration=True, pretty_print=True)

def build_value_xml(feature_id, value_name):
    """Créer XML pour une valeur de caractéristique"""
    prestashop = etree.Element("prestashop", nsmap=NSMAP)
    value_el = etree.SubElement(prestashop, "product_feature_value")

    # Feature id
    feature_id_el = etree.SubElement(value_el, "id_feature")
    feature_id_el.text = str(feature_id)

    # Nom
    name_el = etree.SubElement(value_el, "value")
    lang_el = etree.SubElement(name_el, "language", id=LANG_ID)
    lang_el.set("{http://www.w3.org/1999/xlink}href", f"{WEBSERVICE_URL}/languages/{LANG_ID}")
    lang_el.text = etree.CDATA(value_name)

    return etree.tostring(prestashop, encoding="UTF-8", xml_declaration=True, pretty_print=True)

def post_to_prestashop(xml_data, resource):
    headers = {"Content-Type": "application/xml"}
    response = requests.post(
        f"{WEBSERVICE_URL}/{resource}",
        headers=headers,
        data=xml_data,
        auth=(WEBSERVICE_KEY, "")
    )
    return response

if __name__ == "__main__":
    feature_ids = {}

    # 1️⃣ Créer les caractéristiques
    for feature_name in features.keys():
        xml_feature = build_feature_xml(feature_name)
        response = post_to_prestashop(xml_feature, "product_features")
        if response.status_code in [200, 201]:
            # Récupérer l'ID créé
            tree = etree.fromstring(response.content)
            feature_id_el = tree.find(".//id")
            feature_id = int(feature_id_el.text)
            feature_ids[feature_name] = feature_id
            print(f"Feature '{feature_name}' créée avec id {feature_id}")
        else:
            print(f"Erreur création feature '{feature_name}': {response.text}")

    # 2️⃣ Créer les valeurs pour chaque caractéristique
    for feature_name, values in features.items():
        feature_id = feature_ids.get(feature_name)
        if not feature_id:
            continue
        for val in values:
            xml_val = build_value_xml(feature_id, val)
            response = post_to_prestashop(xml_val, "product_feature_values")
            if response.status_code in [200, 201]:
                print(f"Valeur '{val}' créée pour feature '{feature_name}'")
            else:
                print(f"Erreur création valeur '{val}' pour feature '{feature_name}': {response.text}")
