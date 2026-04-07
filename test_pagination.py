from selenium.webdriver.common.by import By 
import undetected_chromedriver as uc
import os
import time

def test_pagination():
    user_home = os.environ['USERPROFILE']
    brave_path = os.path.join(user_home, 'AppData', 'Local', 'BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe')
    
    options = uc.ChromeOptions()
    driver = uc.Chrome(
        options=options, 
        browser_executable_path=brave_path, 
        version_main=146, 
        headless=False
    )
    
    try:
        # Check Page 1
        print("Checking Page 1...")
        driver.get("https://pcpartpicker.com/products/cpu/")
        time.sleep(5)
        p1_first = driver.find_element(By.CSS_SELECTOR, "td.td__name a").text
        print(f"Page 1 First: {p1_first}")
        
        # Check Page 2
        print("Checking Page 2...")
        driver.get("https://pcpartpicker.com/products/cpu/?page=2")
        time.sleep(5)
        p2_first = driver.find_element(By.CSS_SELECTOR, "td.td__name a").text
        print(f"Page 2 First: {p2_first}")
        
        if p1_first == p2_first:
            print("PAGINATION FAILED: Page 2 is showing Page 1 results.")
        else:
            print("PAGINATION SUCCESS: Page 2 is different.")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    test_pagination()
