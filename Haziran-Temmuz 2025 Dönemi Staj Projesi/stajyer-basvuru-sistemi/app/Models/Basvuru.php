<?php
// app/Models/Basvuru.php

namespace App\Models;

use App\Core\Database; // Database sınıfımızı kullanıyoruz
use PDO;

class Basvuru {
    private $db;

    public function __construct() {
        // Database sınıfından veritabanı bağlantısını alıyoruz.
        $this->db = Database::getInstance()->getConnection();
    }

    /**
     * Yeni bir başvuruyu veritabanına ekler.
     * @param array $data Formdan gelen veriler ($_POST)
     */
    public function create($data) {
        try {
            $sql = "INSERT INTO basvurular (ad_soyad, email, telefon, universite, bolum, on_yazi, staj_belgesi_yolu) 
                    VALUES (:ad_soyad, :email, :telefon, :universite, :bolum, :on_yazi, :staj_belgesi_yolu)";
            
            $stmt = $this->db->prepare($sql);

            // Tüm parametreleri bir dizi içinde doğrudan execute metoduna gönderiyoruz.
            $stmt->execute([
                ':ad_soyad'           => $data['ad_soyad'],
                ':email'              => $data['email'],
                ':telefon'            => $data['telefon'],
                ':universite'         => $data['universite'],
                ':bolum'              => $data['bolum'],
                ':on_yazi'            => $data['on_yazi'],
                ':staj_belgesi_yolu'  => $data['staj_belgesi_yolu'] ?? null
            ]);
            
            return true;

        } catch (\PDOException $e) {
            // Hata olursa (örn: aynı email ile ikinci kayıt) hatayı yazdır.
            die("Kayıt Hatası: " . $e->getMessage());
        }
    }
}