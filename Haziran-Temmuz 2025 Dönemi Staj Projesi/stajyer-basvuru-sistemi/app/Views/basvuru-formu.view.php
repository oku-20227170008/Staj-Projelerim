<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?= $pageTitle ?? 'Başvuru Sistemi' ?></title>
    <style>
        body { font-family: sans-serif; background-color: #f4f4f4; color: #333; }
        .container { max-width: 600px; margin: 50px auto; padding: 20px; background-color: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { text-align: center; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input[type="text"], input[type="email"], input[type="tel"], textarea { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }
        button { width: 100%; padding: 10px; background-color: #3498db; color: white; border: none; border-radius: 4px; font-size: 16px; cursor: pointer; }
        button:hover { background-color: #2980b9; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Stajyer Başvuru Formu</h1>
        <form action="/stajyer-basvuru-sistemi/public/basvuru" method="POST" enctype="multipart/form-data">
            <div class="form-group">
                <label for="ad_soyad">Ad Soyad</label>
                <input type="text" id="ad_soyad" name="ad_soyad" required>
            </div>
            <div class="form-group">
                <label for="email">E-posta</label>
                <input type="email" id="email" name="email" required>
            </div>
            <div class="form-group">
                <label for="telefon">Telefon</label>
                <input type="tel" id="telefon" name="telefon">
            </div>
            <div class="form-group">
                <label for="universite">Üniversite</label>
                <input type="text" id="universite" name="universite">
            </div>
            <div class="form-group">
                <label for="bolum">Bölüm</label>
                <input type="text" id="bolum" name="bolum">
            </div>
            <div class="form-group">
                <label for="on_yazi">Ön Yazı</label>
                <textarea id="on_yazi" name="on_yazi" rows="5"></textarea>
            </div>
            <div class="form-group">
                <label for="staj_belgesi">Zorunlu Staj Belgesi (Varsa, Sadece PDF)</label>
                <input type="file" id="staj_belgesi" name="staj_belgesi" accept=".pdf">
            </div>

            <button type="submit">Başvuruyu Gönder</button>
        </form>
    </div>
</body>
</html>