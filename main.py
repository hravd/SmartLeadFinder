import os
import json
import re
import csv
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import google.generativeai as genai
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import urllib3
import time
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- 1. تنظیمات ---
load_dotenv()
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
MAPS_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
SEARCH_KEY = os.getenv("SEARCH_API_KEY")
CSE_ID = os.getenv("SEARCH_ENGINE_ID")

if GEMINI_KEY:
    try:
        genai.configure(api_key=GEMINI_KEY, transport='rest')
    except: pass

# --- 2. توابع هوشمند ---

def clean_json(text):
    text = text.replace('```json', '').replace('```', '').strip()
    try:
        return json.loads(text)
    except:
        try:
            match = re.search(r'(\[.*\])', text, re.DOTALL)
            if match: return json.loads(match.group(1))
            match_dict = re.search(r'(\{.*\})', text, re.DOTALL)
            if match_dict: return json.loads(match_dict.group(1))
        except: pass
    return {}

def smart_ai_analyze(prompt):
    models = ['gemini-2.5-flash', 'gemini-1.5-flash', 'gemini-pro']
    for m in models:
        try:
            model = genai.GenerativeModel(m)
            response = model.generate_content(prompt)
            return clean_json(response.text)
        except: continue
    return {}

# --- 3. توابع وب ---

def google_search_links(query, num_results=5):
    if not SEARCH_KEY or not CSE_ID: return []
    url = "https://www.googleapis.com/customsearch/v1"
    results = []
    try:
        params = {'key': SEARCH_KEY, 'cx': CSE_ID, 'q': query, 'num': num_results}
        r = requests.get(url, params=params)
        for item in r.json().get('items', []):
            results.append({'link': item['link'], 'title': item['title'], 'snippet': item.get('snippet', '')})
    except: pass
    return results

def get_page_text(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        resp = requests.get(url, headers=headers, timeout=15, verify=False)
        soup = BeautifulSoup(resp.text, 'html.parser')
        for s in soup(['script', 'style', 'nav', 'footer', 'aside']): s.decompose()
        return soup.get_text(separator=' ', strip=True)[:10000]
    except: return ""

# --- 4. شکارچی مدیران ---

def find_decision_maker(company_name, city, role_type="Project"):
    if not company_name or len(company_name) < 3 or "Visit" in company_name: 
        return "N/A", "N/A"
    
    print(f"   👤 جستجوی مدیر ({role_type}) برای: {company_name}...")
    
    if role_type == "Partner":
        roles = '(CEO OR "Business Development" OR "Sales Director" OR Owner)'
    else:
        roles = '(Procurement OR "Project Manager" OR CEO OR Founder)'

    query = f'site:linkedin.com/in/ "{company_name}" {city} {roles}'
    links = google_search_links(query, num_results=3)
    
    if not links: return "Not Found", "N/A"
    
    text_data = "\n".join([f"{x['title']} - {x['snippet']}" for x in links])
    
    prompt = f"""
    Analyze LinkedIn results for "{company_name}".
    Target Role: {role_type}.
    Extract Name and Role.
    Data: {text_data}
    Return JSON: {{ "name": "Full Name", "role": "Role" }}
    """
    res = smart_ai_analyze(prompt)
    return res.get('name', 'Not Found'), res.get('role', 'N/A')

# --- 5. استراتژیست مذاکره (The Negotiator Module) ---

def get_negotiation_strategy(target_type, products):
    """
    تولید استراتژی مذاکره بر اساس نوع مخاطب و محصول
    """
    prod_str = ", ".join(products[:2]) # دو محصول اول
    target_type = target_type.lower()
    
    strategy = {
        "Pitch": "",
        "Emphasis": "",
        "Channel": ""
    }
    
    # سناریو ۱: معماران و طراحان (Architects/Designers)
    if any(x in target_type for x in ['architect', 'design', 'consultant']):
        strategy['Pitch'] = f"ارائه کاتالوگ دیجیتال و نمونه‌های فیزیکی (Sample) برای {prod_str}."
        strategy['Emphasis'] = "زیبایی‌شناسی، قابلیت سفارشی‌سازی رنگ/بافت، لاکچری بودن."
        strategy['Channel'] = "Email (Portfolio) > Instagram > LinkedIn"

    # سناریو ۲: پیمانکاران (Contractors/Construction)
    elif any(x in target_type for x in ['construct', 'contractor', 'build', 'project']):
        strategy['Pitch'] = f"ارائه لیست قیمت رقابتی و مشخصات فنی (Datasheets) برای {prod_str}."
        strategy['Emphasis'] = "موجودی انبار، سرعت اجرا، دوام فنی، شرایط پرداخت."
        strategy['Channel'] = "WhatsApp (Fast) > Phone Call > Email"

    # سناریو ۳: شرکا و فروشندگان (Partners/Showrooms)
    elif any(x in target_type for x in ['trad', 'supplier', 'showroom', 'distributor', 'whole']):
        strategy['Pitch'] = f"پیشنهاد نمایندگی انحصاری یا عاملیت فروش برای {prod_str}."
        strategy['Emphasis'] = "حاشیه سود (Margin)، حمایت مارکتینگ، کیفیت محصول نسبت به رقبای چینی/هندی."
        strategy['Channel'] = "LinkedIn (Formal) > Email > Meeting"
        
    # سناریو ۴: کارفرما/مالک (Developer/Client)
    elif any(x in target_type for x in ['develop', 'real estate', 'owner', 'invest']):
        strategy['Pitch'] = f"افزایش ارزش ملک با استفاده از متریال مدرن مثل {prod_str}."
        strategy['Emphasis'] = "ROI (بازگشت سرمایه)، لوکس شدن پروژه، عمر طولانی."
        strategy['Channel'] = "LinkedIn > Email"

    else:
        strategy['Pitch'] = "معرفی عمومی شرکت و محصولات."
        strategy['Emphasis'] = "کیفیت و سابقه."
        strategy['Channel'] = "Email / Phone"
        
    return strategy

# --- 6. موتورهای استخراج ---

def determine_size(text):
    text = text.lower()
    if any(x in text for x in ['airport', 'mega', 'stadium', 'mall', 'resort', 'billion']): return "Large"
    if any(x in text for x in ['hotel', 'tower', 'hospital', 'complex', 'school']): return "Medium"
    return "Small"

def extract_projects_smart(url, title, text):
    if len(text) < 200: return []
    prompt = f"""
    Analyze construction news. Link: {url}
    TEXT: {text[:9000]}
    TASK: Extract SPECIFIC projects.
    OUTPUT JSON LIST: [{{ "project_name": "Name", "type": "Type", "status": "Stage", "company": "Contractor" }}]
    """
    res = smart_ai_analyze(prompt)
    if isinstance(res, list): return res
    if isinstance(res, dict): return [res]
    return []

# ==========================================
#   موتور ۱: جستجوی شرکت‌ها (Leads)
# ==========================================

def run_company_search(biz_info, city):
    print(f"\n🏢 جستجوی شرکت‌ها (Leads) در {city}...")
    results = []
    queries = [f"Interior Design Firms {city}", f"Construction Companies {city}", f"Real Estate Developers {city}"]
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": MAPS_KEY, "X-Goog-FieldMask": "*"}
    seen = set()
    
    for q in queries:
        print(f"   🔎 مپ: {q}")
        try:
            r = requests.post(url, headers=headers, json={"textQuery": q})
            if r.status_code == 200:
                for p in r.json().get('places', []):
                    name = p.get('displayName', {}).get('text')
                    if name not in seen:
                        seen.add(name)
                        person, role = find_decision_maker(name, city, "Project")
                        
                        # دریافت استراتژی
                        strat = get_negotiation_strategy(q, biz_info['products']) # q نوع شرکت را لو میدهد
                        
                        results.append({
                            "Company Name": name,
                            "Target Type": "End User / Specifier",
                            "Key Person": person,
                            "Position": role,
                            "Strategy": strat['Pitch'],     # ستون جدید
                            "Focus Point": strat['Emphasis'], # ستون جدید
                            "Best Channel": strat['Channel'], # ستون جدید
                            "Phone": p.get('internationalPhoneNumber', 'N/A'),
                            "Address": p.get('formattedAddress'),
                            "Website": p.get('websiteUri', '')
                        })
        except: pass
    return results

# ==========================================
#   موتور ۲: جستجوی پروژه‌ها (Projects)
# ==========================================

def run_project_mining(biz_info, city):
    print(f"\n🏗️ جستجوی پروژه‌ها در {city}...")
    all_projects = []
    seen = set()

    # Web
    web_queries = [f"luxury villa projects {city}", f"hotel construction {city} contractor", f"office renovation {city}"]
    for q in web_queries:
        print(f"   🔎 وب: {q}")
        links = google_search_links(q, num_results=3)
        for item in links:
            extracted = extract_projects_smart(item['link'], item['title'], get_page_text(item['link']))
            if isinstance(extracted, list):
                for proj in extracted:
                    name = proj.get('project_name', 'Unknown')
                    company = proj.get('company', 'Unknown')
                    if name not in seen and len(name) > 3:
                        seen.add(name)
                        size = determine_size(name + " " + proj.get('type', ''))
                        person, role = "N/A", "N/A"
                        if company and company != "Unknown":
                            person, role = find_decision_maker(company, city, "Project")
                        
                        # استراتژی بر اساس نوع پروژه
                        strat = get_negotiation_strategy("Contractor" if company else "Developer", biz_info['products'])

                        all_projects.append({
                            "Project Name": name,
                            "Size": size,
                            "Company": company,
                            "Key Person": person,
                            "Position": role,
                            "Strategy": strat['Pitch'],
                            "Focus Point": strat['Emphasis'],
                            "Best Channel": strat['Channel'],
                            "Status": proj.get('status', ''),
                            "Source": "Web News"
                        })
                        print(f"      ✅ {size}: {name}")
            time.sleep(1)

    # Maps
    map_queries = [f"Construction Site {city}", f"Project Site Office {city}"]
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": MAPS_KEY, "X-Goog-FieldMask": "*"}
    for q in map_queries:
        print(f"   🔎 مپ: {q}")
        try:
            r = requests.post(url, headers=headers, json={"textQuery": q})
            if r.status_code == 200:
                for p in r.json().get('places', []):
                    name = p.get('displayName', {}).get('text')
                    if name not in seen:
                        seen.add(name)
                        clean_name = name.replace("Site Office", "").strip()
                        person, role = find_decision_maker(clean_name, city, "Project")
                        
                        strat = get_negotiation_strategy("Contractor", biz_info['products'])

                        all_projects.append({
                            "Project Name": name,
                            "Size": determine_size(name),
                            "Company": clean_name,
                            "Key Person": person,
                            "Position": role,
                            "Strategy": strat['Pitch'],
                            "Focus Point": strat['Emphasis'],
                            "Best Channel": strat['Channel'],
                            "Status": "Active",
                            "Source": "Google Maps"
                        })
                        print(f"      📍 {name}")
        except: pass

    return all_projects

# ==========================================
#   موتور ۳: جستجوی شرکا (Partners)
# ==========================================

def run_partner_search(biz_info, city):
    print(f"\n🤝 جستجوی شرکای تجاری (Partners) در {city}...")
    results = []
    partner_queries = [
        f"Building Material Suppliers {city}",
        f"Ceramic & Tile Showrooms {city}",
        f"Construction Material Trading {city}"
    ]
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": MAPS_KEY, "X-Goog-FieldMask": "*"}
    seen = set()
    
    for q in partner_queries:
        print(f"   🔎 مپ: {q}")
        try:
            r = requests.post(url, headers=headers, json={"textQuery": q})
            if r.status_code == 200:
                for p in r.json().get('places', []):
                    name = p.get('displayName', {}).get('text')
                    if name not in seen:
                        seen.add(name)
                        person, role = find_decision_maker(name, city, "Partner")
                        
                        # استراتژی مخصوص پارتنر
                        strat = get_negotiation_strategy("Distributor/Showroom", biz_info['products'])
                        
                        results.append({
                            "Partner Company": name,
                            "Type": "Distributor",
                            "Key Person": person,
                            "Position": role,
                            "Strategy": strat['Pitch'],       # پیام: نمایندگی بگیرید
                            "Focus Point": strat['Emphasis'], # تاکید: سود بالا
                            "Best Channel": strat['Channel'], # کانال: لینکدین
                            "Phone": p.get('internationalPhoneNumber', 'N/A'),
                            "Address": p.get('formattedAddress'),
                            "Website": p.get('websiteUri', '')
                        })
                        print(f"      🤝 {name} (Mgr: {person})")
        except: pass
    return results

# --- 7. تشخیص هویت سایت ---
def identify_products(url):
    print(f"\n🕵️‍♂️ آنالیز سایت: {url}")
    # اگر خواستید هوش مصنوعی فعال شود، کد قبلی را بگذارید. اینجا برای سرعت دستی است.
    return {"products": ["Microcement", "Epoxy Flooring", "Decorative Paint"]}

# --- 8. ذخیره‌سازی ---

def save_to_google_sheet_dynamic(data, city, report_type):
    if not os.path.exists('service_account.json') or not data: return
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    tab_name = f"{city}_{report_type}_{timestamp}"[:50]
    print(f"\n☁️ ذخیره در تب: {tab_name}")
    try:
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name('service_account.json', scope)
        client = gspread.authorize(creds)
        sheet = client.open("SmartLeads")
        worksheet = sheet.add_worksheet(title=tab_name, rows="100", cols="20")
        headers = list(data[0].keys())
        rows = [[str(d.get(h, "")) for h in headers] for d in data]
        worksheet.append_row(headers)
        worksheet.append_rows(rows)
        print("✅ موفقیت!")
    except Exception as e: print(f"❌ خطا: {e}")

def save_to_csv(data, filename):
    if not data: return
    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
        print(f"✅ فایل CSV ذخیره شد: {filename}")
    except: pass

# --- MAIN ---
def main():
    my_website = input("\n🌐 آدرس وب‌سایت شما (مثلاً firouze.co): ").strip()
    if not my_website: my_website = "https://www.firouze.co/"
    
    biz_info = identify_products(my_website)

    while True:
        target_city = input("\n🌍 نام شهر هدف (مثلاً Muscat): ").strip()
        if "http" in target_city or ".co" in target_city:
            print("❌ خطا: نام شهر را وارد کنید.")
        elif len(target_city) < 2:
            print("❌ نام شهر نمی‌تواند خالی باشد.")
        else: break
    
    print("\n🎯 چه چیزی می‌خواهید؟")
    print("1️⃣  مشتریان (Leads)")
    print("2️⃣  پروژه‌ها (Projects)")
    print("3️⃣  شرکای تجاری (Partners/Agents)")
    choice = input("👉 گزینه (1، 2 یا 3): ")
    
    final_data = []
    report_type = ""
    
    if choice == '1':
        final_data = run_company_search(biz_info, target_city)
        report_type = "Leads"
    elif choice == '2':
        final_data = run_project_mining(biz_info, target_city)
        report_type = "Projects"
    elif choice == '3':
        final_data = run_partner_search(biz_info, target_city)
        report_type = "Partners"
    
    print(f"\n📦 {len(final_data)} مورد یافت شد.")
    
    if final_data:
        save_to_csv(final_data, f"{report_type}_{target_city}_WithStrategy.csv")
        save_to_google_sheet_dynamic(final_data, target_city, report_type)

if __name__ == "__main__":
    main()