# Documentação técnica - Scopo / Conecta Recife

Versão de encerramento técnico: 04/12/2026. MVP com uma categoria (Drenagem) e
uma RPA (4). O projeto apoia a triagem de locais por regras explícitas, com dados
reais, mapa e fichas. Não avalia a condição física atual nem prevê ocorrências.

## Dados e processamento

O script `camada_preventiva/scripts/01_baixar_dados.py` obtém nove recursos:
156/EMLURB de 2023, 2024 e 2025; bairros oficiais; elementos e rede de drenagem;
setores de coleta; roteiros de coleta; pontos de descarte. Os IDs dos recursos,
URLs resolvidas, contagens e hashes são registrados no manifesto local. As
fontes oficiais estão na tabela do README. Defesa Civil e novas bases não são
necessárias para esta entrega. Descarte é um apoio legado do notebook e não
participa do score do piloto de drenagem.

| Etapa / código | Entrada e regra | Saída principal |
| --- | --- | --- |
| Notebook, limpeza | Nome exato DRENAGEM; RPA informada 4; duplicatas exatas; demanda no ano do arquivo; situação e coordenadas | `156_limpo.parquet`, estatísticas e tabela de perdas |
| Notebook, agrupamento | Coordenadas válidas no Recife; raio fixo 80 m; centro da primeira denúncia ainda não atribuída, por data e ID | `pontos_agrupados.parquet`, `denuncias_pontos.parquet` |
| `exposicao.py` | Pontos e cadastros projetados em EPSG:31985; geometrias reparadas; pequenas ilhas preservadas | Ficha por ponto e exposição dos 12 bairros oficiais |
| `confianca.py` | Denúncias individuais por localização e variáveis independentes por bairro | Observado, esperado relativo, classificação e justificativa |
| `trajetoria.py` | Contagens mensais por ponto; dois blocos iguais de três meses completos | Série mensal, tendência, contexto sazonal |
| `priorizacao.py` | Integração por mesmo conjunto de IDs e contagens | Lista ordenada, score, faixa, encaminhamento e justificativa |
| `visualizacao.py` e `frontend/orb-front/` | Leitura das saídas existentes | Lista, ficha e mapa Scopo |
| `validacao.py` e `diagnostico.py` | Saídas, bases e testes | Evidências de consistência e diagnósticos das ressalvas |

Os caminhos de dados são relativos a `camada_preventiva/`. O agrupamento
mantém 3.448 denúncias em 891 centros, incluindo 246 grupos de uma denúncia.
Cada denúncia pertence a um único ponto a até 80 m do centro; o grupo não cresce
por encadeamento. Dois membros podem distar até 160 m entre si. IDs de ponto
dependem da versão da base, não são identificadores permanentes.

## Decisões de recorte e qualidade

### Datas

Dos 6.607 registros do recorte, 786 têm demanda anterior ao ano do arquivo:
661 publicados no recurso de 2024 e 125 no de 2025. Não são datas inválidas.
A política existente é manter demandas no ano do recurso, como uma série de
entradas anuais comparáveis; publicações de anos posteriores podem incluir
estoque antigo. A entrega conserva essa escolha e passa a exportar todas as
exclusões em `diagnostico_datas_excluidas.csv`, com data original, motivo e
índice de origem nos arquivos concatenados. Não se afirma que essas demandas
antigas são erradas ou que a série é um censo de todas as solicitações.

A base mantida tem 5.821 registros de 02/01/2023 a 10/09/2025. Não há atualização
anterior à demanda na base limpa. O fim de 2025 é parcial. Para mudar a política
de inclusão, deve-se revisar a deduplicação e refazer todas as camadas; não se
reinclui o estoque apenas no ranking final.

### Coordenadas e território

2.355 registros não têm coordenadas e 18 estão fora do Recife: permanecem na
base limpa, com coordenada inválida, e não recebem ponto. Entre os 3.448
georreferenciados válidos no Recife, 94 ficam fora da RPA 4 geométrica. A RPA
informada pelo cidadão e a localização são informações distintas.

Esses 94 registros não são deslocados artificialmente e não entram no observado
dos bairros da RPA 4; 43 centros externos recebem `TERRITORIO_PENDENTE` e
encaminhamento de revisão. O mapa pode mostrar seus registros preservados.
O diagnóstico mede distância à RPA: de aproximadamente 0,18 m a 7,56 km,
com 84 registros a mais de 100 m. Portanto, não se aplica uma correção geral
de fronteira. `diagnostico_territorio.csv` permite investigar cada caso na origem.

### Situação e cadastros

ATENDIDA recebe FINAL; cadastrada, preparação, execução, fiscalização e
pendências recebem ABERTA. Variações de escrita são normalizadas e o valor
original é preservado. Situação nova ou conflitante bloqueia a exportação
até revisão. FINAL é o estado do chamado, não uma vistoria do local.

A drenagem usa qualquer elemento cadastrado CG/PV/BL, sem afirmar que todos
recebem água diretamente da rua. Há 889 pontos com coleta espacial única e
2 sem cobertura mapeada. Ausência de polígono não significa ausência de serviço.
Roteiros por nome de rua são candidatos textuais ou ambíguos; não comprovam rota
territorial e não somam pontos. Confirmar a semântica exige revisão de domínio.

## As três camadas e a regra de prioridade

**Exposição:** distância e tipo do elemento mais próximo, indicador até 100 m,
coleta e candidatos de roteiro por ponto. Por bairro: área, densidade de elementos
e cobertura espacial de coleta regular. As medições usam EPSG:31985 em metros;
a interface recebe WGS84. Presença de infraestrutura não comprova risco.

**Confiança:** observado conta cada denúncia por sua própria coordenada, mesmo
quando o grupo cruza uma fronteira. Empate na fronteira usa o menor código
oficial. O esperado é uma referência proporcional no mesmo período:

```text
densidade_relativa = densidade_drenagem / maior_densidade_drenagem
peso = area_km2 * (1 + densidade_relativa)
esperado = total_observado * peso / soma_dos_pesos
```

Com densidades todas zero, o peso é apenas a área. CONFIRMADO exige observado
positivo e ao menos igual ao esperado, drenagem disponível, pelo menos 50%
de coordenadas válidas no bairro informado e 80% de cobertura de coleta mapeada.
Demais casos ficam A_VERIFICAR, com motivo. Cobertura de coordenadas usa o bairro
informado e pode divergir do bairro geométrico. Os centros herdam a confiança da
área; OBSERVADO_AREA e ESPERADO_AREA não são contagens daquele ponto.

**Trajetória:** compara março-maio com junho-agosto de 2025 nesta base. Os meses
inicial e final são conservadoramente excluídos por possível parcialidade.
Só compara pontos com seis meses completos de histórico; zeros antes do
primeiro registro não são inventados. Janela março-agosto, com antecedência de
30 dias, é uma hipótese sazonal configurável; não é previsão meteorológica.

| Componente | Regra | Máximo |
| --- | --- | ---: |
| Confiança | Confirmado: 40; déficit/possível silêncio: 20; demais revisões: 0 | 40 |
| Trajetória | Crescente: 35; estável com registros: 17,5; demais: 0 | 35 |
| Exposição | Elemento cadastrado até 100 m: 25; demais: 0 | 25 |

Score máximo 100. Alta a partir de 70; média a partir de 40; baixa abaixo de 40.
Empates usam componentes, contagem histórica e ID. Recomendações de revisão
territorial/dados prevalecem sobre a sugestão de atendimento. A justificativa
usa templates. Pesos, limiares e hipótese de exposição permanecem experimentais;
não foram validados com especialista nem têm interpretação causal.

## Interface e manutenção

HTML/CSS/JavaScript sem build; Leaflet 1.9.4 e Leaflet.heat 0.2.0 locais, com
licenças. Space Grotesk e Inter são locais. O símbolo Scopo é uma reconstrução
vetorial da referência; a composição tipográfica do logotipo é aproximada
porque o original em Monument Extended não foi fornecido.

APIs de leitura: `/api/pontos`, `/api/denuncias`, `/api/territorios`, `/api/bairros`.
IDs e contagens incompatíveis geram erro explícito, sem dados fictícios. As
saídas são relidas a cada acesso. Após regenerar, recarregue a página.

O projeto não tem login, edição operacional, exportação avançada ou novos
modelos. Dados brutos e derivados ficam fora do Git. O lock de dependências,
os testes e os hashes da evidência permitem conferir a versão entregue.
Uma nova versão de bases requer execução completa e nova evidência; não
substitua parte das tabelas individualmente.

Os testes de agrupamento podem emitir avisos de depreciação pyproj/NumPy na
pilha fixada; não houve falha nem perda de dados na execução validada. O lock
preserva a combinação testada; atualizações devem ser acompanhadas de testes.
