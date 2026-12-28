const API_BASE =
    window.location.protocol === 'file:'
        ? 'http://localhost:8000/api/'
        : `${window.location.protocol}//${window.location.hostname}:8000/api/`;

let vendasAtuais = [];

function fmtMoeda(valor) {
    return Number(valor || 0).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

async function fetchJSON(url, options) {
    const resp = await fetch(url, options);
    if (!resp.ok) {
        const texto = await resp.text().catch(() => '');
        throw new Error(`HTTP ${resp.status}: ${texto}`);
    }
    return resp.json();
}

function renderCards(dash) {
    document.getElementById('valor-receita').textContent = fmtMoeda(dash.receita_total);
    document.getElementById('valor-ticket').textContent = fmtMoeda(dash.ticket_medio);
    document.getElementById('valor-num-vendas').textContent = dash.num_vendas ?? 0;
}

function renderChart(serie) {
    const bars = document.getElementById('grafico-bars');
    const labels = document.getElementById('grafico-labels');
    bars.innerHTML = '';
    labels.innerHTML = '';
    if (!serie || serie.length === 0) return;

    const maxReceita = Math.max(...serie.map((p) => p.receita), 1);
    const larguraUtil = 500;
    const espaco = larguraUtil / serie.length;
    const larguraBarra = Math.max(5, espaco * 0.6);

    serie.slice(-14).forEach((ponto, i) => {
        const altura = (ponto.receita / maxReceita) * 200;
        const x = 50 + i * espaco + (espaco - larguraBarra) / 2;
        const y = 250 - altura;

        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', larguraBarra);
        rect.setAttribute('height', altura);
        rect.setAttribute('fill', '#004d7a');
        const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        title.textContent = `${ponto.data}: R$ ${fmtMoeda(ponto.receita)}`;
        rect.appendChild(title);
        bars.appendChild(rect);

        const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        label.setAttribute('x', x + larguraBarra / 2);
        label.setAttribute('y', 270);
        label.setAttribute('font-size', '10');
        label.setAttribute('text-anchor', 'middle');
        label.textContent = (ponto.data || '').slice(5);
        labels.appendChild(label);
    });
}

function renderTopProdutos(top) {
    const lista = document.getElementById('top-produtos-list');
    lista.innerHTML = '';
    if (!top || top.length === 0) {
        lista.innerHTML = '<li class="loading">Sem produtos vendidos.</li>';
        return;
    }
    top.forEach((p) => {
        const li = document.createElement('li');
        li.textContent = `${p.produtoId}: ${p.quantidade} unidade(s)`;
        lista.appendChild(li);
    });
}

function renderSalesTable() {
    const tbody = document.getElementById('sales-table-body');
    tbody.innerHTML = '';
    if (!vendasAtuais.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="loading">Nenhuma venda encontrada.</td></tr>';
        return;
    }
    vendasAtuais.slice().reverse().forEach((v) => {
        const tr = document.createElement('tr');
        const total = v.quantidade * v.valorUnitario;
        tr.innerHTML = `
            <td>${v.id}</td>
            <td>${v.produtoId}</td>
            <td>${v.quantidade}</td>
            <td>R$ ${fmtMoeda(total)}</td>
            <td>${v.dataHora || ''}</td>
            <td>${v.canal || ''}</td>`;
        tbody.appendChild(tr);
    });
}

function renderAlertas(alertas) {
    const tbody = document.getElementById('alerts-table-body');
    tbody.innerHTML = '';
    if (!alertas.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="loading">Nenhum alerta cadastrado.</td></tr>';
        return;
    }
    alertas.forEach((a) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${a.id}</td>
            <td>${a.descricao}</td>
            <td>${a.tipo}</td>
            <td>${a.limite}</td>
            <td>${a.status}</td>`;
        tbody.appendChild(tr);
    });
}

function renderDisparados(disparados) {
    const lista = document.getElementById('alertas-disparados-list');
    lista.innerHTML = '';
    if (!disparados.length) {
        lista.innerHTML = '<li class="loading">Nenhum alerta disparado.</li>';
        return;
    }
    disparados.slice().reverse().forEach((d) => {
        const li = document.createElement('li');
        li.textContent = `${d.dataHora} — ${d.mensagem}`;
        lista.appendChild(li);
    });
}

async function carregarDashboard() {
    const dash = await fetchJSON(`${API_BASE}dashboard`);
    renderCards(dash);
    renderChart(dash.serie_temporal);
    renderTopProdutos(dash.top_produtos);
}

async function carregarVendas() {
    const periodo = document.getElementById('periodo').value.trim();
    const canal = document.getElementById('canal').value.trim();
    const params = new URLSearchParams();
    if (periodo) params.set('periodo', periodo);
    if (canal) params.set('canal', canal);
    const query = params.toString() ? `?${params}` : '';
    vendasAtuais = await fetchJSON(`${API_BASE}vendas${query}`);
    renderSalesTable();
}

async function carregarAlertas() {
    const [alertas, disparados] = await Promise.all([
        fetchJSON(`${API_BASE}alertas`),
        fetchJSON(`${API_BASE}alertas/disparados`),
    ]);
    renderAlertas(alertas);
    renderDisparados(disparados);
}

async function atualizarTudo() {
    try {
        await Promise.all([carregarDashboard(), carregarVendas(), carregarAlertas()]);
    } catch (err) {
        console.warn('Falha ao atualizar dados:', err);
    }
}

function conectarSSE() {
    const indicator = document.getElementById('live-indicator');
    const source = new EventSource(`${API_BASE}vendas/stream`);

    source.addEventListener('conectado', () => {
        indicator.textContent = 'Atualizando ao vivo (SSE conectado)';
        indicator.style.color = '#4caf50';
    });

    source.addEventListener('venda', (event) => {
        const venda = JSON.parse(event.data);
        indicator.textContent = `Nova venda recebida ao vivo: ${venda.produtoId}`;
        carregarDashboard().catch(() => {});
        carregarVendas().catch(() => {});
    });

    source.addEventListener('alerta', (event) => {
        const alerta = JSON.parse(event.data);
        indicator.textContent = `Alerta: ${alerta.mensagem}`;
        indicator.style.color = '#ff9800';
        carregarAlertas().catch(() => {});
    });

    source.onerror = () => {
        indicator.textContent = 'SSE desconectado. Tentando reconectar...';
        indicator.style.color = '#ff9800';
    };
}

document.getElementById('filters-form').addEventListener('submit', (e) => {
    e.preventDefault();
    carregarVendas().catch((err) => console.warn('Falha ao filtrar vendas', err));
});

document.getElementById('sale-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = {
        produtoId: document.getElementById('produto-id').value.trim(),
        quantidade: Number(document.getElementById('quantidade').value),
        valorUnitario: Number(document.getElementById('valor').value),
        canal: document.getElementById('canal-venda').value.trim(),
    };
    try {
        await fetchJSON(`${API_BASE}vendas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        e.target.reset();
        document.getElementById('quantidade').value = 1;
        await atualizarTudo();
    } catch (err) {
        alert(`Erro ao registrar venda: ${err.message}`);
    }
});

document.getElementById('product-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = {
        nome: document.getElementById('produto-nome').value.trim(),
        categoria: document.getElementById('produto-categoria').value.trim(),
        preco: Number(document.getElementById('produto-preco').value),
    };
    try {
        await fetchJSON(`${API_BASE}produtos`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        e.target.reset();
    } catch (err) {
        alert(`Erro ao cadastrar produto: ${err.message}`);
    }
});

document.getElementById('alert-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = {
        descricao: document.getElementById('alert-descricao').value.trim(),
        tipo: document.getElementById('alert-tipo').value,
        limite: Number(document.getElementById('alert-limite').value),
    };
    try {
        await fetchJSON(`${API_BASE}alertas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        e.target.reset();
        await carregarAlertas();
    } catch (err) {
        alert(`Erro ao criar alerta: ${err.message}`);
    }
});

atualizarTudo();
conectarSSE();
