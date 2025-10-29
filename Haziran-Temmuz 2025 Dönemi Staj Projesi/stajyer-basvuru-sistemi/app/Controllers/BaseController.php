<?php
// app/Controllers/BaseController.php

namespace App\Controllers;

class BaseController {
    
    /**
     * View dosyasını yükler ve veri aktarır.
     * @param string $viewName Yüklenecek view dosyasının adı.
     * @param array $data View dosyasına aktarılacak veriler.
     */
    public function view($viewName, $data = []) {
        // Bu fonksiyon, bir dizideki anahtarları değişkenlere dönüştürür.
        // Örn: ['ad' => 'Ali'] dizisi, $ad = 'Ali'; değişkenini oluşturur.
        extract($data);

        // View dosyasının tam yolunu oluştur ve yükle.
        require_once __DIR__ . "/../Views/{$viewName}.view.php";
    }
}