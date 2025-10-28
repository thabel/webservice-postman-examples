import requests
import time
import random

class ImageDownloader:
    def __init__(self):
        self.session = requests.Session()
        self.setup_headers()
    
    def setup_headers(self):
        """Configurer des headers réalistes comme un vrai navigateur"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'image',
            'Sec-Fetch-Mode': 'no-cors',
            'Sec-Fetch-Site': 'cross-site',
            'Cache-Control': 'no-cache',
        })
    
    def download_image_with_retry(self, image_url, max_retries=3):
        """Télécharger une image avec système de retry et headers réalistes"""
        for attempt in range(max_retries):
            try:
                # Délai aléatoire entre les tentatives
                if attempt > 0:
                    delay = random.uniform(2, 5)
                    print(f"    ⏳ Nouvelle tentative dans {delay:.1f}s...")
                    time.sleep(delay)
                
                # Ajouter un Referer spécifique
                headers = self.session.headers.copy()
                headers['Referer'] = 'https://www.iris.ma/'
                
                print(f"    📸 Tentative {attempt + 1}/{max_retries}...")
                
                response = self.session.get(image_url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    # Vérifier que c'est bien une image
                    content_type = response.headers.get('content-type', '')
                    if 'image' not in content_type:
                        print(f"    ❌ Le fichier n'est pas une image: {content_type}")
                        continue
                    
                    return response.content
                    
                elif response.status_code == 403:
                    print(f"    🔒 403 Forbidden - Protection anti-bot détectée")
                    # Changer l'User-Agent pour la prochaine tentative
                    self.rotate_user_agent()
                    
                elif response.status_code == 404:
                    print(f"    ❌ 404 Image non trouvée")
                    return None
                    
                else:
                    print(f"    ❌ Erreur HTTP {response.status_code}")
                    
            except requests.exceptions.Timeout:
                print(f"    ⏰ Timeout - Tentative {attempt + 1}")
            except requests.exceptions.ConnectionError:
                print(f"    🔌 Erreur connexion - Tentative {attempt + 1}")
            except Exception as e:
                print(f"    ❌ Erreur: {e} - Tentative {attempt + 1}")
        
        return None
    
    def rotate_user_agent(self):
        """Changer l'User-Agent pour contourner les protections"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        ]
        new_agent = random.choice(user_agents)
        self.session.headers['User-Agent'] = new_agent
        print(f"    🔄 User-Agent changé")