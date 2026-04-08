# %%

import pandas as pd
import streamlit as st
import numpy as np
import time as t
import requests as rq
import datetime


# mudar as configurações da guia de navegação do navegador
st.set_page_config(page_title='Projeto01', page_icon=':fish_cake:')

# %%
@st.cache_data(ttl = '1day')
def get_selic (): 
    url = "https://www.bcb.gov.br/api/servico/sitebcb/historicotaxasjuros"
    resp = rq.get(url)
    df_api = pd.DataFrame(resp.json()["conteudo"])
    df_api['DataInicioVigencia'] = pd.to_datetime(df_api['DataInicioVigencia']).dt.date
    df_api['DataFimVigencia'] = pd.to_datetime(df_api['DataFimVigencia']).dt.date
    df_api['DataFimVigencia'] = df_api['DataFimVigencia'].fillna(datetime.datetime.today().date())

    return df_api

get_selic()

# %%

# Criando funçlão para calcular média entre período seja ela absoluta e relativa
def calculo(df:pd.DataFrame):
    df_data = df.groupby(by='Data')[['Valor']].sum()
    df_data['lag_1'] = df_data['Valor'].shift(1)

    # Absoluto
    df_data['Diferencia Mensal abs'] = df_data['Valor'] - df_data['lag_1']
    df_data['Media 6m diferencia mensal abs'] = df_data['Diferencia Mensal abs'].rolling(6).mean()
    df_data['Media Anual diferencia mensal abs'] = df_data['Diferencia Mensal abs'].rolling(12).mean()
    df_data['Media 2 anos diferencia mensal abs'] = df_data['Diferencia Mensal abs'].rolling(24).mean()
    df_data['Evolução 6m abs'] = df_data['Valor'].rolling(6).apply(lambda x: x.iloc[-1] / x.iloc[0])
    df_data['Evolução 6m abs'] = df_data['Valor'].rolling(12).apply(lambda x: x.iloc[-1] / x.iloc[0])
    df_data['Evolução 6m abs'] = df_data['Valor'].rolling(24).apply(lambda x: x.iloc[-1] / x.iloc[0])

    # Relativo
    df_data['Diferencia Mensal Relativo'] = df_data['Valor'] / df_data['lag_1'] - 1
    df_data['Evolução 6m Relativa'] = df_data['Valor'].rolling(6).apply(lambda x: x.iloc[-1] / x.iloc[0])
    df_data['Evolução 12m Relativa'] = df_data['Valor'].rolling(12).apply(lambda x: x.iloc[-1] / x.iloc[0])
    df_data['Evolução 24m Relativa'] = df_data['Valor'].rolling(24).apply(lambda x: x.iloc[-1] / x.iloc[0])
    # Deletando a coluna drop
    df_data = df_data.drop('lag_1', axis=1)

    return df_data

def main_metas():
    
    col1, col2 = st.columns(2)
    
    salario_bruto = col1._number_input("Salário Bruto", min_value=0., format= "%.2f")
    salario_liquido = col2.number_input("Salário Liquido", min_value=0., format= "%.2f")
    custos_fixos = col2.number_input("Custos Fixos", min_value=0., format= "%.2f")


    data_inicio_meta = col1.date_input('Inicio da Meta', max_value=df_stats.index.max())
    data_filtrada = df_stats.index[df_stats.index <= data_inicio_meta][-1]
    valor_inicio = df_stats.loc[data_filtrada]['Valor']
    default_selic = get_selic()
    filter_selic_date = (default_selic['DataInicioVigencia'] < data_inicio_meta) & (default_selic['DataFimVigencia'] > data_inicio_meta)
    selic_default = default_selic[filter_selic_date]['MetaSelic'].iloc[0]
    selic = st.number_input('Selic',min_value=0., value= selic_default, format='%.2f')
    selic_ano = selic / 100
    selic_mes = (selic_ano + 1) ** (1/12) - 1

    rendimento_ano = valor_inicio * selic_ano
    rendimento_mes = valor_inicio * selic_mes
    col1.markdown(f"**Valor no inicio da meta**: R$ {valor_inicio}")
    
    col1_b, col2_b = st.columns(2)

    salario_mensal = salario_liquido - custos_fixos + valor_inicio * selic_mes
    salario_anual = 12*(salario_liquido - custos_fixos) + valor_inicio * selic_ano

    with col1_b.container(border=True):
        st.markdown(f'''**Potencial Arrecadação Mensal**: R$ {salario_mensal:.2f}''',
                    help= f"{salario_liquido} - {custos_fixos}+{rendimento_mes}")

    with col2_b.container(border=True):
        st.markdown(f'**Potencial Arrecadação Anual**: R$ {salario_anual:.2f} + {rendimento_ano:.2f}',
                    help= f"12 * ({salario_liquido:.2f}) + (-{custos_fixos:.2f}) + {rendimento_ano}")

    

    with st.container(border=True):
        col1_b1, col2_b1 = st.columns(2)
        with col1_b1:
            meta_estipulada = st.number_input("Meta Estipulada", min_value=-9999999., format="%.2f", value=salario_anual)

        with col2_b1:
            patrimonio_final = meta_estipulada + valor_inicio
            st.markdown(f"Patrimonio Estimado por meta: \n\n {patrimonio_final}") 

    return data_inicio_meta, valor_inicio, meta_estipulada, patrimonio_final

# Titulo (h1)
st.markdown("""
# Boas Vindas!
          
# Nosso App Financeiro

""")

# Widget de Upload de dados (campo para o usuário anexar uma planilha em csv)
file_upload = st.file_uploader(label="Faça upload dos dados aqui", type=['csv'])

# valida se foi o upload
if file_upload:
    # Lendo os arquivos
    df = pd.read_csv(file_upload, sep=',')

    # String to Data
    df['Data'] = pd.to_datetime(df['Data'], format='%d/%m/%Y').dt.date

    # widget 1 para exandir data frame
    exp1 = st.expander("Dados Brutos")

    # exibir o dataframe no streamlit
    coluna_valor = {'Valor': st.column_config.NumberColumn('Valor', format='R$ %f')}
    exp1.dataframe(df, hide_index=True, column_config=coluna_valor)

    # Pivot para agrupar os valores totais da instituição por período e armazenando em uma variavel
    df_instituicao = df.pivot_table(index='Data', columns='Instituição', values='Valor')  

    # widget 2 para expandir o data frame instituição
    exp2 = st.expander("Instituições")

    # Adicionar abas para separa o dataframe e os gráficos dentro de um expander
    tab_01, tab_02, tab_03, tab_04, tab_05 = exp2.tabs(['Dados','Histórico','Distribuição','Distribuição V2','Valores Agrupado por Data'])

    # exibir o dataframe no streamlit aba #1
    with tab_01:
        st.dataframe(df_instituicao)

    # exibir um gráfico de linha no streamlit aba #2
    with tab_02:
        st.line_chart(df_instituicao)

    # exibir um gráfico de barra do ultimo valor do dataframe aba #3
    with tab_03:
        # Filtro de periodo
        datas = st.date_input('Data para Distribuição',
                        min_value=df_instituicao.index.min(),
                        max_value=df_instituicao.index.max())
        # condição para quando não tiver dados no período filtrado trazer um alerta de sem informação
        if datas not in df_instituicao.index:
                st.warning('Sem informação')
        else:
        # exibir o ultimo valor do dataframe
            st.bar_chart(df_instituicao.loc[datas])
    # nova aba com uma v2 do tab_03
    with tab_04:
        # Filtro de combo box
        date = st.selectbox('Filtro Data', options=df_instituicao.index)
        # Gráfico de barra com base no filtro
        st.bar_chart(df_instituicao.loc[date])

    with tab_05:
        df_stats = calculo(df)
        st.dataframe(df_stats)

    exp3 = st.expander("Estatistica Gerais")
    df_stats = calculo(df)

    columns_config = {
    'Diferencia Mensal abs':st.column_config.NumberColumn('Diferencia Mensal abs', format = 'R$ %.2f'),
    'Media 6m diferencia mensal abs':st.column_config.NumberColumn('Media 6m diferencia mensal abs', format = 'R$ %.2f'),
    'Media Anual diferencia mensal abs':st.column_config.NumberColumn('Media Anual diferencia mensal abs', format = 'R$ %.2f'),
    'Media 2 anos diferencia mensal abs':st.column_config.NumberColumn('Media 2 anos diferencia mensal abs', format = 'R$ %.2f'),
    'Evolução 6m abs':st.column_config.NumberColumn('Evolução 6m abs', format = 'R$ %.2f'),
    'Evolução 12m abs':st.column_config.NumberColumn('Evolução 12m abs', format = 'R$ %.2f'),
    'Evolução 24m abs':st.column_config.NumberColumn('Evolução 24m abs', format = 'R$ %.2f'),
    'Diferencia Mensal Relativo':st.column_config.NumberColumn('Diferencia Mensal Relativo', format = 'percent'),
    'Evolução 6m Relativa':st.column_config.NumberColumn('Evolução 6m Relativa', format = 'percent'),
    'Evolução 12m Relativa':st.column_config.NumberColumn('Evolução 12m Relativa', format = 'percent'),
    'Evolução 24m Relativa':st.column_config.NumberColumn('Evolução 24m Relativa', format = 'percent')
    }
    tab_06, tab_07,tab_08 = exp3.tabs(tabs=["Dados","Historico de Evolução","Crescimento Relativo"])

    with tab_06:
        st.dataframe(df_stats, column_config=columns_config)

    with tab_07:
        abs_col = [
            "Diferencia Mensal abs",
            "Media 6m diferencia mensal abs",
            "Media Anual diferencia mensal abs",
            "Media 2 anos diferencia mensal abs"
        ]
        st.line_chart(df_stats[abs_col])

    with tab_08:
        rel_cols = [
            'Diferencia Mensal Relativo',
            'Evolução 6m Relativa',
            'Evolução 12m Relativa',
            'Evolução 24m Relativa'
        ]
        st.line_chart(df_stats[rel_cols])

    with st.expander("Metas"):
        tab_09, tab_10, tab_11 = st.tabs(tabs=["Configuração", "Dados", "Gráficos"])
        with tab_09:
            data_inicio_meta, valor_inicio, meta_estipulada, patrimonio_final = main_metas()
        
        

        with tab_10:
            meses = pd.DataFrame({
            "Data Referência":[(data_inicio_meta + pd.DateOffset(months=i)) for i in range(1,13)],
            "Meta Mensal": [valor_inicio + round(meta_estipulada/12,2) * i for i in range(1,13)],
            "Atingimento Esperado": [valor_inicio + round(meta_estipulada/12,2) * i / meta_estipulada for i in range(1,13)]
            })
            meses["Data Referência"] = meses["Data Referência"].dt.strftime("%Y-%m")
            df_patrimonio = df_stats.reset_index()[['Data','Valor']]
            df_patrimonio['Data Referência'] = pd.to_datetime(df_patrimonio['Data']).dt.strftime('%Y-%m')
            meses = meses.merge(df_patrimonio, how='left', on='Data Referência')
            st.dataframe(df_patrimonio)
          
        with tab_11:
            meses = meses[['Data Referência', 'Meta Mensal', 'Valor', ]]
            meses['Atingimento (%)'] = meses['Valor'] / meses['Meta Mensal']
            meses['Atingimento Ano'] = meses['Valor'] / patrimonio_final
            meses['Atingimento Esperado'] = meses['Meta Mensal'] / patrimonio_final
            meses = meses.set_index('Data Referência')

            columns_config_meses = {
                "Meta Mensal": st.column_config.NumberColumn("Meta Mensal", format='R$ %.2f'),
                "Valor": st.column_config.NumberColumn("Valor Atingido", format='R$ %.2f'),
                "Atingimento (%)": st.column_config.NumberColumn("Atingimento (%)", format='percent'),
                "Atingimento Ano": st.column_config.NumberColumn("Atingimento Ano", format='percent'),
                "Atingimento Esperado": st.column_config.NumberColumn("Atingimento Esperado", format='percent')
            }
            st.dataframe(meses, column_config=columns_config_meses)
            st.line_chart(meses[['Atingimento Ano','Atingimento Esperado']])
# %%
