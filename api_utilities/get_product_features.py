#!/usr/bin/env python3
import requests
from lxml import etree
import json

WEBSERVICE_URL = "http://localhost:8001/api"
WEBSERVICE_KEY = "3NNZCPREEERULH2V4GEIY8ZLD4FCCC3H"
LANG_ID = 2
OUTPUT_FILE = "features.json"

def fetch_feature_ids():
    """Get all feature IDs"""
    r = requests.get(f"{WEBSERVICE_URL}/product_features", auth=(WEBSERVICE_KEY, ''))
    r.raise_for_status()
    root = etree.fromstring(r.content)
    return [f.get("id") for f in root.xpath("//product_feature")]

def fetch_feature_name(fid):
    """Get feature name in the desired language"""
    r = requests.get(f"{WEBSERVICE_URL}/product_features/{fid}", auth=(WEBSERVICE_KEY, ''))
    r.raise_for_status()
    root = etree.fromstring(r.content)
    lang_node = root.find(f".//name/language[@id='{LANG_ID}']")
    if lang_node is not None and lang_node.text:
        return lang_node.text
    return f"feature_{fid}"

def fetch_feature_values(fid):
    """Get all feature values for a given feature ID"""
    r = requests.get(f"{WEBSERVICE_URL}/product_feature_values",
                     auth=(WEBSERVICE_KEY, ''))
    r.raise_for_status()
    root = etree.fromstring(r.content)
    feature_values_ids =  []
    values = {}
    for fv in root.xpath("//product_feature_value"):
        fvid = fv.get("id")
        feature_values_ids.append(fvid)
    # Now fetch each value's details
    for fvid in feature_values_ids:
        r = requests.get(f"{WEBSERVICE_URL}/product_feature_values/{fvid}",
                         auth=(WEBSERVICE_KEY, ''))
        r.raise_for_status()
        fv_root = etree.fromstring(r.content)
        feature_id_el = fv_root.find(".//id_feature")
        if feature_id_el is not None and feature_id_el.text == str(fid):
            lang_node = fv_root.find(f".//value/language[@id='{LANG_ID}']")
            if lang_node is not None and lang_node.text:
                values[fvid] = lang_node.text
                
    return values

if __name__ == "__main__":
    feature_ids = fetch_feature_ids()
    features = {}
    feature_values = {}

    for fid in feature_ids:
        name = fetch_feature_name(fid)
        features[name] = fid
        feature_values[fid] = fetch_feature_values(fid)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump({"features": features, "feature_values": feature_values}, f, indent=4, ensure_ascii=False)

    print(f"[+] Saved {len(features)} features and their values to {OUTPUT_FILE}")
