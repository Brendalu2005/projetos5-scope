# Encerramento técnico - Sprints 10 e 11

Revisão de 04/12/2026. Entrega prevista no roteiro: 11/12/2026.
Escopo solicitado: protótipo, ajustes essenciais, documentação e revisão final.
**Material de apresentação excluído por solicitação do responsável.** Assim,
a entrega técnica está preparada; a entrega global prevista no roteiro ainda
depende desse material, a ser tratado separadamente.

## Alterações de encerramento

- Diagnóstico das datas excluídas acrescentado ao notebook, preservando a regra
  original e o resultado do piloto; três testes de regressão desse comportamento.
- Diagnóstico territorial com IDs, coordenadas e distância à geometria da RPA,
  sem deslocar registros nem presumir o território correto.
- Validação agora registra quantidade de testes e Python, permite arquivo de
  evidência separado e invalida o sucesso antigo ao iniciar uma nova tentativa.
- Dependências da instalação validada registradas em lock; ambiente novo
  instalado e pipeline completo executado com ele.
- Teste de interface reproduzível em Chromium, separado das dependências de uso.
- Corrigido o redimensionamento do mapa de calor quando sua tela está oculta:
  o observer agora ignora dimensões zero, evitando erro de canvas ao alternar
  telas e larguras. A sequência que reproduziu a falha passou após a correção.
- Guia operacional e documentação técnica consolidados; revisão de dados,
  limitações, hipóteses e decisões registradas; identidade Scopo preservada.

## Evidências da revisão

| Verificação | Resultado |
| --- | --- |
| Instalação em ambiente novo Ubuntu 22.04 / Python 3.10.12 | Concluída com requirements-lock.txt |
| Integridade das dependências | pip check sem inconsistências |
| Pipeline completo do notebook até ranking | Aprovado |
| Testes automatizados Python | 62 aprovados |
| Conferências de conservação e consistência | 13 aprovadas |
| Página inicial e quatro APIs | HTTP 200 |
| Brutos e manifesto antes/depois | SHA-256 preservados |
| Interface Chromium 159.0.8154.6 | Fluxos testados, sem erros JavaScript |
| Responsividade | Sem rolagem horizontal a 320, 390, 768, 1024 e 1440 px |
| Funcionalidades | Filtros, ordenação, seleção, ficha, bairro, retorno à cidade e pontos/calor aprovados; abertura por teclado também verificada em mobile |
| Interface gráfica | Capturas desktop, mobile e mapas revisadas |

Os registros estão em `docs/evidencias_finais/`. O teste headless exercita os
fluxos listados; não é aceite de um gestor nem auditoria completa de usabilidade.
Os testes do pipeline não comprovam causalidade ou validade dos pesos.

Capturas reais da revisão: [desktop](evidencias_finais/desktop.png),
[ficha mobile](evidencias_finais/mobile-ficha.png) e
[mapa mobile](evidencias_finais/mobile-mapa.png).

## Resultado preservado

5.821 denúncias no piloto, 3.448 georreferenciadas em 891 pontos; 2.373 registros
sem coordenada válida mantidos na base. A confiança usa 3.354 observações nos
12 bairros oficiais. Ranking: 67 pontos de prioridade alta, 760 média e 64 baixa.
Os dados terminam em 10/09/2025; a data de execução não transforma esse histórico
em diagnóstico atual de dezembro de 2026.

## Encaminhamento das pendências da Sprint 9

| Item | Tratamento no encerramento |
| --- | --- |
| 786 exclusões por ano/data | Auditadas: 661 no recurso 2024 e 125 no 2025, todas com ano de demanda anterior ao do recurso. Regra existente conservada; CSV por registro e resumo por ano criados. |
| 94 registros / 43 centros fora da RPA | Auditados: 84 registros a mais de 100 m do limite, máximo 7,56 km. Preservados e sinalizados para revisão; sem correção geográfica arbitrária. |
| Aceite visual anteriormente impedido | Verificado em Chromium headless, com ações reais e inspeção das capturas. |
| Instalação reproduzível | Validada em ambiente virtual novo na plataforma indicada. |
| Tipos de drenagem e roteiros | Mantida leitura genérica e correspondência textual sem confirmação territorial. |
| Coberturas incompletas | Mantidas como limitações visíveis, sem inferir ausência de serviço ou de problema. |
| Pesos, limiares, sazonalidade | Registrados como hipóteses operacionais, sem alterar parâmetros sem evidência de domínio. |
| Especialista da área | Não realizado; opcional no roteiro e permanece como recomendação. |
| Documento de conceito citado pelo roteiro | Não encontrado no repositório; a revisão não presume conteúdo desse documento. |

Não foram identificados bloqueios técnicos na execução validada do piloto.
Os itens de domínio acima continuam sendo limitações conhecidas do MVP, não
aprovações técnicas de uso operacional. As decisões de manutenção da regra
foram tomadas para a entrega do protótipo e não substituem validação com a área.

## Checklist da entrega técnica

- [x] Preservar recorte, lógica simples, regras e fluxos.
- [x] Reexecutar o pipeline sobre as bases locais rastreadas.
- [x] Conferir conservação de denúncias, pontos, séries e ranking.
- [x] Revisar dados questionáveis e registrar o tratamento adotado.
- [x] Testar a instalação em ambiente novo.
- [x] Testar a interface com dados reais, em desktop e mobile.
- [x] Documentar instalação, uso, fontes, regras e limitações.
- [x] Separar evidências finais dos registros históricos da Sprint 9.
- [x] Preparar pacote de código e documentação, sem dados brutos nem ambientes virtuais.
- [ ] Material de apresentação: fora do escopo deste trabalho.
- [ ] Entrega/submissão em 11/12: ação do responsável pelo projeto; não realizada aqui.

Durante a semana de reserva da Sprint 11, repetir a conferência antes da
submissão se houver mudanças e corrigir somente falhas essenciais. A avaliação
com especialista e o original definitivo do logotipo podem ser incorporados
se disponíveis, sem bloquear a reprodução técnica do protótipo.

## Arquivos para levar

Código, notebook, frontend, testes, três arquivos de dependências, README e
`docs/`. O pacote `output/entrega/Scopo_entrega_tecnica.zip` reúne esses arquivos.
Ele não inclui `.git`, dados brutos/derivados ou ambientes virtuais. O guia
explica como baixar as bases. Se a submissão exigir uso offline, acompanhe o
pacote com as pastas de dados locais e o manifesto, mantendo os hashes da
evidência. Não é possível garantir o mesmo conteúdo futuro do portal público.
