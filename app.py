from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import json
import uuid
import sys
from datetime import datetime


HOST = "127.0.0.1"
PORT = 8000


HOSPITALS = [
    {"id": "hospital-alvorada-moema", "nome": "Hospital Alvorada Moema"},
    {"id": "hospital-sao-lucas", "nome": "Hospital Sao Lucas"},
]

STATUS_SOLICITACAO = [
    "INCOMPLETA",
    "NOVA_SOLICITACAO",
    "NOVA_SOLICITACAO_PARTICULAR",
    "AGUARDANDO_ORCAMENTO",
    "AGUARDANDO_APROVACAO_ORCAMENTO",
    "ORCAMENTO_APROVADO",
    "REVISAO_CIRURGICA",
    "ANALISE_PRE_COTACAO",
    "AGUARDANDO_COTACAO",
    "ANALISE_POS_COTACAO",
    "ANALISE_PRE_AUTORIZACAO",
    "AGUARDANDO_CONFIRMACAO",
    "CIRURGIA_CONFIRMADA",
]

ACOES_EXECUTADAS = [
    "ENVIAR_SOLICITACAO",
    "AGENDAR_CIRURGIA",
    "REVISAR_CIRURGIA",
    "AVANCAR",
    "AVANCAR_PRE_COTACAO",
    "AVANCAR_POS_COTACAO",
    "REJEITAR_COTACAO",
    "APROVAR_ORCAMENTO",
    "REJEITAR_ORCAMENTO",
    "AVANCAR_PRE_AUTORIZACAO",
    "AUTORIZAR_CIRURGIA",
    "CANCELAR_CIRURGIA",
]

CONDITION_FIELDS = [
    {"campo": "caraterCirurgia", "rotulo": "Carater da cirurgia", "tipo": "lista"},
    {"campo": "operadora", "rotulo": "Operadora", "tipo": "lista"},
    {"campo": "cirurgiaParticular", "rotulo": "Cirurgia particular", "tipo": "booleano"},
    {"campo": "temOPME", "rotulo": "Tem OPME", "tipo": "booleano"},
    {"campo": "precisaBancoSangue", "rotulo": "Precisa banco de sangue", "tipo": "booleano"},
    {"campo": "faturamentoOPME", "rotulo": "Faturamento OPME", "tipo": "lista"},
    {"campo": "cirurgiaPacote", "rotulo": "Cirurgia e pacote", "tipo": "booleano"},
    {"campo": "valorOPME", "rotulo": "Valor OPME", "tipo": "numero"},
    {"campo": "statusAutorizacao", "rotulo": "Status autorizacao", "tipo": "status"},
    {"campo": "statusReservaSala", "rotulo": "Status reserva sala", "tipo": "status"},
    {"campo": "cotacaoRecebida", "rotulo": "Cotacao recebida", "tipo": "booleano"},
    {"campo": "cotacaoAprovada", "rotulo": "Cotacao aprovada", "tipo": "booleano"},
]

OPERATORS = [
    "IGUAL",
    "DIFERENTE",
    "CONTEM",
    "ESTA_EM_LISTA",
    "MAIOR_QUE",
    "MENOR_QUE",
    "MAIOR_OU_IGUAL",
    "MENOR_OU_IGUAL",
]


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def new_rule(name, priority, status_from, action, conditions, resulting_actions):
    return {
        "id": str(uuid.uuid4()),
        "hospitalId": "hospital-alvorada-moema",
        "nome": name,
        "descricao": "",
        "ativa": True,
        "prioridade": priority,
        "processoPadrao": True,
        "statusOrigem": status_from,
        "acaoExecutada": action,
        "versao": 1,
        "condicoes": conditions,
        "acoesRetornadas": resulting_actions,
        "criadoEm": now_iso(),
        "atualizadoEm": now_iso(),
    }


RULES = [
    new_rule(
        "Solicitacao particular segue para orcamento",
        1,
        "NOVA_SOLICITACAO_PARTICULAR",
        "AVANCAR",
        [{"campo": "operadora", "operador": "IGUAL", "valor": "PARTICULAR"}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "AGUARDANDO_ORCAMENTO", "registrarHistorico": True},
            },
            {
                "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
                "parametros": {
                    "tipoPendencia": "ORCAMENTO",
                    "responsavel": "FARMACIA",
                    "descricao": "Criar pendencia para farmacia",
                    "prioridade": "MEDIA",
                },
            },
            {
                "tipo": "ENVIAR_MENSAGEM",
                "parametros": {
                    "destinatario": "EQUIPE_AGENDAMENTO",
                    "canal": "NOTIFICACAO_INTERNA",
                    "template": "CONFIRMACAO_RESERVA",
                },
            },
        ],
    ),
    new_rule(
        "Cirurgia urgente segue para pre-autorizacao",
        1,
        "REVISAO_CIRURGICA",
        "AVANCAR",
        [{"campo": "caraterCirurgia", "operador": "IGUAL", "valor": "URGENTE"}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "ANALISE_PRE_AUTORIZACAO", "registrarHistorico": True},
            }
        ],
    ),
    new_rule(
        "Cirurgia eletiva com OPME",
        2,
        "REVISAO_CIRURGICA",
        "AVANCAR",
        [
            {"campo": "caraterCirurgia", "operador": "IGUAL", "valor": "ELETIVA"},
            {"campo": "temOPME", "operador": "IGUAL", "valor": True},
        ],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "ANALISE_PRE_COTACAO", "registrarHistorico": True},
            },
            {
                "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
                "parametros": {
                    "tipoPendencia": "COTACAO",
                    "responsavel": "EQUIPE_COTACAO",
                    "descricao": "Realizar cotacao de OPME",
                    "prioridade": "MEDIA",
                },
            },
            {
                "tipo": "ENVIAR_MENSAGEM",
                "parametros": {
                    "destinatario": "EQUIPE_AGENDAMENTO",
                    "canal": "NOTIFICACAO_INTERNA",
                    "template": "AVISO_PRE_COTACAO_OPME",
                },
            },
        ],
    ),
    new_rule(
        "Cirurgia eletiva sem OPME",
        3,
        "REVISAO_CIRURGICA",
        "AVANCAR",
        [
            {"campo": "caraterCirurgia", "operador": "IGUAL", "valor": "ELETIVA"},
            {"campo": "temOPME", "operador": "IGUAL", "valor": False},
        ],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "ANALISE_PRE_AUTORIZACAO", "registrarHistorico": True},
            }
        ],
    ),
    new_rule(
        "OPME segue para aguardando cotacao",
        1,
        "ANALISE_PRE_COTACAO",
        "AVANCAR_PRE_COTACAO",
        [{"campo": "temOPME", "operador": "IGUAL", "valor": True}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "AGUARDANDO_COTACAO", "registrarHistorico": True},
            },
            {
                "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
                "parametros": {
                    "tipoPendencia": "COTACAO",
                    "responsavel": "EQUIPE_COTACAO",
                    "descricao": "Solicitar cotacao de OPME",
                    "prioridade": "ALTA",
                },
            },
        ],
    ),
    new_rule(
        "Cotacao recebida segue para pos-cotacao",
        1,
        "AGUARDANDO_COTACAO",
        "AVANCAR_POS_COTACAO",
        [{"campo": "cotacaoRecebida", "operador": "IGUAL", "valor": True}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "ANALISE_POS_COTACAO", "registrarHistorico": True},
            }
        ],
    ),
    new_rule(
        "Cotacao aprovada segue para pre-autorizacao",
        1,
        "ANALISE_POS_COTACAO",
        "AVANCAR_PRE_AUTORIZACAO",
        [{"campo": "cotacaoAprovada", "operador": "IGUAL", "valor": True}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "ANALISE_PRE_AUTORIZACAO", "registrarHistorico": True},
            }
        ],
    ),
    new_rule(
        "Autorizacao aprovada segue para confirmacao",
        1,
        "ANALISE_PRE_AUTORIZACAO",
        "AUTORIZAR_CIRURGIA",
        [{"campo": "statusAutorizacao", "operador": "IGUAL", "valor": "AUTORIZADA"}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "AGUARDANDO_CONFIRMACAO", "registrarHistorico": True},
            }
        ],
    ),
    new_rule(
        "Reserva confirmada conclui agendamento",
        1,
        "AGUARDANDO_CONFIRMACAO",
        "AGENDAR_CIRURGIA",
        [{"campo": "statusReservaSala", "operador": "IGUAL", "valor": "DATA_CONFIRMADA"}],
        [
            {
                "tipo": "MUDAR_STATUS_SOLICITACAO",
                "parametros": {"novoStatus": "CIRURGIA_CONFIRMADA", "registrarHistorico": True},
            },
            {
                "tipo": "ENVIAR_MENSAGEM",
                "parametros": {
                    "destinatario": "MEDICO",
                    "canal": "WHATSAPP",
                    "template": "CIRURGIA_CONFIRMADA",
                },
            },
        ],
    ),
]

EXECUTIONS = []


def coerce_value(value):
    if value == "true":
        return True
    if value == "false":
        return False
    if value == "":
        return None
    return value


def compare_values(received, operator, expected):
    if operator == "IGUAL":
        return received == expected
    if operator == "DIFERENTE":
        return received != expected
    if operator == "CONTEM":
        return received is not None and str(expected).lower() in str(received).lower()
    if operator == "ESTA_EM_LISTA":
        expected_list = expected if isinstance(expected, list) else [item.strip() for item in str(expected).split(",")]
        return received in expected_list

    try:
        received_number = float(received)
        expected_number = float(expected)
    except (TypeError, ValueError):
        return False

    if operator == "MAIOR_QUE":
        return received_number > expected_number
    if operator == "MENOR_QUE":
        return received_number < expected_number
    if operator == "MAIOR_OU_IGUAL":
        return received_number >= expected_number
    if operator == "MENOR_OU_IGUAL":
        return received_number <= expected_number
    return False


def evaluate_condition(condition, request_data):
    field = condition["campo"]
    received = request_data.get(field)
    expected = condition.get("valor")
    operator = condition["operador"]
    matched = compare_values(received, operator, expected)
    return {
        "campo": field,
        "operador": operator,
        "valorEsperado": expected,
        "valorRecebido": received,
        "atendida": matched,
        "motivo": "Condicao atendida" if matched else "Valor recebido nao atende a condicao",
    }


def status_machine(machine_input):
    current_status = machine_input.get("statusAtual")
    executed_action = machine_input.get("acaoExecutada")
    request_data = machine_input.get("solicitacaoCirurgica", {})
    rules = machine_input.get("regras", [])
    applicable_rules = [
        rule for rule in rules
        if rule["ativa"]
        and rule["statusOrigem"] == current_status
        and rule["acaoExecutada"] == executed_action
    ]
    applicable_rules.sort(key=lambda item: item["prioridade"])

    trace = []
    selected_rule = None

    for rule in applicable_rules:
        condition_results = [evaluate_condition(condition, request_data) for condition in rule["condicoes"]]
        matches = all(item["atendida"] for item in condition_results)
        trace.append({
            "regraId": rule["id"],
            "nome": rule["nome"],
            "prioridade": rule["prioridade"],
            "aplicavel": matches,
            "motivo": "Todas as condicoes foram atendidas" if matches else "Uma ou mais condicoes nao foram atendidas",
            "condicoes": condition_results,
        })
        if matches:
            selected_rule = rule
            break

    if not selected_rule:
        output = {
            "resultado": "SEM_REGRA_APLICAVEL",
            "mensagem": "Nenhuma regra ativa foi encontrada para o hospital, status atual e acao informados.",
            "acoesRetornadas": [],
            "rastreabilidade": {"regrasAvaliadas": trace},
        }
    else:
        output = {
            "resultado": "REGRA_APLICADA",
            "statusAtual": current_status,
            "acaoExecutada": executed_action,
            "regraAplicada": {
                "id": selected_rule["id"],
                "nome": selected_rule["nome"],
                "versao": selected_rule["versao"],
                "prioridade": selected_rule["prioridade"],
            },
            "acoesRetornadas": selected_rule["acoesRetornadas"],
            "rastreabilidade": {"regrasAvaliadas": trace},
        }

    return output


def orchestrate_status_process(payload):
    hospital_id = payload.get("hospitalId")
    current_status = payload.get("statusAtual")
    executed_action = payload.get("acaoExecutada")
    request_data = payload.get("dadosSolicitacao", {})
    simulation = bool(payload.get("modoSimulacao", False))

    trace = []
    trace.append({
        "etapa": "ACAO_EXECUTADA",
        "descricao": "O usuario ou sistema executou uma acao no processo cirurgico.",
        "dados": {"statusAtual": current_status, "acaoExecutada": executed_action},
    })

    hospital_rules = [
        rule for rule in RULES
        if rule["hospitalId"] == hospital_id and rule["ativa"]
    ]
    trace.append({
        "etapa": "CONSULTAR_REGRAS_DO_HOSPITAL",
        "descricao": "O orquestrador consultou as regras ativas configuradas para o hospital.",
        "dados": {"hospitalId": hospital_id, "quantidadeRegras": len(hospital_rules)},
    })

    trace.append({
        "etapa": "CONSULTAR_SOLICITACAO_CIRURGICA",
        "descricao": "O orquestrador montou o JSON da solicitacao cirurgica usado na decisao.",
        "dados": request_data,
    })

    machine_input = {
        "statusAtual": current_status,
        "acaoExecutada": executed_action,
        "regras": hospital_rules,
        "solicitacaoCirurgica": request_data,
    }
    trace.append({
        "etapa": "CHAMAR_MAQUINA_STATUS",
        "descricao": "O orquestrador chamou a maquina passando somente status, acao, regras e solicitacao.",
        "dados": {
            "statusAtual": current_status,
            "acaoExecutada": executed_action,
            "quantidadeRegrasEnviadas": len(hospital_rules),
        },
    })

    machine_output = status_machine(machine_input)

    trace.append({
        "etapa": "RECEBER_RETORNO_MAQUINA",
        "descricao": "A maquina retornou as acoes que devem ser realizadas, sem executar nenhuma delas.",
        "dados": {
            "resultado": machine_output.get("resultado"),
            "quantidadeAcoes": len(machine_output.get("acoesRetornadas", [])),
            "regraAplicada": machine_output.get("regraAplicada", {}).get("nome"),
        },
    })
    trace.append({
        "etapa": "EXECUTAR_ACOES_PELO_ORQUESTRADOR",
        "descricao": "Em producao, o orquestrador chamaria os componentes responsaveis por executar cada acao retornada. Na simulacao, nada e executado.",
        "dados": {"modoSimulacao": simulation, "acoes": machine_output.get("acoesRetornadas", [])},
    })

    output = {
        **machine_output,
        "hospitalId": hospital_id,
        "orquestrador": {
            "modoSimulacao": simulation,
            "responsabilidade": "Consultar regras, consultar solicitacao, chamar maquina e acionar executores.",
        },
        "chamadaMaquinaStatus": machine_input,
        "retornoMaquinaStatus": machine_output,
        "traceExecucao": trace,
    }

    execution = {
        "id": str(uuid.uuid4()),
        "entrada": payload,
        "saida": output,
        "chamadaMaquinaStatus": machine_input,
        "modoSimulacao": simulation,
        "executadoEm": now_iso(),
    }
    EXECUTIONS.insert(0, execution)
    return output


def json_response(handler, status, data):
    body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def html_response(handler, body):
    encoded = body.encode("utf-8")
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(encoded)))
    handler.end_headers()
    handler.wfile.write(encoded)


def read_json(handler):
    size = int(handler.headers.get("Content-Length", "0"))
    if size == 0:
        return {}
    return json.loads(handler.rfile.read(size).decode("utf-8"))


class AppHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            html_response(self, HTML)
            return
        if path == "/api/config":
            json_response(self, 200, {
                "hospitais": HOSPITALS,
                "statusSolicitacao": STATUS_SOLICITACAO,
                "acoesExecutadas": ACOES_EXECUTADAS,
                "camposCondicao": CONDITION_FIELDS,
                "operadores": OPERATORS,
            })
            return
        if path == "/api/rules":
            json_response(self, 200, RULES)
            return
        if path == "/api/executions":
            json_response(self, 200, EXECUTIONS[:20])
            return
        json_response(self, 404, {"erro": "Rota nao encontrada"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            payload = read_json(self)
        except json.JSONDecodeError:
            json_response(self, 400, {"erro": "JSON invalido"})
            return

        if path == "/api/rules":
            rule = {
                "id": str(uuid.uuid4()),
                "hospitalId": payload["hospitalId"],
                "nome": payload["nome"],
                "descricao": payload.get("descricao", ""),
                "ativa": bool(payload.get("ativa", True)),
                "prioridade": int(payload["prioridade"]),
                "processoPadrao": bool(payload.get("processoPadrao", False)),
                "statusOrigem": payload["statusOrigem"],
                "acaoExecutada": payload["acaoExecutada"],
                "versao": 1,
                "condicoes": payload.get("condicoes", []),
                "acoesRetornadas": payload.get("acoesRetornadas", []),
                "criadoEm": now_iso(),
                "atualizadoEm": now_iso(),
            }
            RULES.insert(0, rule)
            json_response(self, 201, rule)
            return

        if path == "/api/status-machine/simulate":
            payload["modoSimulacao"] = True
            json_response(self, 200, orchestrate_status_process(payload))
            return

        json_response(self, 404, {"erro": "Rota nao encontrada"})

    def do_PUT(self):
        path = urlparse(self.path).path
        try:
            payload = read_json(self)
        except json.JSONDecodeError:
            json_response(self, 400, {"erro": "JSON invalido"})
            return

        if path.startswith("/api/rules/"):
            rule_id = path.split("/")[-1]
            for index, current_rule in enumerate(RULES):
                if current_rule["id"] == rule_id:
                    updated_rule = {
                        **current_rule,
                        "hospitalId": payload["hospitalId"],
                        "nome": payload["nome"],
                        "descricao": payload.get("descricao", ""),
                        "ativa": bool(payload.get("ativa", True)),
                        "prioridade": int(payload["prioridade"]),
                        "processoPadrao": bool(payload.get("processoPadrao", current_rule.get("processoPadrao", False))),
                        "statusOrigem": payload["statusOrigem"],
                        "acaoExecutada": payload["acaoExecutada"],
                        "versao": int(current_rule.get("versao", 1)) + 1,
                        "condicoes": payload.get("condicoes", []),
                        "acoesRetornadas": payload.get("acoesRetornadas", []),
                        "atualizadoEm": now_iso(),
                    }
                    RULES[index] = updated_rule
                    json_response(self, 200, updated_rule)
                    return
            json_response(self, 404, {"erro": "Regra nao encontrada"})
            return

        json_response(self, 404, {"erro": "Rota nao encontrada"})


HTML = r"""
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fin-x | MVP Maquina de Status</title>
  <style>
    :root {
      --bg: #f6f7f9;
      --surface: #ffffff;
      --surface-2: #eef3f8;
      --line: #d8dee6;
      --text: #1b2430;
      --muted: #5b6776;
      --brand: #0b6b71;
      --brand-dark: #084d52;
      --accent: #b2472f;
      --ok: #1b7f4d;
      --warn: #a16207;
      --shadow: 0 12px 30px rgba(17, 24, 39, 0.08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: Arial, Helvetica, sans-serif;
      font-size: 14px;
    }
    header {
      background: var(--surface);
      border-bottom: 1px solid var(--line);
      padding: 14px 22px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      position: sticky;
      top: 0;
      z-index: 2;
    }
    .brand {
      display: flex;
      flex-direction: column;
      gap: 2px;
    }
    .brand strong { font-size: 18px; }
    .brand span { color: var(--muted); font-size: 12px; }
    nav {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    nav button, .primary, .secondary {
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--text);
      padding: 9px 12px;
      border-radius: 6px;
      cursor: pointer;
      font-weight: 700;
    }
    nav button.active, .primary {
      background: var(--brand);
      border-color: var(--brand);
      color: white;
    }
    main {
      width: min(1380px, calc(100vw - 32px));
      margin: 18px auto 40px;
    }
    .view { display: none; }
    .view.active { display: block; }
    .grid {
      display: grid;
      grid-template-columns: 390px 1fr;
      gap: 16px;
      align-items: start;
    }
    .grid-wide {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      align-items: start;
    }
    .panel {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    .panel-header {
      padding: 14px 16px;
      border-bottom: 1px solid var(--line);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
    }
    .panel-header h2, .panel-header h3 {
      margin: 0;
      font-size: 16px;
    }
    .panel-body { padding: 16px; }
    label {
      display: block;
      color: var(--muted);
      font-weight: 700;
      font-size: 12px;
      margin-bottom: 6px;
    }
    input, select, textarea {
      width: 100%;
      border: 1px solid var(--line);
      background: #fff;
      color: var(--text);
      border-radius: 6px;
      padding: 9px 10px;
      font: inherit;
      min-height: 38px;
    }
    textarea { min-height: 74px; resize: vertical; }
    .form-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-bottom: 12px;
    }
    .form-row.single { grid-template-columns: 1fr; }
    .rules-workspace {
      background: #fff;
      border: 1px solid #e5e9ef;
      border-radius: 8px;
      box-shadow: 0 10px 28px rgba(22, 34, 51, 0.06);
      padding: 22px;
      min-height: 650px;
    }
    .rules-topline {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 24px;
      margin-bottom: 20px;
    }
    .section-eyebrow {
      display: block;
      color: #64748b;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0;
      margin-bottom: 6px;
      text-transform: uppercase;
    }
    .rules-title {
      color: #111827;
      font-size: 22px;
      font-weight: 700;
      margin: 0 0 6px;
    }
    .rules-subtitle {
      color: #64748b;
      margin: 0 0 22px;
      max-width: 820px;
      line-height: 1.4;
    }
    .hospital-inline {
      display: grid;
      grid-template-columns: 58px 210px;
      gap: 6px;
      align-items: end;
      max-width: 330px;
    }
    .hospital-inline label,
    .filterbar label {
      color: #000;
      font-size: 14px;
      font-weight: 400;
      margin: 0;
    }
    .hospital-inline select {
      border: 0;
      border-bottom: 1px solid #111;
      border-radius: 0;
      min-height: 28px;
      padding: 2px 0;
      color: #000;
    }
    .new-rule-button {
      background: #075f69;
      color: #fff;
      border: 0;
      border-radius: 6px;
      min-width: 136px;
      height: 41px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 6px 14px rgba(7, 95, 105, 0.18);
    }
    .new-rule-button:hover,
    .edit-rule-button:hover {
      background: #064f58;
    }
    .filterbar {
      display: grid;
      grid-template-columns: minmax(220px, 280px) minmax(280px, 1fr) minmax(180px, 220px) minmax(170px, 210px);
      gap: 12px;
      align-items: end;
      background: #f8fafc;
      border: 1px solid #e5e9ef;
      border-radius: 8px;
      padding: 14px;
      margin-bottom: 14px;
    }
    .filter-field label {
      color: #475569;
      display: block;
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 6px;
    }
    .filterbar input,
    .filterbar select,
    .filter-field input,
    .filter-field select {
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      min-height: 38px;
      padding: 8px 10px;
      font-size: 13px;
      background: #fff;
    }
    .filterbar input:focus,
    .filterbar select:focus {
      border-color: #0b6b71;
      outline: 2px solid rgba(11, 107, 113, 0.12);
    }
    .rule-summary {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin: 0 0 12px;
    }
    .summary-pill {
      border: 1px solid #d7dee8;
      background: #fff;
      color: #334155;
      border-radius: 6px;
      padding: 7px 10px;
      font-size: 12px;
      font-weight: 700;
    }
    .version-strip {
      display: grid;
      grid-template-columns: repeat(5, minmax(140px, 1fr));
      gap: 10px;
      background: #f8fafc;
      border: 1px solid #e5e9ef;
      border-radius: 8px;
      padding: 12px;
      margin-bottom: 12px;
    }
    .version-field span {
      display: block;
      color: #64748b;
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 4px;
    }
    .version-field strong {
      color: #111827;
      font-size: 13px;
    }
    .governance-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }
    .governance-actions button {
      border: 1px solid #cbd5e1;
      background: #fff;
      color: #334155;
      border-radius: 6px;
      padding: 8px 10px;
      cursor: pointer;
      font-weight: 700;
    }
    .governance-actions button.primary-action {
      background: #075f69;
      border-color: #075f69;
      color: #fff;
    }
    .journey-shell {
      display: grid;
      grid-template-columns: minmax(0, 1.4fr) minmax(360px, 0.8fr);
      gap: 14px;
      align-items: stretch;
      margin-bottom: 16px;
    }
    .journey-canvas,
    .rule-side-panel,
    .governance-panel {
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
    }
    .canvas-header,
    .side-header,
    .governance-header {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
      padding: 12px 14px;
      background: #f8fafc;
      border-bottom: 1px solid #e2e8f0;
    }
    .canvas-header h3,
    .side-header h3,
    .governance-header h3 {
      margin: 0;
      font-size: 14px;
    }
    .canvas-body {
      padding: 16px;
      display: grid;
      gap: 12px;
      background: linear-gradient(#fff, #fff), radial-gradient(#e5e7eb 1px, transparent 1px);
      background-size: auto, 18px 18px;
    }
    .canvas-status-group {
      display: grid;
      grid-template-columns: 210px 1fr;
      gap: 12px;
      align-items: start;
    }
    .status-node {
      border: 1px solid #cbd5e1;
      background: #fff;
      border-radius: 8px;
      padding: 10px;
      font-weight: 700;
      color: #1f2937;
      box-shadow: 0 4px 10px rgba(15, 23, 42, 0.04);
    }
    .rule-branches {
      display: grid;
      gap: 8px;
    }
    .rule-branch {
      border: 1px solid #dbe4ee;
      border-left: 4px solid #0b6b71;
      background: #fff;
      border-radius: 8px;
      padding: 10px;
      cursor: pointer;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .rule-branch:hover,
    .rule-branch.selected {
      border-color: #0b6b71;
      box-shadow: 0 8px 18px rgba(11, 107, 113, 0.12);
    }
    .branch-title {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 6px;
      font-weight: 700;
    }
    .branch-route {
      color: #475569;
      font-size: 12px;
    }
    .side-body,
    .governance-body {
      padding: 14px;
    }
    .detail-row {
      margin-bottom: 12px;
    }
    .detail-row span {
      display: block;
      color: #64748b;
      font-size: 12px;
      font-weight: 700;
      margin-bottom: 4px;
    }
    .detail-row strong,
    .detail-row div {
      color: #1f2937;
      line-height: 1.45;
    }
    .side-actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 12px;
    }
    .timeline {
      display: grid;
      gap: 10px;
    }
    .timeline-item {
      border-left: 3px solid #cbd5e1;
      padding-left: 10px;
    }
    .timeline-item strong {
      display: block;
      font-size: 13px;
    }
    .timeline-item span {
      color: #64748b;
      font-size: 12px;
    }
    .board-scroll {
      overflow-x: auto;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
    }
    .transition-board {
      width: 100%;
      min-width: 1080px;
      border: 0;
      border-collapse: collapse;
      background: #fff;
      color: #1f2937;
    }
    .transition-board th {
      background: #f8fafc;
      color: #475569;
      font-size: 12px;
      font-weight: 700;
      padding: 11px 14px;
      border-bottom: 1px solid #e2e8f0;
      text-align: left;
      position: sticky;
      top: 0;
      z-index: 1;
    }
    .transition-board td {
      border-bottom: 1px solid #edf2f7;
      padding: 14px;
      vertical-align: top;
      font-size: 13px;
    }
    .transition-board tr.group-start td {
      border-top: 2px solid #dbe4ee;
    }
    .transition-board .status-cell {
      width: 230px;
      font-weight: 700;
      color: #1b2430;
      background: #f8fafc;
    }
    .transition-board .action-link {
      background: #eef7f8;
      border: 1px solid #b8dadd;
      border-radius: 999px;
      color: #075f69;
      padding: 4px 8px;
      font-weight: 700;
      display: inline-block;
      min-width: 0;
    }
    .transition-board .underlined {
      border: 0;
      min-width: 0;
      display: inline-block;
    }
    .transition-board .meta-cell {
      width: 98px;
      white-space: nowrap;
    }
    .condition-line,
    .result-line {
      display: block;
      line-height: 1.55;
      white-space: normal;
      margin-bottom: 4px;
    }
    .condition-line {
      color: #334155;
    }
    .result-line {
      color: #1f2937;
    }
    .edit-rule-button {
      background: #fff;
      color: #075f69;
      border: 1px solid #b8dadd;
      border-radius: 6px;
      padding: 6px 10px;
      min-width: 64px;
      font-weight: 700;
      cursor: pointer;
    }
    .edit-rule-button:hover {
      color: #fff;
    }
    .priority-badge,
    .status-badge {
      display: inline-block;
      border: 1px solid #d6dee8;
      border-radius: 999px;
      padding: 4px 8px;
      margin: 0 0 5px;
      font-size: 12px;
      background: #fff;
      color: #475569;
    }
    .status-badge.active {
      border-color: #8bc7a7;
      background: #eefbf4;
      color: #17663d;
    }
    .modal-backdrop {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.38);
      z-index: 20;
      align-items: flex-start;
      justify-content: center;
      padding: 36px 16px;
      overflow: auto;
    }
    .modal-backdrop.open { display: flex; }
    .modal-panel {
      width: min(760px, 100%);
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
    }
    .modal-actions {
      display: flex;
      justify-content: flex-end;
      gap: 10px;
      margin-top: 12px;
    }
    .rule-table {
      width: 100%;
      border-collapse: collapse;
    }
    th, td {
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
    }
    th {
      background: var(--surface-2);
      font-size: 12px;
      color: var(--muted);
    }
    .tag {
      display: inline-block;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 3px 8px;
      margin: 0 4px 4px 0;
      background: #fff;
      font-size: 12px;
    }
    .tag.ok { color: var(--ok); border-color: #9bd3b7; background: #eefbf4; }
    .tag.warn { color: var(--warn); border-color: #f1d69b; background: #fff8e8; }
    .condition-row, .action-row {
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px;
      margin-bottom: 10px;
      background: #fbfcfd;
    }
    .muted { color: var(--muted); }
    pre {
      margin: 0;
      background: #17212f;
      color: #d7e2ef;
      border-radius: 8px;
      padding: 14px;
      overflow: auto;
      min-height: 160px;
      max-height: 520px;
      font-size: 12px;
      line-height: 1.45;
    }
    .flow {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 10px;
    }
    .step {
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 8px;
      padding: 12px;
      min-height: 112px;
    }
    .step strong {
      display: block;
      color: var(--brand-dark);
      margin-bottom: 8px;
    }
    .result-summary {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 10px;
      margin-bottom: 16px;
    }
    .metric {
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
    }
    .metric span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 5px;
    }
    .metric strong { font-size: 14px; }
    .simulator-hero {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: flex-start;
      margin-bottom: 16px;
    }
    .simulator-hero h1 {
      margin: 0 0 6px;
      font-size: 22px;
      color: #111827;
    }
    .simulator-hero p {
      margin: 0;
      color: #64748b;
      max-width: 760px;
      line-height: 1.45;
    }
    .badge-row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }
    .info-badge {
      border: 1px solid #cbd5e1;
      background: #fff;
      color: #334155;
      border-radius: 999px;
      padding: 6px 10px;
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
    }
    .simulator-grid {
      display: grid;
      grid-template-columns: minmax(360px, 0.9fr) minmax(0, 1.4fr);
      gap: 16px;
      align-items: start;
    }
    .form-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    .form-grid .full {
      grid-column: 1 / -1;
    }
    .button-row {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      margin-top: 14px;
    }
    .decision-card {
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #fff;
      padding: 14px;
      min-height: 104px;
    }
    .decision-card.applied {
      border-color: #8bc7a7;
      background: #f1fbf6;
    }
    .decision-card.no-rule {
      border-color: #f3b8b8;
      background: #fff5f5;
    }
    .decision-card h3 {
      margin: 0 0 8px;
      font-size: 13px;
      color: #64748b;
    }
    .decision-card strong {
      color: #111827;
      font-size: 15px;
    }
    .actions-list {
      margin: 0;
      padding-left: 18px;
      color: #1f2937;
      line-height: 1.5;
    }
    .trace-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    .trace-table th {
      background: #f8fafc;
      color: #475569;
      font-size: 12px;
      padding: 10px;
      border-bottom: 1px solid #e2e8f0;
    }
    .trace-table td {
      padding: 10px;
      border-bottom: 1px solid #edf2f7;
      vertical-align: top;
    }
    .trace-status {
      display: inline-block;
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 12px;
      font-weight: 700;
    }
    .trace-status.applied { background: #dcfce7; color: #166534; }
    .trace-status.discarded { background: #fef3c7; color: #92400e; }
    .trace-status.skipped { background: #f1f5f9; color: #475569; }
    details.json-details {
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #fff;
      overflow: hidden;
    }
    details.json-details summary {
      cursor: pointer;
      padding: 12px 14px;
      font-weight: 700;
      background: #f8fafc;
      border-bottom: 1px solid #e2e8f0;
    }
    .json-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      padding: 14px;
    }
    .model-hero {
      background: #fff;
      border: 1px solid #e5e9ef;
      border-radius: 8px;
      box-shadow: 0 10px 28px rgba(22, 34, 51, 0.06);
      padding: 22px;
      margin-bottom: 16px;
    }
    .model-hero h1 {
      margin: 0 0 8px;
      font-size: 24px;
      color: #111827;
    }
    .model-hero p {
      margin: 0 0 14px;
      color: #64748b;
      max-width: 860px;
      line-height: 1.45;
    }
    .concept-rule {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
    }
    .concept-column {
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #fff;
      padding: 14px;
    }
    .concept-column h3 {
      margin: 0 0 10px;
      font-size: 13px;
      color: #075f69;
    }
    .concept-column ul {
      margin: 0;
      padding-left: 18px;
      line-height: 1.6;
    }
    .entity-flow {
      display: grid;
      grid-template-columns: repeat(7, minmax(130px, 1fr));
      gap: 10px;
      align-items: stretch;
    }
    .entity-node {
      border: 1px solid #dbe4ee;
      border-radius: 8px;
      background: #f8fafc;
      padding: 12px;
      min-height: 104px;
      position: relative;
    }
    .entity-node:not(:last-child)::after {
      content: ">";
      position: absolute;
      right: -9px;
      top: 40%;
      color: #94a3b8;
      font-weight: 700;
    }
    .entity-node strong {
      display: block;
      margin-bottom: 6px;
      color: #111827;
    }
    .entity-node span {
      color: #64748b;
      font-size: 12px;
      line-height: 1.4;
    }
    .entity-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(180px, 1fr));
      gap: 12px;
    }
    .entity-card {
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      background: #fff;
      padding: 12px;
    }
    .entity-card h3 {
      margin: 0 0 8px;
      font-size: 14px;
      color: #111827;
    }
    .field-list {
      margin: 0;
      padding-left: 18px;
      color: #475569;
      line-height: 1.55;
      font-size: 13px;
    }
    .relationship-table {
      width: 100%;
      border-collapse: collapse;
    }
    .relationship-table th,
    .relationship-table td {
      border-bottom: 1px solid #e2e8f0;
      padding: 10px;
      text-align: left;
    }
    .relationship-table th {
      background: #f8fafc;
      color: #475569;
      font-size: 12px;
    }
    .implementation-grid {
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 12px;
    }
    @media (max-width: 980px) {
      header { align-items: flex-start; flex-direction: column; }
      .grid, .grid-wide, .flow, .result-summary, .simulator-grid, .json-grid, .concept-rule, .entity-flow, .entity-grid, .implementation-grid { grid-template-columns: 1fr; }
      .simulator-hero { flex-direction: column; }
      .form-grid { grid-template-columns: 1fr; }
      .entity-node::after { display: none; }
      .filterbar { grid-template-columns: 1fr; gap: 10px; }
      .rules-topline { flex-direction: column; }
      .version-strip, .journey-shell, .canvas-status-group { grid-template-columns: 1fr; }
      .transition-board th, .transition-board td { padding: 10px; }
      main { width: calc(100vw - 20px); }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <strong>Fin-x | Motor de regras de status</strong>
      <span>MVP tecnico para cadastro, simulacao e entendimento da maquina</span>
    </div>
    <nav>
      <button class="active" data-view="rulesView">Cadastro de regras</button>
      <button data-view="simulationView">Simulacao do processo</button>
      <button data-view="machineView">Como a maquina funciona</button>
      <button data-view="conceptModelView">Modelo conceitual</button>
    </nav>
  </header>

  <main>
    <section id="rulesView" class="view active">
      <div class="rules-workspace">
        <div class="rules-topline">
          <div>
            <span class="section-eyebrow">Configuracao do processo</span>
            <h1 class="rules-title">Regras de transicao</h1>
            <p class="rules-subtitle">Gerencie as regras que determinam a evolucao da jornada cirurgica por hospital, considerando status, acao executada, condicoes e acoes retornadas pela maquina.</p>
          </div>
          <button class="new-rule-button" id="openRuleModal" type="button">Nova Regra</button>
        </div>

        <div class="filterbar">
          <div class="filter-field filter-field-wide">
            <label>Hospital</label>
            <select id="rulesHospitalFilter" data-options="hospitais"></select>
          </div>
          <div class="filter-field filter-field-wide">
            <label>Buscar regras</label>
            <input id="rulesSearch" placeholder="Status, acao, condicao ou resultado">
          </div>
          <div class="filter-field">
            <label>Status</label>
            <select id="rulesStatusFilter">
              <option value="">Todos status</option>
            </select>
          </div>
          <div class="filter-field">
            <label>Acao</label>
            <select id="rulesActionFilter">
              <option value="">Todas acoes</option>
            </select>
          </div>
        </div>

        <div class="version-strip">
          <div class="version-field"><span>Hospital</span><strong id="versionHospital">Hospital Alvorada Moema</strong></div>
          <div class="version-field"><span>Processo</span><strong>Jornada Cirurgica</strong></div>
          <div class="version-field"><span>Versao</span><strong>v12 Draft</strong></div>
          <div class="version-field"><span>Situacao</span><strong>Rascunho</strong></div>
          <div class="version-field"><span>Ultima publicacao</span><strong>25/04/2026 18:30</strong></div>
        </div>
        <div class="governance-actions">
          <button type="button">Importar padrao</button>
          <button type="button">Criar nova versao</button>
          <button type="button">Validar</button>
          <button type="button">Comparar versoes</button>
          <button type="button">Reverter publicacao</button>
          <button type="button" class="primary-action">Publicar</button>
        </div>
        <div class="rule-summary" id="rulesSummary"></div>

        <div class="journey-shell">
          <div class="journey-canvas">
            <div class="canvas-header">
              <h3>Canvas do processo</h3>
              <span class="muted">Clique em uma transicao para ver os detalhes</span>
            </div>
            <div class="canvas-body" id="journeyCanvas"></div>
          </div>
          <aside class="rule-side-panel">
            <div class="side-header">
              <h3>Painel da regra</h3>
              <span class="status-badge active">Draft</span>
            </div>
            <div class="side-body" id="ruleDetailPanel">
              <span class="muted">Selecione uma transicao no canvas ou na tabela.</span>
            </div>
          </aside>
        </div>

        <div class="governance-panel" style="margin-bottom:16px">
          <div class="governance-header">
            <h3>Governanca e publicacao</h3>
            <span class="muted">Rascunho -> Validada -> Publicada -> Arquivada</span>
          </div>
          <div class="governance-body">
            <div class="grid-wide">
              <div>
                <div class="detail-row"><span>Validacoes antes da publicacao</span><div id="validationSummary"></div></div>
                <div class="detail-row"><span>Publicar com data de inicio</span><div>Inicio sugerido: 26/04/2026 00:00. A publicacao ativa a versao v12 e arquiva a versao anterior.</div></div>
                <div class="detail-row"><span>Comparacao com versao anterior</span><div>Exibe regras adicionadas, alteradas, inativadas e mudancas de prioridade.</div></div>
              </div>
              <div>
                <div class="detail-row"><span>Historico de alteracoes</span></div>
                <div class="timeline">
                  <div class="timeline-item"><strong>v12 - Rascunho</strong><span>Alterado por Produto/Processos hoje. Ajuste nas regras de OPME.</span></div>
                  <div class="timeline-item"><strong>v11 - Publicada</strong><span>Publicada em 25/04/2026. Versao atualmente vigente.</span></div>
                  <div class="timeline-item"><strong>v10 - Arquivada</strong><span>Disponivel para auditoria e comparacao.</span></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="board-scroll">
          <table class="transition-board">
            <thead>
              <tr>
                <th>Status origem</th>
                <th>Acao</th>
                <th>Condicoes</th>
                <th>Acoes retornadas</th>
                <th>Prioridade</th>
                <th></th>
              </tr>
            </thead>
            <tbody id="rulesTable"></tbody>
          </table>
        </div>
        <div class="muted" id="rulesCount" style="margin-top:10px"></div>
      </div>

      <div class="modal-backdrop" id="ruleModal">
        <div class="modal-panel">
          <div class="panel-header">
            <h2 id="ruleModalTitle">Nova regra</h2>
            <button class="secondary" type="button" id="closeRuleModal">Fechar</button>
          </div>
          <div class="panel-body">
            <form id="ruleForm">
              <input type="hidden" name="ruleId">
              <div class="form-row single">
                <div>
                  <label>Hospital</label>
                  <select name="hospitalId" data-options="hospitais"></select>
                </div>
              </div>
              <div class="form-row single">
                <div>
                  <label>Nome da regra</label>
                  <input name="nome" required value="Nova regra demonstrativa">
                </div>
              </div>
              <div class="form-row">
                <div>
                  <label>Status de origem</label>
                  <select name="statusOrigem" data-options="status"></select>
                </div>
                <div>
                  <label>Acao executada</label>
                  <select name="acaoExecutada" data-options="acoes"></select>
                </div>
              </div>
              <div class="form-row">
                <div>
                  <label>Prioridade</label>
                  <input name="prioridade" type="number" min="1" value="5">
                </div>
                <div>
                  <label>Situacao</label>
                  <select name="ativa">
                    <option value="true">Ativa</option>
                    <option value="false">Inativa</option>
                  </select>
                </div>
              </div>
              <div class="form-row single">
                <div>
                  <label>Descricao</label>
                  <textarea name="descricao">Regra criada no MVP para demonstracao.</textarea>
                </div>
              </div>
              <h3>Condicoes</h3>
              <div id="conditionBuilder"></div>
              <button type="button" class="secondary" id="addCondition">Adicionar condicao</button>
              <h3>Acoes retornadas</h3>
              <div id="actionBuilder"></div>
              <button type="button" class="secondary" id="addAction">Adicionar acao</button>
              <div class="modal-actions">
                <button class="secondary" type="button" id="cancelRuleModal">Cancelar</button>
                <button class="primary" type="submit">Salvar regra</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </section>

    <section id="simulationView" class="view">
      <div class="simulator-hero">
        <div>
          <h1>Simulador da Máquina de Status Fin-x</h1>
          <p>Simule como a máquina de status avalia regras de transição da jornada cirúrgica sem alterar solicitações reais.</p>
        </div>
        <div class="badge-row">
          <span class="info-badge">Ambiente: Simulação</span>
          <span class="info-badge">Versão das regras: v1.0 MVP</span>
        </div>
      </div>
      <div class="simulator-grid">
        <div class="panel">
          <div class="panel-header"><h2>Cenário de entrada</h2></div>
          <div class="panel-body">
            <form id="simulationForm">
              <div class="form-grid">
                <div class="full"><label>Hospital</label><select name="hospital"><option>Hospital Alvorada Moema</option><option>Hospital São Lucas</option></select></div>
                <div><label>Status atual</label><select name="statusAtual"><option>Incompleta</option><option>Nova Solicitação</option><option>Nova Solicitação Particular</option><option>Aguardando orçamento</option><option>Aguardando aprovação de orçamento</option><option>Orçamento aprovado</option><option selected>Revisão cirúrgica</option><option>Análise pré-cotação</option><option>Aguardando cotação</option><option>Análise pós-cotação</option><option>Análise pré-autorização</option><option>Aguardando confirmação</option><option>Cirurgia confirmada</option></select></div>
                <div><label>Ação executada</label><select name="acaoExecutada"><option>Enviar solicitação</option><option>Agendar cirurgia</option><option>Revisar cirurgia</option><option selected>Avançar</option><option>Avançar pré-cotação</option><option>Avançar pós-cotação</option><option>Rejeitar cotação</option><option>Aprovar orçamento</option><option>Rejeitar orçamento</option><option>Avançar pré-autorização</option><option>Autorizar cirurgia</option><option>Cancelar cirurgia</option></select></div>
                <div><label>Caráter da cirurgia</label><select name="caraterCirurgia"><option selected>Eletiva</option><option>Urgência</option></select></div>
                <div><label>Operadora</label><select name="operadora"><option>Particular</option><option>Amil</option><option selected>Bradesco</option><option>SulAmérica</option><option>Unimed</option><option>Hapvida</option></select></div>
                <div><label>Cirurgia particular</label><select name="cirurgiaParticular"><option>Sim</option><option selected>Não</option></select></div>
                <div><label>Tem OPME</label><select name="temOPME"><option selected>Sim</option><option>Não</option></select></div>
                <div><label>Precisa de banco de sangue</label><select name="precisaBancoSangue"><option>Sim</option><option selected>Não</option></select></div>
                <div><label>Faturamento de OPME</label><select name="faturamentoOPME"><option>Hospital</option><option selected>Operadora</option><option>Não se aplica</option></select></div>
                <div><label>Cirurgia é pacote</label><select name="cirurgiaPacote"><option>Sim</option><option selected>Não</option></select></div>
                <div><label>Valor do OPME</label><input name="valorOPME" type="number" value="25000"></div>
                <div><label>Status da autorização</label><select name="statusAutorizacao"><option>Não iniciada</option><option selected>Autorizada</option><option>Autorizada parcialmente</option><option>Negada</option></select></div>
                <div><label>Status da reserva de sala</label><select name="statusReservaSala"><option>Não solicitada</option><option>Data solicitada</option><option selected>Data confirmada</option><option>Nova data solicitada</option></select></div>
              </div>
              <div class="button-row">
                <button class="primary" type="submit">Simular</button>
                <button class="secondary" type="button" id="clearSimulation">Limpar cenário</button>
              </div>
            </form>
          </div>
        </div>
        <div>
          <div class="panel">
            <div class="panel-header"><h2>Resultado da simulação</h2></div>
            <div class="panel-body">
              <div class="result-summary">
                <div class="decision-card" id="ruleCard"><h3>Regra aplicada</h3><strong id="resultRule">Aguardando simulação</strong></div>
                <div class="decision-card" id="statusCard"><h3>Status de destino</h3><strong id="resultNextStatus">-</strong></div>
                <div class="decision-card"><h3>Ações retornadas</h3><ul class="actions-list" id="resultActionsList"><li>Nenhuma simulação executada</li></ul></div>
                <div class="decision-card" id="summaryCard"><h3>Resumo da decisão</h3><div id="decisionSummary" class="muted">Preencha o cenário e clique em Simular.</div></div>
              </div>
            </div>
          </div>
          <div style="height:16px"></div>
          <div class="panel">
            <div class="panel-header"><h3>Rastreabilidade da decisão</h3></div>
            <div class="panel-body" style="padding:0; overflow:auto">
              <table class="trace-table">
                <thead><tr><th>Prioridade</th><th>Regra</th><th>Resultado</th><th>Motivo</th></tr></thead>
                <tbody id="traceTable"><tr><td colspan="4" class="muted">Execute uma simulação para visualizar a rastreabilidade.</td></tr></tbody>
              </table>
            </div>
          </div>
          <div style="height:16px"></div>
          <details class="json-details">
            <summary>JSON de entrada e saída</summary>
            <div class="json-grid">
              <div><label>JSON de entrada</label><pre id="inputJson">{}</pre></div>
              <div><label>JSON de saída</label><pre id="outputJson">{}</pre></div>
            </div>
          </details>
        </div>
      </div>
    </section>

    <section id="machineView" class="view">
      <div class="panel">
        <div class="panel-header"><h2>Como a maquina de status funciona</h2></div>
        <div class="panel-body">
          <div class="flow">
            <div class="step"><strong>1. Acao</strong><span>O usuario ou sistema executa uma acao no processo cirurgico.</span></div>
            <div class="step"><strong>2. Orquestrador</strong><span>Consulta regras do hospital e dados atuais da solicitacao cirurgica.</span></div>
            <div class="step"><strong>3. Maquina</strong><span>Recebe status, acao, JSON de regras e JSON da solicitacao.</span></div>
            <div class="step"><strong>4. Decisao</strong><span>Avalia regras, condicoes e prioridade. Nao executa acoes.</span></div>
            <div class="step"><strong>5. Execucao</strong><span>O orquestrador recebe as acoes e chama os componentes executores.</span></div>
          </div>
        </div>
      </div>
      <div style="height:16px"></div>
      <div class="grid-wide">
        <div class="panel">
          <div class="panel-header"><h3>Contrato da maquina de status</h3></div>
          <div class="panel-body"><pre>{
  "statusAtual": "REVISAO_CIRURGICA",
  "acaoExecutada": "AVANCAR",
  "regras": [
    {
      "statusOrigem": "REVISAO_CIRURGICA",
      "acaoExecutada": "AVANCAR",
      "prioridade": 2,
      "condicoes": [
        { "campo": "caraterCirurgia", "operador": "IGUAL", "valor": "ELETIVA" },
        { "campo": "temOPME", "operador": "IGUAL", "valor": true }
      ],
      "acoesRetornadas": []
    }
  ],
  "solicitacaoCirurgica": {
    "caraterCirurgia": "ELETIVA",
    "operadora": "BRADESCO",
    "temOPME": true,
    "valorOPME": 25000
  }
}</pre></div>
        </div>
        <div class="panel">
          <div class="panel-header"><h3>Retorno para o orquestrador</h3></div>
          <div class="panel-body"><pre>{
  "resultado": "REGRA_APLICADA",
  "regraAplicada": {
    "nome": "Cirurgia eletiva com OPME",
    "versao": 1,
    "prioridade": 2
  },
  "acoesRetornadas": [
    {
      "tipo": "MUDAR_STATUS_SOLICITACAO",
      "parametros": {
        "novoStatus": "ANALISE_PRE_COTACAO"
      }
    }
  ],
  "rastreabilidade": {
    "regrasAvaliadas": []
  }
}</pre></div>
        </div>
      </div>
      <div style="height:16px"></div>
      <div class="panel">
        <div class="panel-header"><h3>Responsabilidades separadas</h3></div>
        <div class="panel-body">
          <div class="flow">
            <div class="step"><strong>Orquestrador</strong><span>Busca regras por hospital, busca a solicitacao, monta a chamada da maquina e dispara os executores.</span></div>
            <div class="step"><strong>Maquina</strong><span>Resolve regra aplicavel e retorna objetos de acao. Nao acessa banco e nao executa efeitos colaterais.</span></div>
            <div class="step"><strong>Executores</strong><span>Alteram status, criam pendencias, enviam mensagens e registram historico.</span></div>
            <div class="step"><strong>Auditoria</strong><span>Registra entrada, regra aplicada, condicoes avaliadas, acoes retornadas e trace.</span></div>
            <div class="step"><strong>Simulacao</strong><span>Executa o mesmo fluxo sem chamar os executores reais.</span></div>
          </div>
        </div>
      </div>
    </section>

    <section id="conceptModelView" class="view">
      <div class="model-hero">
        <h1>Modelo Conceitual — Regras BPM Fin-x</h1>
        <p>Estrutura de dados para cadastro e execução de regras de transição de status da jornada cirúrgica.</p>
        <div class="badge-row">
          <span class="info-badge">BPM</span>
          <span class="info-badge">Máquina de Status</span>
          <span class="info-badge">Multi-hospital</span>
          <span class="info-badge">Versionamento</span>
          <span class="info-badge">Regras configuráveis</span>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header"><h2>Conceito da regra</h2></div>
        <div class="panel-body">
          <div class="concept-rule">
            <div class="concept-column">
              <h3>QUANDO</h3>
              <ul>
                <li>Hospital = Hospital Alvorada Moema</li>
                <li>Processo = Jornada Cirúrgica</li>
                <li>Status atual = Revisão cirúrgica</li>
                <li>Ação executada = Avançar</li>
              </ul>
            </div>
            <div class="concept-column">
              <h3>SE</h3>
              <ul>
                <li>Caráter da cirurgia = Eletiva</li>
                <li>Tem OPME = Sim</li>
              </ul>
            </div>
            <div class="concept-column">
              <h3>ENTÃO</h3>
              <ul>
                <li>Mudar status para Análise pré-cotação</li>
                <li>Criar pendência administrativa</li>
                <li>Enviar mensagem para equipe de cotação</li>
              </ul>
            </div>
          </div>
        </div>
      </div>

      <div style="height:16px"></div>
      <div class="panel">
        <div class="panel-header"><h2>Diagrama conceitual</h2></div>
        <div class="panel-body">
          <div class="entity-flow">
            <div class="entity-node"><strong>Hospital</strong><span>Unidade que possui parametrização própria.</span></div>
            <div class="entity-node"><strong>Processo BPM</strong><span>Processo da jornada cirúrgica.</span></div>
            <div class="entity-node"><strong>Versão do Processo</strong><span>Pacote publicável de regras.</span></div>
            <div class="entity-node"><strong>Regra de Transição</strong><span>Entidade central da decisão.</span></div>
            <div class="entity-node"><strong>Grupo de Condições</strong><span>Agrupa condições com E/OU.</span></div>
            <div class="entity-node"><strong>Condições</strong><span>Critérios avaliados contra a solicitação.</span></div>
            <div class="entity-node"><strong>Ações Resultantes</strong><span>Instruções retornadas pela máquina.</span></div>
          </div>
        </div>
      </div>

      <div style="height:16px"></div>
      <div class="panel">
        <div class="panel-header"><h2>Entidades principais</h2></div>
        <div class="panel-body">
          <div class="entity-grid">
            <div class="entity-card"><h3>Hospital</h3><ul class="field-list"><li>idHospital</li><li>nomeHospital</li><li>ativo</li><li>usaProcessoPadrao</li></ul></div>
            <div class="entity-card"><h3>Processo BPM</h3><ul class="field-list"><li>idProcesso</li><li>nomeProcesso</li><li>tipoProcesso</li><li>ativo</li></ul></div>
            <div class="entity-card"><h3>Versão do Processo</h3><ul class="field-list"><li>idVersaoProcesso</li><li>numeroVersao</li><li>statusVersao</li><li>dataPublicacao</li></ul></div>
            <div class="entity-card"><h3>Status</h3><ul class="field-list"><li>idStatus</li><li>nomeStatus</li><li>tipoStatus</li><li>statusFinal</li></ul></div>
            <div class="entity-card"><h3>Ação</h3><ul class="field-list"><li>idAcao</li><li>nomeAcao</li><li>origemAcao</li></ul></div>
            <div class="entity-card"><h3>Regra de Transição</h3><ul class="field-list"><li>idRegra</li><li>statusOrigem</li><li>acaoExecutada</li><li>prioridade</li><li>estrategiaAplicacao</li><li>ativa</li></ul></div>
            <div class="entity-card"><h3>Grupo de Condições</h3><ul class="field-list"><li>idGrupoCondicao</li><li>operadorLogico</li><li>grupoPai</li></ul></div>
            <div class="entity-card"><h3>Condição</h3><ul class="field-list"><li>campo</li><li>operador</li><li>valorEsperado</li><li>tipoDado</li></ul></div>
            <div class="entity-card"><h3>Campo Condicional</h3><ul class="field-list"><li>nomeCampo</li><li>caminhoCampo</li><li>dominio</li><li>tipoDado</li><li>operadoresPermitidos</li></ul></div>
            <div class="entity-card"><h3>Ação Resultante</h3><ul class="field-list"><li>tipoAcao</li><li>ordemExecucao</li><li>parametros</li></ul></div>
          </div>
        </div>
      </div>

      <div style="height:16px"></div>
      <div class="grid-wide">
        <div class="panel">
          <div class="panel-header"><h2>Relacionamentos</h2></div>
          <div class="panel-body" style="padding:0">
            <table class="relationship-table">
              <thead><tr><th>Origem</th><th>Cardinalidade</th><th>Destino</th></tr></thead>
              <tbody>
                <tr><td>Hospital</td><td>1:N</td><td>Versão do Processo</td></tr>
                <tr><td>Processo BPM</td><td>1:N</td><td>Versão do Processo</td></tr>
                <tr><td>Versão do Processo</td><td>1:N</td><td>Regra de Transição</td></tr>
                <tr><td>Regra de Transição</td><td>1:N</td><td>Grupo de Condições</td></tr>
                <tr><td>Grupo de Condições</td><td>1:N</td><td>Condição</td></tr>
                <tr><td>Regra de Transição</td><td>1:N</td><td>Ação Resultante</td></tr>
                <tr><td>Campo Condicional</td><td>1:N</td><td>Condição</td></tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <div class="panel-header"><h2>Exemplo completo de regra</h2></div>
          <div class="panel-body">
            <div class="detail-row"><span>Nome</span><strong>Revisão cirúrgica — eletiva com OPME</strong></div>
            <div class="detail-row"><span>QUANDO</span><div>Hospital: Hospital Alvorada Moema<br>Processo: Agendamento cirúrgico<br>Status atual: Revisão cirúrgica<br>Ação executada: Avançar</div></div>
            <div class="detail-row"><span>SE</span><div>Caráter da cirurgia = Eletiva<br>Tem OPME = Sim</div></div>
            <div class="detail-row"><span>ENTÃO</span><div>Mudar status para Análise pré-cotação<br>Criar pendência administrativa para cotação de OPME<br>Enviar mensagem para equipe de agendamento</div></div>
            <div class="detail-row"><span>Governança</span><div>Prioridade: 20<br>Estratégia: Primeira regra válida<br>Situação: Ativa</div></div>
          </div>
        </div>
      </div>

      <div style="height:16px"></div>
      <div class="panel">
        <div class="panel-header"><h2>JSON técnico resumido</h2></div>
        <div class="panel-body"><pre>{
  "idRegra": "REGRA_1029",
  "hospital": "HOSP_001",
  "processo": "PROC_AGENDAMENTO",
  "versao": "VERSAO_012",
  "statusOrigem": "REVISAO_CIRURGICA",
  "acaoExecutada": "AVANCAR",
  "prioridade": 20,
  "condicoes": [
    {
      "campo": "caraterCirurgia",
      "operador": "IGUAL",
      "valorEsperado": "ELETIVA"
    },
    {
      "campo": "temOPME",
      "operador": "IGUAL",
      "valorEsperado": true
    }
  ],
  "acoesResultantes": [
    {
      "tipo": "MUDAR_STATUS_SOLICITACAO",
      "parametros": {
        "novoStatus": "ANALISE_PRE_COTACAO"
      }
    },
    {
      "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
      "parametros": {
        "responsavel": "EQUIPE_COTACAO"
      }
    }
  ]
}</pre></div>
      </div>

      <div style="height:16px"></div>
      <div class="grid-wide">
        <div class="panel">
          <div class="panel-header"><h2>Como a máquina usa o modelo</h2></div>
          <div class="panel-body">
            <div class="flow">
              <div class="step"><strong>1</strong><span>Recebe hospital, status atual, ação e dados da solicitação.</span></div>
              <div class="step"><strong>2</strong><span>Busca a versão publicada do processo.</span></div>
              <div class="step"><strong>3</strong><span>Filtra regras por status e ação.</span></div>
              <div class="step"><strong>4</strong><span>Ordena por prioridade.</span></div>
              <div class="step"><strong>5</strong><span>Avalia condições.</span></div>
              <div class="step"><strong>6</strong><span>Retorna ações resultantes.</span></div>
            </div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-header"><h2>Decisões de implementação</h2></div>
          <div class="panel-body">
            <div class="implementation-grid">
              <div class="entity-card"><h3>Decisão ≠ execução</h3><p class="muted">A máquina apenas decide; executores aplicam efeitos.</p></div>
              <div class="entity-card"><h3>Versionar regras</h3><p class="muted">Cada publicação preserva auditoria e rollback.</p></div>
              <div class="entity-card"><h3>Catálogo de campos</h3><p class="muted">Campos condicionais são controlados por domínio e tipo.</p></div>
              <div class="entity-card"><h3>Prioridade</h3><p class="muted">Resolve conflitos entre regras candidatas.</p></div>
              <div class="entity-card"><h3>Trace</h3><p class="muted">Explica por que uma regra aplicou ou foi descartada.</p></div>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <script>
    const state = { config: null, rules: [] };
    const byId = (id) => document.getElementById(id);
    const pretty = (value) => JSON.stringify(value, null, 2);
    let selectedRuleId = null;
    const ACTION_TYPES = [
      'MUDAR_STATUS_SOLICITACAO',
      'ENVIAR_MENSAGEM',
      'MUDAR_STATUS_AUTORIZACAO',
      'MUDAR_STATUS_RESERVA_SALA',
      'CRIAR_PENDENCIA_MEDICA',
      'CRIAR_PENDENCIA_ADMINISTRATIVA',
      'CRIAR_PENDENCIA_APROVACAO'
    ];
    const CONDITION_VALUE_OPTIONS = {
      caraterCirurgia: ['ELETIVA', 'URGENTE'],
      operadora: ['AMIL', 'BRADESCO', 'SULAMERICA', 'UNIMED', 'PARTICULAR'],
      cirurgiaParticular: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }],
      temOPME: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }],
      precisaBancoSangue: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }],
      faturamentoOPME: ['HOSPITAL', 'OPERADORA'],
      cirurgiaPacote: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }],
      statusAutorizacao: ['AUTORIZADA', 'AUTORIZADA_PARCIALMENTE', 'NEGADA'],
      statusReservaSala: ['DATA_SOLICITADA', 'DATA_CONFIRMADA', 'NOVA_DATA_SOLICITADA'],
      cotacaoRecebida: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }],
      cotacaoAprovada: [{ label: 'Sim', value: true }, { label: 'Nao', value: false }]
    };
    const ACTION_PARAMETER_OPTIONS = {
      ENVIAR_MENSAGEM: ['CONFIRMACAO_RESERVA', 'AVISO_PRE_COTACAO_OPME', 'CIRURGIA_CONFIRMADA', 'MENSAGEM_PADRAO'],
      MUDAR_STATUS_AUTORIZACAO: ['AUTORIZADA', 'AUTORIZADA_PARCIALMENTE', 'NEGADA'],
      MUDAR_STATUS_RESERVA_SALA: ['DATA_SOLICITADA', 'DATA_CONFIRMADA', 'NOVA_DATA_SOLICITADA'],
      CRIAR_PENDENCIA_MEDICA: ['MEDICO', 'SECRETARIA'],
      CRIAR_PENDENCIA_ADMINISTRATIVA: ['EQUIPE_ADMINISTRATIVA', 'EQUIPE_COTACAO', 'FARMACIA'],
      CRIAR_PENDENCIA_APROVACAO: ['EQUIPE_APROVACAO', 'EQUIPE_AUTORIZACAO']
    };
    const SIMULATION_RULES = [
      {
        id: 1,
        nome: 'Nova solicitação particular para orçamento',
        hospital: 'Hospital Alvorada Moema',
        statusOrigem: 'Nova Solicitação Particular',
        acaoExecutada: 'Avançar',
        prioridade: 10,
        condicoes: [
          { campo: 'operadora', rotulo: 'Operadora', operador: '=', valor: 'Particular' },
          { campo: 'cirurgiaParticular', rotulo: 'Cirurgia particular', operador: '=', valor: 'Sim' }
        ],
        statusDestino: 'Aguardando orçamento',
        acoesRetornadas: [
          'Mudar status da solicitação para Aguardando orçamento',
          'Criar pendência de aprovação de orçamento',
          'Enviar mensagem para equipe comercial'
        ]
      },
      {
        id: 2,
        nome: 'Urgência para pré-autorização',
        hospital: 'Hospital Alvorada Moema',
        statusOrigem: 'Revisão cirúrgica',
        acaoExecutada: 'Avançar',
        prioridade: 10,
        condicoes: [
          { campo: 'caraterCirurgia', rotulo: 'Caráter da cirurgia', operador: '=', valor: 'Urgência' }
        ],
        statusDestino: 'Análise pré-autorização',
        acoesRetornadas: [
          'Mudar status da solicitação para Análise pré-autorização',
          'Enviar mensagem para equipe de autorização'
        ]
      },
      {
        id: 3,
        nome: 'Eletiva com OPME para pré-cotação',
        hospital: 'Hospital Alvorada Moema',
        statusOrigem: 'Revisão cirúrgica',
        acaoExecutada: 'Avançar',
        prioridade: 20,
        condicoes: [
          { campo: 'caraterCirurgia', rotulo: 'Caráter da cirurgia', operador: '=', valor: 'Eletiva' },
          { campo: 'temOPME', rotulo: 'Tem OPME', operador: '=', valor: 'Sim' }
        ],
        statusDestino: 'Análise pré-cotação',
        acoesRetornadas: [
          'Mudar status da solicitação para Análise pré-cotação',
          'Criar pendência administrativa para cotação de OPME',
          'Enviar mensagem de confirmação de reserva'
        ]
      },
      {
        id: 4,
        nome: 'Eletiva sem OPME para pré-autorização',
        hospital: 'Hospital Alvorada Moema',
        statusOrigem: 'Revisão cirúrgica',
        acaoExecutada: 'Avançar',
        prioridade: 30,
        condicoes: [
          { campo: 'caraterCirurgia', rotulo: 'Caráter da cirurgia', operador: '=', valor: 'Eletiva' },
          { campo: 'temOPME', rotulo: 'Tem OPME', operador: '=', valor: 'Não' }
        ],
        statusDestino: 'Análise pré-autorização',
        acoesRetornadas: [
          'Mudar status da solicitação para Análise pré-autorização',
          'Enviar mensagem para equipe de autorização'
        ]
      },
      {
        id: 5,
        nome: 'Autorizada com sala confirmada para cirurgia confirmada',
        hospital: 'Hospital Alvorada Moema',
        statusOrigem: 'Aguardando confirmação',
        acaoExecutada: 'Agendar cirurgia',
        prioridade: 10,
        condicoes: [
          { campo: 'statusAutorizacao', rotulo: 'Status da autorização', operador: '=', valor: 'Autorizada' },
          { campo: 'statusReservaSala', rotulo: 'Status da reserva de sala', operador: '=', valor: 'Data confirmada' }
        ],
        statusDestino: 'Cirurgia confirmada',
        acoesRetornadas: [
          'Mudar status da solicitação para Cirurgia confirmada',
          'Enviar mensagem de confirmação para médico',
          'Enviar mensagem de confirmação para paciente'
        ]
      }
    ];

    function option(label, value = label) {
      return `<option value="${value}">${label}</option>`;
    }

    function optionFromValue(item) {
      if (typeof item === 'object') return option(item.label, item.value);
      return option(labelize(item), item);
    }

    function fillSelects() {
      document.querySelectorAll('[data-options="hospitais"]').forEach((select) => {
        select.innerHTML = state.config.hospitais.map((item) => option(item.nome, item.id)).join('');
      });
      document.querySelectorAll('[data-options="status"]').forEach((select) => {
        select.innerHTML = state.config.statusSolicitacao.map((item) => option(item)).join('');
        if ([...select.options].some((item) => item.value === 'REVISAO_CIRURGICA')) select.value = 'REVISAO_CIRURGICA';
      });
      document.querySelectorAll('[data-options="acoes"]').forEach((select) => {
        select.innerHTML = state.config.acoesExecutadas.map((item) => option(item)).join('');
        if ([...select.options].some((item) => item.value === 'AVANCAR')) select.value = 'AVANCAR';
      });
      byId('rulesStatusFilter').innerHTML = '<option value="">Todos status</option>' + state.config.statusSolicitacao.map((item) => option(item)).join('');
      byId('rulesActionFilter').innerHTML = '<option value="">Todas acoes</option>' + state.config.acoesExecutadas.map((item) => option(item)).join('');
    }

    function conditionRow(condition = {}) {
      const fields = state.config.camposCondicao.map((item) => option(item.rotulo, item.campo)).join('');
      const operators = state.config.operadores.map((item) => option(item)).join('');
      const row = document.createElement('div');
      row.className = 'condition-row';
      row.innerHTML = `
        <div class="form-row">
          <div><label>Campo</label><select class="condition-field">${fields}</select></div>
          <div><label>Operador</label><select class="condition-operator">${operators}</select></div>
        </div>
        <div class="form-row">
          <div class="condition-value-slot"><label>Valor</label></div>
          <div><label>&nbsp;</label><button type="button" class="secondary remove-row">Remover</button></div>
        </div>
      `;
      row.querySelector('.condition-field').value = condition.campo || 'caraterCirurgia';
      row.querySelector('.condition-operator').value = condition.operador || 'IGUAL';
      updateConditionValueControl(row, condition.valor);
      row.querySelector('.condition-field').onchange = () => updateConditionValueControl(row);
      row.querySelector('.remove-row').onclick = () => row.remove();
      return row;
    }

    function updateConditionValueControl(row, selectedValue = undefined) {
      const field = row.querySelector('.condition-field').value;
      const fieldMeta = state.config.camposCondicao.find((item) => item.campo === field);
      const slot = row.querySelector('.condition-value-slot');
      const existing = slot.querySelector('.condition-value')?.value;
      const value = selectedValue ?? parseTypedValue(existing ?? '');
      const options = CONDITION_VALUE_OPTIONS[field];
      if (options) {
        slot.innerHTML = `<label>Valor</label><select class="condition-value">${options.map(optionFromValue).join('')}</select>`;
        slot.querySelector('.condition-value').value = String(value ?? (typeof options[0] === 'object' ? options[0].value : options[0]));
        return;
      }
      const type = fieldMeta?.tipo || 'texto';
      const inputType = type === 'numero' ? 'number' : 'text';
      const placeholder = type === 'numero' ? 'Ex.: 20000' : 'Valor da condicao';
      slot.innerHTML = `<label>Valor</label><input class="condition-value" type="${inputType}" placeholder="${placeholder}">`;
      slot.querySelector('.condition-value').value = value ?? '';
    }

    function actionRow(action = {}) {
      const row = document.createElement('div');
      row.className = 'action-row';
      row.innerHTML = `
        <div class="form-row">
          <div><label>Tipo da acao</label><select class="action-type">${ACTION_TYPES.map((item) => option(labelize(item), item)).join('')}</select></div>
          <div class="action-value-slot"><label>Parametro principal</label></div>
        </div>
        <div class="form-row single">
          <div><label>Descricao complementar</label><input class="action-description" placeholder="Ex.: Realizar cotacao de OPME"></div>
        </div>
        <button type="button" class="secondary remove-row">Remover</button>
      `;
      row.querySelector('.action-type').value = action.tipo || 'MUDAR_STATUS_SOLICITACAO';
      updateActionValueControl(row, primaryActionValue(action));
      row.querySelector('.action-type').onchange = () => updateActionValueControl(row);
      row.querySelector('.action-description').value = action.parametros?.descricao || '';
      row.querySelector('.remove-row').onclick = () => row.remove();
      return row;
    }

    function primaryActionValue(action) {
      const params = action.parametros || {};
      return params.novoStatus || params.template || params.responsavel || params.statusAutorizacao || params.statusReservaSala || '';
    }

    function updateActionValueControl(row, selectedValue = undefined) {
      const type = row.querySelector('.action-type').value;
      const slot = row.querySelector('.action-value-slot');
      const existing = slot.querySelector('.action-value')?.value;
      const value = selectedValue ?? existing ?? '';
      let options = ACTION_PARAMETER_OPTIONS[type] || [];
      if (type === 'MUDAR_STATUS_SOLICITACAO') options = state.config.statusSolicitacao;
      if (options.length) {
        slot.innerHTML = `<label>Parametro principal</label><select class="action-value">${options.map(optionFromValue).join('')}</select>`;
        slot.querySelector('.action-value').value = value || options[0];
        return;
      }
      slot.innerHTML = '<label>Parametro principal</label><input class="action-value" placeholder="Parametro da acao">';
      slot.querySelector('.action-value').value = value;
    }

    function parseTypedValue(value) {
      if (value === 'true') return true;
      if (value === 'false') return false;
      if (value !== '' && !Number.isNaN(Number(value))) return Number(value);
      return value;
    }

    function collectRulePayload(form) {
      const conditions = [...document.querySelectorAll('#conditionBuilder .condition-row')].map((row) => ({
        campo: row.querySelector('.condition-field').value,
        operador: row.querySelector('.condition-operator').value,
        valor: parseTypedValue(row.querySelector('.condition-value').value)
      }));
      const actions = [...document.querySelectorAll('#actionBuilder .action-row')].map((row) => {
        const type = row.querySelector('.action-type').value;
        const value = row.querySelector('.action-value').value;
        const description = row.querySelector('.action-description').value;
        const parametros = {};
        if (type === 'MUDAR_STATUS_SOLICITACAO') parametros.novoStatus = value || 'ANALISE_PRE_AUTORIZACAO';
        if (type === 'ENVIAR_MENSAGEM') parametros.template = value || 'MENSAGEM_PADRAO';
        if (type === 'MUDAR_STATUS_AUTORIZACAO') parametros.statusAutorizacao = value || 'AUTORIZADA';
        if (type === 'MUDAR_STATUS_RESERVA_SALA') parametros.statusReservaSala = value || 'DATA_SOLICITADA';
        if (type.includes('PENDENCIA')) parametros.responsavel = value || 'EQUIPE_ADMINISTRATIVA';
        if (description) parametros.descricao = description;
        parametros.registrarHistorico = true;
        return { tipo: type, parametros };
      });
      return {
        hospitalId: form.hospitalId.value,
        nome: form.nome.value,
        descricao: form.descricao.value,
        ativa: form.ativa.value === 'true',
        prioridade: Number(form.prioridade.value),
        processoPadrao: false,
        statusOrigem: form.statusOrigem.value,
        acaoExecutada: form.acaoExecutada.value,
        condicoes: conditions,
        acoesRetornadas: actions,
      };
    }

    async function loadRules() {
      state.rules = await fetch('/api/rules').then((response) => response.json());
      renderRules();
    }

    function labelize(value) {
      if (value === true) return 'Sim';
      if (value === false) return 'Nao';
      if (value === null || value === undefined || value === '') return '-';
      return String(value)
        .replaceAll('_', ' ')
        .toLowerCase()
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
    }

    function conditionText(condition) {
      const field = state.config.camposCondicao.find((item) => item.campo === condition.campo);
      const label = field?.rotulo || condition.campo;
      const operator = condition.operador === 'IGUAL' ? '=' : condition.operador;
      return `<span class="condition-line"><strong>${label}</strong> ${operator} ${labelize(condition.valor)}</span>`;
    }

    function actionText(action) {
      if (action.tipo === 'MUDAR_STATUS_SOLICITACAO') {
        return `<span class="result-line"><strong>${labelize(action.tipo)}:</strong> ${labelize(action.parametros?.novoStatus)}</span>`;
      }
      if (action.tipo === 'ENVIAR_MENSAGEM') {
        const template = action.parametros?.template ? labelize(action.parametros.template) : 'Mensagem padrao';
        return `<span class="result-line"><strong>${labelize(action.tipo)}:</strong> ${template}</span>`;
      }
      if (action.tipo === 'MUDAR_STATUS_AUTORIZACAO') {
        return `<span class="result-line"><strong>${labelize(action.tipo)}:</strong> ${labelize(action.parametros?.statusAutorizacao)}</span>`;
      }
      if (action.tipo === 'MUDAR_STATUS_RESERVA_SALA') {
        return `<span class="result-line"><strong>${labelize(action.tipo)}:</strong> ${labelize(action.parametros?.statusReservaSala)}</span>`;
      }
      if (action.tipo.includes('PENDENCIA')) {
        const owner = action.parametros?.responsavel ? ` (${labelize(action.parametros.responsavel)})` : '';
        const desc = action.parametros?.descricao || labelize(action.tipo);
        return `<span class="result-line"><strong>${labelize(action.tipo)}:</strong> ${desc}${owner}</span>`;
      }
      return `<span class="result-line">${labelize(action.tipo)}</span>`;
    }

    function nextStatusOf(rule) {
      return rule.acoesRetornadas.find((action) => action.tipo === 'MUDAR_STATUS_SOLICITACAO')?.parametros?.novoStatus || 'Sem mudanca de status';
    }

    function renderRuleDetail(rule) {
      if (!rule) {
        byId('ruleDetailPanel').innerHTML = '<span class="muted">Selecione uma transicao no canvas ou na tabela.</span>';
        return;
      }
      byId('ruleDetailPanel').innerHTML = `
        <div class="detail-row"><span>Nome da regra</span><strong>${rule.nome}</strong></div>
        <div class="detail-row"><span>Quando</span><div>Status: ${labelize(rule.statusOrigem)}<br>Acao: ${labelize(rule.acaoExecutada)}<br>Origem da acao: Usuario/Sistema</div></div>
        <div class="detail-row"><span>Se</span><div>${rule.condicoes.map(conditionText).join('')}</div></div>
        <div class="detail-row"><span>Entao</span><div>${rule.acoesRetornadas.map(actionText).join('')}</div></div>
        <div class="detail-row"><span>Governanca</span><div>Prioridade ${rule.prioridade} · Versao ${rule.versao} · ${rule.ativa ? 'Ativa' : 'Inativa'} · ${rule.processoPadrao ? 'Processo padrao' : 'Customizada'}</div></div>
        <div class="detail-row"><span>Vigencia</span><div>Aplicavel apos publicacao da versao do fluxo.</div></div>
        <div class="side-actions">
          <button type="button" class="secondary" data-test-rule-id="${rule.id}">Testar</button>
          <button type="button" class="secondary edit-rule-button" data-rule-id="${rule.id}">Editar</button>
          <button type="button" class="primary" data-draft-rule-id="${rule.id}">Salvar rascunho</button>
        </div>
      `;
    }

    function renderJourneyCanvas(groups) {
      const entries = Object.entries(groups);
      byId('journeyCanvas').innerHTML = entries.length ? entries.map(([statusName, rules]) => `
        <div class="canvas-status-group">
          <div class="status-node">${labelize(statusName)}</div>
          <div class="rule-branches">
            ${rules.map((rule) => `
              <div class="rule-branch ${rule.id === selectedRuleId ? 'selected' : ''}" data-rule-id="${rule.id}">
                <div class="branch-title">
                  <span>${rule.nome}</span>
                  <span class="priority-badge">P${rule.prioridade}</span>
                </div>
                <div class="branch-route">${rule.condicoes.map((item) => `${labelize(item.campo)} ${item.operador === 'IGUAL' ? '=' : item.operador} ${labelize(item.valor)}`).join(' + ')} -> ${labelize(nextStatusOf(rule))}</div>
              </div>
            `).join('')}
          </div>
        </div>
      `).join('') : '<span class="muted">Nenhuma transicao encontrada para os filtros informados.</span>';
    }

    function ruleMatchesSearch(rule, search) {
      if (!search) return true;
      const haystack = [
        rule.nome,
        rule.statusOrigem,
        rule.acaoExecutada,
        ...rule.condicoes.flatMap((item) => [item.campo, item.operador, String(item.valor)]),
        ...rule.acoesRetornadas.flatMap((item) => [item.tipo, JSON.stringify(item.parametros || {})]),
      ].join(' ').toLowerCase();
      return haystack.includes(search.toLowerCase());
    }

    function statusOrder(status) {
      const index = state.config.statusSolicitacao.indexOf(status);
      return index === -1 ? 999 : index;
    }

    function renderRules() {
      const hospitalId = byId('rulesHospitalFilter')?.value || state.config.hospitais[0].id;
      const status = byId('rulesStatusFilter')?.value || '';
      const action = byId('rulesActionFilter')?.value || '';
      const search = byId('rulesSearch')?.value || '';
      const filtered = state.rules
        .filter((rule) => rule.hospitalId === hospitalId)
        .filter((rule) => !status || rule.statusOrigem === status)
        .filter((rule) => !action || rule.acaoExecutada === action)
        .filter((rule) => ruleMatchesSearch(rule, search))
        .sort((a, b) => statusOrder(a.statusOrigem) - statusOrder(b.statusOrigem) || a.prioridade - b.prioridade);

      const groups = filtered.reduce((acc, rule) => {
        acc[rule.statusOrigem] = acc[rule.statusOrigem] || [];
        acc[rule.statusOrigem].push(rule);
        return acc;
      }, {});

      byId('rulesCount').textContent = `${filtered.length} regras exibidas`;
      const activeCount = filtered.filter((rule) => rule.ativa).length;
      const defaultCount = filtered.filter((rule) => rule.processoPadrao).length;
      const hospital = state.config.hospitais.find((item) => item.id === hospitalId);
      byId('versionHospital').textContent = hospital?.nome || 'Hospital';
      byId('validationSummary').innerHTML = `
        <span class="tag ok">${activeCount} regras ativas</span>
        <span class="tag ok">${Object.keys(groups).length} status cobertos</span>
        <span class="tag warn">Prioridades duplicadas devem ser verificadas antes da publicacao</span>
      `;
      byId('rulesSummary').innerHTML = `
        <span class="summary-pill">${filtered.length} regras exibidas</span>
        <span class="summary-pill">${activeCount} ativas</span>
        <span class="summary-pill">${Object.keys(groups).length} status de origem</span>
        <span class="summary-pill">${defaultCount} do processo padrao</span>
      `;
      renderJourneyCanvas(groups);
      const selectedRule = filtered.find((rule) => rule.id === selectedRuleId) || filtered[0];
      selectedRuleId = selectedRule?.id || null;
      renderRuleDetail(selectedRule);
      byId('rulesTable').innerHTML = Object.entries(groups).map(([statusName, rules], groupIndex) => (
        rules.map((rule, index) => `
          <tr class="${index === 0 && groupIndex > 0 ? 'group-start' : ''}">
            ${index === 0 ? `<td class="status-cell" rowspan="${rules.length}">${labelize(statusName)}</td>` : ''}
            <td><span class="action-link">${labelize(rule.acaoExecutada)}</span></td>
            <td>${rule.condicoes.map(conditionText).join('')}</td>
            <td>${rule.acoesRetornadas.map(actionText).join('')}</td>
            <td class="meta-cell">
              <span class="priority-badge">P${rule.prioridade}</span><br>
              <span class="status-badge ${rule.ativa ? 'active' : ''}">${rule.ativa ? 'Ativa' : 'Inativa'}</span>
            </td>
            <td><button type="button" class="edit-rule-button" data-rule-id="${rule.id}" title="${rule.nome}">Editar</button></td>
          </tr>
        `).join('')
      )).join('') || '<tr><td colspan="6" class="muted">Nenhuma regra encontrada para os filtros informados.</td></tr>';
    }

    function clearRuleBuilders() {
      byId('conditionBuilder').innerHTML = '';
      byId('actionBuilder').innerHTML = '';
    }

    function openRuleModal(rule = null) {
      const form = byId('ruleForm');
      clearRuleBuilders();
      form.reset();
      form.ruleId.value = rule?.id || '';
      form.hospitalId.value = rule?.hospitalId || byId('rulesHospitalFilter').value || state.config.hospitais[0].id;
      form.nome.value = rule?.nome || 'Nova regra demonstrativa';
      form.descricao.value = rule?.descricao || 'Regra criada no MVP para demonstracao.';
      form.statusOrigem.value = rule?.statusOrigem || 'REVISAO_CIRURGICA';
      form.acaoExecutada.value = rule?.acaoExecutada || 'AVANCAR';
      form.prioridade.value = rule?.prioridade || 5;
      form.ativa.value = String(rule?.ativa ?? true);
      (rule?.condicoes?.length ? rule.condicoes : [{}]).forEach((condition) => byId('conditionBuilder').appendChild(conditionRow(condition)));
      (rule?.acoesRetornadas?.length ? rule.acoesRetornadas : [{}]).forEach((action) => byId('actionBuilder').appendChild(actionRow(action)));
      byId('ruleModalTitle').textContent = rule ? 'Editar regra' : 'Nova regra';
      byId('ruleModal').classList.add('open');
    }

    function buildSimulationInput(form) {
      return {
        hospital: form.hospital.value,
        statusAtual: form.statusAtual.value,
        acaoExecutada: form.acaoExecutada.value,
        solicitacaoCirurgica: {
          caraterCirurgia: form.caraterCirurgia.value,
          operadora: form.operadora.value,
          cirurgiaParticular: form.cirurgiaParticular.value,
          temOPME: form.temOPME.value,
          precisaBancoSangue: form.precisaBancoSangue.value,
          faturamentoOPME: form.faturamentoOPME.value,
          cirurgiaPacote: form.cirurgiaPacote.value,
          valorOPME: Number(form.valorOPME.value || 0),
          statusAutorizacao: form.statusAutorizacao.value,
          statusReservaSala: form.statusReservaSala.value
        }
      };
    }

    function evaluateSimulationConditions(rule, input) {
      const failed = [];
      rule.condicoes.forEach((condition) => {
        const received = input.solicitacaoCirurgica[condition.campo];
        if (received !== condition.valor) {
          failed.push(`${condition.rotulo} recebido = ${received}, esperado = ${condition.valor}`);
        }
      });
      return {
        passed: failed.length === 0,
        reason: failed.length === 0 ? 'Todas as condições foram atendidas' : failed.join('; ')
      };
    }

    function generateDecisionTrace(candidateRules, appliedRule, appliedIndex, input) {
      return candidateRules.map((rule, index) => {
        if (appliedRule && index > appliedIndex) {
          return {
            prioridade: rule.prioridade,
            regra: rule.nome,
            resultado: 'Não avaliada',
            motivo: 'Regra anterior aplicada com prioridade maior'
          };
        }
        const evaluation = evaluateSimulationConditions(rule, input);
        return {
          prioridade: rule.prioridade,
          regra: rule.nome,
          resultado: evaluation.passed ? 'Aplicada' : 'Descartada',
          motivo: evaluation.reason
        };
      });
    }

    function runLocalSimulation(input) {
      const candidateRules = SIMULATION_RULES
        .filter((rule) => rule.hospital === input.hospital)
        .filter((rule) => rule.statusOrigem === input.statusAtual)
        .filter((rule) => rule.acaoExecutada === input.acaoExecutada)
        .sort((a, b) => a.prioridade - b.prioridade);

      let appliedRule = null;
      let appliedIndex = -1;
      for (let index = 0; index < candidateRules.length; index += 1) {
        const evaluation = evaluateSimulationConditions(candidateRules[index], input);
        if (evaluation.passed) {
          appliedRule = candidateRules[index];
          appliedIndex = index;
          break;
        }
      }

      const trace = generateDecisionTrace(candidateRules, appliedRule, appliedIndex, input);
      if (!appliedRule) {
        return {
          resultado: 'SEM_REGRA_APLICAVEL',
          regraAplicada: 'Nenhuma',
          statusDestino: 'Sem alteração',
          acoesRetornadas: [],
          resumoDecisao: 'Nenhuma regra ativa foi encontrada para o cenário informado.',
          rastreabilidade: trace,
          entrada: input
        };
      }
      return {
        resultado: 'REGRA_APLICADA',
        regraAplicada: appliedRule.nome,
        statusDestino: appliedRule.statusDestino,
        acoesRetornadas: appliedRule.acoesRetornadas,
        resumoDecisao: `A regra "${appliedRule.nome}" foi aplicada porque todas as condições configuradas foram atendidas para o hospital, status atual e ação executada informados.`,
        rastreabilidade: trace,
        entrada: input
      };
    }

    function renderLocalSimulation(input, output) {
      const applied = output.resultado === 'REGRA_APLICADA';
      byId('ruleCard').className = `decision-card ${applied ? 'applied' : 'no-rule'}`;
      byId('statusCard').className = `decision-card ${applied ? 'applied' : 'no-rule'}`;
      byId('summaryCard').className = `decision-card ${applied ? 'applied' : 'no-rule'}`;
      byId('resultRule').textContent = output.regraAplicada;
      byId('resultNextStatus').textContent = output.statusDestino;
      byId('decisionSummary').textContent = output.resumoDecisao;
      byId('resultActionsList').innerHTML = output.acoesRetornadas.length
        ? output.acoesRetornadas.map((action) => `<li>${action}</li>`).join('')
        : '<li>Nenhuma ação retornada</li>';
      byId('traceTable').innerHTML = output.rastreabilidade.length
        ? output.rastreabilidade.map((item) => {
          const css = item.resultado === 'Aplicada' ? 'applied' : item.resultado === 'Descartada' ? 'discarded' : 'skipped';
          return `<tr><td>${item.prioridade}</td><td>${item.regra}</td><td><span class="trace-status ${css}">${item.resultado}</span></td><td>${item.motivo}</td></tr>`;
        }).join('')
        : '<tr><td colspan="4" class="muted">Nenhuma regra encontrada para o hospital, status e ação informados.</td></tr>';
      byId('inputJson').textContent = pretty(input);
      byId('outputJson').textContent = pretty(output);
    }

    function clearSimulationForm() {
      byId('simulationForm').reset();
      byId('inputJson').textContent = '{}';
      byId('outputJson').textContent = '{}';
      byId('resultRule').textContent = 'Aguardando simulação';
      byId('resultNextStatus').textContent = '-';
      byId('decisionSummary').textContent = 'Preencha o cenário e clique em Simular.';
      byId('resultActionsList').innerHTML = '<li>Nenhuma simulação executada</li>';
      byId('traceTable').innerHTML = '<tr><td colspan="4" class="muted">Execute uma simulação para visualizar a rastreabilidade.</td></tr>';
      byId('ruleCard').className = 'decision-card';
      byId('statusCard').className = 'decision-card';
      byId('summaryCard').className = 'decision-card';
    }

    async function init() {
      state.config = await fetch('/api/config').then((response) => response.json());
      fillSelects();
      await loadRules();

      document.querySelectorAll('nav button').forEach((button) => {
        button.onclick = () => {
          document.querySelectorAll('nav button').forEach((item) => item.classList.remove('active'));
          document.querySelectorAll('.view').forEach((item) => item.classList.remove('active'));
          button.classList.add('active');
          byId(button.dataset.view).classList.add('active');
        };
      });

      byId('addCondition').onclick = () => byId('conditionBuilder').appendChild(conditionRow());
      byId('addAction').onclick = () => byId('actionBuilder').appendChild(actionRow());
      byId('openRuleModal').onclick = () => openRuleModal();
      byId('closeRuleModal').onclick = () => byId('ruleModal').classList.remove('open');
      byId('cancelRuleModal').onclick = () => byId('ruleModal').classList.remove('open');
      byId('rulesHospitalFilter').onchange = renderRules;
      byId('rulesStatusFilter').onchange = renderRules;
      byId('rulesActionFilter').onchange = renderRules;
      byId('rulesSearch').oninput = renderRules;
      byId('rulesTable').onclick = (event) => {
        const button = event.target.closest('.edit-rule-button');
        const rowButton = event.target.closest('[data-rule-id]');
        if (rowButton) {
          selectedRuleId = rowButton.dataset.ruleId;
          renderRules();
        }
        if (!button) return;
        const rule = state.rules.find((item) => item.id === button.dataset.ruleId);
        if (rule) openRuleModal(rule);
      };
      byId('journeyCanvas').onclick = (event) => {
        const branch = event.target.closest('.rule-branch');
        if (!branch) return;
        selectedRuleId = branch.dataset.ruleId;
        renderRules();
      };
      byId('ruleDetailPanel').onclick = (event) => {
        const editButton = event.target.closest('.edit-rule-button');
        if (editButton) {
          const rule = state.rules.find((item) => item.id === editButton.dataset.ruleId);
          if (rule) openRuleModal(rule);
          return;
        }
        const testButton = event.target.closest('[data-test-rule-id]');
        if (testButton) {
          document.querySelector('[data-view="simulationView"]').click();
        }
      };
      byId('clearSimulation').onclick = clearSimulationForm;

      byId('ruleForm').onsubmit = async (event) => {
        event.preventDefault();
        const payload = collectRulePayload(event.target);
        const editingId = event.target.ruleId.value;
        await fetch(editingId ? `/api/rules/${editingId}` : '/api/rules', {
          method: editingId ? 'PUT' : 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        await loadRules();
        byId('ruleModal').classList.remove('open');
        alert(editingId ? 'Regra atualizada em memoria para a demonstracao.' : 'Regra salva em memoria para a demonstracao.');
      };

      byId('simulationForm').onsubmit = async (event) => {
        event.preventDefault();
        const input = buildSimulationInput(event.target);
        const output = runLocalSimulation(input);
        renderLocalSimulation(input, output);
      };
    }

    init();
  </script>
</body>
</html>
"""


def main():
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    try:
        print(f"Fin-x MVP rodando em http://{HOST}:{PORT}")
        print("Pressione Ctrl+C para encerrar.")
    except Exception:
        pass
    server.serve_forever()


if __name__ == "__main__":
    main()
