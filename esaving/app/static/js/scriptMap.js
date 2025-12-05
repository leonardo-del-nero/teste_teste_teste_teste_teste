document.addEventListener('DOMContentLoaded', function() {
    // 1. Inicializa o Mapa (Centralizado em SP)
    var map = L.map('map').setView([-23.5505, -46.6333], 11);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    // ============================================================
    // PARTE 1: SEUS PONTOS FIXOS (MOCK) - PARA TESTE
    // ============================================================
    var ecopontos = [
        { name: "Ecoponto - Liberdade", lat: -23.5561, lon: -46.6346 },
        { name: "Ecoponto - Metalúrgicos", lat: -23.5642, lon: -46.8138 },
        { name: "Ecoponto - Vila dos Remédios", lat: -23.5138, lon: -46.7541 },
        { name: "Ecoponto - Parque Imperial", lat: -23.4903, lon: -46.8049 },
        { name: "Ecoponto - Jardim das Belezas", lat: -23.5257, lon: -46.8405 }
    ];

    ecopontos.forEach(function(ponto) {
        var marker = L.marker([ponto.lat, ponto.lon]).addTo(map);
        marker.bindPopup(`
            <div style="text-align:center;">
                <b style="color:blue;">TESTE: ${ponto.name}</b><br>
                <span>Este ponto é fixo (Mock)</span>
            </div>
        `);
    });

    // ============================================================
    // PARTE 2: PONTOS DO BANCO DE DADOS (DINÂMICOS)
    // ============================================================
    var dataElement = document.getElementById('pontos-data');
    if (dataElement) {
        try {
            var pontosBanco = JSON.parse(dataElement.textContent);

            if (pontosBanco && pontosBanco.length > 0) {
                pontosBanco.forEach(function(ponto) {
                    // Ícone Verde para diferenciar os do banco
                    var iconeVerde = new L.Icon({
                        iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
                        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                        iconSize: [25, 41],
                        iconAnchor: [12, 41],
                        popupAnchor: [1, -34],
                        shadowSize: [41, 41]
                    });

                    var marker = L.marker([ponto.lat, ponto.lon], {icon: iconeVerde}).addTo(map);
                    
                    marker.bindPopup(`
                        <div style="text-align:center;">
                            <h6 style="color:#198754; font-weight:bold;">${ponto.name}</h6>
                            <small>${ponto.parceiro}</small><br>
                            <p>${ponto.desc}</p>
                            <a href="https://www.google.com/maps/search/?api=1&query=${ponto.lat},${ponto.lon}" 
                               target="_blank" class="btn btn-sm btn-outline-success">Ir para lá</a>
                        </div>
                    `);
                });
            }
        } catch (e) {
            console.error("Erro ao ler JSON do banco:", e);
        }
    }
});
