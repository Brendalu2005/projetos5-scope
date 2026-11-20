"""Contrato entre as saídas da sprint 7 e a interface da sprint 8."""
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from camada_preventiva.visualizacao import carregar_denuncias, carregar_pontos


class VisualizacaoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'saidas').mkdir()
        self.lista = pd.DataFrame({
            'ID_PONTO': [2, 1], 'N_DENUNCIAS': [8, 3],
            'SCORE_PRIORIDADE': [100.0, 25.0], 'DISTANCIA_DRENAGEM_M': [2.5, None],
        })
        self.centros = pd.DataFrame({
            'ID_PONTO': [1, 2], 'N_DENUNCIAS': [3, 8], 'BAIRRO': ['A', 'B'],
            'ID_LINHA_REFERENCIA': [11, 22],
            'PRIMEIRA_DATA': ['2023-01-02', '2023-03-04'],
            'ULTIMA_DATA': ['2025-09-10', '2025-08-03'],
        })
        self.salvar()

    def salvar(self):
        self.lista.to_csv(self.root / 'saidas/lista_priorizada.csv', index=False)
        self.centros.to_csv(self.root / 'saidas/pontos_agrupados.csv', index=False)

    def test_preserva_ranking_e_vincula_centro_pelo_id(self):
        data = carregar_pontos(self.root)
        self.assertEqual([p['ID_PONTO'] for p in data['pontos']], [2, 1])
        self.assertEqual(data['pontos'][0]['BAIRRO'], 'B')
        self.assertEqual(data['pontos'][0]['SCORE_PRIORIDADE'], 100)
        self.assertEqual(data['meta']['inicio'], '2023-01-02')
        self.assertEqual(data['meta']['fim'], '2025-09-10')

    def test_ausencias_viram_null_e_serie_indisponivel_nao_vira_zero(self):
        data = carregar_pontos(self.root)
        self.assertIsNone(data['pontos'][1]['DISTANCIA_DRENAGEM_M'])
        self.assertEqual(data['pontos'][1]['SERIE_MENSAL'], [])
        json.dumps(data, allow_nan=False)

    def test_historico_mensal_e_endereco_da_referencia(self):
        processado = self.root / 'dados/processado'
        processado.mkdir(parents=True)
        pd.DataFrame({'ID_LINHA': [22, 11], 'LOGRADOURO': ['Rua B', 'Rua A'],
                      'NUMERO': ['20', '10']}).to_parquet(processado / '156_limpo.parquet')
        pd.DataFrame({'ID_PONTO': [2, 2], 'MES': ['2025-02', '2025-01'],
                      'N_DENUNCIAS_MES': [0, 2]}).to_csv(
            self.root / 'saidas/trajetoria_mensal_por_ponto.csv', index=False)
        p = carregar_pontos(self.root)['pontos'][0]
        self.assertEqual(p['LOGRADOURO'], 'Rua B')
        self.assertEqual([r['N_DENUNCIAS_MES'] for r in p['SERIE_MENSAL']], [2, 0])

    def test_rejeita_ids_de_versoes_diferentes(self):
        self.centros.loc[0, 'ID_PONTO'] = 99
        self.salvar()
        with self.assertRaisesRegex(ValueError, 'versões diferentes'):
            carregar_pontos(self.root)

    def test_rejeita_ids_duplicados(self):
        self.lista.loc[1, 'ID_PONTO'] = 2
        self.salvar()
        with self.assertRaisesRegex(ValueError, 'duplicados'):
            carregar_pontos(self.root)

    def test_rejeita_contagem_divergente(self):
        self.centros.loc[0, 'N_DENUNCIAS'] = 99
        self.salvar()
        with self.assertRaisesRegex(ValueError, 'Contagens divergentes'):
            carregar_pontos(self.root)

    def test_base_ausente_pede_preparacao_sem_inventar_dados(self):
        (self.root / 'saidas/lista_priorizada.csv').unlink()
        with self.assertRaises(FileNotFoundError):
            carregar_pontos(self.root)

    def test_base_vazia_tem_json_valido_sem_datas_inventadas(self):
        self.lista = self.lista.iloc[:0]
        self.centros = self.centros.iloc[:0]
        self.salvar()
        data = carregar_pontos(self.root)
        self.assertEqual(data['pontos'], [])
        self.assertEqual(data['meta']['total'], 0)
        self.assertIsNone(data['meta']['inicio'])
        json.dumps(data, allow_nan=False)

    def salvar_denuncias(self):
        pasta = self.root / 'dados/processado'
        pasta.mkdir(parents=True, exist_ok=True)
        base = pd.DataFrame({
            'ID_LINHA': [11, 12, 13], 'ID_PONTO': [1, 1, 2],
            'LAT': [-8.04, -8.041, None], 'LON': [-34.93, -34.931, -34.9],
            'BAIRRO': ['A'] * 3, 'LOGRADOURO': ['Rua A'] * 3, 'NUMERO': ['10'] * 3,
            'DATA_DEMANDA': pd.to_datetime(['2025-01-01', '2025-01-02', '2025-02-01']),
            'DATA_ULT_SITUACAO': pd.to_datetime(['2025-03-01'] * 3),
            'SITUACAO': ['ATENDIDA'] * 3, 'SITUACAO_TIPO': ['FINAL'] * 3,
            'SERVICO_DESCRICAO': ['Drenagem'] * 3,
        })
        base.to_parquet(pasta / 'denuncias_pontos.parquet')
        return base

    def test_mapa_preserva_coordenada_e_detalhes_de_cada_denuncia(self):
        self.salvar_denuncias()
        data = carregar_denuncias(self.root)
        self.assertEqual(len(data['denuncias']), 2)
        self.assertEqual([r['ID_PONTO'] for r in data['denuncias']], [1, 1])
        self.assertAlmostEqual(data['denuncias'][1]['LAT'], -8.041)
        self.assertNotEqual(data['denuncias'][0]['LAT'], data['denuncias'][1]['LAT'])
        self.assertEqual(data['denuncias'][0]['DATA_DEMANDA'][:10], '2025-01-01')
        self.assertEqual(data['denuncias'][0]['SITUACAO'], 'ATENDIDA')
        json.dumps(data, allow_nan=False)

    def test_mapa_rejeita_duplicacao_de_registro(self):
        base = self.salvar_denuncias()
        base.loc[1, 'ID_LINHA'] = 11
        base.to_parquet(self.root / 'dados/processado/denuncias_pontos.parquet')
        with self.assertRaisesRegex(ValueError, 'duplicados'):
            carregar_denuncias(self.root)


if __name__ == '__main__':
    unittest.main()
