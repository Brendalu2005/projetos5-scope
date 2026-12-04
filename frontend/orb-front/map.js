'use strict';
// Leaflet 1.9.4 + Leaflet.heat 0.2.0, distribuídos localmente em vendor/.
let geoMap, cityLayer, alertLayer, complaintLayer, heatLayer, activeMarker;
let mapMode='points', requestMapFocus=true, mapDataError='', reportMarkers=new Map();
const normalizeNeighborhood = value => String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toUpperCase();
const sameNeighborhood = (a,b) => normalizeNeighborhood(a)===normalizeNeighborhood(b);
function visibleReports(){
 const ids=new Set(points.filter(p=>(!$('priority-filter').value||p.FAIXA_PRIORIDADE===$('priority-filter').value)&&(!$('confidence-filter').value||p.CLASSIFICACAO===$('confidence-filter').value)).map(p=>p.ID_PONTO));
 return reports.filter(d=>ids.has(d.ID_PONTO)&&(!$('neighborhood').value||sameNeighborhood(d.BAIRRO,$('neighborhood').value)));
}
function neighborhoodFeature(name){return cityTerritories.find(f=>sameNeighborhood(f.properties.BAIRRO,name))||territories.find(f=>sameNeighborhood(f.properties.BAIRRO_AREA,name));}
function initMap(){
 if(geoMap)return;
 geoMap=L.map('geo-map',{minZoom:10,maxZoom:19,zoomControl:true,scrollWheelZoom:true}).setView([-8.055,-34.93],12);
 const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>'}).addTo(geoMap);
 tiles.on('tileerror',()=>{$('tile-status').hidden=false;});tiles.on('tileload',()=>{$('tile-status').hidden=true;});
 L.control.scale({position:'bottomright',imperial:false}).addTo(geoMap);
 cityLayer=L.layerGroup().addTo(geoMap);alertLayer=L.layerGroup().addTo(geoMap);complaintLayer=L.layerGroup().addTo(geoMap);
 geoMap.createPane('heat');geoMap.getPane('heat').style.zIndex=450;geoMap.getPane('heat').style.pointerEvents='none';
 geoMap.on('popupclose',()=>activeMarker=null);
 // A tela oculta tem tamanho zero; não redimensionar o canvas do mapa de calor.
 new ResizeObserver(()=>{if(!$('map-screen').hidden&&$('geo-map').clientWidth&&$('geo-map').clientHeight)geoMap.invalidateSize({pan:false});}).observe($('geo-map'));
}
function fitNeighborhood(){
 if(!geoMap)return;
 const neighborhood=$('neighborhood').value,feature=neighborhoodFeature(neighborhood);
 if(feature){geoMap.fitBounds(L.geoJSON(feature).getBounds(),{padding:[28,28],maxZoom:16,animate:false});}
 else if(neighborhood){const coords=visibleReports().map(d=>[d.LAT,d.LON]);if(coords.length)geoMap.fitBounds(coords,{padding:[40,40],maxZoom:16,animate:false});}
 else if(cityTerritories.length){geoMap.fitBounds(L.geoJSON({type:'FeatureCollection',features:cityTerritories}).getBounds(),{padding:[20,20],animate:false});}
 else{const coords=reports.map(d=>[d.LAT,d.LON]);if(coords.length)geoMap.fitBounds(coords,{padding:[30,30],maxZoom:14,animate:false});}
 requestMapFocus=false;
}
function setNeighborhood(name){
 const option=[...$('neighborhood').options].find(o=>sameNeighborhood(o.value,name));
 if(option)$('neighborhood').value=option.value;
 applyFilters();
}
function selectReport(report){
 if(!sameNeighborhood($('neighborhood').value,report.BAIRRO))setNeighborhood(report.BAIRRO);
 selectedReport=report.ID_LINHA;selected=report.ID_PONTO;selectedArea=null;
 renderRows();renderDetail();renderMapDetail();
 const marker=reportMarkers.get(report.ID_LINHA);
 if(marker){geoMap.setView([report.LAT,report.LON],Math.max(17,geoMap.getZoom()),{animate:false});
  marker.bindPopup('<strong>Denúncia · registro '+report.ID_LINHA+'</strong><br>'+esc(address(report))+'<br>'+date(report.DATA_DEMANDA)+' · '+esc(report.SITUACAO)+'<br><small>Detalhes no painel ao lado</small>').openPopup();activeMarker=marker;}
 $('map-location').textContent='Recife / '+report.BAIRRO+' / local selecionado';
}
function renderMap(){
 if($('map-screen').hidden)return;
 if(typeof L==='undefined'){$('map-status').textContent='Não foi possível iniciar o mapa. Recarregue a página.';return;}
 initMap();geoMap.invalidateSize({pan:false});
 cityLayer.clearLayers();alertLayer.clearLayers();complaintLayer.clearLayers();reportMarkers.clear();
 if(heatLayer){geoMap.removeLayer(heatLayer);heatLayer=null;}
 const neighborhood=$('neighborhood').value, visible=visibleReports();
 $('mode-points').setAttribute('aria-pressed',String(mapMode==='points'));$('mode-heat').setAttribute('aria-pressed',String(mapMode==='heat'));
 $('map-location').textContent=neighborhood?'Recife / '+neighborhood:'Recife · visão geral';
 $('back-city').disabled=!neighborhood;
 const features=cityTerritories.length?cityTerritories:territories;
 L.geoJSON({type:'FeatureCollection',features},{style:f=>({color:'#64728f',weight:neighborhood&&sameNeighborhood(f.properties.BAIRRO||f.properties.BAIRRO_AREA,neighborhood)?3:1,fillColor:'#8b95ac',fillOpacity:neighborhood&&sameNeighborhood(f.properties.BAIRRO||f.properties.BAIRRO_AREA,neighborhood)?.14:.025}),onEachFeature:(f,layer)=>{const name=f.properties.BAIRRO||f.properties.BAIRRO_AREA;layer.bindTooltip(name,{sticky:true});layer.on('click',()=>setNeighborhood(name));}}).addTo(cityLayer);
 if(mapMode==='points'){
  for(const feature of territories){const a=feature.properties;if(a.TIPO_SINAL!=='DEFICIT_POSSIVEL_SILENCIO'||(neighborhood&&!sameNeighborhood(neighborhood,a.BAIRRO_AREA))||$('priority-filter').value||$('confidence-filter').value==='CONFIRMADO')continue;
   L.geoJSON(feature,{style:{color:'#b83a3a',weight:1.5,dashArray:'5 4',fillColor:'#f1dada',fillOpacity:.22},onEachFeature:(f,layer)=>{layer.bindTooltip(a.BAIRRO_AREA+' · possível silêncio');layer.on('click',()=>{selectedArea=a.ID_AREA;selectedReport=null;renderMapDetail();});}}).addTo(alertLayer);
  }
  const locations=new Map();for(const d of visible){const key=d.LAT.toFixed(7)+','+d.LON.toFixed(7);if(!locations.has(key))locations.set(key,[]);locations.get(key).push(d);}
  const byPoint=new Map(points.map(p=>[p.ID_PONTO,p]));
  for(const group of locations.values()){
   const report=group.find(d=>d.ID_LINHA===selectedReport)||group[0],p=byPoint.get(report.ID_PONTO),active=group.some(d=>d.ID_LINHA===selectedReport);
   const marker=L.circleMarker([report.LAT,report.LON],{radius:active?10:group.length>1?8:6,color:active?'#0b1b3f':'white',weight:active?3:1.5,fillColor:({ALTA:'#d62828',MEDIA:'#0b1b3f',BAIXA:'#8b95ac'}[p?.FAIXA_PRIORIDADE]||'#0b1b3f'),fillOpacity:.9,className:'complaint-marker'}).addTo(complaintLayer);
   marker.bindTooltip(esc(address(report))+' · '+group.length+' denúncia(s) nesta coordenada');
   marker.on('click',()=>selectReport(report));
   const el=marker.getElement();if(el){el.setAttribute('tabindex','0');el.setAttribute('role','button');el.setAttribute('aria-label',address(report)+', '+group.length+' denúncias, abrir detalhes');el.setAttribute('data-report',String(report.ID_LINHA));el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();selectReport(report);}});}
   for(const d of group)reportMarkers.set(d.ID_LINHA,marker);
  }
  $('map-legend').innerHTML='<strong>Denúncias nos locais</strong><p><i class="dot high"></i>Alta <i class="dot medium"></i>Média <i class="dot low"></i>Baixa</p><p>Cor = prioridade do grupo territorial</p><p><i class="silent-key"></i>Possível silêncio no bairro · verificar</p><small>Clique no alerta para aproximar e ver os registros.</small>';
 }else{
  heatLayer=L.heatLayer(visible.map(d=>[d.LAT,d.LON,1]),{pane:'heat',radius:25,blur:18,maxZoom:15,max:4,minOpacity:.25,gradient:{.2:'#0b1b3f',.4:'#7486a7',.6:'#f7f5e9',.8:'#b83a3a',1:'#d62828'}}).addTo(geoMap);
  $('map-legend').innerHTML='<strong>Concentração de denúncias</strong><div class="heat-scale"></div><p class="heat-labels"><span>Menor</span><span>Maior</span></p><small>Volume relativo ao zoom atual; cada registro tem peso 1.<br>Calor não representa risco ou prioridade.</small>';
 }
 $('map-status').textContent=mapDataError||num(visible.length)+' denúncias georreferenciadas'+(neighborhood?' em '+neighborhood:' no piloto · Drenagem/RPA 4');
 if(requestMapFocus)fitNeighborhood();
}
function setMapMode(mode){mapMode=mode;selectedArea=null;renderMap();renderMapDetail();}
function renderReportDetail(){
 const d=reports.find(r=>r.ID_LINHA===selectedReport);if(!d)return false;
 const p=points.find(r=>r.ID_PONTO===d.ID_PONTO);
 const nearby=visibleReports().filter(r=>r.LAT.toFixed(7)===d.LAT.toFixed(7)&&r.LON.toFixed(7)===d.LON.toFixed(7)).sort((a,b)=>String(b.DATA_DEMANDA).localeCompare(String(a.DATA_DEMANDA)));
 $('map-details').innerHTML='<span class="eyebrow">DENÚNCIA · REGISTRO '+d.ID_LINHA+'</span><h2>'+esc(d.BAIRRO)+'</h2><p>'+esc(address(d))+'</p>'+(nearby.length>1?'<label class="report-picker">'+nearby.length+' denúncias nesta coordenada<select id="nearby-reports">'+nearby.map(r=>'<option value="'+r.ID_LINHA+'"'+(r.ID_LINHA===d.ID_LINHA?' selected':'')+'>'+date(r.DATA_DEMANDA)+' · registro '+r.ID_LINHA+'</option>').join('')+'</select></label>':'')+'<div class="map-tags">'+(p?tag(p):'')+'<span class="tag outline">'+esc(d.SITUACAO_TIPO==='ABERTA'?'Aberta':'Finalizada')+'</span></div><p class="map-summary"><strong>'+esc(d.SERVICO_DESCRICAO || 'Drenagem')+'</strong><br>Registrada em '+date(d.DATA_DEMANDA)+'<br>Situação: '+esc(d.SITUACAO)+'<br>Atualização: '+date(d.DATA_ULT_SITUACAO)+'</p><p>Coordenada da denúncia:<br>'+coord(d.LAT)+' / '+coord(d.LON)+'</p><div class="silent-info"><strong>Histórico do local</strong><p>Este registro faz parte do ponto '+d.ID_PONTO+(p?', com '+num(p.N_DENUNCIAS)+' denúncias agrupadas':'')+'. O número do registro é um identificador da base, não um protocolo de atendimento.</p></div><button id="focus-neighborhood" class="secondary">Ver somente o bairro</button><button id="open-group" class="primary">Abrir ficha do local ↗</button>';
 if($('nearby-reports'))$('nearby-reports').onchange=e=>selectReport(reports.find(r=>r.ID_LINHA===Number(e.target.value)));
 $('focus-neighborhood').onclick=()=>{setNeighborhood(d.BAIRRO);fitNeighborhood();};
 $('open-group').onclick=()=>{selected=d.ID_PONTO;if(!filtered.some(p=>p.ID_PONTO===selected)){$('neighborhood').value='';applyFilters();selected=d.ID_PONTO;}renderRows();renderDetail();location.hash='tabela';requestAnimationFrame(()=>$('details').scrollIntoView({block:'start'}));};
 return true;
}
function renderHeatDetail(){
 if(mapMode!=='heat')return false;
 const visible=visibleReports();
 $('map-details').innerHTML='<span class="eyebrow">MAPA DE CALOR</span><h2>'+esc($('neighborhood').value||'Recife')+'</h2><p class="map-summary"><strong>'+num(visible.length)+' denúncias</strong> georreferenciadas no recorte selecionado.</p><p>As áreas mais quentes concentram mais registros próximos. Use o filtro de bairro ou clique em seu contorno para aproximar a região.</p><div class="silent-info"><strong>Da concentração ao detalhe</strong><p>Troque para “Denúncias nos locais” para clicar em cada alerta e consultar data, endereço e situação.</p></div><button id="heat-to-points" class="primary">Ver denúncias nos locais ↗</button>';
 $('heat-to-points').onclick=()=>setMapMode('points');return true;
}
window.addEventListener('DOMContentLoaded',()=>{
 $('mode-points').onclick=()=>setMapMode('points');$('mode-heat').onclick=()=>setMapMode('heat');
 $('back-city').onclick=()=>{$('neighborhood').value='';selectedReport=null;applyFilters();};
});
