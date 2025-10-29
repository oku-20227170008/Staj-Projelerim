<?php
// public/index.php

require_once '../init.php';

// Yeni bir router nesnesi oluştur
$router = new App\Core\Router();

// Rotaları (URL'leri) tanımla
// Tarayıcıda /public/ adresine gelindiğinde hangi controller'ın hangi metodunun çalışacağını belirtiyoruz.
$router->get('/stajyer-basvuru-sistemi/public/', ['App\Controllers\HomeController', 'index']);
$router->get('/stajyer-basvuru-sistemi/public/basvuru', ['App\Controllers\BasvuruController', 'create']); // YENİ EKLENDİ
$router->post('/stajyer-basvuru-sistemi/public/basvuru', ['App\Controllers\BasvuruController', 'store']); // YENİ EKLENDİ

// İsteğin URI ve Metod bilgilerini al
$uri = $_SERVER['REQUEST_URI'];
$method = $_SERVER['REQUEST_METHOD'];

// Router'a isteği gönder, o da doğru controller'ı çalıştırsın
$router->dispatch($uri, $method);