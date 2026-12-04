# Camada Preventiva de Priorização Territorial — Conecta Recife

## Entrega técnica Scopo - Sprints 10 e 11

Encerramento técnico preparado em **04/12/2026**, sem o material de apresentação.
O piloto mantém Drenagem/RPA 4 e dados históricos até setembro de 2025.

- [Guia de instalação, execução e uso](docs/guia_execucao.md)
- [Documentação técnica, regras e limitações](docs/documentacao_tecnica.md)
- [Revisão final e checklist da entrega](docs/entrega_final.md)
- [Evidências finais](docs/evidencias_finais/)

Em Ubuntu/WSL com Python 3.10, `requirements-lock.txt` reproduz as versões
validadas. Depois do download, execute:

```bash
python -m camada_preventiva.validacao --executar-pipeline --data-referencia 2026-12-04 --arquivo-evidencia validacao_final.json
python -m camada_preventiva.diagnostico
python -m camada_preventiva.visualizacao
```

O download e os caminhos alternativos estão abaixo. Os diagnósticos de datas
e território permitem revisar as ressalvas sem deslocar coordenadas ou
reincluir registros silenciosamente. A interface Scopo mantém os fluxos da
Sprint 8. A validação de domínio com especialista continua opcional e não realizada.

## Preparar o ambiente

Na raiz do projeto, com Python 3.10 ou superior:

```bash
python -m venv .venv
```

Ative o ambiente no Linux/WSL com `source .venv/bin/activate` ou no PowerShell
com `.\.venv\Scripts\Activate.ps1`. Depois instale as dependências:

```bash
python -m pip install -r requirements.txt
```

## Baixar os dados brutos (sprint 1)

```bash
python camada_preventiva/scripts/01_baixar_dados.py
```

O script cria `camada_preventiva/dados/bruto/` e baixa os nove arquivos abaixo.
O destino padrão é calculado a partir do script, independentemente da pasta
em que ele for executado. Não é necessário preencher URLs manualmente.

| Arquivo local | Conjunto oficial do Portal de Dados Abertos do Recife |
| --- | --- |
| `156_2023.csv`, `156_2024.csv`, `156_2025.csv` | [Central de Atendimento de Serviços da EMLURB – 156](https://dados.recife.pe.gov.br/dataset/central-de-atendimento-de-servicos-da-emlurb-156) |
| `bairros.geojson` | [Área urbana — Bairros do Recife](https://dados.recife.pe.gov.br/dataset/area-urbana) |
| `drenagem_elementos.geojson`, `drenagem_rede.geojson`, `setores_coleta.geojson` | [Núcleos urbanizados](https://dados.recife.pe.gov.br/dataset/nucleos-urbanizados) |
| `roteiros_coleta.csv` | [Roteiro de Coleta](https://dados.recife.pe.gov.br/dataset/roteiro-de-coleta) |
| `onde_descartar.csv` | [Destinação de resíduos sólidos — Onde Descartar](https://dados.recife.pe.gov.br/dataset/destinacao-de-residuos-solidos) |

`onde_descartar.csv` é incluído porque o notebook atual exige esse arquivo.
As bases opcionais da Defesa Civil não são baixadas nesta etapa.

O portal possui publicações com nomes iguais para 2024 e 2025. O script fixa os
IDs dos recursos correspondentes aos arquivos usados na execução histórica do
projeto, consultando a API oficial para obter seus endereços atuais. A escolha
não depende da ordem da listagem. Um recurso do portal ainda pode ter seu conteúdo
atualizado: o manifesto registra a versão efetivamente baixada pelo seu SHA-256.

O script valida o formato e a presença de registros; nos CSVs, também confere
as colunas necessárias. Ele reutiliza arquivos existentes válidos e confere o
SHA-256 quando já existe um registro anterior. Arquivos locais sem manifesto
têm sua origem marcada como não verificada. Downloads incompletos ou inválidos
não substituem arquivos anteriores.

O arquivo `dados/bruto/manifesto_downloads.json` registra fontes, IDs, datas,
tamanhos, contagens e SHA-256, além de eventuais falhas. Os dados e o manifesto
ficam fora do Git, conforme o `.gitignore`. Se algum arquivo falhar, o script
continua os demais, termina com código 1 e permite tentar novamente.

Para baixar novamente os recursos selecionados:

```bash
python camada_preventiva/scripts/01_baixar_dados.py --sobrescrever
```

Para usar outra pasta, por exemplo uma pasta compartilhada com o Colab:

```bash
python camada_preventiva/scripts/01_baixar_dados.py --destino /caminho/dados/bruto
```

Nesse caso, ajuste `BRUTO_CUSTOM` no notebook para o mesmo caminho de dados
brutos. Se usar `PASTA_LOCAL`, ela deve apontar para a pasta `camada_preventiva`,
que contém `dados/`. Consulte todas as opções com `--help`.

## Depois do download

Abra `camada_preventiva/notebooks/camada_preventiva.ipynb` e execute as células
em ordem. O script prepara apenas os dados brutos: o notebook gera os arquivos
de `dados/processado/` e `saidas/`. A classificação de situações segue as regras
da etapa 3 abaixo. A execução integral do piloto está registrada na Sprint 9.

## Recorte piloto (etapa 2)

O notebook está configurado para **Drenagem na RPA 4**, usando os arquivos de
2023, 2024 e 2025. Na base baixada, esse recorte tem 5.821 registros após a
limpeza de datas, dos quais 3.448 possuem coordenadas válidas. A RPA 4 tem o
maior número de registros georreferenciados de Drenagem entre as seis RPAs,
oferecendo volume para o agrupamento territorial da próxima sprint.

A seleção usa o nome exato da categoria, sem incluir `MACRODRENAGEM` ou outros
grupos por semelhança do nome. O filtro de RPA é aplicado antes das demais
etapas de limpeza, para que contagens e arquivos derivados usem o mesmo piloto.
A RPA é a informada na solicitação; a validação de coordenadas continua usando
o limite do Recife, conforme a lógica original do notebook.

Para mudar o piloto, edite `GRUPOS_RECORTE` (uma categoria) e `RPA_PILOTO`
(um número de 1 a 6) na célula de parâmetros e execute as células em ordem.
O notebook interrompe o processamento se a configuração for inválida ou o
recorte não tiver registros. Os dados brutos continuam completos.

Os dados de 2025 cobrem até 10/09/2025.

## Classificar situações (etapa 3)

A etapa 4 do notebook mantém a classificação simples em `FINAL` e `ABERTA`.
A regra operacional adotada pelo projeto é:

| Situação normalizada | Classificação |
| --- | --- |
| `ATENDIDA` | `FINAL` |
| `CADASTRADA`, `PREPARACAO`, `EXECUCAO`, `FISCALIZACAO`, `PENDENCIA`, `PENDENTE` | `ABERTA` |

As grafias `PREPARAO`, `EXECUO` e `FISCALIZAO` são corrigidas para
`PREPARACAO`, `EXECUCAO` e `FISCALIZACAO`. O valor recebido é preservado em
`SITUACAO_ORIGINAL`, para permitir a conferência com a origem.

O arquivo `camada_preventiva/saidas/situacoes_unicas.csv` registra a frequência
e o tipo de cada situação do recorte. Classificações manuais já preenchidas
nesse arquivo prevalecem sobre o padrão, desde que sejam `FINAL` ou `ABERTA`.
Linhas vazias do CSV são preenchidas pelo padrão apenas para situações conhecidas.

Situações novas não recebem uma classificação presumida: o notebook salva a
lista para revisão e interrompe a execução. Confira o significado na origem,
preencha a coluna `tipo` e execute a etapa 4 novamente. Situações ausentes na
base precisam ser corrigidas na origem. Se duas grafias da mesma situação tiverem
classificações conflitantes, corrija o conflito no CSV antes de continuar.

A célula de exportação também impede salvar a base enquanto houver tipos
vazios ou inválidos, inclusive se a etapa de classificação tiver sido pulada.
O recorte permanece Drenagem na RPA 4; essa classificação não remove registros.

## Sprint 3 — Agrupamento territorial

Execute as novas células depois do fechamento das bases tratadas. A entrada é
`camada_preventiva/dados/processado/156_limpo.parquet`; o recorte permanece
Drenagem/RPA 4. A padronização textual adicional segue adiada.

O parâmetro `RAIO_M = 80` define a distância em metros nas coordenadas projetadas
em EPSG:31985. As denúncias com coordenadas válidas são ordenadas por
`DATA_DEMANDA` e `ID_LINHA`. A primeira ainda não agrupada vira o centro fixo de
um ponto; as denúncias ainda disponíveis dentro do raio pertencem a esse ponto.
O processo se repete até atribuir um ponto a cada denúncia georreferenciada.
Denúncias isoladas também são preservadas, formando pontos de contagem 1.

O centro é uma coordenada de denúncia real e não se desloca com a entrada de
novos membros. O agrupamento não se expande por encadeamento de vizinhos.
Cada denúncia fica a até 80 m do centro; duas denúncias do mesmo ponto podem
estar a até 160 m entre si. Em áreas com raios sobrepostos, a ordem estabelecida
define a atribuição. Os resultados são reproduzíveis para a mesma base e raio;
os IDs dos pontos não são identificadores permanentes entre versões da base.

A tabela por ponto reúne centro, referência da denúncia inicial, bairro/RPA
informados, contagem, primeiras e últimas datas de demanda, última atualização,
contagens abertas/finais e última situação observada. Esta última usa a data de
atualização, com data da demanda e ID como desempate. `SITUACAO_PONTO` indica
`ABERTA` se houver alguma solicitação aberta no grupo; caso contrário, `FINAL`.
É um resumo das solicitações, sem inferir a condição física atual do local.

Saídas:

- `dados/processado/pontos_agrupados.parquet`: centros e histórico resumido, com geometria e CRS.
- `dados/processado/denuncias_pontos.parquet`: denúncias com `ID_PONTO`, centro e distância, preservando seu histórico individual.
- `saidas/pontos_agrupados.csv`: tabela dos pontos para consulta.
- `saidas/validacao_pontos.png`: amostra visual com centros, raios e denúncias.
- `saidas/pontos_validacao.csv`: dados dos pontos selecionados na amostra visual.

Os caminhos acima são relativos a `camada_preventiva/`. Registros sem coordenada
válida continuam em `156_limpo.parquet` e não recebem ponto. A célula de entrada
confere o piloto e as coordenadas; a de exportação confere contagens, vínculo
único de cada denúncia, situações e distância máxima antes de salvar.

Na execução sobre a base atual, 3.448 denúncias geraram 891 pontos, sendo 246
com uma única denúncia. Os outros 2.373 registros do piloto permanecem fora do
agrupamento por não terem coordenadas válidas.

A conferência visual seleciona o ponto mais frequente, o de maior distância ao
centro e um de menor contagem, removendo repetições. Os gráficos usam distâncias
em metros em relação ao centro e mostram os outros grupos próximos como contexto.

## Sprint 4 - Camada de exposição simples

Após gerar os pontos no notebook, execute na raiz:

```bash
python camada_preventiva/exposicao.py
```

A ficha `camada_preventiva/saidas/ficha_exposicao_por_ponto.csv` preserva os
891 pontos e seus identificadores. Ela usa três aspectos mínimos:

- Distância e tipo do elemento de drenagem mais próximo, com indicador até 100 m.
- Setor, frequência e turno da coleta regular e seletiva, com campos separados e resumo textual.
- Candidatos de roteiro associados aos nomes dos logradouros das denúncias.

A drenagem significa **qualquer elemento cadastrado** (CG, PV ou BL), sem afirmar
que todos recebem água diretamente da rua. A distância usa a geometria em
EPSG:31985; presença de infraestrutura não comprova risco nem condição física.
Os campos originais X/Y dos elementos não são usados para medir a distância.

Os setores são reconstruídos do GeoJSON bruto: geometrias inválidas são
corrigidas, componentes sem área são descartados e ilhas pequenas são mantidas.
A união usa a combinação completa dos seis campos de coleta. O notebook usa a
mesma regra, para não voltar a remover a cobertura das ilhas pequenas. O resultado
substitui `dados/processado/setores_coleta.parquet`. Sem polígono o status é
`SEM_COBERTURA_MAPEADA`, não "sem serviço". Sobreposição de cadastros distintos
recebe `AMBIGUA`; os atributos separados não são preenchidos com uma escolha arbitrária.

O CSV de roteiros não possui geometria ou chave territorial comprovadamente
compatível com os polígonos. Portanto, o nome da rua **não confirma uma rota**.
`STATUS_ROTEIRO` distingue `SEM_CORRESPONDENCIA`, `CANDIDATO_TEXTUAL` (uma
combinação) e `AMBIGUO` (várias). As alternativas ficam visíveis para conferência,
mas não entram no cálculo da confiança como cobertura confirmada. Isso permite
usar a cobertura espacial dos setores sem inventar uma correspondência entre códigos.

Também são gerados `dados/processado/exposicao_areas.parquet` e
`saidas/exposicao_areas.csv`, com os **12 bairros oficiais da RPA 4**:
`ID_AREA` é o código oficial do bairro; as variáveis mínimas são área em km²,
densidade de elementos de drenagem e fração da área com coleta regular mapeada.
Elas são calculadas independentemente das denúncias, incluindo bairros sem registros.
As interseções usam geometrias válidas e o mesmo CRS em metros.

## Sprint 5 - Confiança do Sinal (primeira versão)

Execute depois da exposição:

```bash
python camada_preventiva/confianca.py
```

A unidade de comparação é o **bairro oficial da RPA 4**. Os pontos mantêm
`ID_PONTO` e recebem o resultado da área onde está seu centro. A comparação
é por área: `OBSERVADO_AREA` e `ESPERADO_AREA` na ficha dos pontos não são
contagens individuais daquele ponto.

O observado conta cada denúncia com coordenada válida dentro dos bairros uma
única vez, usando sua própria localização, mesmo quando um grupo atravessa uma
fronteira. Sobre a fronteira, o menor código oficial desempata a atribuição.
Bairros sem denúncias continuam na tabela com zero. Coordenadas fora da RPA não
são deslocadas para o bairro informado: ficam em diagnóstico para revisão.

A referência esperada é uma heurística relativa, sem regressão, treinamento ou
previsão. Para o mesmo período e conjunto de áreas:

```text
densidade_relativa = densidade_drenagem / maior_densidade_drenagem
peso = area_km2 * (1 + densidade_relativa)
esperado = total_observado * peso / soma_dos_pesos
```

Se todas as densidades forem zero, o ajuste vale zero e o peso é apenas a área.
O fator entre 1 e 2 dá mais peso a áreas com maior densidade de infraestrutura.
Essa é uma **hipótese operacional do piloto**, não uma relação causal validada.
Os esperados somam o total observado e podem ser fracionários. Quando não há
observação em nenhuma área, todas ficam `A_VERIFICAR` e não se calcula uma razão 0/0.
A proximidade/densidade de drenagem não prova maior risco de alagamento.

A regra de classificação é explícita:

- `CONFIRMADO`: observado positivo e igual ou acima do esperado, com dados disponíveis,
  pelo menos 50% de coordenadas válidas no bairro informado e 80% de cobertura de coleta mapeada.
- `A_VERIFICAR`: déficit de denúncias, dados ausentes ou cobertura abaixo desses limites.
  A justificativa informa o motivo. Déficit é **possível silêncio**, não ausência comprovada de denúncias.

Os limites 50%/80% são parâmetros fixos em `confianca.py`, não limiares aprendidos.
A cobertura de coordenadas é um diagnóstico pelo bairro **informado** no 156,
que pode divergir da localização. Os registros sem coordenadas válidas não viram
observação zero nem são redistribuídos. Falta de coleta mapeada também não vira
peso de risco: serve para sinalizar dados insuficientes.

A execução atual compara 3.354 denúncias dentro da RPA geométrica. Dos 5.821
registros do piloto, 2.373 não têm coordenadas válidas e 94 georreferenciados ficam
fora da RPA. Os 891 pontos continuam na ficha; centros fora da RPA recebem
`A_VERIFICAR`. Essas exclusões ficam explícitas nos diagnósticos.

O período usado vai de 02/01/2023 a 10/09/2025. Não é uma previsão para 2026;
2025 está incompleto. A regra trabalha no mesmo período acumulado em todas as
áreas, sem interpretar quedas anuais como silêncio. A padronização textual
adicional e a política de exclusão por ano do arquivo permanecem como limitações
anteriores, sem alteração nesta entrega.

Saídas em `camada_preventiva/`:

- `dados/processado/confianca_areas.parquet`: áreas com exposição, observado, esperado e classificação.
- `saidas/confianca_por_area.csv`: tabela simples das áreas e justificativas.
- `saidas/confianca_por_ponto.csv`: todos os pontos com o resultado de sua área.
- `saidas/diagnostico_confianca.csv`: contagens usadas e excluídas.
- `saidas/denuncias_fora_area.csv`: IDs das denúncias georreferenciadas fora do piloto geométrico.

As bases brutas, a base limpa e os vínculos da sprint 3 são preservados. As saídas
das sprints 4 e 5 são substituídas a cada execução. Ambas continuam no escopo de
regras simples; não há IA generativa, modelos preditivos ou novas funcionalidades de interface.

## Sprint 6 — Trajetória temporal simples

Execute após gerar os pontos na sprint 3:

```bash
python camada_preventiva/trajetoria.py
```

O módulo lê `dados/processado/denuncias_pontos.parquet` e
`dados/processado/pontos_agrupados.parquet`, sem alterar os históricos anteriores.
São gerados:

- `saidas/trajetoria_mensal_por_ponto.csv`: contagem mensal por `ID_PONTO`, do
  primeiro mês observado naquele ponto até o último mês da base.
- `saidas/trajetoria_por_ponto.csv`: totais dos dois períodos comparados,
  tendência e contexto da janela chuvosa.

Para a tendência, compara-se a soma dos **três últimos meses completos** com a
soma dos três meses completos imediatamente anteriores. O mês inicial e o mês
mais recente da base são tratados conservadoramente como potencialmente parciais;
não entram nessa comparação. `TENDENCIA` pode ser `CRESCENTE`, `ESTAVEL`,
`DECRESCENTE` ou `HISTORICO_INSUFICIENTE`. A queda fica separada de estabilidade
para não esconder a direção observada. São necessários seis meses completos de
histórico desde o primeiro registro do ponto. A série mensal não inventa zeros
antes do primeiro registro; zeros depois dele significam apenas que não houve
denúncia naquele mês na base.

Como hipótese inicial configurável em `trajetoria.py`, a janela chuvosa usa os
meses de março a agosto e considera próxima a partir dos 30 dias anteriores ao
início. O indicador vale para o contexto temporal do piloto, não varia por ponto
e não usa previsão meteorológica. Essa janela deve ser validada com a área
responsável. Por padrão, a referência é a data da execução; para reproduzir uma
data específica:

```bash
python camada_preventiva/trajetoria.py --data-referencia 2026-02-01
```

As tendências descrevem contagens observadas em períodos iguais; não são previsão
nem evidência de mudança física no local. Como na sprint 3, `ID_PONTO` depende da
versão da base e não é identificador permanente.

## Sprint 7 — Consolidação e priorização

Execute após gerar as fichas das sprints 4, 5 e 6:

```bash
python camada_preventiva/exposicao.py
python camada_preventiva/confianca.py
python camada_preventiva/trajetoria.py
python camada_preventiva/priorizacao.py
```

O integrador exige que as três fichas tenham o mesmo conjunto de `ID_PONTO`; se
IDs ou contagens divergirem, interrompe a execução em vez de montar uma lista
inconsistente. Todos os pontos são preservados. A lista é ordenada por score,
componentes e, em empate, quantidade histórica de denúncias e `ID_PONTO`.

A regra inicial soma pesos fixos até 100 pontos:

| Camada | Componente | Pontos usados | Peso máximo |
| --- | --- | --- | ---: |
| Confiança | `CONFIRMADO` = 2; possível silêncio (`A_VERIFICAR`) = 1; demais verificações = 0 | `score / 2 × 40` | 40 |
| Trajetória | Crescente = 2; estável com ao menos uma ocorrência nas janelas = 1; decrescente, estável com zero/zero ou histórico insuficiente = 0 | `score / 2 × 35` | 35 |
| Exposição | Elemento cadastrado de drenagem a até 100 m = 1; acima de 100 m ou sem dado = 0 | `score × 25` | 25 |

As faixas são `ALTA` (70–100), `MEDIA` (40–69,9) e `BAIXA` (0–39,9). Elas
ordenam a triagem, mas não são uma decisão automática de atendimento. `A_VERIFICAR`
por déficit recebe pontuação parcial para destacar investigação, sem ser tratado
como confirmação. Centro fora da geometria oficial recebe recomendação
`REVISAR_TERRITORIO`; outras pendências aparecem em `PENDENCIAS_DADOS`.

A proximidade de drenagem é apenas contexto territorial e não prova risco físico.
Cobertura de coleta e correspondência textual de roteiros não somam pontos:
ausência de mapeamento não comprova ausência de serviço e roteiro por nome de
rua não confirma cobertura. As contagens de confiança são do bairro e estão
identificadas como `OBSERVADO_AREA`/`ESPERADO_AREA`, não como medidas individuais
do ponto. A justificativa é montada por template a partir desses componentes.

Saídas em `camada_preventiva/saidas/`:

- `lista_priorizada.csv`: ranking completo com score, faixa, componentes,
  recomendação, pendências e justificativa textual por ponto.
- `resumo_priorizacao.csv`: contagem de pontos e score médio por faixa e tipo de
  recomendação.

A primeira execução com os dados do piloto gerou 891 pontos: 67 na faixa alta,
760 na média e 64 na baixa. Os períodos da trajetória são março–maio e
junho–agosto de 2025; a base termina em 10/09/2025. Portanto, o ranking resume
dados históricos e não representa a situação atual de 2026. Pesos, limites e
regras são hipóteses operacionais desta versão e devem ser revistos com a equipe
responsável antes de apoiar decisões reais.

## Sprint 8 — Protótipo navegável (Orb)

As duas telas do ZIP de referência foram implementadas em
`frontend/orb-front/`, preservando fonte Inter, ícones e a identidade visual.
A lista e o mapa agora usam as saídas reais do piloto de **Drenagem/RPA 4**.
O frontend é HTML/CSS/JavaScript, servido por um módulo Python local, sem
dependências adicionais e sem etapa de build ou instalação de Node.js.

Com as dependências Python instaladas e as sprints 3 a 7 executadas, inicie na
raiz do repositório:

```bash
python -m camada_preventiva.visualizacao
```

No PowerShell, sem ativar o ambiente virtual:

```powershell
.\.venv\Scripts\python.exe -m camada_preventiva.visualizacao
```

Abra **http://127.0.0.1:8000** no navegador. Para usar outra porta:

```bash
python -m camada_preventiva.visualizacao --port 8001
```

Encerre com `Ctrl+C` no terminal. O servidor escuta somente em `127.0.0.1`.
Abrir `index.html` diretamente ou com Live Server não conecta as APIs.

### Preparação dos dados

Depois de executar o notebook até a exportação da sprint 3, gere as três
camadas e o ranking, nesta ordem:

```bash
python camada_preventiva/exposicao.py
python camada_preventiva/confianca.py
python camada_preventiva/trajetoria.py --data-referencia 2026-11-20
python camada_preventiva/priorizacao.py
```

A data de referência controla apenas a leitura do calendário chuvoso; não
atualiza os registros históricos. Na execução de validação, a base vai de
02/01/2023 a 10/09/2025 e contém 891 pontos. A referência do calendário aparece
na ficha, separada do período das denúncias.

### Navegação e leitura

- **Lista de lugares:** filtros de bairro, prioridade e sinal de confiança;
  ordenação por prioridade, local ou contagem histórica; seleção de um lugar
  abre sua ficha ao lado (abaixo da lista em telas pequenas).
- **Ficha:** referência da denúncia inicial do grupo, contagens abertas e
  finalizadas, datas, exposição, série mensal, tendência, confiança do bairro,
  encaminhamento sugerido e justificativa com os componentes do score.
- **Mapa de denúncias:** escolha entre “Denúncias nos locais” e “Mapa de calor”.
  O primeiro mostra cada coordenada de denúncia, com clique para aproximar o
  endereço e consultar registro, data, serviço e situação. Denúncias na mesma
  coordenada aparecem juntas, com seletor de registros no painel. A ficha do
  grupo territorial continua acessível a partir do registro individual.
- **Foco territorial:** o seletor inclui os 94 bairros oficiais de Recife.
  Selecionar um bairro ou clicar em seu contorno enquadra aquela região;
  “Ver Recife inteiro” retorna à visão geral. Os filtros permanecem ativos ao
  alternar os modos. Bairros fora do piloto podem ser explorados no mapa de
  ruas, com mensagem de ausência de dados quando não houver registros.
- **Mapa de calor:** usa as coordenadas individuais, com peso 1 por denúncia,
  respeitando bairro, prioridade do grupo e sinal de confiança. A escala é
  relativa ao zoom, representa concentração de registros e não risco físico.
- **Possível silêncio:** polígonos de bairros com déficit observado/esperado,
  inclusive áreas sem pontos. A ficha da área mostra a justificativa e pede
  verificação; não inventa coordenadas nem atribui prioridade individual.
  Esses polígonos ficam selecionáveis quando compatíveis com o filtro de bairro
  e de confiança e quando não há filtro de prioridade de ponto.

O mapa usa Leaflet 1.9.4 e Leaflet.heat 0.2.0, incluídos em
`frontend/orb-front/vendor/` com as licenças. Não requer Node.js ou build.
As ruas são fornecidas por tiles do OpenStreetMap e precisam de conexão com
internet. Sem conexão, os alertas e limites locais continuam disponíveis, com
aviso na tela. A atribuição do mapa permanece visível.

### Contrato de leitura e limites

`GET /api/pontos` lê `lista_priorizada.csv` e `pontos_agrupados.csv`, valida IDs
e contagens e preserva a ordem do ranking da sprint 7. Complementa o endereço
com `156_limpo.parquet` e o gráfico com `trajetoria_mensal_por_ponto.csv`, quando
disponíveis. Ausências são informadas, sem preencher métricas com dados fictícios.
`GET /api/territorios` lê `confianca_areas.parquet` e converte os polígonos para
WGS84. Se os limites faltarem, os pontos continuam navegáveis.

`GET /api/denuncias` lê `denuncias_pontos.parquet` com as coordenadas de cada
registro (sem substituí-las pelo centro do grupo). Publica apenas os campos
necessários à ficha; não expõe o histórico bruto inteiro.
`GET /api/bairros` publica os limites oficiais da cidade em WGS84.

O servidor só publica a pasta do frontend e essas quatro rotas de leitura; não
publica os arquivos brutos do projeto. As APIs releem as saídas a cada acesso;
recarregue a página após regenerar o pipeline. Dados ausentes ou incompatíveis
produzem mensagem orientando a preparação, com opção de tentar novamente.

O filtro de período ilustrativo do ZIP foi substituído pelas datas reais da
base: o ranking usa todo o histórico, e selecionar 30/90 dias sem recalcular as
camadas daria uma interpretação incorreta. A confiança segue `CONFIRMADO` ou
`A_VERIFICAR`, em vez de uma escala fictícia baixa/média/alta. A ficha não
afirma exposição de escolas/moradias nem retorno após atendimento, pois essas
métricas não são produzidas pelo pipeline atual.

O protótipo é apenas de visualização: sem login, edição operacional ou
exportação avançada. Os cálculos das sprints anteriores permanecem no pipeline.

## Executar os testes

```bash
python -m unittest discover -s tests -v
```

## Sprint 9 - Testes e validação

Para repetir o notebook (limpeza e agrupamento), as três camadas, a priorização,
as conferências de conservação, as rotas HTTP locais e os testes:

```bash
python -m camada_preventiva.validacao --executar-pipeline --data-referencia 2026-11-28
```

O comando usa os dados brutos locais, sem novo download. Substitui as saídas
derivadas como as etapas originais, preserva o notebook e verifica SHA-256 de
todos os arquivos brutos antes/depois. A instalação `%pip` do notebook é
omitida: instale previamente `requirements.txt`, que agora declara `ipython`.
A conferência interrompe a execução se houver perdas ou inconsistências.
Sem `--executar-pipeline`, confere as saídas existentes e executa os testes,
registrando que o pipeline não foi reexecutado.

Evidências locais: `camada_preventiva/saidas/execucao_validacao.log` e
`camada_preventiva/saidas/validacao_sprint9.json`. A referência versionada da
execução de 28/11 está em `docs/evidencias_sprint9.json`; o relatório com os
pontos em aberto está em `docs/validacao_sprint9.md` e `output/pdf/`.
