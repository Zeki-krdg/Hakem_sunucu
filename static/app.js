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
