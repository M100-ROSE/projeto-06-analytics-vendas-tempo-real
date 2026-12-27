function aplicarFiltros() {
    const periodoInput = document.getElementById('periodo');
    const canalInput = document.getElementById('canal');
    currentPeriodo = periodoInput.value.trim();
    currentCanal = canalInput.value.trim();

    // Atualiza a lista de vendas (filtrada ou não)
    if (!isMockMode) {
        // Busca na API
        fetchJSON(`${API_BASE}vendas?periodo=${encodeURIComponent(currentPeriodo)}&canal=${encodeURIComponent(currentCanal)}`)
            .then(v => {
                vendas = v;
                renderSalesTable();
            })
            .catch(err => {
                console.warn('Falha ao filtrar vendas', err);
            });
    } else {
        // Filtra localmente os dados mock
        const filtered = vendas.filter(v => {
            const matchesPeriod = currentPeriodo === '' || v.dataHora.startsWith(currentPeriodo);
            const matchesCanal = currentCanal === '' || v.canal === currentCanal;
            return matchesPeriod && matchesCanal;
        });
        vendas = filtered;
        renderSalesTable();
    }
}