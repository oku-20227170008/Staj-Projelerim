<?php
// app/Controllers/BasvuruController.php

namespace App\Controllers;

use App\Models\Basvuru; // Basvuru modelini kullanacağımızı belirtiyoruz.

class BasvuruController extends BaseController {
    
    /**
     * Boş başvuru formunu gösterir. (GET isteği için)
     */
    public function create() {
        $this->view('basvuru-formu', [
            'pageTitle' => 'Yeni Başvuru'
        ]);
    }

    /**
     * Formdan gelen verileri veritabanına kaydeder. (POST isteği için)
     */
    public function store() {
        $belgeYolu = null; // Başlangıçta dosya yolu boş.

        // 1. Dosya yüklenmiş mi kontrol et. (UPLOAD_ERR_NO_FILE hatası yoksa dosya seçilmiştir)
        if (isset($_FILES['staj_belgesi']) && $_FILES['staj_belgesi']['error'] !== UPLOAD_ERR_NO_FILE) {
            
            $file = $_FILES['staj_belgesi'];

            // 2. Yüklemede bir hata var mı kontrol et.
            if ($file['error'] === UPLOAD_ERR_OK) {
                
                // 3. Dosya boyutunu kontrol et (örn: max 2MB).
                $maxFileSize = 2 * 1024 * 1024; // 2 MB
                if ($file['size'] > $maxFileSize) {
                    die("Hata: Dosya boyutu 2MB'den büyük olamaz.");
                }

                // 4. Dosya tipini kontrol et (sadece pdf).
                $allowedFileType = 'application/pdf';
                // mime_content_type fonksiyonu dosyanın gerçek tipini söyler, bu daha güvenlidir.
                $fileType = mime_content_type($file['tmp_name']);
                if ($fileType !== $allowedFileType) {
                    die("Hata: Sadece PDF formatında dosya yükleyebilirsiniz.");
                }

                // 5. Güvenli ve benzersiz bir dosya adı oluştur.
                // Asla kullanıcının gönderdiği orijinal adı kullanma!
                $dosyaAdi = uniqid() . '_' . basename($file['name']);
                $hedefKlasor = __DIR__ . '/../../uploads/';
                $belgeYolu = 'uploads/' . $dosyaAdi; // Veritabanına kaydedilecek yol.

                // 6. Dosyayı geçici konumundan kalıcı konuma taşı.
                if (!move_uploaded_file($file['tmp_name'], $hedefKlasor . $dosyaAdi)) {
                    die("Hata: Dosya yüklenirken bir sorun oluştu.");
                }

            } else {
                // Dosya yüklenirken bir hata oluştuysa...
                die("Dosya yükleme hatası: Hata kodu " . $file['error']);
            }
        }

        // Hem POST verilerini hem de varsa dosya yolunu birleştir.
        $kayitVerisi = $_POST;
        $kayitVerisi['staj_belgesi_yolu'] = $belgeYolu;

        // Modeli oluştur ve veriyi kaydet.
        $basvuruModel = new Basvuru();
        $basvuruModel->create($kayitVerisi);

        // Kullanıcıyı yönlendir.
        header('Location: /stajyer-basvuru-sistemi/public/');
        exit();
    }
}