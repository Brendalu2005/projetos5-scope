"""A célula de datas mantém a política e registra as exclusões para auditoria."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd


class DatasTests(unittest.TestCase):
    def executar(self, datas):
        notebook = json.loads((Path(__file__).resolve().parents[1] /
                               'camada_preventiva/notebooks/camada_preventiva.ipynb').read_text())
        celula = next(''.join(c['source']) for c in notebook['cells']
                      if ''.join(c['source']).startswith('# ===== ETAPA 3: converter datas'))
        with tempfile.TemporaryDirectory() as pasta:
            df = pd.DataFrame({'DATA_DEMANDA': datas, 'ANO_ARQUIVO': [2024] * len(datas),
                               'DATA_ULT_SITUACAO': ['2024-12-01'] * len(datas)})
            contexto = {'df': df, 'np': np, 'SAIDAS': pasta,
                        'parse_data': lambda s: pd.to_datetime(s, errors='coerce'),
                        'achar_coluna': lambda df, *nomes: next(n for n in nomes if n in df),
                        'log': lambda *args: None}
            exec(compile(celula, 'celula-datas', 'exec'), contexto)
            diagnostico = pd.read_csv(Path(pasta) / 'diagnostico_datas_excluidas.csv')
            return contexto['df'], diagnostico

    def test_ano_anterior_vai_para_diagnostico_com_valor_original(self):
        base, diag = self.executar(['2023-01-02', '2024-02-03'])
        self.assertEqual(base.index.tolist(), [1])
        self.assertEqual(diag.DATA_DEMANDA_ORIGINAL.tolist(), ['2023-01-02'])
        self.assertEqual(diag.MOTIVO_EXCLUSAO.tolist(), ['ANO_DIFERENTE_DO_ARQUIVO'])

    def test_data_invalida_tem_motivo_distinto(self):
        base, diag = self.executar(['invalida'])
        self.assertTrue(base.empty)
        self.assertEqual(diag.MOTIVO_EXCLUSAO.tolist(), ['DATA_INVALIDA'])

    def test_nenhuma_exclusao_ainda_produz_csv_com_cabecalho(self):
        base, diag = self.executar(['2024-02-03'])
        self.assertEqual(len(base), 1)
        self.assertTrue(diag.empty)
        self.assertIn('INDICE_ORIGEM', diag.columns)
