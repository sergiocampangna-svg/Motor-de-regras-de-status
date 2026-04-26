import json
from copy import deepcopy

import streamlit as st


st.set_page_config(
    page_title="Simulador da Máquina de Status Fin-x",
    page_icon="⚙️",
    layout="wide",
)


STATUS = [
    "Incompleta",
    "Nova Solicitação",
    "Nova Solicitação Particular",
    "Aguardando orçamento",
    "Aguardando aprovação de orçamento",
    "Orçamento aprovado",
    "Revisão cirúrgica",
    "Análise pré-cotação",
    "Aguardando cotação",
    "Análise pós-cotação",
    "Análise pré-autorização",
    "Aguardando confirmação",
    "Cirurgia confirmada",
]

ACTIONS = [
    "Enviar solicitação",
    "Agendar cirurgia",
    "Revisar cirurgia",
    "Avançar",
    "Avançar pré-cotação",
    "Avançar pós-cotação",
    "Rejeitar cotação",
    "Aprovar orçamento",
    "Rejeitar orçamento",
    "Avançar pré-autorização",
    "Autorizar cirurgia",
    "Cancelar cirurgia",
]

RULES = [
    {
        "id": 1,
        "nome": "Nova solicitação particular para orçamento",
        "hospital": "Hospital Alvorada Moema",
        "statusOrigem": "Nova Solicitação Particular",
        "acaoExecutada": "Avançar",
        "prioridade": 10,
        "condicoes": [
            {"campo": "operadora", "rotulo": "Operadora", "valor": "Particular"},
            {"campo": "cirurgiaParticular", "rotulo": "Cirurgia particular", "valor": "Sim"},
        ],
        "statusDestino": "Aguardando orçamento",
        "acoesRetornadas": [
            "Mudar status da solicitação para Aguardando orçamento",
            "Criar pendência de aprovação de orçamento",
            "Enviar mensagem para equipe comercial",
        ],
    },
    {
        "id": 2,
        "nome": "Urgência para pré-autorização",
        "hospital": "Hospital Alvorada Moema",
        "statusOrigem": "Revisão cirúrgica",
        "acaoExecutada": "Avançar",
        "prioridade": 10,
        "condicoes": [{"campo": "caraterCirurgia", "rotulo": "Caráter da cirurgia", "valor": "Urgência"}],
        "statusDestino": "Análise pré-autorização",
        "acoesRetornadas": [
            "Mudar status da solicitação para Análise pré-autorização",
            "Enviar mensagem para equipe de autorização",
        ],
    },
    {
        "id": 3,
        "nome": "Eletiva com OPME para pré-cotação",
        "hospital": "Hospital Alvorada Moema",
        "statusOrigem": "Revisão cirúrgica",
        "acaoExecutada": "Avançar",
        "prioridade": 20,
        "condicoes": [
            {"campo": "caraterCirurgia", "rotulo": "Caráter da cirurgia", "valor": "Eletiva"},
            {"campo": "temOPME", "rotulo": "Tem OPME", "valor": "Sim"},
        ],
        "statusDestino": "Análise pré-cotação",
        "acoesRetornadas": [
            "Mudar status da solicitação para Análise pré-cotação",
            "Criar pendência administrativa para cotação de OPME",
            "Enviar mensagem de confirmação de reserva",
        ],
    },
    {
        "id": 4,
        "nome": "Eletiva sem OPME para pré-autorização",
        "hospital": "Hospital Alvorada Moema",
        "statusOrigem": "Revisão cirúrgica",
        "acaoExecutada": "Avançar",
        "prioridade": 30,
        "condicoes": [
            {"campo": "caraterCirurgia", "rotulo": "Caráter da cirurgia", "valor": "Eletiva"},
            {"campo": "temOPME", "rotulo": "Tem OPME", "valor": "Não"},
        ],
        "statusDestino": "Análise pré-autorização",
        "acoesRetornadas": [
            "Mudar status da solicitação para Análise pré-autorização",
            "Enviar mensagem para equipe de autorização",
        ],
    },
    {
        "id": 5,
        "nome": "Autorizada com sala confirmada para cirurgia confirmada",
        "hospital": "Hospital Alvorada Moema",
        "statusOrigem": "Aguardando confirmação",
        "acaoExecutada": "Agendar cirurgia",
        "prioridade": 10,
        "condicoes": [
            {"campo": "statusAutorizacao", "rotulo": "Status da autorização", "valor": "Autorizada"},
            {"campo": "statusReservaSala", "rotulo": "Status da reserva de sala", "valor": "Data confirmada"},
        ],
        "statusDestino": "Cirurgia confirmada",
        "acoesRetornadas": [
            "Mudar status da solicitação para Cirurgia confirmada",
            "Enviar mensagem de confirmação para médico",
            "Enviar mensagem de confirmação para paciente",
        ],
    },
]


def build_scenario(values):
    return {
        "hospital": values["hospital"],
        "statusAtual": values["status_atual"],
        "acaoExecutada": values["acao_executada"],
        "solicitacaoCirurgica": {
            "caraterCirurgia": values["carater"],
            "operadora": values["operadora"],
            "cirurgiaParticular": values["particular"],
            "temOPME": values["opme"],
            "precisaBancoSangue": values["banco_sangue"],
            "faturamentoOPME": values["faturamento_opme"],
            "cirurgiaPacote": values["pacote"],
            "valorOPME": values["valor_opme"],
            "statusAutorizacao": values["status_autorizacao"],
            "statusReservaSala": values["status_reserva"],
        },
    }


def evaluate_conditions(rule, scenario):
    failed = []
    data = scenario["solicitacaoCirurgica"]
    for condition in rule["condicoes"]:
        received = data.get(condition["campo"])
        expected = condition["valor"]
        if received != expected:
            failed.append(f"{condition['rotulo']} recebido = {received}, esperado = {expected}")
    return len(failed) == 0, "; ".join(failed) if failed else "Todas as condições foram atendidas"


def simulate(scenario):
    candidates = [
        rule
        for rule in RULES
        if rule["hospital"] == scenario["hospital"]
        and rule["statusOrigem"] == scenario["statusAtual"]
        and rule["acaoExecutada"] == scenario["acaoExecutada"]
    ]
    candidates.sort(key=lambda item: item["prioridade"])

    applied = None
    applied_index = -1
    trace = []
    for index, rule in enumerate(candidates):
        passed, reason = evaluate_conditions(rule, scenario)
        trace.append(
            {
                "Prioridade": rule["prioridade"],
                "Regra": rule["nome"],
                "Resultado": "Aplicada" if passed else "Descartada",
                "Motivo": reason,
            }
        )
        if passed:
            applied = rule
            applied_index = index
            break

    if applied:
        for rule in candidates[applied_index + 1 :]:
            trace.append(
                {
                    "Prioridade": rule["prioridade"],
                    "Regra": rule["nome"],
                    "Resultado": "Não avaliada",
                    "Motivo": "Regra anterior aplicada com prioridade maior",
                }
            )
        return {
            "resultado": "REGRA_APLICADA",
            "regraAplicada": applied["nome"],
            "statusDestino": applied["statusDestino"],
            "acoesRetornadas": applied["acoesRetornadas"],
            "resumo": f"A regra '{applied['nome']}' foi aplicada porque todas as condições foram atendidas.",
            "rastreabilidade": trace,
            "entrada": scenario,
        }

    return {
        "resultado": "SEM_REGRA_APLICAVEL",
        "regraAplicada": "Nenhuma",
        "statusDestino": "Sem alteração",
        "acoesRetornadas": [],
        "resumo": "Nenhuma regra ativa foi encontrada para o cenário informado.",
        "rastreabilidade": trace,
        "entrada": scenario,
    }


def show_simulator():
    st.title("Simulador da Máquina de Status Fin-x")
    st.caption("Simule como a máquina de status avalia regras de transição da jornada cirúrgica sem alterar solicitações reais.")
    st.badge("Ambiente: Simulação")
    st.badge("Versão das regras: v1.0 MVP")

    form_col, result_col = st.columns([0.95, 1.35], gap="large")
    with form_col:
        st.subheader("Cenário de entrada")
        with st.form("simulation_form"):
            values = {
                "hospital": st.selectbox("Hospital", ["Hospital Alvorada Moema", "Hospital São Lucas"]),
                "status_atual": st.selectbox("Status atual", STATUS, index=6),
                "acao_executada": st.selectbox("Ação executada", ACTIONS, index=3),
                "carater": st.selectbox("Caráter da cirurgia", ["Eletiva", "Urgência"]),
                "operadora": st.selectbox("Operadora", ["Particular", "Amil", "Bradesco", "SulAmérica", "Unimed", "Hapvida"], index=2),
                "particular": st.selectbox("Cirurgia particular", ["Sim", "Não"], index=1),
                "opme": st.selectbox("Tem OPME", ["Sim", "Não"]),
                "banco_sangue": st.selectbox("Precisa de banco de sangue", ["Sim", "Não"], index=1),
                "faturamento_opme": st.selectbox("Faturamento de OPME", ["Hospital", "Operadora", "Não se aplica"], index=1),
                "pacote": st.selectbox("Cirurgia é pacote", ["Sim", "Não"], index=1),
                "valor_opme": st.number_input("Valor do OPME", min_value=0.0, value=25000.0, step=1000.0),
                "status_autorizacao": st.selectbox("Status da autorização", ["Não iniciada", "Autorizada", "Autorizada parcialmente", "Negada"], index=1),
                "status_reserva": st.selectbox("Status da reserva de sala", ["Não solicitada", "Data solicitada", "Data confirmada", "Nova data solicitada"], index=2),
            }
            submitted = st.form_submit_button("Simular", type="primary")

    scenario = build_scenario(values)
    output = simulate(scenario) if submitted else None

    with result_col:
        st.subheader("Resultado da simulação")
        if not output:
            st.info("Preencha o cenário e clique em Simular.")
            return

        ok = output["resultado"] == "REGRA_APLICADA"
        metric_1, metric_2 = st.columns(2)
        metric_1.metric("Regra aplicada", output["regraAplicada"])
        metric_2.metric("Status de destino", output["statusDestino"])
        if ok:
            st.success(output["resumo"])
        else:
            st.error(output["resumo"])

        st.markdown("**Ações retornadas**")
        if output["acoesRetornadas"]:
            for action in output["acoesRetornadas"]:
                st.write(f"- {action}")
        else:
            st.write("- Nenhuma ação retornada")

        st.markdown("**Rastreabilidade da decisão**")
        st.dataframe(output["rastreabilidade"], use_container_width=True, hide_index=True)

        with st.expander("JSON de entrada e saída", expanded=False):
            left, right = st.columns(2)
            left.code(json.dumps(scenario, ensure_ascii=False, indent=2), language="json")
            right.code(json.dumps(output, ensure_ascii=False, indent=2), language="json")


def show_conceptual_model():
    st.title("Modelo Conceitual — Regras BPM Fin-x")
    st.caption("Estrutura de dados para cadastro e execução de regras de transição de status da jornada cirúrgica.")
    for badge in ["BPM", "Máquina de Status", "Multi-hospital", "Versionamento", "Regras configuráveis"]:
        st.badge(badge)

    st.subheader("Conceito da regra")
    c1, c2, c3 = st.columns(3)
    c1.markdown("**QUANDO**\n- Hospital = X\n- Processo = Jornada Cirúrgica\n- Status atual = Revisão cirúrgica\n- Ação executada = Avançar")
    c2.markdown("**SE**\n- Caráter da cirurgia = Eletiva\n- Tem OPME = Sim")
    c3.markdown("**ENTÃO**\n- Mudar status para Análise pré-cotação\n- Criar pendência administrativa\n- Enviar mensagem")

    st.subheader("Entidade central")
    st.info("A entidade central é a Regra de Transição. Ela conecta hospital, versão do processo, status de origem, ação executada, condições e ações resultantes.")

    st.subheader("Relacionamentos")
    st.table(
        [
            ["Hospital", "1:N", "Versão do Processo"],
            ["Processo BPM", "1:N", "Versão do Processo"],
            ["Versão do Processo", "1:N", "Regra de Transição"],
            ["Regra de Transição", "1:N", "Grupo de Condições"],
            ["Grupo de Condições", "1:N", "Condição"],
            ["Regra de Transição", "1:N", "Ação Resultante"],
            ["Campo Condicional", "1:N", "Condição"],
        ]
    )


def show_rules_catalog():
    st.title("Cadastro de regras de transição")
    st.caption("Visão técnica resumida das regras mockadas do MVP.")
    st.dataframe(deepcopy(RULES), use_container_width=True, hide_index=True)


def main():
    page = st.sidebar.radio(
        "Navegação",
        ["Simulador", "Cadastro de regras", "Modelo conceitual"],
    )
    if page == "Simulador":
        show_simulator()
    elif page == "Cadastro de regras":
        show_rules_catalog()
    else:
        show_conceptual_model()


if __name__ == "__main__":
    main()
