# Sprint 9 - Validação do piloto

Este é o registro histórico de 28/11. O aceite visual pendente foi realizado
no encerramento técnico de 04/12; consulte [a revisão final](entrega_final.md)
para o estado atual. A evidência original da Sprint 9 foi preservada.

Execução: 28/11/2026. Período planejado da sprint: 20 a 27/11/2026.
Recorte: Drenagem, RPA 4. Dados históricos: 02/01/2023 a 10/09/2025.

## Estado encontrado e implementação

As sprints 6 a 8 já estavam implementadas em `trajetoria.py`, `priorizacao.py`,
`visualizacao.py` e `frontend/orb-front/`. Os 55 testes existentes passaram.
Não foi encontrado um relatório de validação integral da Sprint 9.

Foi criado `camada_preventiva/validacao.py`, com funções simples para executar
as células originais do notebook, chamar os quatro módulos na ordem correta,
conferir conservação e consultar o servidor HTTP real em uma porta local livre.
O notebook não é editado. A instalação `%pip` é substituída pela preparação
prévia via requirements; IPython, já importado pelo notebook, foi declarado.
Quatro testes de regressão verificam a própria validação: preservação de
registros sem coordenada, perda de histórico, perda mensal e score incompatível.

## Resultados da execução

- Notebook completo e módulos de exposição, confiança, trajetória e priorização executados.
- 288.603 registros brutos do 156; 6.607 no recorte antes do filtro de datas;
  786 removidos pela regra de ano/data; 5.821 mantidos na base limpa.
- 3.448 denúncias com coordenadas válidas em 891 pontos, todas a até 80 m do centro.
- 2.373 sem coordenadas válidas mantidas na base; 94 georreferenciadas fora da RPA geométrica.
- 12 áreas oficiais, com 3.354 observações e soma dos esperados equivalente.
- Ranking: 67 ALTA, 760 MEDIA e 64 BAIXA; contagens e ordem preservadas na API.
- Trajetória: 56 crescentes, 716 estáveis, 86 decrescentes e 33 com histórico insuficiente.
- 889 pontos com coleta única; 2 sem cobertura mapeada, sem inferir ausência de serviço.
- 13 conferências de integração e 59 testes aprovados.
- Página inicial e quatro APIs responderam HTTP 200; JSON válido.
- Arquivos brutos e manifesto com SHA-256 idênticos antes/depois.

O teste HTTP verifica entrega de dados, não comprova a interação visual de
filtros e mapa. A tentativa de inspeção pelo navegador foi impedida por acesso
negado ao ambiente gráfico. Não foi realizada validação com especialista.

## O que ainda precisa ser verificado

Não foi encontrado neste repositório o documento de conceito com a seção
original citada pelo roteiro. A lista abaixo registra as pendências verificáveis
do código e dos dados, sem presumir que substitui todos os itens daquele documento.

| Prioridade | Pendência e ação recomendada |
| --- | --- |
| Importante | Revisar com a equipe a exclusão de 786 registros por ano/data. A regra existente permanece; não se deve reincluir registros sem decidir a política de período. |
| Importante | Confirmar pesos 40/35/25, limiares 50%/80%, hipótese de exposição e janela chuvosa março-agosto com alguém da área; são hipóteses operacionais. |
| Importante | Revisar os 94 registros e 43 centros fora da RPA geométrica; não deslocar coordenadas pelo bairro informado. |
| Importante | Registrar aceite informal com um perfil de análise/qualidade, se disponível. Ainda não realizado e opcional no roteiro. |
| Importante | Conferir visualmente lista, filtros, ficha, mapa e modo de calor em navegador; o teste HTTP não substitui esse aceite. |
| Menor | Confirmar significado dos tipos CG/PV/BL e correspondência territorial dos roteiros. Até lá, manter infraestrutura genérica e candidatos textuais. |
| Menor | Revisar cobertura incompleta de coordenadas e coleta, sem interpretar falta de dado como ausência de problema ou serviço. |
| Menor | A base termina em setembro de 2025; atualizar somente com nova versão rastreável. O resultado não descreve a situação de novembro de 2026. |

Não foi identificada falha bloqueante na execução técnica do piloto. A entrega
técnica da Sprint 9 foi realizada com ressalvas de validação de domínio e aceite
visual, que permanecem explícitas para a Sprint 10. Não houve alteração de pesos,
modelos ou recorte para obter esse resultado.

## Reprodução

`python -m camada_preventiva.validacao --executar-pipeline --data-referencia 2026-11-28`

Preparar o ambiente com `requirements.txt` e manter os nove arquivos brutos
disponíveis. A evidência JSON versionada contém os hashes efetivamente usados.
As saídas locais são regeneradas e o log registra cada célula e os 59 testes.
