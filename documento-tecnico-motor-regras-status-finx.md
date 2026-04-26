# Documento tecnico para desenvolvimento

## Motor de regras de transicao de status Fin-x

### 1. Visao geral

O Motor de Regras de Transicao de Status da Fin-x tem como objetivo permitir a configuracao, execucao e simulacao de regras de evolucao da jornada cirurgica por hospital.

A solucao devera atuar como um componente de BPM parametrizavel, capaz de decidir quais acoes sistemicas devem ser realizadas quando uma solicitacao cirurgica estiver em determinado status, uma acao for executada e um conjunto de condicoes for atendido.

O motor nao deve executar diretamente as acoes. Ele deve apenas resolver a regra aplicavel e retornar uma lista estruturada de acoes para que outros componentes da aplicacao Fin-x executem.

### 2. Componentes da solucao

A aplicacao sera composta por tres componentes principais:

1. Cadastro de Regras de Transicao
2. Maquina de Status
3. Simulador da Maquina de Status

### 3. Responsabilidades por componente

#### 3.1. Cadastro de Regras de Transicao

Responsavel por permitir a criacao, edicao, consulta, ativacao, inativacao, versionamento e copia de regras de transicao por hospital.

Principais responsabilidades:

- cadastrar regras por hospital;
- configurar gatilho da regra;
- configurar condicoes;
- configurar acoes resultantes;
- definir prioridade de avaliacao;
- controlar status da regra;
- permitir copia a partir de processo padrao Fin-x;
- manter historico de alteracoes e versoes.

#### 3.2. Maquina de Status

Responsavel por avaliar as regras cadastradas e retornar as acoes que devem ser executadas.

Principais responsabilidades:

- receber contexto da solicitacao cirurgica;
- buscar regras ativas do hospital;
- filtrar regras por status de origem e acao executada;
- ordenar regras por prioridade;
- avaliar condicoes;
- selecionar a regra aplicavel;
- retornar acoes configuradas;
- registrar rastreabilidade da decisao;
- operar em modo real ou simulacao.

#### 3.3. Simulador da Maquina de Status

Responsavel por permitir que usuarios testem cenarios antes de aplicar regras em producao.

Principais responsabilidades:

- permitir preenchimento manual de dados de entrada;
- executar a maquina em modo simulacao;
- apresentar regra aplicada;
- apresentar acoes retornadas;
- exibir regras avaliadas e descartadas;
- explicar o motivo de aplicacao ou descarte de cada regra.

### 4. Entidades de dominio

#### 4.1. Hospital

Representa o hospital ao qual as regras pertencem.

Campos sugeridos:

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador unico do hospital |
| nome | Texto | Sim | Nome do hospital |
| ativo | Booleano | Sim | Indica se o hospital esta ativo |
| criadoEm | Data/hora | Sim | Data de criacao |
| atualizadoEm | Data/hora | Sim | Data da ultima atualizacao |

#### 4.2. RegraTransicao

Representa uma regra configuravel de transicao de status.

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador unico da regra |
| hospitalId | UUID | Sim | Hospital dono da regra |
| nome | Texto | Sim | Nome amigavel da regra |
| descricao | Texto longo | Nao | Descricao complementar |
| statusRegra | Enum | Sim | ATIVA ou INATIVA |
| prioridade | Inteiro | Sim | Ordem de avaliacao da regra |
| processoPadrao | Booleano | Sim | Indica se pertence a modelo padrao |
| statusOrigem | Enum | Sim | Status atual exigido para avaliacao |
| acaoExecutada | Enum | Sim | Acao que dispara avaliacao |
| modoAvaliacao | Enum | Sim | PRIMEIRA_REGRA_VALIDA ou TODAS_REGRAS_VALIDAS |
| versaoAtual | Inteiro | Sim | Numero da versao ativa |
| criadoPor | UUID | Sim | Usuario criador |
| alteradoPor | UUID | Nao | Usuario da ultima alteracao |
| criadoEm | Data/hora | Sim | Data de criacao |
| atualizadoEm | Data/hora | Nao | Data da ultima alteracao |

#### 4.3. CondicaoRegra

Representa uma condicao que precisa ser atendida para a regra ser aplicada.

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador unico da condicao |
| regraId | UUID | Sim | Regra relacionada |
| campo | Texto/Enum | Sim | Campo da solicitacao avaliado |
| operador | Enum | Sim | Operador da condicao |
| valor | JSON | Sim | Valor esperado |
| ordem | Inteiro | Sim | Ordem de exibicao/avaliacao |

Na primeira versao, todas as condicoes da regra devem ser combinadas com operador logico `E`. A evolucao para grupos `E/OU` pode ser prevista como melhoria futura.

#### 4.4. AcaoResultanteRegra

Representa uma acao que sera retornada pela maquina quando a regra for aplicada.

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador unico da acao |
| regraId | UUID | Sim | Regra relacionada |
| tipo | Enum | Sim | Tipo da acao resultante |
| parametros | JSON | Sim | Parametros especificos da acao |
| ordem | Inteiro | Sim | Ordem de retorno das acoes |

#### 4.5. VersaoRegraTransicao

Representa o historico versionado de uma regra.

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador da versao |
| regraId | UUID | Sim | Regra relacionada |
| numeroVersao | Inteiro | Sim | Numero sequencial da versao |
| snapshotRegra | JSON | Sim | Estado completo da regra na versao |
| criadoPor | UUID | Sim | Usuario responsavel pela alteracao |
| criadoEm | Data/hora | Sim | Data de criacao da versao |
| motivoAlteracao | Texto | Nao | Justificativa da alteracao |

#### 4.6. ExecucaoMaquinaStatus

Representa o registro auditavel de uma execucao real ou simulada.

| Campo | Tipo | Obrigatorio | Descricao |
|---|---|---:|---|
| id | UUID | Sim | Identificador da execucao |
| hospitalId | UUID | Sim | Hospital usado na execucao |
| solicitacaoId | UUID | Nao | Solicitacao cirurgica, quando houver |
| statusAtual | Enum | Sim | Status atual informado |
| acaoExecutada | Enum | Sim | Acao informada |
| entrada | JSON | Sim | Payload completo de entrada |
| resultado | Enum | Sim | REGRA_APLICADA ou SEM_REGRA_APLICAVEL |
| regraAplicadaId | UUID | Nao | Regra aplicada |
| regraAplicadaVersao | Inteiro | Nao | Versao da regra aplicada |
| acoesRetornadas | JSON | Sim | Lista de acoes retornadas |
| regrasAvaliadas | JSON | Sim | Rastreabilidade das regras avaliadas |
| modoSimulacao | Booleano | Sim | Indica se foi simulacao |
| executadoPor | UUID | Sim | Usuario que executou a acao |
| executadoEm | Data/hora | Sim | Data/hora da execucao |

### 5. Enumeradores

#### 5.1. Status da solicitacao

- INCOMPLETA
- NOVA_SOLICITACAO
- NOVA_SOLICITACAO_PARTICULAR
- AGUARDANDO_ORCAMENTO
- AGUARDANDO_APROVACAO_ORCAMENTO
- ORCAMENTO_APROVADO
- REVISAO_CIRURGICA
- ANALISE_PRE_COTACAO
- AGUARDANDO_COTACAO
- ANALISE_POS_COTACAO
- ANALISE_PRE_AUTORIZACAO
- AGUARDANDO_CONFIRMACAO
- CIRURGIA_CONFIRMADA

#### 5.2. Acoes executadas

- ENVIAR_SOLICITACAO
- AGENDAR_CIRURGIA
- REVISAR_CIRURGIA
- AVANCAR
- AVANCAR_PRE_COTACAO
- AVANCAR_POS_COTACAO
- REJEITAR_COTACAO
- APROVAR_ORCAMENTO
- REJEITAR_ORCAMENTO
- AVANCAR_PRE_AUTORIZACAO
- AUTORIZAR_CIRURGIA
- CANCELAR_CIRURGIA

Observacao tecnica: a especificacao original usa exemplos com a acao "Avancar". Recomenda-se incluir `AVANCAR` como acao generica, mesmo que a lista inicial detalhe avancos por etapa.

#### 5.3. Status da autorizacao

- AUTORIZADA
- AUTORIZADA_PARCIALMENTE
- NEGADA

#### 5.4. Status da reserva de sala

- DATA_SOLICITADA
- DATA_CONFIRMADA
- NOVA_DATA_SOLICITADA

#### 5.5. Operadores de condicao

- IGUAL
- DIFERENTE
- CONTEM
- ESTA_EM_LISTA
- MAIOR_QUE
- MENOR_QUE
- MAIOR_OU_IGUAL
- MENOR_OU_IGUAL
- ANTES_DE
- DEPOIS_DE
- ENTRE

#### 5.6. Tipos de acao resultante

- MUDAR_STATUS_SOLICITACAO
- ENVIAR_MENSAGEM
- MUDAR_STATUS_AUTORIZACAO
- MUDAR_STATUS_RESERVA_SALA
- CRIAR_PENDENCIA_MEDICA
- CRIAR_PENDENCIA_ADMINISTRATIVA
- CRIAR_PENDENCIA_APROVACAO

### 6. Campos condicionais suportados na primeira versao

| Campo tecnico | Tipo | Descricao |
|---|---|---|
| caraterCirurgia | Lista | Urgente ou eletiva |
| operadora | Lista | Operadora da solicitacao |
| cirurgiaParticular | Booleano | Indica se e cirurgia particular |
| temOPME | Booleano | Indica se ha OPME |
| precisaBancoSangue | Booleano | Indica necessidade de banco de sangue |
| faturamentoOPME | Lista | Hospital ou operadora |
| cirurgiaPacote | Booleano | Indica se a cirurgia e pacote |
| valorOPME | Numero | Valor estimado de OPME |
| statusAutorizacao | Lista | Status da autorizacao |
| statusReservaSala | Lista | Status da reserva de sala |

O desenho deve permitir inclusao futura de qualquer campo da solicitacao cirurgica como condicao, preferencialmente por meio de um catalogo configuravel de campos.

### 7. Modelo de payload da regra

```json
{
  "hospitalId": "uuid",
  "nome": "Cirurgia eletiva com OPME",
  "descricao": "Avanca cirurgia eletiva com OPME para analise pre-cotacao",
  "statusRegra": "ATIVA",
  "statusOrigem": "REVISAO_CIRURGICA",
  "acaoExecutada": "AVANCAR",
  "prioridade": 2,
  "processoPadrao": false,
  "modoAvaliacao": "PRIMEIRA_REGRA_VALIDA",
  "condicoes": [
    {
      "campo": "caraterCirurgia",
      "operador": "IGUAL",
      "valor": "ELETIVA"
    },
    {
      "campo": "temOPME",
      "operador": "IGUAL",
      "valor": true
    }
  ],
  "acoesRetornadas": [
    {
      "tipo": "MUDAR_STATUS_SOLICITACAO",
      "parametros": {
        "novoStatus": "ANALISE_PRE_COTACAO",
        "motivo": "Cirurgia eletiva com OPME",
        "registrarHistorico": true
      }
    },
    {
      "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
      "parametros": {
        "tipoPendencia": "COTACAO",
        "responsavel": "EQUIPE_COTACAO",
        "descricao": "Realizar cotacao de OPME",
        "prioridade": "MEDIA"
      }
    }
  ]
}
```

### 8. APIs sugeridas

#### 8.1. Regras de transicao

##### Listar regras

`GET /api/hospitais/{hospitalId}/regras-transicao`

Parametros de query:

| Parametro | Descricao |
|---|---|
| busca | Busca textual por nome, status, acao, condicao ou acao retornada |
| statusOrigem | Filtro por status de origem |
| statusDestino | Filtro por status de destino |
| acaoExecutada | Filtro por acao |
| statusRegra | ATIVA ou INATIVA |
| pagina | Numero da pagina |
| tamanhoPagina | Tamanho da pagina |

##### Obter regra

`GET /api/hospitais/{hospitalId}/regras-transicao/{regraId}`

##### Criar regra

`POST /api/hospitais/{hospitalId}/regras-transicao`

##### Atualizar regra

`PUT /api/hospitais/{hospitalId}/regras-transicao/{regraId}`

Cada atualizacao deve gerar nova versao da regra.

##### Ativar regra

`POST /api/hospitais/{hospitalId}/regras-transicao/{regraId}/ativar`

##### Inativar regra

`POST /api/hospitais/{hospitalId}/regras-transicao/{regraId}/inativar`

##### Ativar ou inativar regras em lote

`POST /api/hospitais/{hospitalId}/regras-transicao/alterar-status-lote`

##### Listar versoes de uma regra

`GET /api/hospitais/{hospitalId}/regras-transicao/{regraId}/versoes`

##### Restaurar versao

`POST /api/hospitais/{hospitalId}/regras-transicao/{regraId}/versoes/{versao}/restaurar`

#### 8.2. Processo padrao

##### Listar modelos padrao

`GET /api/processos-padrao`

##### Criar modelo padrao

`POST /api/processos-padrao`

##### Versionar modelo padrao

`POST /api/processos-padrao/{processoPadraoId}/versoes`

##### Copiar processo padrao para hospital

`POST /api/processos-padrao/{processoPadraoId}/copiar-para-hospital/{hospitalId}`

#### 8.3. Maquina de status

##### Executar maquina

`POST /api/maquina-status/executar`

Payload:

```json
{
  "hospitalId": "uuid",
  "solicitacaoId": "uuid",
  "statusAtual": "REVISAO_CIRURGICA",
  "acaoExecutada": "AVANCAR",
  "dadosSolicitacao": {
    "caraterCirurgia": "ELETIVA",
    "operadora": "BRADESCO",
    "cirurgiaParticular": false,
    "temOPME": true,
    "precisaBancoSangue": false,
    "faturamentoOPME": "OPERADORA",
    "cirurgiaPacote": false,
    "valorOPME": 25000,
    "statusAutorizacao": null,
    "statusReservaSala": "DATA_SOLICITADA"
  },
  "modoSimulacao": false
}
```

Resposta com regra aplicada:

```json
{
  "resultado": "REGRA_APLICADA",
  "hospitalId": "uuid",
  "statusAtual": "REVISAO_CIRURGICA",
  "acaoExecutada": "AVANCAR",
  "regraAplicada": {
    "id": "uuid",
    "nome": "Cirurgia eletiva com OPME",
    "versao": 3,
    "prioridade": 2
  },
  "acoesRetornadas": [
    {
      "tipo": "MUDAR_STATUS_SOLICITACAO",
      "parametros": {
        "novoStatus": "ANALISE_PRE_COTACAO",
        "registrarHistorico": true
      }
    },
    {
      "tipo": "CRIAR_PENDENCIA_ADMINISTRATIVA",
      "parametros": {
        "responsavel": "EQUIPE_COTACAO",
        "descricao": "Realizar cotacao de OPME"
      }
    }
  ],
  "rastreabilidade": {
    "regrasAvaliadas": [
      {
        "regraId": "uuid",
        "nome": "Cirurgia eletiva com OPME",
        "aplicavel": true,
        "condicoes": [
          {
            "campo": "caraterCirurgia",
            "operador": "IGUAL",
            "valorEsperado": "ELETIVA",
            "valorRecebido": "ELETIVA",
            "atendida": true
          },
          {
            "campo": "temOPME",
            "operador": "IGUAL",
            "valorEsperado": true,
            "valorRecebido": true,
            "atendida": true
          }
        ]
      }
    ]
  }
}
```

Resposta sem regra aplicavel:

```json
{
  "resultado": "SEM_REGRA_APLICAVEL",
  "mensagem": "Nenhuma regra ativa foi encontrada para o hospital, status atual e acao informados.",
  "acoesRetornadas": [],
  "rastreabilidade": {
    "regrasAvaliadas": []
  }
}
```

##### Simular maquina

`POST /api/maquina-status/simular`

O endpoint de simulacao deve usar a mesma logica da execucao, mas sempre com `modoSimulacao = true` e sem acionar qualquer componente executor.

### 9. Algoritmo da maquina de status

Fluxo principal:

1. Receber hospital, status atual, acao executada e dados da solicitacao.
2. Validar payload obrigatorio.
3. Buscar regras ativas do hospital.
4. Incluir regras herdadas do processo padrao, quando aplicavel.
5. Filtrar regras por `statusOrigem`.
6. Filtrar regras por `acaoExecutada`.
7. Ordenar regras por `prioridade` crescente.
8. Avaliar condicoes de cada regra.
9. Registrar resultado da avaliacao de cada condicao.
10. Selecionar a primeira regra valida ou todas as regras validas, conforme configuracao.
11. Retornar acoes resultantes da regra.
12. Registrar execucao para auditoria e rastreabilidade.

Pseudocodigo:

```text
executarMaquina(entrada):
  validarEntrada(entrada)

  regras = buscarRegrasAtivas(entrada.hospitalId)
  regras = aplicarHerancaProcessoPadrao(regras, entrada.hospitalId)
  regras = filtrarPorStatusOrigem(regras, entrada.statusAtual)
  regras = filtrarPorAcaoExecutada(regras, entrada.acaoExecutada)
  regras = ordenarPorPrioridade(regras)

  rastreabilidade = []
  regrasValidas = []

  para cada regra em regras:
    resultadoCondicoes = avaliarCondicoes(regra.condicoes, entrada.dadosSolicitacao)
    aplicavel = todasCondicoesAtendidas(resultadoCondicoes)

    rastreabilidade.adicionar({
      regraId: regra.id,
      nome: regra.nome,
      prioridade: regra.prioridade,
      aplicavel: aplicavel,
      condicoes: resultadoCondicoes
    })

    se aplicavel:
      regrasValidas.adicionar(regra)

      se regra.modoAvaliacao == PRIMEIRA_REGRA_VALIDA:
        interromper avaliacao

  se regrasValidas estiver vazia:
    registrarExecucaoSemRegra(entrada, rastreabilidade)
    retornar SEM_REGRA_APLICAVEL

  acoes = montarAcoesRetornadas(regrasValidas)
  registrarExecucaoComRegra(entrada, regrasValidas, acoes, rastreabilidade)
  retornar REGRA_APLICADA
```

### 10. Avaliacao de operadores

| Tipo de campo | Operadores permitidos |
|---|---|
| Texto/lista | IGUAL, DIFERENTE, CONTEM, ESTA_EM_LISTA |
| Numero/valor | IGUAL, DIFERENTE, MAIOR_QUE, MENOR_QUE, MAIOR_OU_IGUAL, MENOR_OU_IGUAL |
| Booleano | IGUAL |
| Data | IGUAL, ANTES_DE, DEPOIS_DE, ENTRE |
| Status | IGUAL, DIFERENTE, ESTA_EM_LISTA |

Regras tecnicas:

- valores nulos devem ser tratados explicitamente;
- condicoes com campo inexistente devem ser consideradas nao atendidas;
- valores monetarios devem ser avaliados como numero decimal;
- datas devem ser normalizadas para timezone definido pela aplicacao;
- comparacoes de texto devem seguir padrao definido pelo produto, preferencialmente case-insensitive para campos de busca e case-sensitive ou normalizado para enums.

### 11. Regras de prioridade

Quando mais de uma regra ativa existir para o mesmo hospital, status de origem e acao executada, a avaliacao deve seguir a prioridade crescente.

A menor prioridade numerica deve ser avaliada primeiro.

Exemplo:

| Prioridade | Regra |
|---:|---|
| 1 | Cirurgia urgente segue para analise pre-autorizacao |
| 2 | Cirurgia eletiva com OPME segue para analise pre-cotacao |
| 3 | Cirurgia eletiva sem OPME segue para analise pre-autorizacao |

Recomendacao: o sistema deve alertar quando houver duas regras ativas com mesmo hospital, status de origem, acao executada e prioridade, pois isso pode gerar ambiguidade operacional.

### 12. Processo padrao Fin-x

O processo padrao permite acelerar a implantacao de novos hospitais por meio de um conjunto base de regras.

Funcionalidades obrigatorias:

- criar modelo padrao;
- versionar modelo padrao;
- copiar modelo para hospital;
- editar regras apos copia;
- ativar ou inativar regras em lote;
- identificar a origem da regra copiada.

Ao copiar um processo padrao para um hospital, as regras devem ser materializadas como regras do hospital. Alteracoes futuras no processo padrao nao devem alterar automaticamente regras ja copiadas, salvo se houver funcionalidade especifica de sincronizacao.

### 13. Interface de cadastro de regras

#### 13.1. Tela de lista

Campos e controles:

- seletor obrigatorio de hospital;
- campo de busca textual;
- filtro por status de origem;
- filtro por status de destino;
- filtro por acao executada;
- filtro por situacao da regra;
- botao Nova Regra;
- lista paginada de regras;
- acao Editar;
- acao Ativar/Inativar;
- acao Ver versoes.

Colunas da lista:

- status de origem;
- acao executada;
- resumo das condicoes;
- resumo das acoes resultantes;
- prioridade;
- situacao;
- versao atual;
- ultima alteracao;
- acoes.

#### 13.2. Tela de criacao/edicao

Blocos:

1. Identificacao da regra
2. Gatilho da regra
3. Condicoes
4. Acoes resultantes
5. Auditoria e versoes

Validacoes principais:

- hospital obrigatorio;
- nome obrigatorio;
- status da regra obrigatorio;
- prioridade obrigatoria e numerica;
- status de origem obrigatorio;
- acao executada obrigatoria;
- ao menos uma acao resultante obrigatoria;
- parametros obrigatorios conforme tipo de acao resultante;
- operadores devem ser compativeis com o tipo do campo selecionado.

### 14. Interface do simulador

Campos de entrada:

- hospital;
- status atual;
- acao executada;
- carater da cirurgia;
- operadora;
- cirurgia particular;
- tem OPME;
- precisa de banco de sangue;
- faturamento de OPME;
- cirurgia e pacote;
- valor do OPME;
- status da autorizacao;
- status da reserva;
- botao Simular.

Resultado da simulacao:

- resultado da execucao;
- regra aplicada;
- versao da regra aplicada;
- motivo da aplicacao;
- acoes retornadas;
- status de destino;
- pendencias que seriam criadas;
- mensagens que seriam enviadas;
- status de autorizacao atualizado;
- status de reserva atualizado;
- regras avaliadas;
- regras descartadas e motivo.

O simulador nao deve executar acoes reais. Ele deve apenas retornar o resultado previsto pela maquina.

### 15. Auditoria

A aplicacao deve registrar eventos de auditoria para:

- criacao de regra;
- alteracao de regra;
- ativacao de regra;
- inativacao de regra;
- restauracao de versao;
- copia de processo padrao para hospital;
- execucao real da maquina;
- execucao simulada da maquina.

Dados minimos de auditoria:

- usuario responsavel;
- data e hora;
- hospital;
- regra afetada;
- versao anterior;
- versao nova;
- payload anterior;
- payload novo;
- regra aplicada;
- condicoes avaliadas;
- acoes retornadas.

### 16. Permissoes

| Perfil | Permissoes |
|---|---|
| Administrador Fin-x | Criar, editar, excluir, ativar, inativar e simular regras de qualquer hospital |
| Consultor de implantacao | Criar, editar e simular regras de hospitais sob sua responsabilidade |
| Produto/Processos | Criar e manter processos padrao |
| Suporte | Consultar regras e executar simulacoes |
| Hospital | Consultar regras proprias, quando autorizado |

Recomendacao: exclusao fisica de regras deve ser evitada. Preferir inativacao com auditoria.

### 17. Criterios de aceite funcionais

#### 17.1. Cadastro de regras

- Dado um usuario autorizado, quando cadastrar uma regra com dados validos, entao a regra deve ser salva com versao 1.
- Dado um usuario autorizado, quando editar uma regra existente, entao uma nova versao deve ser criada.
- Dado uma regra ativa, quando ela for inativada, entao ela nao deve ser considerada pela maquina.
- Dado uma regra com operador incompativel com o campo, quando salvar, entao o sistema deve bloquear o cadastro.
- Dado um hospital selecionado, quando listar regras, entao apenas regras do hospital ou regras herdadas aplicaveis devem ser exibidas.

#### 17.2. Maquina de status

- Dado hospital, status e acao com regra ativa aplicavel, quando executar a maquina, entao as acoes configuradas devem ser retornadas.
- Dado multiplas regras aplicaveis, quando houver prioridades diferentes, entao a regra com menor prioridade numerica deve ser avaliada primeiro.
- Dado nenhuma regra aplicavel, quando executar a maquina, entao o resultado deve ser `SEM_REGRA_APLICAVEL`.
- Dado uma execucao da maquina, quando concluida, entao a execucao deve ser registrada com rastreabilidade.
- Dado uma regra inativa, quando executar a maquina, entao essa regra nao deve ser avaliada como aplicavel.

#### 17.3. Simulador

- Dado um usuario autorizado, quando preencher os dados e clicar em Simular, entao a maquina deve ser executada em modo simulacao.
- Dado uma simulacao com regra aplicavel, quando exibir resultado, entao devem aparecer regra aplicada, acoes retornadas e condicoes atendidas.
- Dado uma simulacao sem regra aplicavel, quando exibir resultado, entao deve aparecer mensagem de ausencia de regra.
- Dado regras descartadas, quando exibir rastreabilidade, entao deve ser apresentado o motivo do descarte.

### 18. Requisitos nao funcionais

- A avaliacao da maquina deve ser deterministica.
- A execucao da maquina deve ter baixa latencia para uso em fluxo operacional.
- Todas as decisoes devem ser rastreaveis.
- A estrutura de condicoes deve permitir expansao para novos campos.
- A estrutura de acoes resultantes deve permitir expansao para novos tipos de acao.
- Regras devem ser versionadas a cada alteracao.
- O motor deve manter separacao clara entre decisao e execucao.
- Payloads devem ser serializaveis em JSON.
- APIs devem validar permissao por perfil e hospital.

### 19. Pontos de atencao para desenvolvimento

- Definir se a maquina aplicara sempre a primeira regra valida ou se cada regra podera configurar o modo de avaliacao.
- Definir estrategia para conflito de prioridades iguais.
- Definir se regras de processo padrao serao herdadas dinamicamente ou copiadas fisicamente para o hospital.
- Definir catalogo oficial de campos condicionais e seus tipos.
- Definir padrao de normalizacao de enums exibidos em tela e persistidos em banco.
- Definir se o historico da solicitacao sera uma acao retornada ou responsabilidade do componente executor.
- Definir politica de restauracao de versoes e impacto sobre versao atual.
- Definir retencao dos logs de execucao da maquina.

### 20. Exemplo de regra padrao

| Status origem | Acao | Condicao | Acao resultante |
|---|---|---|---|
| NOVA_SOLICITACAO_PARTICULAR | AVANCAR | operadora = PARTICULAR | Status: AGUARDANDO_ORCAMENTO |
| REVISAO_CIRURGICA | AVANCAR | caraterCirurgia = URGENTE | Status: ANALISE_PRE_AUTORIZACAO |
| REVISAO_CIRURGICA | AVANCAR | caraterCirurgia = ELETIVA e temOPME = true | Status: ANALISE_PRE_COTACAO |
| REVISAO_CIRURGICA | AVANCAR | caraterCirurgia = ELETIVA e temOPME = false | Status: ANALISE_PRE_AUTORIZACAO |
| ANALISE_PRE_COTACAO | AVANCAR_PRE_COTACAO | temOPME = true | Status: AGUARDANDO_COTACAO |
| AGUARDANDO_COTACAO | AVANCAR_POS_COTACAO | cotacaoRecebida = true | Status: ANALISE_POS_COTACAO |
| ANALISE_POS_COTACAO | AVANCAR_PRE_AUTORIZACAO | cotacaoAprovada = true | Status: ANALISE_PRE_AUTORIZACAO |
| ANALISE_PRE_AUTORIZACAO | AUTORIZAR_CIRURGIA | statusAutorizacao = AUTORIZADA | Status: AGUARDANDO_CONFIRMACAO |
| AGUARDANDO_CONFIRMACAO | AGENDAR_CIRURGIA | statusReservaSala = DATA_CONFIRMADA | Status: CIRURGIA_CONFIRMADA |

### 21. Definicao de pronto

Uma entrega tecnica desta solucao pode ser considerada pronta quando:

- o cadastro de regras permite criar, editar, listar, ativar e inativar regras;
- alteracoes em regras geram versoes;
- a maquina de status avalia regras ativas por hospital, status, acao, condicoes e prioridade;
- a maquina retorna acoes sem executa-las;
- execucoes reais e simuladas sao auditadas;
- o simulador exibe regra aplicada, acoes retornadas e rastreabilidade;
- permissoes por perfil sao respeitadas;
- existem testes automatizados para avaliacao de operadores, prioridade, ausencia de regra e versionamento.
