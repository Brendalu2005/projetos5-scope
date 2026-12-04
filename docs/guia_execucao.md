# Instalação e execução da entrega Scopo

Referência: 04/12/2026. Protótipo local de Drenagem/RPA 4 do Conecta Recife.

## Ambiente validado

Ubuntu 22.04 no WSL, Python 3.10.12. A instalação em um ambiente virtual novo
com `requirements-lock.txt` foi concluída, seguida do pipeline inteiro e dos
testes. O lock registra essa plataforma; não é uma garantia de reprodução em
outros sistemas. `requirements.txt` mantém a lista geral de dependências.
Não é necessário Node.js, build do frontend nem Streamlit para abrir a interface.

Na raiz do repositório, no terminal Ubuntu/WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip check
```

Se já existe `.venv`, use outro nome para testar uma instalação nova; não
apague o ambiente atual. No Windows nativo, use Python 3.10 ou superior,
`python -m venv .venv`, `.venv\Scripts\Activate.ps1` e instale
`requirements.txt`; esse caminho não foi revalidado em um ambiente Windows novo.

## Preparar as bases e gerar as saídas

```bash
python camada_preventiva/scripts/01_baixar_dados.py
python -m camada_preventiva.validacao --executar-pipeline \
  --data-referencia 2026-12-04 --arquivo-evidencia validacao_final.json
python -m camada_preventiva.diagnostico
```

O download consulta o portal oficial e reutiliza arquivos locais válidos. O
portal pode atualizar recursos: para comparar com a entrega, confira os hashes
em `docs/evidencias_finais/pipeline.json`. Uma instalação a partir do Git baixa
a versão disponível no portal; o Git não contém os dados históricos. Para
reprodução idêntica, use uma cópia das bases com aqueles hashes.

O comando de validação executa as células originais do notebook sem interface
gráfica, exceto a instalação `%pip`, substituída pelo preparo acima. Depois
executa exposição, confiança, trajetória e priorização. Regenera as saídas,
testa o servidor em porta temporária e executa a suíte de testes. Os arquivos
brutos são comparados por SHA-256 antes/depois. A referência temporal apenas
controla a janela sazonal; não atualiza os registros até 2026.

As classificações manuais em `situacoes_unicas.csv` e `tipos_drenagem.csv`, se
existirem, são entradas de revisão: preserve-as ao transportar a pasta de dados.
Os defaults e as limitações da entrega estão na documentação técnica.

## Abrir o protótipo

```bash
python -m camada_preventiva.visualizacao
```

Abra `http://127.0.0.1:8000`. Para outra porta, acrescente `--port 8001`.
Encerre com Ctrl+C. O servidor serve apenas o frontend e as APIs locais.
Abrir o HTML diretamente ou por Live Server não conecta as APIs.

No WSL, o navegador Windows pode usar a mesma URL se o encaminhamento local
estiver habilitado. Caso não esteja, execute no navegador do ambiente Linux
ou confira a configuração do WSL. Os tiles de ruas do OpenStreetMap precisam
de internet; dados, limites, fontes e bibliotecas do frontend são locais.

## Usar e interpretar

1. Na lista, filtre bairro, prioridade e confiança; selecione um local para abrir
   sua ficha. Clique nos cabeçalhos para ordenar e em Limpar filtros para voltar.
2. A ficha distingue dados do ponto de dados do bairro e explica o score.
3. No mapa, selecione o bairro ou seu contorno. Clique em uma denúncia para
   consultar o registro e abrir a ficha territorial. Registros coincidentes
   têm seletor próprio. Ver Recife inteiro desfaz o foco territorial.
4. Troque entre denúncias e calor sem perder os filtros. Calor representa
   concentração de registros; cor do ponto representa prioridade do grupo.
5. Áreas tracejadas são possível silêncio a verificar. Um chamado finalizado
   não comprova resolução física; uma área confirmada não comprova risco.

## Repetir as verificações

```bash
python -m unittest discover -s tests -v
```

Teste opcional do navegador, em ambiente com Chromium headless suportado:

```bash
python -m pip install -r requirements-verificacao.txt
python -m playwright install chromium
python tests/verificar_interface.py
```

O teste inicia e fecha seu servidor local, lê os dados reais e produz capturas
e `evidencia.json` em `tmp/entrega/interface/`. Verifica a base congelada de 891
pontos; os valores esperados devem ser revistos se a versão dos dados mudar.
Playwright não é dependência de operação do protótipo.

## Problemas comuns

| Sintoma | Ação |
| --- | --- |
| Dados ainda não preparados / HTTP 503 | Execute download e pipeline completo. |
| IDs, contagens ou coordenadas incompatíveis | Reexecute todas as etapas sobre a mesma versão da base; não misture CSVs antigos e novos. |
| Situação desconhecida | Revise `saidas/situacoes_unicas.csv` conforme o README; não classifique sem conferir. |
| Porta ocupada | Use `--port 8001`. |
| Ruas indisponíveis | Confira internet; os dados locais continuam disponíveis e a tela informa o problema. |
| Evidência EM_EXECUCAO | A tentativa não terminou; confira o log. Isso não equivale a aprovação. |
| Resultado diferente da entrega | Compare hashes das bases, arquivos de classificação manual, versões instaladas e data de referência. |

Os resultados regeneráveis ficam em `camada_preventiva/saidas/` e
`camada_preventiva/dados/processado/`, fora do Git. Copie as pastas se a entrega
precisar funcionar sem novo download, mantendo o manifesto junto dos brutos.

## Gerar o pacote de código e documentação

```bash
python camada_preventiva/scripts/02_empacotar_entrega.py
```

Gera `output/entrega/Scopo_entrega_tecnica.zip` e seu arquivo SHA-256. O ZIP
contém um manifesto de hashes dos arquivos incluídos. O script verifica a
integridade do arquivo; dados e ambientes não entram no pacote. Depois de
qualquer alteração, gere novamente o pacote para evitar entregar versão antiga.
