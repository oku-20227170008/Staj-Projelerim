<?php
// app/Core/Router.php

namespace App\Core;

class Router {
    // Rotaları saklayacağımız dizi. ['GET' => [...], 'POST' => [...]] yapısında olacak.
    protected $routes = [];

    // Yeni bir GET rotası tanımlamamızı sağlayacak metod.
    public function get($uri, $controllerAction) {
        $this->routes['GET'][$uri] = $controllerAction;
    }

    // Yeni bir POST rotası tanımlamamızı sağlayacak metod.
    public function post($uri, $controllerAction) {
        $this->routes['POST'][$uri] = $controllerAction;
    }

    /**
     * Gelen isteği analiz edip ilgili controller'ı çalıştıran ana metod.
     */
    public function dispatch($uri, $requestMethod) {
        // İsteğe uygun rota var mı kontrol et
        if (array_key_exists($uri, $this->routes[$requestMethod])) {
            
            // Rotanın karşılığı olan ['Controller', 'method'] bilgisini al
            $action = $this->routes[$requestMethod][$uri];
            
            $controllerName = $action[0]; // Örn: App\Controllers\HomeController
            $methodName = $action[1];     // Örn: index

            // Controller sınıfından yeni bir nesne oluştur
            $controller = new $controllerName();

            // Nesnenin ilgili metodunu çalıştır
            $controller->$methodName();

        } else {
            // Eşleşen bir rota bulunamazsa 404 hatası ver
            http_response_code(404);
            echo "404 - Sayfa Bulunamadı";
        }
    }
}