import re

class FeatureMatcher:
    """Enhanced fuzzy matching for product features with configurable patterns"""
    
    def __init__(self):
        # Define matching patterns for each feature
        self.patterns = {
            "3": [  # Processeur
                (r'\bi9\b', "19"),
                (r'\bi7\b', "11"),
                (r'\bi5\b', "12"),
                (r'\bi3\b', "15"),
                (r'ultra\s*9', "20"),
                (r'ultra\s*7', "13"),
                (r'ultra\s*5', "14"),
                (r'core[™®\s]*5', "24"),
                (r'ryzen\s*7', "17"),
                (r'ryzen\s*5', "18"),
                (r'ryzen\s*3', "25"),
                (r'celeron', "16"),
                (r'\bm3\b', "21"),
                (r'\bm2\b', "23"),
                (r'série\s*n|series\s*n', "22"),
            ],
            "4": [  # Mémoire RAM
                (r'64\s*g[ob]', "30"),
                (r'32\s*g[ob]', "29"),
                (r'24\s*g[ob]', "31"),
                (r'16\s*g[ob]', "27"),
                (r'8\s*g[ob]', "26"),
                (r'4\s*g[ob]', "28"),
            ],
            "5": [  # Type de disques durs
                (r'nvme', "32"),
                (r'ssd', "34"),
                (r'hdd', "33"),
            ],
            "6": [  # Carte graphique
                (r'nvidia', "36"),
                (r'amd', "37"),
                (r'intel', "35"),
            ],
            "7": [  # Système d'exploitation
                (r'windows\s*11\s*pro', "40"),
                (r'windows\s*11\s*home', "43"),
                (r'windows\s*11', "42"),
                (r'windows\s*10\s*pro', "50"),
                (r'windows\s*10\s*famille', "51"),
                (r'windows\s*10', "48"),
                (r'windows', "38"),
                (r'ubuntu\s*linux|linux\s*ubuntu', "44"),
                (r'ubuntu', "45"),
                (r'macos\s*sequoia', "46"),
                (r'macos', "47"),
                (r'linux', "41"),
                (r'freedos|sans\s*windows', "39"),
            ],
            "8": [  # Connecteurs
                (r'usb[\s-]*c|type[\s-]*c', "52"),
                (r'hdmi', "53"),
                (r'display\s*port|displayport', "54"),
                (r'usb\s*2\.0|usb\s*2', "55"),
            ],
            "9": [  # Clavier
                (r'azerty|français|francais', "56"),
                (r'backlit|rétroéclairé|retroeclaire', "57"),
            ],
            "10": [  # Audio
                (r'haut[\s-]*parleurs?', "58"),
                (r'hd\s*audio|high\s*definition\s*audio', "59"),
                (r'cirrus\s*logic', "60"),
            ],
            "11": [  # Ecran
                (r'16["\s]*pouces?|16\s*"', "63"),
                (r'15\.?6?["\s]*pouces?|15\.?6?\s*"', "62"),
                (r'15["\s]*pouces?|15\s*"', "62"),
                (r'14["\s]*pouces?|14\s*"', "61"),
                (r'13["\s]*pouces?|13\s*"', None),  # Not in feature_values for "11"
            ],
            "12": [  # Ecran tactile
                (r'oui|yes|touch|tactile', "64"),
                (r'non|no', "65"),
            ],
            "13": [  # Taille écran
                (r'16["\s]*pouces?|16\s*"', "68"),
                (r'15\.6["\s]*pouces?|15\.6\s*"', "69"),
                (r'15["\s]*pouces?|15\s*"', "66"),
                (r'14["\s]*pouces?|14\s*"', "67"),
                (r'13["\s]*pouces?|13\s*"', "70"),
            ],
            "14": [  # Couleurs
                (r'silver|argent', "71"),
                (r'noir', "72"),
                (r'luna\s*grey', "73"),
                (r'gris\s*arctique', "75"),
            ],
            "15": [  # Ethernet
                (r'oui|yes|ethernet|lan|rj[\s-]*45', "76"),
                (r'non|no', "77"),
            ],
            "16": [  # Wifi
                (r'oui|yes|wifi|wi[\s-]*fi|sans\s*fil|wireless', "78"),
                (r'non|no', "79"),
            ],
            "17": [  # Stockage (capacité)
                (r'4\s*t[ob]|4000\s*g[ob]', "85"),
                (r'2\s*t[ob]|2000\s*g[ob]', "84"),
                (r'1\s*t[ob]|1000\s*g[ob]', "83"),
                (r'512\s*g[ob]', "82"),
                (r'256\s*g[ob]', "81"),
                (r'128\s*g[ob]', "80"),
            ],
        }
    
    def fuzzy_match_feature(self, feature_id, spec_value):
        """
        Enhanced fuzzy matching for feature values
        
        Args:
            feature_id: ID of the feature to match
            spec_value: Value to match against patterns
            
        Returns:
            Matched feature value ID or None
        """
        if not spec_value:
            return None
            
        # Normalize input text
        spec_text = str(spec_value).lower().strip()
        spec_text = re.sub(r'\s+', ' ', spec_text)  # Normalize whitespace
        
        # Get patterns for this feature
        feature_patterns = self.patterns.get(str(feature_id), [])
        
        # Try to match patterns in order (most specific first)
        for pattern, value_id in feature_patterns:
            if re.search(pattern, spec_text, re.IGNORECASE):
                return value_id
        
        return None
    
    def match_with_confidence(self, feature_id, spec_value):
        """
        Match with confidence score
        
        Returns:
            Tuple of (value_id, confidence_score)
        """
        if not spec_value:
            return None, 0.0
            
        spec_text = str(spec_value).lower().strip()
        spec_text = re.sub(r'\s+', ' ', spec_text)
        
        feature_patterns = self.patterns.get(str(feature_id), [])
        
        for pattern, value_id in feature_patterns:
            match = re.search(pattern, spec_text, re.IGNORECASE)
            if match:
                # Calculate confidence based on match coverage
                match_length = len(match.group(0))
                total_length = len(spec_text)
                confidence = min(match_length / total_length, 1.0)
                return value_id, confidence
        
        return None, 0.0


# Example usage
if __name__ == "__main__":
    matcher = FeatureMatcher()
    
    # Test examples
    test_cases = [
        # ("3", "Intel Core i7-12700H", "11"),
        # ("4", "16 Go DDR4", "27"),
        ("17", "512GB SSD NVMe", "82"),
        # ("11", "15.6 pouces Full HD", "62"),
        # ("12", "Écran tactile", "64"),
        # ("14", "Couleur: Silver", "71"),
    ]
    
    print("Testing fuzzy matching:\n")
    for feature_id, spec_value, expected in test_cases:
        result = matcher.fuzzy_match_feature(feature_id, spec_value)
        result_conf, confidence = matcher.match_with_confidence(feature_id, spec_value)
        status = "✓" if result == expected else "✗"
        print(f"{status} Feature {feature_id}: '{spec_value}'")
        print(f"   Result: {result} (expected: {expected})")
        print(f"   Confidence: {confidence:.2%}\n")