# ETF Takip: Kurulum (tek seferlik, ~15 dakika, Terminal yok)

Site GitHub Pages'te ücretsiz yayınlanır. GitHub Actions da her hafta içi veriyi kendisi günceller:
ABD seansında yaklaşık 2 saatte bir, kapanıştan sonra da bir kez.

## 1. GitHub hesabı ve depo
1. github.com'da ücretsiz bir hesap aç (varsa giriş yap).
2. Sağ üstte **+ → New repository**.
3. Name: `etf-takip`. **Public** seçili olsun (ücretsiz Pages için gerekli; içinde kişisel bilgi yok).
4. **Create repository**.

## 2. Dosyaları yükle
1. Depo sayfasında **uploading an existing file** bağlantısına (ya da **Add file → Upload files**) tıkla.
2. Zip'ten çıkan klasördeki şu dosyaları ve klasörleri sürükle bırak:
   - `index.html`
   - `etfs.json`
   - `scripts` klasörü (içinde `fetch_data.py` var)
3. Alttaki **Commit changes** butonuna bas.

## 3. Otomatik güncelleme dosyasını oluştur
Mac, adı nokta ile başlayan `.github` klasörünü gizler. Bu yüzden bu dosyayı GitHub'da elle oluşturuyoruz:
1. **Add file → Create new file**.
2. Dosya adı kutusuna tam olarak şunu yaz: `.github/workflows/update.yml`
   (eğik çizgileri yazdıkça klasörler kendiliğinden oluşur).
3. Zip içindeki `update.yml.txt` dosyasını TextEdit ile aç, tamamını kopyala ve buraya yapıştır.
4. **Commit changes**.

## 4. İzinleri aç
1. Depoda **Settings → Actions → General**.
2. En altta **Workflow permissions → Read and write permissions** seç, **Save**.

## 5. İlk veriyi çek
1. Üstteki **Actions** sekmesi. Bir uyarı çıkarsa "I understand… enable" butonuna bas.
2. Soldan **ETF verisini guncelle → Run workflow → Run workflow**.
3. 1-2 dakika sonra yeşil tik çıkar. Depoda `data/etf_data.json` dosyası oluşmuş olmalı.

## 6. Siteyi yayınla
1. **Settings → Pages**.
2. Source: **Deploy from a branch**, Branch: **main**, klasör **/ (root)**, **Save**.
3. 1-2 dakika sonra adresin aynı sayfada görünür: `https://KULLANICIADIN.github.io/etf-takip/`

**iPhone:** Adresi Safari'de aç → Paylaş → **Ana Ekrana Ekle**. Uygulama gibi açılır.
**Mac:** Chrome'da adresi açıp ⋮ → **Yayınla, kaydet ve paylaş → Sayfayı uygulama olarak yükle** dersen ayrı pencerede açılır.

## Liste nasıl değiştirilir
`etfs.json` dosyasını GitHub'da açıp kalem simgesiyle düzenle. Her satırda kod (`t`), ad, kategori (`cat`) ve alt grup (`sub`) var. Yeni ETF eklemek için bir satırı kopyalayıp kodunu ve adını değiştirmen yeterli. Bir sonraki güncellemede listeye gelir.

## Sorun olursa
- Sitede **"Veri gecikmeli"** uyarısı çıkarsa Actions sekmesine bak. Kırmızı çarpı varsa işi tekrar çalıştır (**Re-run**).
- GitHub, uzun süre (60 gün) hiçbir değişiklik olmayan depolarda zamanlanmış işleri kapatabiliyor. Öyle olursa Actions sekmesinde **Enable workflow** butonu çıkar, ona basman yeterli.
- Veri Yahoo Finance'tan gelir. Ücretsiz bir kaynak olduğu için ara sıra bir güncelleme boş geçebilir; bir sonraki saatte düzelir.
