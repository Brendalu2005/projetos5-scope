# Orb — frontend da sprint 8

Telas de lista com ficha e mapa geográfico, adaptadas do ZIP de referência
(frames 64:85 e 64:217). Mantém a fonte Inter e os ícones originais.

## Executar

Na raiz do repositório, com o ambiente Python preparado e as saídas das
sprints 3 a 7 disponíveis:

~~~powershell
.\.venv\Scripts\python.exe -m camada_preventiva.visualizacao
~~~

Abra http://127.0.0.1:8000. Não é necessário Node.js, build ou CDN.
Não abra o HTML diretamente: os dados dependem das APIs locais.
Consulte a seção Sprint 8 do README da raiz para preparar a base.

## Arquivos

- index.html: estrutura das duas telas, filtros e estados de carregamento.
- style.css: identidade visual do ZIP, layout responsivo e estilos do mapa.
- script.js: leitura das APIs, filtros compartilhados, seleção, fichas,
  gráfico mensal e integração com o mapa.
- map.js: ruas, bairros, denúncias individuais, foco local e mapa de calor.
- vendor/: Leaflet e Leaflet.heat com versões fixas e licenças.
- assets/: fonte e ícones fornecidos no ZIP.
- ../../camada_preventiva/visualizacao.py: servidor local e adaptação das saídas.

## Escopo

Usa dados reais de Drenagem/RPA 4 e mantém o ranking calculado na sprint 7.
O mapa mostra ruas do OpenStreetMap (requer internet), coordenadas de cada
denúncia e limites dos 94 bairros. Os modos “Mapa de calor” e “Denúncias nos
locais” respeitam os filtros; selecionar um bairro aproxima essa região.
Clique em um alerta para abrir seus detalhes e aproximar a rua.
Polígonos tracejados representam possível silêncio na área, a verificar.
A ficha mantém separados o histórico do ponto e as métricas do bairro.
Período, confiança e recomendações foram adequados às métricas disponíveis,
sem os placeholders, categorias extras e exemplos fictícios do ZIP.
