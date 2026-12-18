// Farbschema vor dem ersten Bild setzen (im <head>, nicht am Ende von <body>), sonst blitzt
// beim Laden das Schema des Geräts auf; den Knopf dazu baut app.js (Schlüssel kih-theme)
try{ const t = localStorage.getItem('kih-theme'); if (t === 'light' || t === 'dark') document.documentElement.dataset.theme = t; }catch(e){}
