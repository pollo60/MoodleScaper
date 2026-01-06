#!/usr/bin/env python3
"""
MoodleScraper - Download PDFs from Moodle courses using browser automation
Created with GitHub Copilot
"""

import os
import time
import urllib3
from pathlib import Path
from urllib.parse import unquote
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import requests

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Course configurations
COURSES = {
    7557: "Antonietti WINF Kurs 2c Wirtschaftsprivatrecht - SoSe 25",
    218: "Bremm Statistik - WiSe 2526",
    1787: "Grüne - Keul- WiSe 25 - Process Management",
    8740: "Hartmann Internetrecht WiSe 2526",
    621: "Kamlage Analysis",
    8488: "KneseVoigt Logistik und Produktion WiSe 2526",
    737: "Lehmann Web-basierte Anwendungssysteme - WiSe 2526",
    8419: "Ritter Datenschutz WiSe 2526",
    8198: "Urbach Geschäftsprozessmanagement - WiSe 2526",
    8381: "Weitershagen Software Engineering - WiSe 202526"
}

BASE_URL = "https://campuas.frankfurt-university.de"


def setup_driver():
    """Initialize Chrome WebDriver with optimal settings"""
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver


def manual_login(driver):
    """Guide user through manual Microsoft SSO login"""
    driver.get(BASE_URL)
    
    print("\n" + "=" * 70)
    print("🔐 MANUELLE ANMELDUNG ERFORDERLICH")
    print("=" * 70)
    print("\n1. Melde dich mit deinem Microsoft Account an")
    print("2. Bestätige die 2FA falls nötig")
    print("3. Warte bis zur Moodle-Startseite")
    print("\n" + "=" * 70 + "\n")
    
    input("Drücke Enter wenn du eingeloggt bist...")


def download_course(driver, course_id, course_name, download_dir):
    """Download all PDFs from a specific course"""
    course_url = f"{BASE_URL}/course/view.php?id={course_id}"
    
    print(f"\n📚 {course_name}")
    print(f"🔗 {course_url}")
    print("-" * 70)
    
    # Navigate to course page
    print("🌐 Lade Kursseite...")
    driver.get(course_url)
    time.sleep(3)
    
    # Create course directory in Downloads folder
    course_dir = download_dir / course_name
    course_dir.mkdir(parents=True, exist_ok=True)
    print(f"📂 Ordner erstellt: {course_dir.name}")
    
    # Expand all collapsed sections using JavaScript
    print("📖 Klappe alle Bereiche auf...")
    driver.execute_script("""
        document.querySelectorAll('.collapse').forEach(c => {
            if (!c.classList.contains('show')) {
                c.classList.add('show');
            }
        });
        document.querySelectorAll('[data-toggle="collapse"]').forEach(t => {
            if (t.getAttribute('aria-expanded') === 'false') {
                t.click();
            }
        });
    """)
    time.sleep(2)
    
    # Setup requests session with cookies from Selenium
    session = requests.Session()
    session.verify = False
    
    cookies = driver.get_cookies()
    for cookie in cookies:
        session.cookies.set(cookie['name'], cookie['value'])
    
    # Find all resource links (mod/resource/view.php)
    print("🔍 Suche nach Ressourcen...")
    resource_urls = set()
    
    for link in driver.find_elements(By.TAG_NAME, "a"):
        href = link.get_attribute('href') or ""
        if 'mod/resource/view.php' in href:
            resource_urls.add(href)
    
    print(f"✓ Gefunden: {len(resource_urls)} Ressourcen")
    
    # Download each resource
    downloaded_count = 0
    for idx, url in enumerate(resource_urls, 1):
        try:
            # Request the URL (will redirect to actual PDF)
            response = session.get(url, timeout=30, verify=False, 
                                  allow_redirects=True, stream=True)
            
            # Check if it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type:
                print(f"📥 [{idx:2d}/{len(resource_urls)}] ⚠️  Keine PDF (ist {content_type})")
                continue
            
            # Extract filename from final URL after redirect
            final_url = response.url
            filename = final_url.split('/')[-1].split('?')[0]
            filename = unquote(filename)
            
            # Ensure filename ends with .pdf
            if not filename.lower().endswith('.pdf'):
                filename += '.pdf'
            
            # Limit filename length for display
            display_name = filename[:50] if len(filename) > 50 else filename
            
            # Save file
            file_path = course_dir / filename
            
            # Skip if file already exists
            if file_path.exists():
                print(f"📥 [{idx:2d}/{len(resource_urls)}] ⊘ {display_name}")
                continue
            
            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            file_size_kb = file_path.stat().st_size / 1024
            print(f"📥 [{idx:2d}/{len(resource_urls)}] ✓ {display_name:50s} ({file_size_kb:7.1f}KB)")
            downloaded_count += 1
            
        except Exception as e:
            print(f"📥 [{idx:2d}/{len(resource_urls)}] ✗ Fehler: {str(e)[:50]}")
    
    print(f"\n✅ {downloaded_count} PDF(s) heruntergeladen")


def main():
    # Get user's Downloads folder
    download_dir = Path.home() / "Downloads"
    
    print("\n" + "=" * 70)
    print("🌐 MOODLESCRAPER")
    print("=" * 70)
    print(f"\n📁 Downloads werden gespeichert in: {download_dir}")
    
    # Setup browser
    print("\n🔧 Setup Chrome WebDriver...")
    driver = setup_driver()
    
    try:
        # Manual login once for all courses
        manual_login(driver)
        
        # Download all courses
        print("\n" + "=" * 70)
        print("📥 STARTE DOWNLOADS FÜR ALLE KURSE")
        print("=" * 70)
        
        for course_id, course_name in COURSES.items():
            download_course(driver, course_id, course_name, download_dir)
        
        print("\n" + "=" * 70)
        print("✅ ALLE KURSE FERTIG!")
        print("=" * 70)
        print(f"\n📂 Dateien wurden gespeichert in: {download_dir}")
        print("\n💡 Browser bleibt offen. Enter zum Beenden...")
        input()
        
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
