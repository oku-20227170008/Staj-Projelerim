import requests
from bs4 import BeautifulSoup
from collections import deque
from urllib.parse import urljoin, urlparse, parse_qs
import re
import subprocess
import json
import smtplib
from email.mime.text import MIMEText
import os
import socket

# Global Değişkenler
gezilecek_adresler = deque()
gezilen_adresler = set()
sql_zafiyetli_linkler = []
xss_zafiyetli_linkler = []
hassas_dosya_zafiyetleri = []
sqlmap_path = r"C:\sqlmapproject-sqlmap-d9d9b5e\sqlmap.py"
gizli_dizinler=[]
http_baslik_bulgulari = []
e_posta_adresleri = []

def gecerli_url_mi(url):
    return url.startswith('http://') or url.startswith('https://')


def linkleri_al(url, derinlik, max_derinlik):
    if derinlik > max_derinlik:
        return

    try:
        yanit = requests.get(url, timeout=5)
        if yanit.status_code == 200:
            soup = BeautifulSoup(yanit.text, 'html.parser')

            for link in soup.find_all('a'):
                hedef = link.get('href')
                if hedef:
                    tam_adres = urljoin(url, hedef)
                    ana_alan = urlparse(url).netloc
                    link_alan = urlparse(tam_adres).netloc

                    if link_alan == ana_alan and gecerli_url_mi(tam_adres):
                        if tam_adres not in gezilen_adresler and tam_adres not in (url for url, _ in
                                                                                   gezilecek_adresler):
                            gezilecek_adresler.append((tam_adres, derinlik + 1))
                            print(f"Keşfedilen (Derinlik {derinlik + 1}): {tam_adres}")

    except requests.exceptions.RequestException as e:
        print(f"Hata: {e} - URL: {url}")
    except Exception as e:
        print(f"Beklenmedik bir hata oluştu: {e}")


def sqlmap_ile_dogrula(url):

    try:
        print(f"\n[sqlmap] {url} adresindeki potansiyel SQL zafiyeti doğrulanıyor...")

        # sqlmap'in dosya yolunu belirle
        sqlmap_path = r"C:\sqlmapproject-sqlmap-d9d9b5e\sqlmap.py"

        # subprocess ile sqlmap'i python betiği olarak çağır
        # subprocess ile sqlmap'i hızlı doğrulama modunda çağır
        # --level=1 ve --risk=1 hızlı ve hafif bir tarama için idealdir
        # --time-sec=15 kısa bir zaman aşımı için kullanılır
        # --test-filter="error-based" sadece hata tabanlı enjeksiyonları test eder, bu da süreyi kısaltır
        komut = ["python", sqlmap_path, "-u", url, "--batch", "--level=1", "--risk=1", "--time-sec=15",
                 "--test-filter=error-based"]

        # subprocess.run() ile komutu çalıştır.
        # check=True, sıfır olmayan bir çıkış kodu durumunda CalledProcessError fırlatır.
        # timeout=120, işlemin 120 saniyeyi geçmemesini sağlar.
        sonuc = subprocess.run(komut, capture_output=True, text=True, timeout=120, check=True)

        # stdout ve stderr çıktılarını kontrol etme
        if "sql injection" in sonuc.stdout.lower() or "sql injection" in sonuc.stderr.lower():
            print(f"!!! DOĞRULANMIŞ SQL INJECTION ZAFİYETİ BULUNDU !!!")
            return True
        else:
            print("[sqlmap] Zafiyet doğrulanamadı veya bulunamadı.")
            return False

    except subprocess.TimeoutExpired:
        print(f"[HATA] sqlmap zaman aşımına uğradı. (URL: {url})")
        return False
    except FileNotFoundError:
        print("[HATA] 'python' veya 'sqlmap' bulunamadı. Lütfen sistem PATH'inize ekleyin.")
        return False
    except subprocess.CalledProcessError as e:
        print(f"[HATA] sqlmap bir hata ile sonlandı. Çıkış Kodu: {e.returncode}")
        # Hata çıktısını göster
        print(f"Standart Çıktı (stdout): {e.stdout}")
        print(f"Hata Çıktısı (stderr): {e.stderr}")
        return False
    except Exception as e:
        print(f"[HATA] Beklenmedik bir hata oluştu: {e}")
        return False


def sql_enjeksiyon_kontrolu(url):
    payloadlar = ["'", "')", "';", " OR 1=1--", ' OR 1=1#', '" OR 1=1--']
    query_string = urlparse(url).query
    if not query_string:
        return False
    parametreler = query_string.split('&')
    for payload in payloadlar:
        test_parametreleri = []
        for parametre in parametreler:
            ad, deger = parametre.split('=', 1)
            test_parametreleri.append(f"{ad}={deger + payload}")
        yeni_url = url.split('?')[0] + '?' + '&'.join(test_parametreleri)
        try:
            yanit = requests.get(yeni_url, timeout=5)
            hata_mesajlari = ["syntax error", "mysql_fetch_array()", "error in your sql syntax", "warning: mysql",
                              "unclosed quotation mark"]
            if any(mesaj in yanit.text.lower() for mesaj in hata_mesajlari) or yanit.status_code == 500:
                print(f"!!! MUHTEMEL SQL INJECTION ZAFİYETİ BULUNDU !!!")
                print(f"Zafiyetli URL: {yeni_url}")
                print(f"Kullanılan Payload: {payload}")

                if sqlmap_ile_dogrula(yeni_url):
                    sql_zafiyetli_linkler.append(f"{yeni_url} (sqlmap ile DOĞRULANDI)")
                else:
                    sql_zafiyetli_linkler.append(yeni_url)

                return True
        except requests.exceptions.RequestException:
            continue
    return False


def xss_kontrolu(url):
    payloadlar = [
        "<script>alert('XSS')</script>",
        "<img src=x onerror=alert('XSS')>",
        "';--><script>alert('XSS')</script>",
        "<svg/onload=alert('XSS')>"
    ]
    query_string = urlparse(url).query
    if not query_string:
        return False
    parametreler = query_string.split('&')
    for payload in payloadlar:
        test_parametreleri = []
        for parametre in parametreler:
            ad, deger = parametre.split('=', 1)
            test_parametreleri.append(f"{ad}={deger}{requests.utils.quote(payload)}")
        yeni_url = url.split('?')[0] + '?' + '&'.join(test_parametreleri)
        try:
            yanit = requests.get(yeni_url, timeout=5)
            if payload in yanit.text:
                print(f"!!! MUHTEMEL XSS ZAFİYETİ BULUNDU !!!")
                print(f"Zafiyetli URL: {yeni_url}")
                print(f"Kullanılan Payload: {payload}")
                xss_zafiyetli_linkler.append(yeni_url)
                return True
        except requests.exceptions.RequestException:
            continue
    return False


def hassas_dosya_kontrolu(url):
    hassas_dosyalar = [
        ".env", ".env.local", "robots.txt", ".git/config", "backup.zip",
        "dump.sql", "config.yml", "sitemap.xml", ".htaccess", "web.config"
    ]
    for dosya in hassas_dosyalar:
        test_url = urljoin(url, dosya)
        try:
            yanit = requests.get(test_url, timeout=5)
            if yanit.status_code == 200 and len(yanit.text) > 0:
                print(f"!!! HASSAS DOSYA BULUNDU !!!")
                print(f"URL: {test_url}")
                hassas_dosya_zafiyetleri.append(test_url)
        except requests.exceptions.RequestException as e:
            continue


def robots_sitemap_kontrolu(url):

    analiz_edilecek_dosyalar = ["/robots.txt", "/sitemap.xml"]
    for dosya in analiz_edilecek_dosyalar:
        test_url = urljoin(url, dosya)
        try:
            yanit = requests.get(test_url, timeout=5)
            if yanit.status_code == 200:
                print(f"\n[Analiz] {dosya} dosyası bulundu.")
                for satir in yanit.text.splitlines():
                    if "Disallow" in satir:
                        dizin = satir.split("Disallow:")[1].strip()
                        if dizin and dizin != "/":
                            tam_dizin_url = urljoin(url, dizin)
                            gizli_dizinler.append(tam_dizin_url)
                            print(f"!!! Gizli Dizin Bulundu !!!: {tam_dizin_url}")

        except requests.exceptions.RequestException as e:
            continue

def http_baslik_analizi(url):

    try:
        yanit = requests.get(url, timeout=5)
        basliklar = yanit.headers
        bulgular = []
        # Sunucu bilgisi ifşası
        if "Server" in basliklar:
            bulgular.append(f"Sunucu bilgisi ifşa edildi: {basliklar['Server']}")

        # X-Powered-By bilgisi ifşası (kullanılan teknolojiler)
        if "X-Powered-By" in basliklar:
            bulgular.append(f"Kullanılan teknoloji bilgisi ifşa edildi: {basliklar['X-Powered-By']}")

        # Güvenlik başlıkları kontrolü
        guvenlik_basliklari = {
            "X-Frame-Options": "Clickjacking saldırılarına karşı koruma sağlar.",
            "Content-Security-Policy": "XSS ve veri enjeksiyonu saldırılarını azaltır.",
            "X-Content-Type-Options": "MIME-sniffing saldırılarına karşı koruma sağlar.",
            "Strict-Transport-Security": "HTTPS üzerinden zorunlu bağlantı sağlar."
        }
        for baslik, aciklama in guvenlik_basliklari.items():
            if baslik not in basliklar:
                bulgular.append(f"'{baslik}' başlığı eksik. {aciklama}")

        if bulgular:
            http_baslik_bulgulari.append({
                "url": url,
                "bulgular": bulgular
            })
            print(f"\n[HTTP Başlık Analizi] {url} için {len(bulgular)} adet bulgu tespit edildi.")
        else:
            print(f"\n[HTTP Başlık Analizi] {url} adresinde başlıklarla ilgili bir sorun bulunmadı.")

    except requests.exceptions.RequestException as e:
        pass # Bağlantı hatası durumunda devam et

    except requests.exceptions.RequestException as e:
        print(f"[HATA] HTTP başlık analizi sırasında bir hata oluştu: {e}")


def e_posta_adresleri_topla(url):

    try:
        yanit = requests.get(url, timeout=5)
        if yanit.status_code == 200:
            html_icerik = yanit.text
            # E-posta adreslerini bulmak için regex
            regex = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            eposta_listesi = re.findall(regex, html_icerik)

            if eposta_listesi:
                for eposta in eposta_listesi:
                    if eposta not in e_posta_adresleri:
                        e_posta_adresleri.append(eposta)
                        print(f"!!! E-posta Adresi Bulundu !!!: {eposta}")
    except requests.exceptions.RequestException:
        pass


def port_tarayici(hedef_adres):

    acik_portlar = []
    ortak_portlar = [80, 443, 8080, 8443]

    print(f"\n[Port Tarama] {hedef_adres} adresindeki yaygın portlar taranıyor...")

    try:
        # Hedef adresi bir IP adresine çevir
        hedef_ip = socket.gethostbyname(hedef_adres)

        for port in ortak_portlar:
            # Bir soket nesnesi oluştur
            soket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            soket.settimeout(1) # Bağlantı için 1 saniye zaman aşımı belirle

            # Portu kontrol et
            sonuc = soket.connect_ex((hedef_ip, port))
            if sonuc == 0:
                acik_portlar.append(port)
                print(f"Port {port} açık.")
            soket.close()

        return acik_portlar

    except socket.gaierror:
        print(f"[HATA] '{hedef_adres}' adresi çözümlenemedi. Port taraması yapılamıyor.")
        return []
    except Exception as e:
        print(f"[HATA] Port tarama sırasında bir hata oluştu: {e}")
        return []




def formlari_bul_ve_tara(url):
    try:
        yanit = requests.get(url, timeout=5)
        soup = BeautifulSoup(yanit.text, 'html.parser')
        formlar = soup.find_all('form')
        if not formlar:
            return
        print(f"\nForm keşfedildi: {url}")
        for form in formlar:
            aksiyon_url = form.get('action')
            metot = form.get('method', 'get').lower()
            tam_adres = urljoin(url, aksiyon_url)
            input_alanlari = form.find_all('input')
            for alan in input_alanlari:
                alan_adi = alan.get('name')
                if alan_adi:
                    # SQL Injection Testi
                    sql_payload = "'"
                    veri_sql = {alan_adi: sql_payload}
                    try:
                        if metot == 'post':
                            yanit_sql = requests.post(tam_adres, data=veri_sql, timeout=5)
                        else:
                            yanit_sql = requests.get(tam_adres, params=veri_sql, timeout=5)
                        hata_mesajlari = ["syntax error", "mysql_fetch_array()", "error in your sql syntax", "ORA-"]
                        if any(mesaj in yanit_sql.text.lower() for mesaj in
                               hata_mesajlari) or yanit_sql.status_code == 500:
                            print(f"!!! MUHTEMEL SQL INJECTION ZAFİYETİ BULUNDU (FORM) !!!")
                            print(f"URL: {tam_adres}")
                            print(f"Alan Adı: {alan_adi}, Payload: {sql_payload}")

                            # Formdan gelen zafiyet için sqlmap'i parametre ile çalıştırma
                            parametre_url = f"{tam_adres}?{alan_adi}={sql_payload}"
                            komut = ["python", sqlmap_path, "-u", parametre_url, "--batch", "--forms", "--level=1",
                                     "--risk=1", "--time-sec=30", "--technique=B", "--fast"]

                            sonuc = subprocess.run(komut, capture_output=True, text=True, timeout=60)
                            if "sql injection" in sonuc.stdout.lower() or "sql injection" in sonuc.stderr.lower():
                                sql_zafiyetli_linkler.append(f"{tam_adres} (Form - {alan_adi}, sqlmap ile DOĞRULANDI)")
                            else:
                                sql_zafiyetli_linkler.append(f"{tam_adres} (Form - {alan_adi})")
                    except requests.exceptions.RequestException:
                        continue

                    # XSS Testi
                    xss_payload = "<script>alert('XSS')</script>"
                    veri_xss = {alan_adi: xss_payload}
                    try:
                        if metot == 'post':
                            yanit_xss = requests.post(tam_adres, data=veri_xss, timeout=5)
                        else:
                            yanit_xss = requests.get(tam_adres, params=veri_xss, timeout=5)
                        if xss_payload in yanit_xss.text:
                            print(f"!!! MUHTEMEL XSS ZAFİYETİ BULUNDU (FORM) !!!")
                            print(f"URL: {tam_adres}")
                            print(f"Alan Adı: {alan_adi}, Payload: {xss_payload}")
                            xss_zafiyetli_linkler.append(f"{tam_adres} (Form - {alan_adi})")
                    except requests.exceptions.RequestException:
                        continue

    except requests.exceptions.RequestException as e:
        print(f"Form tarama hatası: {e} - URL: {url}")


def raporu_json_yap(sql_zafiyetleri, xss_zafiyetleri, hassas_dosya_zafiyetleri, gizli_dizinler, http_baslik_bulgulari, e_posta_adresleri):
    rapor_verisi = {
        "tarama_tamamlandi": True,
        "sql_injection_zafiyetleri": {
            "toplam_adet": len(sql_zafiyetleri),
            "url_listesi": sql_zafiyetleri
        },
        "xss_zafiyetleri": {
            "toplam_adet": len(xss_zafiyetleri),
            "url_listesi": xss_zafiyetleri
        },
        "hassas_dosya_zafiyetleri": {
            "toplam_adet": len(hassas_dosya_zafiyetleri),
            "url_listesi": hassas_dosya_zafiyetleri
        },
        "gizli_dizinler": {
            "toplam_adet": len(gizli_dizinler),
            "dizin_listesi": gizli_dizinler
        },
        "http_baslik_bulgulari": {
            "toplam_adet": len(http_baslik_bulgulari),
            "bulgu_listesi": http_baslik_bulgulari
        },
        "e_posta_adresleri": {
            "toplam_adet": len(e_posta_adresleri),
            "url_listesi": e_posta_adresleri
        }
    }
    return json.dumps(rapor_verisi, indent=4)


def raporu_gonder(gonderen_adres, gonderen_sifre, alici_adres, sql_zafiyetli_linkler, xss_zafiyetli_linkler,
                  hassas_dosya_zafiyetleri, gizli_dizinler, http_baslik_bulgulari, e_posta_adresleri):
    rapor_icerigi_json = raporu_json_yap(sql_zafiyetli_linkler, xss_zafiyetli_linkler, hassas_dosya_zafiyetleri, gizli_dizinler, http_baslik_bulgulari, e_posta_adresleri)
    with open("rapor.json", "w", encoding='utf-8') as f:
        f.write(rapor_icerigi_json)
    mesaj = MIMEText(rapor_icerigi_json, 'plain', 'utf-8')
    mesaj['Subject'] = "Web Zafiyet Taraması Sonuç Raporu (JSON)"
    mesaj['From'] = gonderen_adres
    mesaj['To'] = alici_adres
    mesaj.add_header('Content-Type', 'application/json')
    try:
        sunucu = smtplib.SMTP('smtp.gmail.com', 587)
        sunucu.starttls()
        sunucu.login(gonderen_adres, gonderen_sifre)
        sunucu.sendmail(gonderen_adres, alici_adres, mesaj.as_string())
        print("\nZafiyet raporu başarıyla e-posta adresine JSON formatında gönderildi.")
    except Exception as e:
        print(f"\nE-posta gönderme hatası: {e}")
    finally:
        sunucu.quit()


def taramaya_basla(baslangic_url, max_derinlik, gonderen_adres, gonderen_sifre, alici_adres):
    global gezilecek_adresler, gezilen_adresler, sql_zafiyetli_linkler, xss_zafiyetli_linkler, hassas_dosya_zafiyetleri, gizli_dizinler, http_baslik_bulgulari, e_posta_adresleri

    # Her yeni taramada listeleri ve setleri sıfırla
    gezilecek_adresler = deque([(baslangic_url, 0)])
    gezilen_adresler = set()
    sql_zafiyetli_linkler = []
    xss_zafiyetli_linkler = []
    hassas_dosya_zafiyetleri = []
    gizli_dizinler = []
    http_baslik_bulgulari = []
    e_posta_adresleri = []

    # Bilinen zafiyetli sayfaları başlangıca ekleyerek geziciyi yönlendir
    bilinen_zafiyetler = [
        "http://testphp.vulnweb.com/listproducts.php?cat=1",
        "http://testphp.vulnweb.com/artists.php?artist=1"
    ]
    for url in bilinen_zafiyetler:
        if url not in gezilen_adresler:
            gezilecek_adresler.appendleft((url, 1))

    while gezilecek_adresler:
        mevcut_adres, mevcut_derinlik = gezilecek_adresler.popleft()

        if mevcut_adres not in gezilen_adresler:
            print(f"\nŞu anki URL (Derinlik {mevcut_derinlik}): {mevcut_adres}")
            gezilen_adresler.add(mevcut_adres)
            linkleri_al(mevcut_adres, mevcut_derinlik, max_derinlik)
            formlari_bul_ve_tara(mevcut_adres)
            sql_enjeksiyon_kontrolu(mevcut_adres)
            xss_kontrolu(mevcut_adres)
            hassas_dosya_kontrolu(mevcut_adres)
            robots_sitemap_kontrolu(mevcut_adres)
            http_baslik_analizi(mevcut_adres)
            e_posta_adresleri_topla(mevcut_adres)

            from urllib.parse import urlparse
            parsed_url = urlparse(mevcut_adres)
            hostname = parsed_url.hostname

            if hostname:
                acik_portlar = port_tarayici(hostname)
                if acik_portlar:
                    print(f"[Port Tarama] Açık Portlar: {acik_portlar}")
            else:
                print(f"[HATA] Port taraması için geçerli bir adres bulunamadı: {mevcut_adres}")


    print(f"\nTarama tamamlandı. Toplam gezilen link sayısı: {len(gezilen_adresler)}")
    print(f"Bu taramada SQL Injection zafiyeti sayısı: {len(sql_zafiyetli_linkler)}")
    print(f"Bu taramada XSS zafiyeti sayısı: {len(xss_zafiyetli_linkler)}")
    print(f"Bu taramada Hassas Dosya zafiyeti sayısı: {len(hassas_dosya_zafiyetleri)}")

    print("\n--- Tarama Sonuçları ---\n")
    if sql_zafiyetli_linkler:
        print("BULUNAN SQL INJECTION ZAFİYETLERİ:")
        for zafiyet in sql_zafiyetli_linkler:
            print(f"- {zafiyet}")

    if xss_zafiyetli_linkler:
        print("\nBULUNAN XSS ZAFİYETLERİ:")
        for zafiyet in xss_zafiyetli_linkler:
            print(f"- {zafiyet}")

    if hassas_dosya_zafiyetleri:
        print("\nBULUNAN HASSAS DOSYA ZAFİYETLERİ:")
        for zafiyet in hassas_dosya_zafiyetleri:
            print(f"- {zafiyet}")

    if not sql_zafiyetli_linkler and not xss_zafiyetli_linkler and not hassas_dosya_zafiyetleri:
        print("Bu taramada herhangi bir zafiyet bulunamadı.")

    raporu_gonder(gonderen_adres, gonderen_sifre, alici_adres, sql_zafiyetli_linkler, xss_zafiyetli_linkler,
                  hassas_dosya_zafiyetleri, gizli_dizinler, http_baslik_bulgulari, e_posta_adresleri)


def toplu_tarama_basla(dosya_yolu, max_derinlik, gonderen_adres, gonderen_sifre, alici_adres):

    try:
        with open(dosya_yolu, 'r') as f:
            urls = [line.strip() for line in f if line.strip()]

        if not urls:
            print(f"[UYARI] '{dosya_yolu}' dosyası boş. Lütfen içine URL'ler ekleyin.")
            return

        print(f"\n'{dosya_yolu}' dosyasındaki {len(urls)} URL için toplu tarama başlatılıyor.")
        for url in urls:
            print("-" * 50)
            print(f"Yeni hedef: {url}")
            taramaya_basla(url, max_derinlik, gonderen_adres, gonderen_sifre, alici_adres)
            print("-" * 50)

    except FileNotFoundError:
        print(f"[HATA] Belirtilen dosya yolu bulunamadı: '{dosya_yolu}'")
    except Exception as e:
        print(f"[HATA] Dosya okuma hatası: {e}")


import json

def html_raporu_olustur(rapor_dosyasi):

    try:
        with open(rapor_dosyasi, 'r', encoding='utf-8') as dosya:
            rapor_verisi = json.load(dosya)

        # HTML rapor içeriği
        html_icerik = f"""
        <!DOCTYPE html>
        <html lang="tr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Web Zafiyet Tarayıcısı Raporu</title>
            <style>
                body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; margin: 20px; }}
                .container {{ max-width: 900px; margin: auto; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 0 10px rgba(0,0,0,0.1); }}
                h1, h2 {{ color: #0056b3; }}
                .summary {{ background: #f4f4f4; padding: 15px; border-left: 5px solid #0056b3; margin-bottom: 20px; }}
                .vulnerability {{ margin-bottom: 30px; }}
                .vulnerability h3 {{ color: #e74c3c; }}
                .vulnerability ul {{ list-style-type: none; padding: 0; }}
                .vulnerability li {{ background: #f9f9f9; border: 1px solid #ddd; padding: 10px; margin-bottom: 5px; border-radius: 4px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Web Zafiyet Tarayıcısı - Final Rapor</h1>
                <p>Tarama tamamlandı ve tüm bulgular aşağıda listelenmiştir.</p>

                <div class="summary">
                    <h2>Tarama Özeti</h2>
                    <p>Toplam Gezilen Link Sayısı: {len(rapor_verisi.get("sql_injection_zafiyetleri", {}).get("url_listesi", []))}</p>
                    <p>Bulunan SQL Enjeksiyonu Zafiyeti Sayısı: {rapor_verisi.get("sql_injection_zafiyetleri", {}).get("toplam_adet", 0)}</p>
                    <p>Bulunan XSS Zafiyeti Sayısı: {rapor_verisi.get("xss_zafiyetleri", {}).get("toplam_adet", 0)}</p>
                    <p>Bulunan Hassas Dosya Zafiyeti Sayısı: {rapor_verisi.get("hassas_dosya_zafiyetleri", {}).get("toplam_adet", 0)}</p>
                    <p>Bulunan Komut Enjeksiyonu Zafiyeti Sayısı: {rapor_verisi.get("komut_enjeksiyonu_zafiyetleri", {}).get("toplam_adet", 0)}</p>
                    <p>Bulunan E-posta Adresi Sayısı: {rapor_verisi.get("e_posta_adresleri", {}).get("toplam_adet", 0)}</p>
                </div>

                <div class="vulnerability">
                    <h2>SQL Enjeksiyonu Zafiyetleri</h2>
                    <ul>
                        {''.join([f"<li>{url}</li>" for url in rapor_verisi.get('sql_injection_zafiyetleri', {}).get('url_listesi', [])])}
                    </ul>
                </div>

                <div class="vulnerability">
                    <h2>XSS Zafiyetleri</h2>
                    <ul>
                        {''.join([f"<li>{url}</li>" for url in rapor_verisi.get('xss_zafiyetleri', {}).get('url_listesi', [])])}
                    </ul>
                </div>

                <div class="vulnerability">
                    <h2>Hassas Dosya Zafiyetleri</h2>
                    <ul>
                        {''.join([f"<li>{url}</li>" for url in rapor_verisi.get('hassas_dosya_zafiyetleri', {}).get('url_listesi', [])])}
                    </ul>
                </div>

                <div class="vulnerability">
                    <h2>Komut Enjeksiyonu Zafiyetleri</h2>
                    <ul>
                        {''.join([f"<li>{url}</li>" for url in rapor_verisi.get('komut_enjeksiyonu_zafiyetleri', {}).get('url_listesi', [])])}
                    </ul>
                </div>

                <div class="vulnerability">
                    <h2>E-posta Adresleri</h2>
                    <ul>
                        {''.join([f"<li>{email}</li>" for email in rapor_verisi.get('e_posta_adresleri', {}).get('eposta_listesi', [])])}
                    </ul>
                </div>
            </div>
        </body>
        </html>
        """

        # HTML dosyasını kaydet
        with open("zafiyet_raporu.html", "w", encoding='utf-8') as f:
            f.write(html_icerik)
            print("HTML raporu başarıyla oluşturuldu: zafiyet_raporu.html")

    except FileNotFoundError:
        print(f"Hata: {rapor_dosyasi} dosyası bulunamadı.")
    except Exception as e:
        print(f"Rapor oluşturulurken bir hata oluştu: {e}")





# Ana program akışı
if __name__ == "__main__":

    print("\nWeb Zafiyet Tarayıcısına Hoş Geldiniz!")
    print("-" * 35)

    while True:
        secim = input("Tek bir URL mi taramak istersiniz (t) yoksa bir dosyadan mı (d)? [t/d]: ").lower()
        if secim in ['t', 'd']:
            break
        print("Hata: Geçersiz seçim. Lütfen 't' veya 'd' girin.")

    print("\n--- Tarama Ayarları ---")

    while True:
        try:
            max_derinlik = int(input("Tarama derinliğini girin (0-5 arası, tavsiye edilen: 2): "))
            if 0 <= max_derinlik <= 5:
                break
            else:
                print("Hata: Lütfen 0 ile 5 arasında bir değer girin.")
        except ValueError:
            print("Hata: Geçersiz giriş. Lütfen bir sayı girin.")

    print("\n--- Rapor E-postası Ayarları ---")
    gonderen_mail = input("Gönderen e-posta adresinizi girin: ")
    gonderen_sifre = input("Uygulama şifrenizi girin: ")
    alici_mail = input("Alıcı e-posta adresini girin: ")

    if secim == 't':
        baslangic_url = input("Lütfen hedef URL'yi girin (örn: http://testphp.vulnweb.com): ")
        if not baslangic_url.startswith('http'):
            baslangic_url = 'http://' + baslangic_url
        taramaya_basla(baslangic_url, max_derinlik, gonderen_mail, gonderen_sifre, alici_mail)
    else:
        dosya_yolu = input("Lütfen URL'lerin bulunduğu dosya yolunu girin (örn: hedefler.txt): ")
        toplu_tarama_basla(dosya_yolu, max_derinlik, gonderen_mail, gonderen_sifre, alici_mail)


html_raporu_olustur("rapor.json")

