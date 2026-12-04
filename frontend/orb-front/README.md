# Scopo — frontend

Telas de lista com ficha e mapa geográfico, adaptadas do ZIP de referência
(frames 64:85 e 64:217), com a identidade Scopo aplicada em 04/12/2026.
Mantém os fluxos e os ícones originais.

## Identidade visual

- Azul-marinho `#0B1B3F`, creme `#F7F5E9`, vermelho `#D62828` e apoio `#B83A3A`.
- Space Grotesk nos títulos e indicadores; Inter nos textos e controles.
- Space Grotesk é distribuída localmente com sua licença OFL em `assets/`;
  origem: https://github.com/google/fonts/tree/main/ofl/spacegrotesk.
- Símbolo em SVG reconstruído a partir das referências fornecidas. A composição
  do logotipo usa Space Grotesk como aproximação; não é o arquivo oficial da
  marca em Monument Extended, que não foi fornecido nem redistribuído.
- As cores do mapa e sua legenda usam a mesma paleta: alta em vermelho,
  média em marinho e baixa em cinza-azulado; possível silêncio mantém contorno
  tracejado. A escala de calor continua representando concentração de registros.

Validação em Chromium, desktop (1440 px) e mobile (390 px): carregamento dos
891 pontos, filtros, ordenação, seleção, abertura da ficha pelo mapa, foco no
bairro, retorno à cidade e troca entre pontos/calor. Sem erros JavaScript ou
rolagem horizontal nessas larguras; os 59 testes Python passaram.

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
- style.css: identidade Scopo, layout responsivo e estilos do mapa.
- script.js: leitura das APIs, filtros compartilhados, seleção, fichas,
  gráfico mensal e integração com o mapa.
- map.js: ruas, bairros, denúncias individuais, foco local e mapa de calor.
- vendor/: Leaflet e Leaflet.heat com versões fixas e licenças.
- assets/: fontes locais, ícones originais e símbolos Scopo em SVG.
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
