# Comparador de Similaridade Textual

Sistema em Streamlit para comparar dois textos, calcular similaridade, exibir termos em comum, destacar trechos coincidentes e salvar histórico em CSV.

## Como executar

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Funcionalidades

- Entrada manual de dois textos
- Upload de dois arquivos `.txt`
- Normalização textual
- Índice de similaridade por Jaccard
- Métrica complementar por Overlap e SequenceMatcher
- Destaque visual de termos em comum
- Histórico das comparações em CSV

## Estrutura

- `app.py`: interface web
- `text_similarity.py`: regras de negócio e comparação textual
- `historico_comparacoes.csv`: histórico gerado automaticamente na primeira comparação
