const SUNUCU_ADRESI = ""; // Aynı sunucu olduğu için boş bırakılabilir veya window.location.origin kullanılabilir

const ihalar = [
    { id: 1, enlem: 41.49, boylam: 36.10, irtifa: 50, hiz: 35 },
    { id: 2, enlem: 41.50, boylam: 36.11, irtifa: 60, hiz: 42 },
    { id: 3, enlem: 41.48, boylam: 36.09, irtifa: 55, hiz: 30 }
];

function logYaz(metin, renk = "var(--text-light)") {
    const logEkrani = document.getElementById("logEkrani");
    if (!logEkrani) return;

    let satir = document.createElement("div");
    satir.style.color = renk;
    satir.innerHTML = `<span style="color: var(--accent-orange)">></span> ${metin}`;
    logEkrani.prepend(satir);
}

function hataKontrolu(res) {
    if (res.status === 200) return res;
    logYaz(`Hata: ${res.status}`, "red");
    throw new Error("Sunucu Hatası");
}

function sim_girisYap() {
    fetch(SUNUCU_ADRESI + "/api/giris", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kadi: "admin", sifre: "1234" })
    })
        .then(hataKontrolu)
        .then(r => r.json())
        .then(() => logYaz("Simülasyon Girişi Başarılı", "var(--accent-orange)"));
}

function gpsSaati() {
    const d = new Date();
    return {
        saat: d.getUTCHours(),
        dakika: d.getUTCMinutes(),
        saniye: d.getUTCSeconds(),
        milisaniye: d.getUTCMilliseconds()
    };
}

function sim_telemetriGonder(ihaId) {
    const iha = ihalar.find(i => i.id === ihaId) || ihalar[0];
    const veri = {
        takim_numarasi: iha.id,
        iha_enlem: iha.enlem + (Math.random() - 0.5) * 0.01,
        iha_boylam: iha.boylam + (Math.random() - 0.5) * 0.01,
        iha_irtifa: iha.irtifa + randomInt(-5, 5),
        iha_dikilme: 5,
        iha_yonelme: randomInt(0, 360),
        iha_yatis: 0,
        iha_hiz: iha.hiz + randomInt(-2, 2),
        iha_batarya: 80,
        iha_otonom: 1,
        iha_kilitlenme: 0,
        hedef_merkez_X: 0,
        hedef_merkez_Y: 0,
        hedef_genislik: 0,
        hedef_yukseklik: 0,
        gps_saati: gpsSaati()
    };

    fetch(SUNUCU_ADRESI + "/api/telemetri_gonder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(veri)
    })
        .then(hataKontrolu)
        .then(r => r.json())
        .then(data => {
            logYaz(`İHA ${iha.id} Telemetrisi Gönderildi`, "cyan");
        });
}

function sim_kilitlenmeGonder() {
    const veri = {
        kilitlenmeBitisZamani: gpsSaati(),
        otonom_kilitlenme: 1
    };

    fetch(SUNUCU_ADRESI + "/api/kilitlenme_bilgisi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(veri)
    })
        .then(hataKontrolu)
        .then(() => logYaz("Kilitlenme Verisi Gönderildi", "yellow"));
}

function sim_kamikazeGonder() {
    const veri = {
        kamikazeBaslangicZamani: gpsSaati(),
        kamikazeBitisZamani: gpsSaati(),
        qrMetni: "teknofest2025"
    };

    fetch(SUNUCU_ADRESI + "/api/kamikaze_bilgisi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(veri)
    })
        .then(hataKontrolu)
        .then(() => logYaz("Kamikaze Verisi Gönderildi", "orange"));
}

function randomInt(min, max) {
    return Math.floor(Math.random() * (max - min + 1) + min);
}

// Global olarak erişilebilir kılıyoruz
window.sim_girisYap = sim_girisYap;
window.sim_telemetriGonder = sim_telemetriGonder;
window.sim_kilitlenmeGonder = sim_kilitlenmeGonder;
window.sim_kamikazeGonder = sim_kamikazeGonder;












// const SUNUCU_ADRESI = "http://127.0.0.1:5000";

// const ihalar = [
//     {id:1, enlem:41.49, boylam:36.10, irtifa:50, hiz:1.5},
//     {id:2, enlem:41.50, boylam:36.11, irtifa:60, hiz:20},
//     {id:3, enlem:41.48, boylam:36.09, irtifa:55, hiz:1.8}
// ];

// function logYaz(metin, renk="white") {
//     let satir = document.createElement("div");
//     satir.style.color = renk;
//     satir.innerText = metin;

//     const logAlani = document.getElementById("logAlani");
//     if(logAlani) logAlani.prepend(satir);
// }

// function tumIhalariGonder(){
//     ihalar.forEach(iha => {
//         telemetriGonder(iha);
//     });
// }

// function telemetriGonder(iha){

//     const telemetriPaketi = {
//         takim_numarasi: iha.id,
//         iha_enlem: iha.enlem,
//         iha_boylam: iha.boylam,
//         iha_irtifa: iha.irtifa,
//         iha_hiz: iha.hiz,
//         gps_saati:{
//             saat:11,
//             dakika:30,
//             saniye:10,
//             milisaniye:100
//         }
//     };

//     fetch(SUNUCU_ADRESI + "/api/telemetri_gonder",{
//         method:"POST",
//         headers:{"Content-Type":"application/json"},
//         body:JSON.stringify(telemetriPaketi) // 🔥 DÜZELTİLDİ
//     })
//     .then(r => r.json())
//     .then(() => {
//         logYaz(`200 → İHA ${iha.id} gönderildi`, "cyan");
//     });
// }

// function sunucuSaatiniGetir() {
//     fetch(SUNUCU_ADRESI + "/api/sunucusaati")
//     .then(r => r.json())
//     .then(sonuc => {
//         const z = sonuc.data;

//         document.getElementById("sunucuSaati").innerText =
//             `${z.saat}:${z.dakika}:${z.saniye}`;
//     });
// }
// function qrKoordinatiniGetir(){
//     fetch(SUNUCU_ADRESI + "/api/qr_koordinati")
//     .then(r => r.json())
//     .then(sonuc => {

//         document.getElementById("qrBilgisi").innerText =
//         `En: ${sonuc.data.qrEnlem}
// Boy: ${sonuc.data.qrBoylam}`;

//         logYaz("200 → QR Koordinatı Alındı","white");
//     });
// }
// function havaSavunmaSistemleriniGetir(){
//     fetch(SUNUCU_ADRESI + "/api/hss_koordinatlari")
//     .then(r => r.json())
//     .then(sonuc => {

//         let metin = sonuc.data.hss_koordinat_bilgileri
//         .map(h => `ID:${h.id} [${h.hssEnlem}, ${h.hssBoylam}] R:${h.hssYaricap}`)
//         .join("\n");

//         document.getElementById("havaSavunma").innerText = metin;

//         logYaz("200 → HSS Bilgisi Alındı","white");
//     });
// }
// function girisYap() {
//     fetch(SUNUCU_ADRESI + "/api/giris", {
//         method: "POST",
//         headers: {
//             "Content-Type": "application/json"
//         },
//         body: JSON.stringify({
//             kadi: "admin",
//             sifre: "1234"
//         })
//     })
//     .then(r => r.json())
//     .then(() => {
//         logYaz("200 → Giriş başarılı", "green");
//     });
// }
// function ihalariEkranaYaz() {

//     const panel = document.getElementById("ihaPanel");
//     panel.innerHTML = "";

//     ihalar.forEach(iha => {

//         let kart = document.createElement("div");
//         kart.style.border = "1px solid #444";
//         kart.style.margin = "5px";
//         kart.style.padding = "10px";

//         kart.innerHTML = `
//             <b>İHA ${iha.id}</b><br>
//             Enlem: ${iha.enlem}<br>
//             Boylam: ${iha.boylam}<br>
//             İrtifa: ${iha.irtifa} m<br>
//             Hız: ${iha.hiz} m/s
//         `;

//         panel.appendChild(kart);
//     });
// }
// setInterval(() => {
//     tumIhalariGonder();   // gönder
//     ihalariEkranaYaz();   // ekrana yaz
// }, 2000);









// function girisYap() {
//     const kullaniciAdi = prompt("Takım Adı:");
//     const sifre = prompt("Şifre:");

//     if (!kullaniciAdi || !sifre) {
//         logYaz("Giriş iptal edildi.", "yellow");
//         return;
//     }

//     fetch(SUNUCU_ADRESI + "/api/giris", {
//         method: "POST",
//         headers: {
//             "Accept": "application/json",
//             "Content-Type": "application/json"
//         },
//         body: JSON.stringify({
//             kadi: kullaniciAdi.trim(),
//             sifre: sifre.trim()
//         })
//     })
//     .then(cevap => {
//         if (cevap.status === 200) {
//             return cevap.json();
//         } else {
//             logYaz("400 → Giriş Bilgileri Hatalı!", "red");
//             throw new Error("Giriş başarısız");
//         }
//     })
//     .then(veri => {
//         if (veri.status === "success") {
//             logYaz("200 → Giriş Başarılı!", "#4cff4c");
//         }
//     })
//     .catch(err => console.error("Hata:", err));
// }


// let sunucuZamani = null;

// function sunucuSaatiniGetir() {
//     fetch(SUNUCU_ADRESI + "/api/sunucusaati")
//     .then(r => r.json())
//     .then(sonuc => {
//         const z = sonuc.data;

//         sunucuZamani = new Date(
//             2026, 0, z.gun,
//             z.saat,
//             z.dakika,
//             z.saniye,
//             z.milisaniye
//         );
//     });
// }


// setInterval(() => {
//     if (!sunucuZamani) return;

//     sunucuZamani.setMilliseconds(
//         sunucuZamani.getMilliseconds() + 1000
//     );

//     function pad(n) {
//         return n.toString().padStart(2, "0");
//     }

//     document.getElementById("sunucuSaati").innerText =
//         `${pad(sunucuZamani.getHours())}:` +
//         `${pad(sunucuZamani.getMinutes())}:` +
//         `${pad(sunucuZamani.getSeconds())}`;
// }, 1000);

// function kilitlenmeBilgisiGonder(){

//     const kilitlenmeVerisi = {

//         "kilitlenmeBaslangicZamani":{

//             "saat":11,

//             "dakika":40,

//             "saniye":50,

//             "milisaniye":100

//         },

//         "kilitlenmeBitisZamani":{

//             "saat":11,

//             "dakika":41,

//             "saniye":3,

//             "milisaniye":141

//         },

//         "otonom_kilitlenme":1

//     };



//     fetch(SUNUCU_ADRESI + "/api/kilitlenme_bilgisi",{

//         method:"POST",

//         headers:{"Content-Type":"application/json"},

//         body:JSON.stringify(kilitlenmeVerisi)

//     })

//     .then(hataKontrolu)

//     .then(r => r.json())

//     .then(() =>

//         logYaz("200 → Kilitlenme Bilgisi Gönderildi","yellow")

//     );

// }



// function kamikazeBilgisiGonder(){

//     const kamikazeVerisi = {

//         "kamikazeBaslangicZamani":{

//             "saat":11,

//             "dakika":44,

//             "saniye":13,

//             "milisaniye":361

//         },

//         "kamikazeBitisZamani":{

//             "saat":11,

//             "dakika":44,

//             "saniye":27,

//             "milisaniye":874

//         },

//         "qrMetni":"teknofest2026"

//     };



//     fetch(SUNUCU_ADRESI + "/api/kamikaze_bilgisi",{

//         method:"POST",

//         headers:{"Content-Type":"application/json"},

//         body:JSON.stringify(kamikazeVerisi)

//     })

//     .then(hataKontrolu)

//     .then(r => r.json())

//     .then(() =>

//         logYaz("200 → Kamikaze Bilgisi Gönderildi","#ff7a00")

//     );

// }



// function qrKoordinatiniGetir(){

//     fetch(SUNUCU_ADRESI + "/api/qr_koordinati")

//     .then(hataKontrolu)

//     .then(r => r.json())

//     .then(sonuc => {

//         document.getElementById("qrBilgisi").innerText =

//         `En: ${sonuc.data.qrEnlem}

// Boy: ${sonuc.data.qrBoylam}`;

//         logYaz("200 → QR Koordinatı Alındı","white");

//     });

// }



// function havaSavunmaSistemleriniGetir(){

//     fetch(SUNUCU_ADRESI + "/api/hss_koordinatlari")

//     .then(hataKontrolu)

//     .then(r => r.json())

//     .then(sonuc => {

//         let metin = sonuc.data.hss_koordinat_bilgileri

//         .map(h => `ID:${h.id} [${h.hssEnlem}, ${h.hssBoylam}] R:${h.hssYaricap}`)

//         .join("\n");

//         document.getElementById("havaSavunma").innerText = metin || "HSS Verisi Yok";

//         logYaz("200 → HSS Bilgisi Alındı","white");

//     });

// }







// sunucuSaatiniGetir();