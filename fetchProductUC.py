import undetected_chromedriver as uc
from bs4 import BeautifulSoup
import time
import random
import os

def fetch_pcpartpicker_product(url):
    # Path to Brave on your Windows system
    user_home = os.environ['USERPROFILE']
    brave_path = os.path.join(user_home, 'AppData', 'Local', 'BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe')
    
    print(f"Launching undetected-chromedriver (forcing version 146) for {url}...")
    
    options = uc.ChromeOptions()
    
    try:
        # We force version_main=146 to match your Brave version
        driver = uc.Chrome(
            options=options, 
            browser_executable_path=brave_path, 
            version_main=146, 
            headless=False
        )
        
        print(f"Navigating to {url}...")
        driver.get(url)
        
        # Wait for the page and Cloudflare
        time.sleep(random.uniform(5, 10))
        
        if "Just a moment" in driver.title or "Cloudflare" in driver.page_source:
            print("Solving Cloudflare challenge (please wait)...")
            # You might need to click the checkbox manually if it appears!
            time.sleep(15) 
        
        content = driver.page_source
        soup = BeautifulSoup(content, 'html.parser')
        
        product_name = soup.select_one('h1.pageTitle')
        if product_name:
            print(f"\n[SUCCESS] Found: {product_name.get_text(strip=True)}")
        
        price_element = soup.select_one('.td__finalPrice')
        if price_element:
            print(f"Cheapest Price: {price_element.get_text(strip=True)}")
            
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        print("\nClosing browser...")
        if 'driver' in locals():
            driver.quit()

if __name__ == "__main__":
    url = "https://pcpartpicker.com/product/fN88TW"
    fetch_pcpartpicker_product(url)
