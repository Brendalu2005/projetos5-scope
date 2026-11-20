'use strict';
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num = value => value === null || value === undefined || value === '' || !Number.isFinite(Number(value)) ? 'Não informado' : Number(value).toLocaleString('pt-BR', {maximumFractionDigits:1});
const coord = value => Number.isFinite(value) ? value.toFixed(6).replace('.', ',') : 'Não informada';
const date = value => value ? String(value).slice(0,10).split('-').reverse().join('/') : 'Não informada';
const labels = {ALTA:'Alta',MEDIA:'Média',BAIXA:'Baixa',CONFIRMADO:'Confirmado',A_VERIFICAR:'A verificar',CRESCENTE:'Crescente',ESTAVEL:'Estável',DECRESCENTE:'Decrescente',HISTORICO_INSUFICIENTE:'Histórico insuficiente'};
const recommendations = {REVISAR_TERRITORIO:'Conferir coordenada e RPA informada antes da decisão.',REVISAR_DADOS_ANTES_DA_DECISAO:'Revisar os dados e a cobertura antes de decidir uma ação.',INVESTIGAR_POSSIVEL_SILENCIO:'Investigar possível silêncio do canal. Verificar a área e a cobertura dos dados antes de indicar atendimento.',AVALIAR_PARA_PRIORIZACAO:'Avaliar este local para priorização da ação preventiva de drenagem.',ACOMPANHAR:'Acompanhar o histórico e avaliar a necessidade de vistoria preventiva.',MANTER_EM_MONITORAMENTO:'Manter o local em monitoramento e reavaliar com novos registros.'};
let points = [], territories = [], cityTerritories = [], reports = [], filtered = [], selected = null, selectedArea = null, selectedReport = null;
let sortKey = 'SCORE_PRIORIDADE', sortDirection = -1;
const priorityClass = p => ({ALTA:'alta',MEDIA:'media',BAIXA:'baixa'}[p] || 'baixa');
const address = p => [p.LOGRADOURO, p.NUMERO].filter(v=>v && String(v).trim()).join(', ') || 'Endereço de referência não informado';
const tag = p => '<span class="tag '+priorityClass(p.FAIXA_PRIORIDADE)+'">'+esc(labels[p.FAIXA_PRIORIDADE] || p.FAIXA_PRIORIDADE)+'</span>';
function current(){return filtered.find(p=>p.ID_PONTO===selected);}
function applyFilters(){
 const neighborhood=$('neighborhood').value, priority=$('priority-filter').value, confidence=$('confidence-filter').value;
 filtered=points.filter(p=>(!neighborhood||p.BAIRRO===neighborhood)&&(!priority||p.FAIXA_PRIORIDADE===priority)&&(!confidence||p.CLASSIFICACAO===confidence));
 filtered.sort((a,b)=>{const x=a[sortKey],y=b[sortKey];return (typeof x==='number'?x-y:String(x||'').localeCompare(String(y||''),'pt-BR'))*sortDirection || a._rank-b._rank;});
 if(!filtered.some(p=>p.ID_PONTO===selected))selected=filtered[0]?.ID_PONTO??null;
 selectedArea=null;selectedReport=null;requestMapFocus=true;
 $('results-count').textContent=num(filtered.length)+' de '+num(points.length)+' lugares';
 $('total-stat').textContent=num(filtered.length);
 $('high-stat').textContent=num(filtered.filter(p=>p.FAIXA_PRIORIDADE==='ALTA').length);
 $('verify-stat').textContent=num(filtered.filter(p=>p.CLASSIFICACAO==='A_VERIFICAR').length);
 renderRows();renderDetail();renderMap();renderMapDetail();
}
function renderRows(){
 const container=$('rows'), scroll=container.scrollTop;
 container.innerHTML=filtered.length?filtered.map(p=>'<button type="button" class="row'+(p.ID_PONTO===selected?' selected':'')+'" data-id="'+p.ID_PONTO+'" aria-pressed="'+(p.ID_PONTO===selected)+'"><span>'+tag(p)+'<span class="score-hint">'+num(p.SCORE_PRIORIDADE)+' / 100</span></span><span><strong>'+esc(p.BAIRRO || 'Bairro não informado')+'</strong><span class="subject">'+esc(address(p))+'<br>Ponto '+p.ID_PONTO+' · '+esc(labels[p.CLASSIFICACAO])+'</span></span><span class="count"><b>'+num(p.N_DENUNCIAS)+'</b><small>denúncias</small></span></button>').join(''):'<p class="empty">Nenhum lugar encontrado para esses filtros.<br>Limpe os filtros para explorar outros pontos.</p>';
 container.scrollTop=scroll;
 document.querySelectorAll('[data-sort]').forEach(btn=>{const active=btn.dataset.sort===sortKey;btn.querySelector('span').textContent=active?(sortDirection===-1?'↓':'↑'):'↕';btn.setAttribute('aria-label',btn.textContent.trim()+(active?(sortDirection===-1?', ordem decrescente':', ordem crescente'):''));});
}
function card(icon,title,body,caption=''){
 return '<article class="detail-card"><img src="assets/'+icon+'.svg" alt=""><div><h3>'+title+'</h3><div class="card-body">'+body+'</div>'+(caption?'<small>'+caption+'</small>':'')+'</div></article>';
}
function chart(p){
 const series=p.SERIE_MENSAL||[];if(!series.length)return '<small>Série mensal indisponível.</small>';
 const max=Math.max(1,...series.map(r=>r.N_DENUNCIAS_MES));
 return '<div class="chart" role="img" aria-label="Histórico mensal: '+esc(series.map(r=>r.MES+': '+r.N_DENUNCIAS_MES+' denúncias').join('; '))+'">'+series.map(r=>'<i class="'+(r.MES_COMPLETO?'':'partial')+'" style="height:'+Math.max(2,r.N_DENUNCIAS_MES/max*100)+'%" title="'+esc(r.MES)+': '+num(r.N_DENUNCIAS_MES)+' denúncias'+(r.MES_COMPLETO?'':' · mês potencialmente parcial')+'"></i>').join('')+'</div><div class="chart-caption"><span>'+esc(series[0].MES)+'</span><span>Contagem mensal · claro = parcial</span><span>'+esc(series.at(-1).MES)+'</span></div>';
}
function renderDetail(){
 const p=current();if(!p){$('details').innerHTML='<p class="empty">Selecione um lugar da lista para abrir sua ficha.</p>';return;}
 const distance=p.DISTANCIA_DRENAGEM_M==null?'Distância de drenagem indisponível.':'Elemento cadastrado de drenagem a '+num(p.DISTANCIA_DRENAGEM_M)+' m · tipo '+esc(p.TIPO_DRENAGEM_PROXIMA || 'não informado')+'.';
 let trend=esc(labels[p.TENDENCIA])+'. ';
 if(p.TENDENCIA==='HISTORICO_INSUFICIENTE')trend+='Não há seis meses completos para comparação.';
 else trend+=num(p.N_ANTERIOR_3_MESES)+' → '+num(p.N_RECENTE_3_MESES)+' denúncias nos blocos '+esc(p.PERIODO_ANTERIOR)+' e '+esc(p.PERIODO_RECENTE)+'.';
 if(p.TENDENCIA==='ESTAVEL' && p.N_ANTERIOR_3_MESES===0 && p.N_RECENTE_3_MESES===0)trend+=' Sem denúncias nos dois blocos; isso não indica estabilidade física.';
 const rain=p.JANELA_CHUVOSA_PROXIMA===true||p.JANELA_CHUVOSA_PROXIMA==='True';
 let confidence='<span class="tag outline">'+esc(labels[p.CLASSIFICACAO])+'</span><br>';
 if(p.TIPO_SINAL==='TERRITORIO_PENDENTE')confidence+='Centro fora dos bairros oficiais do piloto. Conferir território.';
 else confidence+='Bairro de referência: '+esc(p.BAIRRO_AREA || 'não atribuído')+'. Observado: '+num(p.OBSERVADO_AREA)+' · esperado: '+num(p.ESPERADO_AREA)+'.'+(p.TIPO_SINAL==='DEFICIT_POSSIVEL_SILENCIO'?' Possível silêncio a verificar.':'');
 $('details').innerHTML='<div class="detail-heading"><span class="eyebrow">FICHA DO LUGAR · PONTO '+p.ID_PONTO+'</span>'+tag(p)+'</div><h2>'+esc(p.BAIRRO || 'Bairro não informado')+'</h2><p class="detail-subtitle">Drenagem · RPA 4 · '+esc(p.SITUACAO_PONTO==='ABERTA'?'Há solicitações abertas':'Solicitações finalizadas')+'</p><div class="recurrence"><strong>'+num(p.N_DENUNCIAS)+'</strong><span>denúncias agrupadas<br>neste local<small>'+num(p.N_ABERTAS)+' abertas · '+num(p.N_FINAIS)+' finalizadas</small></span><span class="dates"><small>Histórico desde '+date(p.PRIMEIRA_DATA)+'<br>Última denúncia: '+date(p.ULTIMA_DATA)+'</small></span></div>'+
 card('ee667','Referência do local',esc(address(p)), 'Centro: '+coord(p.LAT)+' / '+coord(p.LON)+' · raio de agrupamento: '+num(p.RAIO_M)+' m. A referência identifica a denúncia inicial do grupo.')+
 card('10446','Exposição territorial',distance,'Coleta no setor: '+esc(p.COLETA_NO_SETOR || 'não informada')+'. Proximidade é contexto; não comprova risco físico.')+
 card('e7766','Trajetória no tempo',trend+chart(p),'Janela chuvosa (mar–ago): '+(rain?'próxima ou em curso':'não próxima')+' na referência de '+date(p.DATA_REFERENCIA_JANELA)+'. Calendário, sem previsão meteorológica.')+
 card('bdd90','Confiança do sinal',confidence,'Observado e esperado se referem ao bairro, não ao ponto. Ausência de denúncia não prova ausência de problema.')+
 '<article class="recommendation"><h3>Encaminhamento sugerido para triagem</h3><p>'+esc(recommendations[p.RECOMENDACAO] || p.RECOMENDACAO)+'</p><small>Finalização de chamado não comprova resolução física do problema.</small></article><details class="explanation"><summary>Por que este lugar está na lista? · '+num(p.SCORE_PRIORIDADE)+' / 100</summary><div class="weights"><span><b>'+num(p.PONTOS_CONFIANCA)+' / 40</b>Confiança</span><span><b>'+num(p.PONTOS_TRAJETORIA)+' / 35</b>Trajetória</span><span><b>'+num(p.PONTOS_EXPOSICAO)+' / 25</b>Exposição</span></div><p>'+esc(p.JUSTIFICATIVA)+'</p><p><strong>Pendências:</strong> '+esc(p.PENDENCIAS_DADOS)+'</p><p>Roteiro de coleta (correspondência textual, sem confirmação de cobertura): '+esc(p.ROTEIRO_DE_COLETA || 'sem correspondência')+'. Pesos fixos da sprint 7: alta ≥ 70; média ≥ 40; baixa &lt; 40.</p></details>';
}
function choosePoint(id){selected=id;selectedArea=null;selectedReport=null;renderRows();renderDetail();renderMap();renderMapDetail();}
function navigate(){const map=location.hash==='#mapa';$('table-screen').hidden=map;$('map-screen').hidden=!map;$('table-link').classList.toggle('active',!map);$('map-link').classList.toggle('active',map);$('table-link').setAttribute('aria-current',map?'false':'page');$('map-link').setAttribute('aria-current',map?'page':'false');$('page-title').textContent=map?'Mapa de denúncias':'Lugares para ação preventiva';$('view-heading').textContent=map?'Um território, muitos sinais.':'Cada lugar tem uma história.';if(map)requestAnimationFrame(()=>{renderMap();renderMapDetail();});}
function renderMapDetail(){
 if(renderHeatDetail())return;
 if(selectedArea===null && renderReportDetail())return;
 const a=territories.find(f=>f.properties.ID_AREA===selectedArea)?.properties;
 if(a){$('map-details').innerHTML='<span class="eyebrow">FICHA DA ÁREA</span><h2>'+esc(a.BAIRRO_AREA)+'</h2><div class="map-tags"><span class="tag media">A verificar</span><span class="tag outline">Possível silêncio</span></div><p class="map-summary">Observado: '+num(a.OBSERVADO)+' denúncias<br>Esperado: '+num(a.ESPERADO)+' na área.</p><p>'+esc(a.JUSTIFICATIVA)+'</p><div class="silent-info"><strong>Verificar antes de agir</strong><p>O déficit é um sinal relativo do bairro. Não localiza um problema físico e não recebe prioridade de ponto. A ausência de denúncia pode indicar pouco uso do canal ou cobertura insuficiente.</p></div><button id="back-point" class="primary">Voltar à ficha do ponto</button>';$('back-point').onclick=()=>{selectedArea=null;renderMap();renderMapDetail();};return;}
 const p=current();if(!p){$('map-details').innerHTML='<h2>Nenhuma denúncia neste recorte</h2><p>O bairro pode ser explorado no mapa de ruas. A base atual contém apenas registros de Drenagem da RPA 4; não há alertas disponíveis para estes filtros.</p>';return;}
 $('map-details').innerHTML='<span class="eyebrow">PONTO '+p.ID_PONTO+' · DRENAGEM</span><h2>'+esc(p.BAIRRO)+'</h2><p>'+esc(address(p))+'</p><div class="map-tags">'+tag(p)+'<span class="tag outline">'+esc(labels[p.CLASSIFICACAO])+'</span></div><p class="map-summary"><strong>'+num(p.N_DENUNCIAS)+' denúncias</strong> neste local<br>'+date(p.PRIMEIRA_DATA)+' a '+date(p.ULTIMA_DATA)+'<br>Tendência: '+esc(labels[p.TENDENCIA])+'.</p><p>'+esc(recommendations[p.RECOMENDACAO] || p.RECOMENDACAO)+'</p><div class="silent-info"><strong>Como ler o mapa</strong><p>Cada alerta marca a coordenada de uma ou mais denúncias. Clique para ver o registro e aproximar o local. As áreas tracejadas indicam possível silêncio do bairro, a verificar. Clique em um ponto ou área para explorar.</p></div><button id="open-detail" class="primary">Abrir ficha completa ↗</button>';
 $('open-detail').onclick=()=>{location.hash='tabela';requestAnimationFrame(()=>{$('details').scrollIntoView({behavior:'smooth',block:'start'});const row=document.querySelector('.row[data-id="'+selected+'"]');if(row)row.scrollIntoView({block:'nearest'});});};
}
$('rows').addEventListener('click',e=>{const row=e.target.closest('[data-id]');if(row)choosePoint(Number(row.dataset.id));});
for(const id of ['neighborhood','priority-filter','confidence-filter'])$(id).addEventListener('change',applyFilters);
$('clear-filters').onclick=()=>{for(const id of ['neighborhood','priority-filter','confidence-filter'])$(id).value='';applyFilters();};
document.querySelectorAll('[data-sort]').forEach(btn=>btn.onclick=()=>{const key=btn.dataset.sort;if(key===sortKey)sortDirection*=-1;else{sortKey=key;sortDirection=key==='BAIRRO'?1:-1;}applyFilters();});
window.addEventListener('hashchange',navigate);
async function getJSON(path){const response=await fetch(path,{cache:'no-store'});let data;try{data=await response.json();}catch{throw new Error('Inicie o servidor Python conforme o README. Abrir apenas o HTML não carrega os dados.');}if(!response.ok)throw new Error(data.erro || 'Falha ao carregar os dados.');return data;}
async function load(){
 $('workspace').hidden=true;$('load-state').hidden=false;$('load-state').className='state';
 $('load-state').innerHTML='<h2>Preparando a visualização</h2><p>Carregando a lista priorizada e as fichas dos pontos.</p>';
 try{
  const data=await getJSON('/api/pontos');if(!Array.isArray(data.pontos))throw new Error('Formato de dados incompatível.');
  points=data.pontos.map((p,i)=>({...p,_rank:i}));
  $('data-context').textContent=data.meta.fonte+' · '+date(data.meta.inicio)+' a '+date(data.meta.fim);
  const results=await Promise.allSettled([getJSON('/api/territorios'),getJSON('/api/bairros'),getJSON('/api/denuncias')]);
  territories=results[0].status==='fulfilled'?results[0].value.features||[]:[];
  cityTerritories=results[1].status==='fulfilled'?results[1].value.features||[]:[];
  reports=results[2].status==='fulfilled'?results[2].value.denuncias||[]:[];
  mapDataError=results[2].status==='rejected'?'Denúncias indisponíveis. Reinicie o servidor Python e recarregue a página.':'';
  $('neighborhood').replaceChildren(new Option('Todos os bairros',''));
  const names=new Map();
  for(const name of points.map(p=>p.BAIRRO).concat(cityTerritories.map(f=>f.properties.BAIRRO)).filter(Boolean))if(!names.has(normalizeNeighborhood(name)))names.set(normalizeNeighborhood(name),name);
  [...names.values()].sort((a,b)=>a.localeCompare(b,'pt-BR')).forEach(n=>$('neighborhood').add(new Option(n,n)));
  $('workspace').hidden=false;$('load-state').hidden=true;applyFilters();navigate();
  if(!points.length){$('results-count').textContent='A base não contém pontos.';}
 }catch(e){$('data-context').textContent='Não foi possível carregar o piloto';$('load-state').className='state error';$('load-state').innerHTML='<h2>Os dados precisam estar prontos</h2><p>'+esc(e.message)+'</p><p>Consulte as instruções de execução da sprint 8 no README do projeto.</p><button id="retry" class="primary">Tentar novamente</button>';$('retry').onclick=load;}
}
navigate();load();
