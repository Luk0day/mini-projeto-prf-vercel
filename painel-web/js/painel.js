// Cálculos e desenhos do painel. Os filtros e a carga dos dados ficam em runtime.js.
// ---------- cálculos: todos respeitam o filtro de estado e período ----------
dash.calc('c_kpi', {
  inputs: ['ano_uf'], title: 'Resumo do filtro',
  description: 'Totais do estado e período escolhidos, e mortos a cada 100 acidentes no país no mesmo período.',
  fn: (anoUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const periodo = anoUf.filter((r) => r.ano >= de && r.ano <= ate);
    const sel = periodo.filter((r) => !uf || r.uf === uf);
    const soma = (rs, k) => rs.reduce((s, r) => s + r[k], 0);
    const um = (v) => Math.round(v * 10) / 10;
    const acidentes = soma(sel, 'acidentes'), mortos = soma(sel, 'mortos');
    const letalidade = acidentes ? mortos / acidentes * 100 : 0;
    const letalidadeBrasil = soma(periodo, 'mortos') / soma(periodo, 'acidentes') * 100;
    return [{escopo: uf || 'Brasil', acidentes, mortos, feridos_graves: soma(sel, 'feridos_graves'),
             letalidade: um(letalidade), letalidade_brasil: um(letalidadeBrasil),
             razao: um(letalidade / letalidadeBrasil)}];
  },
});

dash.calc('c_ano', {
  inputs: ['ano_uf'], title: 'Por ano',
  description: 'Acidentes, mortos e mortos a cada 100 acidentes por ano, no filtro e no país.',
  fn: (anoUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const anos = d3.range(de, ate + 1);
    return anos.map((ano) => {
      const doAno = anoUf.filter((r) => r.ano === ano);
      const sel = doAno.filter((r) => !uf || r.uf === uf);
      const acidentes = d3.sum(sel, (r) => r.acidentes), mortos = d3.sum(sel, (r) => r.mortos);
      const br = d3.sum(doAno, (r) => r.mortos) / d3.sum(doAno, (r) => r.acidentes) * 100;
      return {ano, acidentes, mortos, letalidade: Math.round((acidentes ? mortos / acidentes * 100 : 0) * 10) / 10,
              letalidade_brasil: Math.round(br * 10) / 10};
    });
  },
});

dash.calc('c_uf', {
  inputs: ['ano_uf'], title: 'Por estado',
  description: 'Mortos a cada 100 acidentes de cada estado no período escolhido.',
  fn: (anoUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025;
    const periodo = anoUf.filter((r) => r.ano >= de && r.ano <= ate);
    return d3.rollups(periodo, (rs) => ({acidentes: d3.sum(rs, (r) => r.acidentes), mortos: d3.sum(rs, (r) => r.mortos), regiao: rs[0].regiao}), (r) => r.uf)
      .map(([uf, v]) => ({uf, regiao: v.regiao, acidentes: v.acidentes, mortos: v.mortos,
                          letalidade: Math.round(v.mortos / v.acidentes * 1000) / 10}))
      .sort((a, b) => b.letalidade - a.letalidade || d3.ascending(a.uf, b.uf));
  },
});

dash.calc('c_hora', {
  inputs: ['hora_uf'], title: 'Por hora do dia',
  description: 'Mortos a cada 100 acidentes pela hora do acidente, no filtro.',
  fn: (horaUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = horaUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    return d3.range(24).map((hora) => {
      const rs = sel.filter((r) => r.hora === hora);
      const acidentes = d3.sum(rs, (r) => r.acidentes), mortos = d3.sum(rs, (r) => r.mortos);
      return {hora, acidentes, mortos, letalidade: acidentes ? Math.round(mortos / acidentes * 1000) / 10 : 0};
    });
  },
});

dash.calc('c_tipo', {
  inputs: ['tipo_uf'], title: 'Por tipo de acidente',
  description: 'Mortos e mortos a cada 100 acidentes de cada tipo, no filtro.',
  fn: (tipoUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = tipoUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    const total = d3.sum(sel, (r) => r.mortos);
    return d3.rollups(sel, (rs) => ({acidentes: d3.sum(rs, (r) => r.acidentes), mortos: d3.sum(rs, (r) => r.mortos)}), (r) => r.tipo)
      .map(([tipo, v]) => ({tipo, acidentes: v.acidentes, mortos: v.mortos,
                            letalidade: Math.round(v.mortos / v.acidentes * 1000) / 10,
                            pct_mortes: total ? Math.round(v.mortos / total * 1000) / 10 : 0}))
      .sort((a, b) => b.mortos - a.mortos || b.acidentes - a.acidentes);
  },
});

dash.calc('c_causa', {
  inputs: ['causa_uf'], title: 'Por tema de causa (2021 a 2025)',
  description: 'Mortos e mortos a cada 100 acidentes por tema de causa, nos anos de 2021 a 2025 dentro do filtro.',
  fn: (causaUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = causaUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    const total = d3.sum(sel, (r) => r.mortos);
    return d3.rollups(sel, (rs) => ({acidentes: d3.sum(rs, (r) => r.acidentes), mortos: d3.sum(rs, (r) => r.mortos), categoria: rs[0].categoria}), (r) => r.tema)
      .map(([tema, v]) => ({tema, categoria: v.categoria, acidentes: v.acidentes, mortos: v.mortos,
                            letalidade: Math.round(v.mortos / v.acidentes * 1000) / 10,
                            pct_mortes: total ? Math.round(v.mortos / total * 1000) / 10 : 0}))
      .sort((a, b) => b.mortos - a.mortos || b.acidentes - a.acidentes);
  },
});

dash.calc('c_usuario', {
  inputs: ['usuario_uf'], title: 'Por tipo de usuário da via',
  description: 'Parte das pessoas envolvidas e parte dos mortos de cada tipo de usuário, no filtro.',
  fn: (usuarioUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = usuarioUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    const env = d3.sum(sel, (r) => r.envolvidos), mor = d3.sum(sel, (r) => r.mortos);
    return d3.rollups(sel, (rs) => ({envolvidos: d3.sum(rs, (r) => r.envolvidos), mortos: d3.sum(rs, (r) => r.mortos)}), (r) => r.usuario)
      .map(([usuario, v]) => ({usuario, envolvidos: v.envolvidos, mortos: v.mortos,
                               pct_envolvidos: env ? Math.round(v.envolvidos / env * 1000) / 10 : 0,
                               pct_mortes: mor ? Math.round(v.mortos / mor * 1000) / 10 : 0,
                               mortos_por_100: v.envolvidos ? Math.round(v.mortos / v.envolvidos * 1000) / 10 : 0}))
      .sort((a, b) => b.mortos - a.mortos || b.envolvidos - a.envolvidos);
  },
});

dash.calc('c_idade', {
  inputs: ['idade_uf'], title: 'Vítimas fatais por idade',
  description: 'Vítimas fatais com idade informada, por faixa etária, no filtro.',
  fn: (idadeUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const faixas = ['até 17', '18 a 24', '25 a 34', '35 a 44', '45 a 59', '60 ou mais'];
    const sel = idadeUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf) && r.faixa !== 'não informada');
    const total = d3.sum(sel, (r) => r.mortos);
    return faixas.map((faixa) => {
      const mortos = d3.sum(sel.filter((r) => r.faixa === faixa), (r) => r.mortos);
      return {faixa, mortos, pct: total ? Math.round(mortos / total * 1000) / 10 : 0};
    });
  },
});

dash.calc('c_sexo', {
  inputs: ['idade_uf'], title: 'Vítimas fatais por sexo',
  description: 'Parte de homens entre as vítimas fatais com sexo informado, no filtro.',
  fn: (idadeUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = idadeUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    const homens = d3.sum(sel.filter((r) => r.sexo === 'Masculino'), (r) => r.mortos);
    const mulheres = d3.sum(sel.filter((r) => r.sexo === 'Feminino'), (r) => r.mortos);
    return [{homens, mulheres, pct_homens: homens + mulheres ? Math.round(homens / (homens + mulheres) * 1000) / 10 : 0}];
  },
});

dash.calc('c_pista', {
  inputs: ['pista_uf'], title: 'Por tipo de pista',
  description: 'Acidentes, parte das mortes, mortos a cada 100 acidentes e parte das mortes em colisão frontal por tipo de pista, no filtro.',
  fn: (pistaUf) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = pistaUf.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    const total = d3.sum(sel, (r) => r.mortos);
    return ['Simples', 'Dupla', 'Múltipla'].map((pista) => {
      const rs = sel.filter((r) => r.pista === pista);
      const acidentes = d3.sum(rs, (r) => r.acidentes), mortos = d3.sum(rs, (r) => r.mortos);
      const frontais = d3.sum(rs, (r) => r.mortos_frontais);
      return {pista, acidentes, mortos,
              pct_mortes: total ? Math.round(mortos / total * 1000) / 10 : 0,
              letalidade: acidentes ? Math.round(mortos / acidentes * 1000) / 10 : 0,
              pct_mortes_frontais: mortos ? Math.round(frontais / mortos * 1000) / 10 : 0};
    }).filter((r) => r.acidentes > 0);
  },
});

dash.calc('c_trechos', {
  inputs: ['trechos'], title: 'Trechos com mais mortes',
  description: 'Os 10 trechos de 10 km com mais mortes no filtro, entre os 40 com mais mortes de cada estado em 2017 a 2025.',
  fn: (trechos) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = trechos.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    return d3.rollups(sel, (rs) => ({acidentes: d3.sum(rs, (r) => r.acidentes), mortos: d3.sum(rs, (r) => r.mortos), r: rs[0]}),
                      (r) => `${r.uf} ${r.trecho}`)
      .map(([chave, v]) => ({chave, trecho: v.r.trecho, uf: v.r.uf, municipio: v.r.municipio,
                             acidentes: v.acidentes, mortos: v.mortos,
                             letalidade: Math.round(v.mortos / v.acidentes * 1000) / 10}))
      .sort((a, b) => b.mortos - a.mortos || b.acidentes - a.acidentes)
      .slice(0, 10);
  },
});

dash.calc('c_mapa', {
  inputs: ['mapa'], title: 'Mapa dos acidentes com morte',
  description: 'Acidentes com morte e mortos em cada quadrado de 0,25 grau, no filtro.',
  fn: (mapa) => {
    const p = dash.params(), de = Number(p.de) || 2017, ate = Number(p.ate) || 2025, uf = p.uf || '';
    const sel = mapa.filter((r) => r.ano >= de && r.ano <= ate && (!uf || r.uf === uf));
    return d3.rollups(sel, (rs) => ({acidentes_fatais: d3.sum(rs, (r) => r.acidentes_fatais), mortos: d3.sum(rs, (r) => r.mortos)}),
                      (r) => `${r.lat}|${r.lon}`)
      .map(([k, v]) => { const [lat, lon] = k.split('|').map(Number); return {lat, lon, ...v}; });
  },
});

// ---------- utilidades compartilhadas pelos desenhos ----------
window.PRF = {
  UF_NOME: {AC: 'Acre', AL: 'Alagoas', AP: 'Amapá', AM: 'Amazonas', BA: 'Bahia', CE: 'Ceará', DF: 'Distrito Federal',
            ES: 'Espírito Santo', GO: 'Goiás', MA: 'Maranhão', MT: 'Mato Grosso', MS: 'Mato Grosso do Sul', MG: 'Minas Gerais',
            PA: 'Pará', PB: 'Paraíba', PR: 'Paraná', PE: 'Pernambuco', PI: 'Piauí', RJ: 'Rio de Janeiro', RN: 'Rio Grande do Norte',
            RS: 'Rio Grande do Sul', RO: 'Rondônia', RR: 'Roraima', SC: 'Santa Catarina', SP: 'São Paulo', SE: 'Sergipe', TO: 'Tocantins'},
  anoDe: () => Number(dash.params().de) || 2017,
  anoAte: () => Number(dash.params().ate) || 2025,
  int: (v) => Math.round(v).toLocaleString('pt-BR'),
  dec: (v) => Number(v).toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1}),
  // Escreve um valor simples num elemento, ou "—" enquanto o dado não está pronto.
  texto(el, id, f) {
    const s = dash.data(id);
    el.classList.toggle('prf-carregando', s.status === 'loading');
    el.textContent = s.status === 'ok' && s.data && s.data.length ? f(s.data[0]) : '—';
  },
  // Prepara a área de um gráfico: devolve as linhas ou null (e escreve a mensagem certa).
  preparar(el, id) {
    const s = dash.data(id);
    el.classList.toggle('prf-carregando', s.status === 'loading');
    if (s.status === 'ok' && s.data && s.data.length) return s.data;
    const msg = document.createElement('div');
    msg.className = 'prf-vazio';
    msg.textContent = s.status === 'error' ? 'Este gráfico não carregou.' : s.status === 'ok' ? 'Sem dados para este filtro.' : '';
    el.replaceChildren(msg);
    return null;
  },
  // Dica que acompanha o ponteiro, sempre dentro do gráfico.
  dica(el) {
    const d = document.createElement('div');
    d.className = 'prf-dica';
    d.hidden = true;
    return {
      no: d,
      mostrar(event, linhas) {
        d.replaceChildren(...linhas.map((t) => { const x = document.createElement('div'); x.textContent = t; return x; }));
        d.hidden = false;
        const [x, y] = d3.pointer(event, el);
        const w = d.offsetWidth, h = d.offsetHeight;
        d.style.left = `${Math.max(0, Math.min(el.clientWidth - w, x + 12))}px`;
        d.style.top = `${Math.max(0, y - h - 10)}px`;
      },
      esconder() { d.hidden = true; },
    };
  },
  // Barras horizontais com o nome em cima e o valor à direita, boas em tela estreita.
  barras(el, linhas, o) {
    const w = el.clientWidth, alto = 38, h = linhas.length * alto;
    const x = d3.scaleLinear().domain([0, d3.max(linhas, o.valor) || 1]).range([0, w]);
    const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h)
      .attr('role', 'img').attr('aria-label', o.rotulo);
    const dica = PRF.dica(el);
    const g = svg.selectAll('g').data(linhas).join('g').attr('transform', (d, i) => `translate(0,${i * alto})`);
    g.append('text').attr('class', 'nome').attr('x', 0).attr('y', 13).text(o.nome);
    g.append('text').attr('x', w).attr('y', 13).attr('text-anchor', 'end').text(o.texto);
    g.append('rect').attr('x', 0).attr('y', 19).attr('height', 12).attr('rx', 2)
      .attr('width', (d) => Math.max(1, x(o.valor(d))))
      .style('fill', (d) => (o.destaque && o.destaque(d)) ? dash.colors[0] : 'var(--p-chart-muted)')
      .on('mousemove', (e, d) => dica.mostrar(e, o.dica(d))).on('mouseleave', () => dica.esconder());
    el.replaceChildren(svg.node(), dica.no);
    return svg;
  },
};
// ---------- filtros ----------

dash.onData(() => {
  const p = dash.params();
  document.querySelectorAll('.prf-de').forEach((s) => { if (document.activeElement !== s) s.value = String(PRF.anoDe()); });
  document.querySelectorAll('.prf-ate').forEach((s) => { if (document.activeElement !== s) s.value = String(PRF.anoAte()); });
  document.querySelectorAll('.prf-comp').forEach((s) => { s.hidden = !p.uf; });
});
document.querySelectorAll('.prf-de').forEach((s) => s.addEventListener('change', () => {
  const de = Number(s.value);
  dash.setParams(de > PRF.anoAte() ? {de, ate: de} : {de});
}));
document.querySelectorAll('.prf-ate').forEach((s) => s.addEventListener('change', () => {
  const ate = Number(s.value);
  dash.setParams(ate < PRF.anoDe() ? {de: ate, ate} : {ate});
}));
document.querySelectorAll('.prf-limpar').forEach((b) => b.addEventListener('click', () => dash.resetParams()));

dash.draw('uf-select', (sel) => {
  const s = dash.data('c_uf');
  const ufs = s.status === 'ok' ? s.data.map((r) => r.uf).sort(d3.ascending) : [];
  sel.replaceChildren(new Option('Todos (Brasil)', ''), ...ufs.map((uf) => new Option(`${PRF.UF_NOME[uf] || uf} (${uf})`, uf)));
  sel.value = dash.params().uf || '';
  sel.onchange = () => dash.setParams({uf: sel.value});
});

// ---------- frase de resumo e números ----------
dash.draw('escopo', (el) => {
  const uf = dash.params().uf || '';
  el.textContent = uf ? `Em ${PRF.UF_NOME[uf] || uf}` : 'No Brasil';
});
dash.draw('de', (el) => { el.textContent = String(PRF.anoDe()); });
dash.draw('ate', (el) => { el.textContent = String(PRF.anoAte()); });
dash.draw('mortos-txt', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.int(r.mortos)));
dash.draw('acidentes-txt', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.int(r.acidentes)));
dash.draw('let-txt', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.dec(r.letalidade)));
dash.draw('razao', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.dec(r.razao)));
dash.draw('vezes', (el) => PRF.texto(el, 'c_kpi', (r) => (r.razao >= 2 ? 'vezes' : 'vez')));
dash.draw('let-br-txt', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.dec(r.letalidade_brasil)));
dash.draw('kpi-acidentes', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.int(r.acidentes)));
dash.draw('kpi-mortos', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.int(r.mortos)));
dash.draw('kpi-let', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.dec(r.letalidade)));
dash.draw('kpi-let-br', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.dec(r.letalidade_brasil)));
dash.draw('kpi-graves', (el) => PRF.texto(el, 'c_kpi', (r) => PRF.int(r.feridos_graves)));
dash.draw('pct-homens', (el) => PRF.texto(el, 'c_sexo', (r) => PRF.dec(r.pct_homens)));
// ---------- linha por ano ----------
dash.draw('g-ano', (el) => {
  const linhas = PRF.preparar(el, 'c_ano');
  if (!linhas) return;
  const comUf = !!dash.params().uf;
  const w = el.clientWidth, h = 240, m = {l: 36, r: 16, t: 24, b: 28};
  const vals = linhas.flatMap((d) => comUf ? [d.letalidade, d.letalidade_brasil] : [d.letalidade]);
  const lo = Math.floor(d3.min(vals) - 1), hi = Math.ceil(d3.max(vals) + 1);
  const x = d3.scalePoint().domain(linhas.map((d) => d.ano)).range([m.l, w - m.r]).padding(linhas.length === 1 ? 0.5 : 0);
  const y = d3.scaleLinear().domain([Math.max(0, lo), hi]).range([h - m.b, m.t]);
  const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h).attr('role', 'img')
    .attr('aria-label', 'Mortos a cada 100 acidentes por ano');
  const ticks = y.ticks(4);
  svg.append('g').selectAll('line').data(ticks).join('line').attr('x1', m.l).attr('x2', w - m.r)
    .attr('y1', y).attr('y2', y).style('stroke', 'var(--p-chart-grid)');
  svg.append('g').selectAll('text').data(ticks).join('text').attr('x', m.l - 6).attr('y', (d) => y(d) + 4)
    .attr('text-anchor', 'end').text((d) => PRF.dec(d));
  const passo = Math.ceil(linhas.length / Math.max(1, Math.floor(w / 60)));
  svg.append('g').selectAll('text').data(linhas.filter((d, i) => i % passo === 0)).join('text')
    .attr('x', (d) => x(d.ano)).attr('y', h - 6).attr('text-anchor', 'middle').text((d) => d.ano);
  const linha = (k) => d3.line().x((d) => x(d.ano)).y((d) => y(d[k]));
  if (comUf) {
    svg.append('path').datum(linhas).attr('d', linha('letalidade_brasil')).attr('fill', 'none')
      .style('stroke', 'var(--p-chart-reference)').attr('stroke-dasharray', '4 3').attr('stroke-width', 1.5);
  }
  svg.append('path').datum(linhas).attr('d', linha('letalidade')).attr('fill', 'none')
    .style('stroke', dash.colors[0]).attr('stroke-width', 2.5);
  const dica = PRF.dica(el);
  svg.append('g').selectAll('circle').data(linhas).join('circle').attr('cx', (d) => x(d.ano)).attr('cy', (d) => y(d.letalidade))
    .attr('r', 4).style('fill', dash.colors[0])
    .on('mousemove', (e, d) => dica.mostrar(e, [`${d.ano}: ${PRF.dec(d.letalidade)} mortos a cada 100 acidentes`,
      `${PRF.int(d.mortos)} mortos em ${PRF.int(d.acidentes)} acidentes`, `País: ${PRF.dec(d.letalidade_brasil)}`]))
    .on('mouseleave', () => dica.esconder());
  const pontas = linhas.length > 1 ? [linhas[0], linhas[linhas.length - 1]] : [linhas[0]];
  svg.append('g').selectAll('text').data(pontas).join('text').attr('class', 'forte')
    .attr('x', (d) => x(d.ano)).attr('y', (d) => y(d.letalidade) - 10)
    .attr('text-anchor', (d, i) => linhas.length === 1 ? 'middle' : i === 0 ? 'start' : 'end').text((d) => PRF.dec(d.letalidade));
  el.replaceChildren(svg.node(), dica.no);
});

// ---------- barras por estado ----------
dash.draw('g-uf', (el) => {
  const linhas = PRF.preparar(el, 'c_uf');
  if (!linhas) return;
  const uf = dash.params().uf || '';
  const k = dash.data('c_kpi'), media = k.status === 'ok' && k.data.length ? k.data[0].letalidade_brasil : null;
  const w = el.clientWidth, alto = 18, m = {l: 30, r: 40, t: 22}, h = m.t + linhas.length * alto + 4;
  const x = d3.scaleLinear().domain([0, d3.max(linhas, (d) => d.letalidade) || 1]).range([m.l, w - m.r]);
  const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h).attr('role', 'img')
    .attr('aria-label', 'Mortos a cada 100 acidentes por estado');
  const dica = PRF.dica(el);
  const g = svg.selectAll('g.barra').data(linhas).join('g').attr('class', 'barra')
    .attr('transform', (d, i) => `translate(0,${m.t + i * alto})`).style('cursor', 'pointer')
    .on('click', (e, d) => dash.setParams({uf: d.uf === uf ? '' : d.uf}))
    .on('mousemove', (e, d) => dica.mostrar(e, [`${PRF.UF_NOME[d.uf] || d.uf}: ${PRF.dec(d.letalidade)} mortos a cada 100 acidentes`,
      `${PRF.int(d.mortos)} mortos em ${PRF.int(d.acidentes)} acidentes`]))
    .on('mouseleave', () => dica.esconder());
  g.append('text').attr('class', (d) => d.uf === uf ? 'forte' : 'nome').attr('x', m.l - 6).attr('y', 12).attr('text-anchor', 'end').text((d) => d.uf);
  g.append('rect').attr('x', m.l).attr('y', 3).attr('height', alto - 6).attr('rx', 2)
    .attr('width', (d) => Math.max(1, x(d.letalidade) - m.l))
    .style('fill', (d) => (!uf || d.uf === uf) ? dash.colors[0] : 'var(--p-chart-muted)');
  g.append('text').attr('class', (d) => d.uf === uf ? 'forte' : null).attr('x', (d) => x(d.letalidade) + 4).attr('y', 12).text((d) => PRF.dec(d.letalidade));
  if (media != null) {
    svg.append('line').attr('x1', x(media)).attr('x2', x(media)).attr('y1', m.t - 4).attr('y2', h)
      .style('stroke', 'var(--p-chart-reference)').attr('stroke-dasharray', '4 3').style('pointer-events', 'none');
    svg.append('text').attr('x', x(media)).attr('y', 12).attr('text-anchor', 'middle').text(`média do país: ${PRF.dec(media)}`);
  }
  el.replaceChildren(svg.node(), dica.no);
});

// ---------- mapa em quadrados ----------
dash.draw('g-mapa', (el) => {
  const linhas = PRF.preparar(el, 'c_mapa');
  if (!linhas) return;
  const Q = 0.25, w = el.clientWidth, h = Math.min(520, Math.max(260, w * 0.95));
  const pontos = linhas.flatMap((d) => [[d.lon, d.lat], [d.lon + Q, d.lat + Q]]);
  const proj = d3.geoMercator().fitExtent([[6, 6], [w - 6, h - 6]], {type: 'MultiPoint', coordinates: pontos});
  const max = d3.max(linhas, (d) => d.mortos) || 1;
  const op = d3.scaleSqrt().domain([1, max]).range([0.3, 1]).clamp(true);
  const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h).attr('role', 'img')
    .attr('aria-label', 'Mapa em quadrados dos acidentes com morte');
  const dica = PRF.dica(el);
  svg.append('g').selectAll('rect').data(linhas.slice().sort((a, b) => a.mortos - b.mortos)).join('rect')
    .each(function (d) {
      const [x0, y0] = proj([d.lon, d.lat + Q]), [x1, y1] = proj([d.lon + Q, d.lat]);
      d3.select(this).attr('x', x0).attr('y', y0).attr('width', Math.max(1.5, x1 - x0)).attr('height', Math.max(1.5, y1 - y0));
    })
    .style('fill', dash.colors[0]).style('fill-opacity', (d) => op(d.mortos))
    .on('mousemove', (e, d) => dica.mostrar(e, [`${PRF.int(d.mortos)} mortos em ${PRF.int(d.acidentes_fatais)} acidentes com morte`,
      `Perto de ${PRF.dec(Math.abs(d.lat + Q / 2))}° S, ${PRF.dec(Math.abs(d.lon + Q / 2))}° O`]))
    .on('mouseleave', () => dica.esconder());
  el.replaceChildren(svg.node(), dica.no);
});

// ---------- tabela de trechos ----------
dash.draw('t-trechos', (tb) => {
  const s = dash.data('c_trechos');
  if (s.status !== 'ok') { tb.replaceChildren(); return; }
  tb.replaceChildren(...s.data.map((r) => {
    const tr = document.createElement('tr');
    tr.dataset.key = encodeURIComponent(r.chave);
    [r.trecho, r.uf, r.municipio, PRF.int(r.acidentes), PRF.int(r.mortos), PRF.dec(r.letalidade)].forEach((v, i) => {
      const td = document.createElement('td');
      td.textContent = v;
      if (i === 1 || i === 2) td.className = 'texto';
      tr.appendChild(td);
    });
    return tr;
  }));
});

// ---------- tabela de tipo de pista ----------
dash.draw('t-pista', (tb) => {
  const s = dash.data('c_pista');
  if (s.status !== 'ok') { tb.replaceChildren(); return; }
  tb.replaceChildren(...s.data.map((r) => {
    const tr = document.createElement('tr');
    tr.dataset.key = encodeURIComponent(r.pista);
    [r.pista, PRF.int(r.acidentes), `${PRF.dec(r.pct_mortes)}%`, PRF.dec(r.letalidade), `${PRF.dec(r.pct_mortes_frontais)}%`].forEach((v) => {
      const td = document.createElement('td');
      td.textContent = v;
      tr.appendChild(td);
    });
    return tr;
  }));
});

// ---------- barras por hora ----------
dash.draw('g-hora', (el) => {
  const linhas = PRF.preparar(el, 'c_hora');
  if (!linhas) return;
  const w = el.clientWidth, h = 240, m = {l: 30, r: 6, t: 22, b: 24};
  const x = d3.scaleBand().domain(linhas.map((d) => d.hora)).range([m.l, w - m.r]).padding(0.2);
  const y = d3.scaleLinear().domain([0, (d3.max(linhas, (d) => d.letalidade) || 1) * 1.1]).range([h - m.b, m.t]);
  const tot = d3.sum(linhas, (d) => d.acidentes), media = tot ? d3.sum(linhas, (d) => d.mortos) / tot * 100 : 0;
  const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h).attr('role', 'img')
    .attr('aria-label', 'Mortos a cada 100 acidentes por hora do dia');
  const ticks = y.ticks(4);
  svg.append('g').selectAll('line').data(ticks).join('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y).attr('y2', y)
    .style('stroke', 'var(--p-chart-grid)');
  svg.append('g').selectAll('text').data(ticks).join('text').attr('x', m.l - 6).attr('y', (d) => y(d) + 4).attr('text-anchor', 'end').text((d) => d);
  const dica = PRF.dica(el);
  svg.append('g').selectAll('rect').data(linhas).join('rect').attr('x', (d) => x(d.hora)).attr('width', x.bandwidth())
    .attr('y', (d) => y(d.letalidade)).attr('height', (d) => y(0) - y(d.letalidade))
    .style('fill', (d) => d.hora < 6 ? dash.colors[0] : 'var(--p-chart-muted)')
    .on('mousemove', (e, d) => dica.mostrar(e, [`${d.hora}h: ${PRF.dec(d.letalidade)} mortos a cada 100 acidentes`,
      `${PRF.int(d.mortos)} mortos em ${PRF.int(d.acidentes)} acidentes`]))
    .on('mouseleave', () => dica.esconder());
  svg.append('line').attr('x1', m.l).attr('x2', w - m.r).attr('y1', y(media)).attr('y2', y(media))
    .style('stroke', 'var(--p-chart-reference)').attr('stroke-dasharray', '4 3').style('pointer-events', 'none');
  svg.append('g').selectAll('text').data(linhas.filter((d) => d.hora % 3 === 0)).join('text')
    .attr('x', (d) => x(d.hora) + x.bandwidth() / 2).attr('y', h - 6).attr('text-anchor', 'middle').text((d) => `${d.hora}h`);
  const pico = linhas.reduce((a, d) => d.letalidade > a.letalidade ? d : a, linhas[0]);
  svg.append('text').attr('class', 'forte').attr('x', x(pico.hora) + x.bandwidth() / 2).attr('y', y(pico.letalidade) - 6)
    .attr('text-anchor', 'middle').text(PRF.dec(pico.letalidade));
  el.replaceChildren(svg.node(), dica.no);
});

// ---------- tipos, causas, usuários e idade ----------
dash.draw('g-tipo', (el) => {
  const linhas = PRF.preparar(el, 'c_tipo');
  if (!linhas) return;
  const top = linhas.slice(0, 8);
  PRF.barras(el, top, {
    rotulo: 'Mortos por tipo de acidente', nome: (d) => d.tipo, valor: (d) => d.mortos,
    texto: (d) => `${PRF.int(d.mortos)} · ${PRF.dec(d.letalidade)} a cada 100`,
    destaque: (d) => d === top[0],
    dica: (d) => [`${d.tipo}: ${PRF.int(d.mortos)} mortos (${PRF.dec(d.pct_mortes)}% das mortes)`,
                  `${PRF.int(d.acidentes)} acidentes; ${PRF.dec(d.letalidade)} mortos a cada 100`],
  });
});

dash.draw('g-causa', (el) => {
  if (PRF.anoAte() < 2021) {
    const msg = document.createElement('div');
    msg.className = 'prf-vazio';
    msg.textContent = 'Escolha um período que inclua 2021 a 2025 para ver as causas.';
    el.classList.remove('prf-carregando');
    el.replaceChildren(msg);
    return;
  }
  const linhas = PRF.preparar(el, 'c_causa');
  if (!linhas) return;
  const top = linhas.slice(0, 8);
  PRF.barras(el, top, {
    rotulo: 'Mortos por tema de causa', nome: (d) => d.tema, valor: (d) => d.mortos,
    texto: (d) => `${PRF.int(d.mortos)} · ${PRF.dec(d.letalidade)} a cada 100`,
    destaque: (d) => d === top[0],
    dica: (d) => [`${d.tema} (${d.categoria}): ${PRF.int(d.mortos)} mortos (${PRF.dec(d.pct_mortes)}% das mortes)`,
                  `${PRF.int(d.acidentes)} acidentes; ${PRF.dec(d.letalidade)} mortos a cada 100`],
  });
});

dash.draw('g-usuario', (el) => {
  const linhas = PRF.preparar(el, 'c_usuario');
  if (!linhas) return;
  const top = linhas.slice(0, 7);
  const w = el.clientWidth, alto = 46, h = top.length * alto;
  const x = d3.scaleLinear().domain([0, d3.max(top, (d) => Math.max(d.pct_envolvidos, d.pct_mortes)) || 1]).range([0, w]);
  const svg = d3.create('svg').attr('viewBox', `0 0 ${w} ${h}`).attr('height', h).attr('role', 'img')
    .attr('aria-label', 'Parte das pessoas envolvidas e dos mortos por tipo de usuário da via');
  const dica = PRF.dica(el);
  const g = svg.selectAll('g').data(top).join('g').attr('transform', (d, i) => `translate(0,${i * alto})`)
    .on('mousemove', (e, d) => dica.mostrar(e, [`${d.usuario}: ${PRF.dec(d.pct_envolvidos)}% dos envolvidos e ${PRF.dec(d.pct_mortes)}% dos mortos`,
      `${PRF.int(d.mortos)} mortos entre ${PRF.int(d.envolvidos)} envolvidos (${PRF.dec(d.mortos_por_100)} a cada 100)`]))
    .on('mouseleave', () => dica.esconder());
  g.append('text').attr('class', 'nome').attr('x', 0).attr('y', 13).text((d) => d.usuario);
  g.append('text').attr('x', w).attr('y', 13).attr('text-anchor', 'end').text((d) => `${PRF.dec(d.pct_envolvidos)}% → ${PRF.dec(d.pct_mortes)}%`);
  g.append('rect').attr('y', 19).attr('height', 8).attr('rx', 2).attr('width', (d) => Math.max(1, x(d.pct_envolvidos))).style('fill', 'var(--p-chart-muted)');
  g.append('rect').attr('y', 29).attr('height', 8).attr('rx', 2).attr('width', (d) => Math.max(1, x(d.pct_mortes))).style('fill', dash.colors[0]);
  el.replaceChildren(svg.node(), dica.no);
});

dash.draw('g-idade', (el) => {
  const linhas = PRF.preparar(el, 'c_idade');
  if (!linhas) return;
  const maior = linhas.reduce((a, d) => d.mortos > a.mortos ? d : a, linhas[0]);
  PRF.barras(el, linhas, {
    rotulo: 'Vítimas fatais por faixa etária', nome: (d) => d.faixa === 'até 17' ? 'até 17 anos' : d.faixa, valor: (d) => d.mortos,
    texto: (d) => `${PRF.int(d.mortos)} · ${PRF.dec(d.pct)}%`,
    destaque: (d) => d === maior,
    dica: (d) => [`${d.faixa}: ${PRF.int(d.mortos)} vítimas fatais`, `${PRF.dec(d.pct)}% das que têm idade informada`],
  });
});

// cor da legenda de "Quem morre" vem da mesma paleta dos gráficos
document.querySelectorAll('.prf-cor-1').forEach((i) => { i.style.background = dash.colors[0]; });
