import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import json
import os
from google import genai
from google.genai import types

# Page Config
st.set_page_config(
    page_title="Planta Solar & BESS - Dimensionamento com IA",
    page_icon="☀️",
    layout="wide"
)

st.title("☀️ Sistema Híbrido de Dimensionamento Solar + BESS + IA Gemini")
st.markdown("Plataforma integrada de modelagem técnica, financeira e geração de propostas com inteligência artificial.")

# Sidebar Configuration
st.sidebar.header("⚙️ Configurações & Navegação")

# Gemini API Key configuration
api_key_env = os.environ.get("GEMINI_API_KEY", "")
user_api_key = st.sidebar.text_input("Chave API do Gemini (Google AI Studio)", value=api_key_env, type="password", help="Insira sua API Key do Gemini. Se deixada em branco, usará a chave do ambiente se configurada.")

api_key = user_api_key if user_api_key else api_key_env

# Navigation
step = st.sidebar.radio("Etapas do Projeto:", [
    "1. Informações Iniciais",
    "2. Dados da Conta de Energia",
    "3. Análise de Carga e Tarifa",
    "4. Dimensionamento e Finanças",
    "5. Assistente de IA & Documentos"
])

# Initialize session state
if "customer_data" not in st.session_state:
    st.session_state.customer_data = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Helper function to get Gemini Client
def get_gemini_client():
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as e:
        st.error(f"Erro ao inicializar cliente Gemini: {e}")
        return None

# ==========================================
# ETAPA 1: INFORMAÇÕES INICIAIS
# ==========================================
if step == "1. Informações Iniciais":
    st.header("📋 1. Coleta de Informações Iniciais")
    st.info("Preencha as 18 perguntas iniciais para fundamentar a modelagem da usina.")

    with st.form("form_etapa1"):
        c1, c2 = st.columns(2)
        
        with c1:
            nome_cliente = st.text_input("1. Nome do cliente *", value=st.session_state.customer_data.get("nome_cliente", "Empresa Exemplo S.A."))
            numero_uc = st.text_input("2. Número da UC *", value=st.session_state.customer_data.get("numero_uc", "10/9876543-2"))
            area_m2 = st.number_input("3. Área Disponível para planta solar (m²)", min_value=0.0, value=float(st.session_state.customer_data.get("area_m2", 8500.0)))
            custo_diesel = st.number_input("4. O Custo do Diesel (R$ / Litro)", min_value=0.0, value=float(st.session_state.customer_data.get("custo_diesel", 6.20)))
            tarifa_alvo = st.number_input("5. Tarifa Alvo pretendida (Venda) (R$ / kWh)", min_value=0.0, value=float(st.session_state.customer_data.get("tarifa_alvo", 0.65)))
            sla_disponibilidade = st.number_input("6. SLA de Disponibilidade (%)", min_value=0.0, max_value=100.0, value=float(st.session_state.customer_data.get("sla_disponibilidade", 99.8)))
            horizonte_ppa = st.number_input("7. Horizonte de contrato (PPA) (anos)", min_value=1, value=int(st.session_state.customer_data.get("horizonte_ppa", 15)))
            potencia_placa = st.number_input("8. Potência por placa a ser utilizada (W)", min_value=100, value=int(st.session_state.customer_data.get("potencia_placa", 580)))
            capex_mw = st.number_input("9. CAPEX projetado / MW (R$)", min_value=0.0, value=float(st.session_state.customer_data.get("capex_mw", 3500000.0)))

        with c2:
            opex_pct = st.number_input("10. OPEX projetado (% do faturamento mensal)", min_value=0.0, value=float(st.session_state.customer_data.get("opex_pct", 2.5)))
            pct_depreciacao = st.number_input("11. % de depreciação anual", min_value=0.0, value=float(st.session_state.customer_data.get("pct_depreciacao", 10.0)))
            pct_residual = st.number_input("12. % de valor residual ao final do contrato", min_value=0.0, value=float(st.session_state.customer_data.get("pct_residual", 20.0)))
            preco_alvo_venda = st.number_input("13. Qual o nosso preço alvo para venda do kWh (R$)", min_value=0.0, value=float(st.session_state.customer_data.get("preco_alvo_venda", 0.65)))
            custo_financiamento = st.number_input("14. Custo do financiamento (% ano)", min_value=0.0, value=float(st.session_state.customer_data.get("custo_financiamento", 11.5)))
            prazo_financiamento = st.number_input("15. Prazo do financiamento em anos", min_value=1, value=int(st.session_state.customer_data.get("prazo_financiamento", 8)))
            markup_pretendido = st.number_input("16. Markup pretendido (%)", min_value=0.0, value=float(st.session_state.customer_data.get("markup_pretendido", 25.0)))
            
            tem_gas = st.selectbox("17. Existe Gás disponível no local?", ["Sim", "Não"], index=0 if st.session_state.customer_data.get("tem_gas", "Não") == "Sim" else 1)
            preco_gas = 0.0
            if tem_gas == "Sim":
                preco_gas = st.number_input("18. Caso exista, qual o preço do m³ (R$/m³)", min_value=0.0, value=float(st.session_state.customer_data.get("preco_gas", 3.80)))

        fatura_file = st.file_uploader("Upload do arquivo da conta de energia (PDF, JPG, PNG)", type=["pdf", "png", "jpg", "jpeg", "txt", "csv"])

        submitted = st.form_submit_button("💾 Salvar Dados Iniciais")
        if submitted:
            st.session_state.customer_data = {
                "nome_cliente": nome_cliente,
                "numero_uc": numero_uc,
                "area_m2": area_m2,
                "custo_diesel": custo_diesel,
                "tarifa_alvo": tarifa_alvo,
                "sla_disponibilidade": sla_disponibilidade,
                "horizonte_ppa": horizonte_ppa,
                "potencia_placa": potencia_placa,
                "capex_mw": capex_mw,
                "opex_pct": opex_pct,
                "pct_depreciacao": pct_depreciacao,
                "pct_residual": pct_residual,
                "preco_alvo_venda": preco_alvo_venda,
                "custo_financiamento": custo_financiamento,
                "prazo_financiamento": prazo_financiamento,
                "markup_pretendido": markup_pretendido,
                "tem_gas": tem_gas,
                "preco_gas": preco_gas,
                "fatura_nome": fatura_file.name if fatura_file else "Não anexada"
            }
            st.success(f"Dados salvos com sucesso para **{nome_cliente}**!")

# ==========================================
# ETAPA 2: DADOS DA CONTA DE ENERGIA
# ==========================================
elif step == "2. Dados da Conta de Energia":
    st.header("📄 2. Extração e Validação dos Dados da Fatura")
    if "nome_cliente" not in st.session_state.customer_data:
        st.warning("Preencha a Etapa 1 primeiro!")
    else:
        st.subheader(f"Cliente: {st.session_state.customer_data['nome_cliente']} | UC: {st.session_state.customer_data['numero_uc']}")
        
        c1, c2 = st.columns(2)
        with c1:
            classe_consumo = st.selectbox("Classe de Consumo e Grupo", ["Grupo A4 (Média Tensão)", "Grupo A3 (Alta Tensão)", "Grupo B (Baixa Tensão)"])
            tipo_fornecimento = st.selectbox("Tipo de Fornecimento", ["Trifásico", "Bifásico", "Monofásico"])
            demanda_contratada = st.number_input("Demanda Contratada (kW)", value=450.0)
            te_ponta = st.number_input("Tarifa TE Ponta (R$/kWh)", value=0.85)
            te_fora_ponta = st.number_input("Tarifa TE Fora Ponta (R$/kWh)", value=0.45)
            tusd_ponta = st.number_input("Tarifa TUSD Ponta (R$/kWh)", value=1.35)
            tusd_fora_ponta = st.number_input("Tarifa TUSD Fora Ponta (R$/kWh)", value=0.25)

        with c2:
            icms = st.number_input("ICMS (%)", value=18.0)
            pis = st.number_input("PIS (%)", value=1.65)
            cofins = st.number_input("COFINS (%)", value=7.60)
            cosip = st.number_input("COSIP / Iluminação (R$)", value=320.0)
            hsp_local = st.number_input("Irradiação Solar Média (HSP - kWh/m²/dia)", value=5.3)
            endereco_uc = st.text_input("Endereço / Localização da UC", value="Distrito Industrial, Galpão 04 - PE")

        st.markdown("### Histórico de Consumo (Últimos 12 Meses - kWh)")
        meses = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
        df_hist = pd.DataFrame({
            "Mês": meses,
            "Consumo_kWh": [62000, 65000, 61000, 59000, 58000, 56000, 57000, 60000, 63000, 66000, 68000, 64000]
        })
        edited_df = st.data_editor(df_hist, num_rows="fixed", use_container_width=True)

        fig_hist = px.bar(edited_df, x="Mês", y="Consumo_kWh", title="Sazonalidade de Consumo Anual (kWh)", color_discrete_sequence=["#0284c7"])
        st.plotly_chart(fig_hist, use_container_width=True)

        st.session_state.fatura_data = {
            "classe_consumo": classe_consumo,
            "tipo_fornecimento": tipo_fornecimento,
            "demanda_contratada": demanda_contratada,
            "te_ponta": te_ponta,
            "te_fora_ponta": te_fora_ponta,
            "tusd_ponta": tusd_ponta,
            "tusd_fora_ponta": tusd_fora_ponta,
            "tarifa_total_ponta": te_ponta + tusd_ponta,
            "tarifa_total_fora_ponta": te_fora_ponta + tusd_fora_ponta,
            "icms": icms, "pis": pis, "cofins": cofins, "cosip": cosip,
            "hsp_local": hsp_local, "endereco_uc": endereco_uc,
            "historico": edited_df.to_dict(orient="records")
        }

# ==========================================
# ETAPA 3: ANÁLISE DE CARGA E TARIFA
# ==========================================
elif step == "3. Análise de Carga e Tarifa":
    st.header("⚡ 3. Análise Horária da Carga e Faixas Tarifárias")
    if "fatura_data" not in st.session_state:
        st.warning("Complete a Etapa 2 primeiro!")
    else:
        cust = st.session_state.customer_data
        fat = st.session_state.fatura_data

        preco_alvo = cust["preco_alvo_venda"]
        horas = list(range(24))

        # Tarifa cobrada por hora (Ponta das 17h às 20h)
        tarifas_horarias = [fat["tarifa_total_ponta"] if 17 <= h < 20 else fat["tarifa_total_fora_ponta"] for h in horas]
        
        # Simulação da Carga Horária
        consumo_diario_medio = sum([m["Consumo_kWh"] for m in fat["historico"]]) / 365.0
        carga_base = consumo_diario_medio / 24.0
        carga_horaria = [carga_base * (1.3 if 8 <= h <= 17 else (1.7 if 17 <= h < 20 else 0.5)) for h in horas]

        df_perfil = pd.DataFrame({
            "Hora": horas,
            "Tarifa_Concessionaria": tarifas_horarias,
            "Preco_Alvo": [preco_alvo]*24,
            "Carga_kW": carga_horaria
        })

        df_perfil["Acima_do_Alvo"] = df_perfil["Tarifa_Concessionaria"] > df_perfil["Preco_Alvo"]
        df_perfil["Energia_Acima_Alvo_kWh"] = np.where(df_perfil["Acima_do_Alvo"], df_perfil["Carga_kW"], 0.0)

        total_kwh_dia = sum(df_perfil["Carga_kW"])
        total_acima_alvo = sum(df_perfil["Energia_Acima_Alvo_kWh"])
        pico_demanda = max(df_perfil["Carga_kW"])
        carga_continua = total_kwh_dia / 24.0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Consumo Diário", f"{total_kwh_dia:.1f} kWh/dia")
        m2.metric("Carga Contínua Média", f"{carga_continua:.1f} kW")
        m3.metric("Pico de Demanda", f"{pico_demanda:.1f} kW")
        m4.metric("Consumo Acima do Preço Alvo", f"{total_acima_alvo:.1f} kWh/dia")

        fig = go.Figure()
        fig.add_trace(go.Bar(x=df_perfil["Hora"], y=df_perfil["Carga_kW"], name="Carga (kW)", marker_color="#f59e0b"))
        fig.add_trace(go.Scatter(x=df_perfil["Hora"], y=df_perfil["Tarifa_Concessionaria"], name="Tarifa Concessionária (R$/kWh)", yaxis="y2", line=dict(color="#ef4444", width=3)))
        fig.add_trace(go.Scatter(x=df_perfil["Hora"], y=df_perfil["Preco_Alvo"], name="Preço Alvo Venda (R$/kWh)", yaxis="y2", line=dict(color="#10b981", width=3, dash="dash")))

        fig.update_layout(
            title="Curva de Carga Horária vs. Comparativo Tarifário",
            xaxis=dict(title="Hora do Dia"),
            yaxis=dict(title="Carga (kW)"),
            yaxis2=dict(title="Tarifa (R$/kWh)", overlaying="y", side="right"),
            legend=dict(x=0.01, y=0.99)
        )
        st.plotly_chart(fig, use_container_width=True)

        st.session_state.analise_data = {
            "total_kwh_dia": total_kwh_dia,
            "total_acima_alvo": total_acima_alvo,
            "pico_demanda": pico_demanda,
            "carga_continua": carga_continua,
            "df_perfil": df_perfil
        }

# ==========================================
# ETAPA 4: DIMENSIONAMENTO E FINANÇAS
# ==========================================
elif step == "4. Dimensionamento e Finanças":
    st.header("🎯 4. Dimensionamento do Projeto e Análise Financeira")
    if "analise_data" not in st.session_state:
        st.warning("Complete a Etapa 3 primeiro!")
    else:
        cust = st.session_state.customer_data
        fat = st.session_state.fatura_data
        an = st.session_state.analise_data

        # Cálculo do Solar
        potencia_solar_kwp = (an["total_acima_alvo"] / (fat["hsp_local"] * 0.80))
        num_placas = int(np.ceil((potencia_solar_kwp * 1000) / cust["potencia_placa"]))
        area_necessaria = num_placas * 2.5

        # Cálculo BESS
        capacidade_bess_kwh = an["pico_demanda"] * 3.0
        potencia_bess_kw = an["pico_demanda"]

        # Gerador Auxiliar
        gerador_tipo = "Gás Natural" if cust["tem_gas"] == "Sim" else "Diesel"
        potencia_gerador_kw = an["pico_demanda"] if cust["sla_disponibilidade"] > 99.0 else 0.0

        # CAPEX
        capex_solar = (potencia_solar_kwp / 1000.0) * cust["capex_mw"]
        capex_bess = capacidade_bess_kwh * 1800.0
        capex_gerador = potencia_gerador_kw * 1200.0
        capex_total = capex_solar + capex_bess + capex_gerador

        # Financeiro
        receita_anual = (an["total_acima_alvo"] * 365.0) * cust["preco_alvo_venda"]
        opex_anual = receita_anual * (cust["opex_pct"] / 100.0)
        ebitda_anual = receita_anual - opex_anual
        payback = capex_total / ebitda_anual if ebitda_anual > 0 else 99
        tir = (ebitda_anual / capex_total) * 100.0 * 0.85
        lcoe = (capex_total / (cust["horizonte_ppa"] * an["total_acima_alvo"] * 365.0)) + (opex_anual / (an["total_acima_alvo"] * 365.0))

        st.subheader("Arquitetura e CAPEX")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Solar Fotovoltaica", f"{potencia_solar_kwp:.1f} kWp", f"{num_placas} placas ({area_necessaria:.0f}m²)")
        c2.metric("Sistema BESS", f"{capacidade_bess_kwh:.0f} kWh", f"{potencia_bess_kw:.0f} kW")
        c3.metric(f"Gerador Backup ({gerador_tipo})", f"{potencia_gerador_kw:.0f} kW", f"SLA {cust['sla_disponibilidade']}%")
        c4.metric("CAPEX Total", f"R$ {capex_total:,.2f}")

        st.subheader("Indicadores Econômicos")
        f1, f2, f3, f4 = st.columns(4)
        f1.metric("Receita Anual", f"R$ {receita_anual:,.2f}")
        f2.metric("TIR Estimada", f"{tir:.1f}% a.a.")
        f3.metric("Payback", f"{payback:.1f} anos")
        f4.metric("LCOE do kWh", f"R$ {lcoe:.3f}/kWh")

        st.session_state.dim_data = {
            "potencia_solar_kwp": potencia_solar_kwp,
            "num_placas": num_placas,
            "area_necessaria": area_necessaria,
            "capacidade_bess_kwh": capacidade_bess_kwh,
            "potencia_bess_kw": potencia_bess_kw,
            "potencia_gerador_kw": potencia_gerador_kw,
            "gerador_tipo": gerador_tipo,
            "capex_total": capex_total,
            "receita_anual": receita_anual,
            "ebitda_anual": ebitda_anual,
            "payback": payback,
            "tir": tir,
            "lcoe": lcoe
        }

# ==========================================
# ETAPA 5: ASSISTENTE DE IA & DOCUMENTOS
# ==========================================
elif step == "5. Assistente de IA & Documentos":
    st.header("🤖 5. Assistente IA Gemini & Geração de Documentos Executivos")
    
    client = get_gemini_client()
    
    if not client:
        st.warning("⚠️ Insira sua **API Key do Gemini** na barra lateral (Sidebar) para habilitar as funções de IA.")
    elif "dim_data" not in st.session_state:
        st.warning("Por favor, conclua o dimensionamento até a Etapa 4 antes de interagir com a IA.")
    else:
        cust = st.session_state.customer_data
        fat = st.session_state.fatura_data
        an = st.session_state.analise_data
        dim = st.session_state.dim_data

        # Prepara o contexto estruturado em JSON
        contexto_projeto = {
            "Cliente": cust,
            "Fatura_e_Concessionaria": fat,
            "Analise_de_Carga": {
                "total_kwh_dia": an["total_kwh_dia"],
                "total_acima_alvo": an["total_acima_alvo"],
                "pico_demanda_kw": an["pico_demanda"],
                "carga_continua_kw": an["carga_continua"]
            },
            "Dimensionamento_e_Financas": dim
        }

        tab1, tab2 = st.tabs(["📄 Gerar Documentos Oficiais com IA", "💬 Chat Interativo de Engenharia"])

        with tab1:
            st.markdown("### Selecione o documento que deseja gerar com o Gemini 2.5:")
            doc_option = st.selectbox("Documento:", [
                "Proposta Comercial Completa",
                "Apresentação Executiva do Projeto",
                "Plano de Implantação e Cronograma Detalhado",
                "Relatório de Análise Financeira e Proteção de Margem"
            ])

            if st.button("🚀 Gerar Documento com Gemini IA"):
                with st.spinner("O Gemini está processando os dados e redigindo seu documento..."):
                    prompt = f"""
                    Você é um consultor especialista em Engenharia de Energia Solar, BESS e Modelagem de PPA Híbrido.
                    Elabore o seguinte documento: '{doc_option}'.
                    
                    Utilize os seguintes dados do projeto em formato JSON:
                    {json.dumps(contexto_projeto, indent=2, ensure_ascii=False)}
                    
                    Instruções:
                    - Redija um documento técnico-comercial altamente profissional, formal e estruturado em Markdown.
                    - Inclua tabelas de capex/opex/indicadores, justificativas técnicas da topologia BESS + Solar + Gerador ({dim['gerador_tipo']}).
                    - Destaque a economia do cliente, a proteção de margem e o cumprimento do SLA de {cust['sla_disponibilidade']}%.
                    """
                    
                    try:
                        response = client.models.generate_content(
                            model="gemini-2.5-flash",
                            contents=prompt
                        )
                        st.markdown("---")
                        st.markdown(response.text)
                        
                        # Botão para baixar em arquivo texto/markdown
                        st.download_button(
                            label="📥 Baixar Documento em Markdown",
                            data=response.text,
                            file_name=f"{doc_option.replace(' ', '_')}_{cust['nome_cliente']}.md",
                            mime="text/markdown"
                        )
                    except Exception as e:
                        st.error(f"Erro ao comunicar com a API do Gemini: {e}")

        with tab2:
            st.markdown("### Converse com o Gemini sobre este projeto")
            st.info("Você pode fazer perguntas como: 'Qual a economia anual estimada?', 'Como o BESS protege da tarifa de ponta?', 'Quais os riscos financeiros do PPA?'")

            # Exibe histórico do chat
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            user_query = st.chat_input("Digite sua pergunta sobre este dimensionamento...")
            if user_query:
                st.session_state.chat_history.append({"role": "user", "content": user_query})
                with st.chat_message("user"):
                    st.markdown(user_query)

                with st.chat_message("assistant"):
                    with st.spinner("Pensando..."):
                        chat_prompt = f"""
                        Você é o assistente virtual de engenharia fotovoltaica e BESS do projeto para o cliente {cust['nome_cliente']}.
                        Responda à pergunta do usuário considerando os seguintes dados técnicos e financeiros do projeto:
                        {json.dumps(contexto_projeto, indent=2, ensure_ascii=False)}
                        
                        Pergunta do Usuário: {user_query}
                        """
                        try:
                            res = client.models.generate_content(
                                model="gemini-2.5-flash",
                                contents=chat_prompt
                            )
                            answer = res.text
                            st.markdown(answer)
                            st.session_state.chat_history.append({"role": "assistant", "content": answer})
                        except Exception as e:
                            st.error(f"Erro ao consultar Gemini: {e}")
