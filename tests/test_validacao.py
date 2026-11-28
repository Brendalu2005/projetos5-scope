"""A validação deve detectar perdas reais entre as etapas."""
import unittest
from unittest.mock import patch

import pandas as pd

from camada_preventiva.validacao import conferir


class ValidacaoTests(unittest.TestCase):
    def entradas(self):
        base = pd.DataFrame({'ID_LINHA': [1, 2], 'COORD_VALIDA': [True, False],
                             'SITUACAO_TIPO': ['ABERTA', 'FINAL'],
                             'DATA_DEMANDA': pd.to_datetime(['2025-01-01', '2025-02-01'])})
        historico = pd.DataFrame({'ID_LINHA': [1], 'ID_PONTO': [7], 'DISTANCIA_M': [80.]})
        pontos = pd.DataFrame({'ID_PONTO': [7], 'N_DENUNCIAS': [1]})
        lista = pd.DataFrame({'ID_PONTO': [7], 'N_DENUNCIAS': [1], 'SCORE_PRIORIDADE': [65.],
                              'PONTOS_CONFIANCA': [40.], 'PONTOS_TRAJETORIA': [0.],
                              'PONTOS_EXPOSICAO': [25.], 'POSICAO': [1],
                              'JUSTIFICATIVA': ['Contexto histórico'], 'FAIXA_PRIORIDADE': ['MEDIA']})
        mensal = pd.DataFrame({'ID_PONTO': [7], 'N_DENUNCIAS_MES': [1]})
        areas = pd.DataFrame({'OBSERVADO': [1], 'ESPERADO': [1.]})
        return base, historico, pontos, lista, mensal, areas

    def executar(self, entradas):
        with patch('camada_preventiva.validacao.pd.read_parquet', side_effect=entradas[:3]), \
             patch('camada_preventiva.validacao.pd.read_csv', side_effect=entradas[3:]), \
             patch('camada_preventiva.validacao.visualizacao.carregar_pontos',
                   return_value={'pontos': [{'ID_PONTO': 7}]}), \
             patch('camada_preventiva.validacao.visualizacao.carregar_denuncias',
                   return_value={'denuncias': [{'ID_LINHA': 1}]}):
            return conferir()

    def test_base_sem_coordenada_permanece_no_diagnostico(self):
        resultado = self.executar(self.entradas())
        self.assertEqual(resultado['sem_coordenada_valida'], 1)
        self.assertEqual(len(resultado['verificacoes']), 13)

    def test_perda_de_denuncia_no_historico_bloqueia(self):
        entradas = list(self.entradas())
        entradas[1] = entradas[1].iloc[:0]
        with self.assertRaisesRegex(ValueError, 'georreferenciadas preservadas'):
            self.executar(entradas)

    def test_perda_na_serie_mensal_bloqueia(self):
        entradas = self.entradas()
        entradas[4].loc[0, 'N_DENUNCIAS_MES'] = 0
        with self.assertRaisesRegex(ValueError, 'Série mensal'):
            self.executar(entradas)

    def test_score_incompativel_com_componentes_bloqueia(self):
        entradas = self.entradas()
        entradas[3].loc[0, 'SCORE_PRIORIDADE'] = 99
        with self.assertRaisesRegex(ValueError, 'Scores finitos'):
            self.executar(entradas)
