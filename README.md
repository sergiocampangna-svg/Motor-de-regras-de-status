# MVP Fin-x - Maquina de Status

Aplicacao Python standalone para demonstrar:

- cadastro de regras de transicao;
- simulacao do processo do hospital;
- funcionamento interno da maquina de status;
- JSON enviado para a maquina;
- JSON retornado pela maquina;
- rastreabilidade das regras avaliadas.

## Como executar

Se o Python estiver configurado no PATH:

```powershell
python app.py
```

Neste ambiente do Codex, tambem foi validado com o Python empacotado:

```powershell
& 'C:\Users\SergioCampangna\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' app.py
```

Depois acesse:

```text
http://127.0.0.1:8000
```

## Observacoes do MVP

- As regras ficam em memoria enquanto o servidor esta rodando.
- Ao reiniciar a aplicacao, as regras voltam para os exemplos padrao.
- O motor decide quais acoes retornar, mas nao executa as acoes.
- A tela de simulacao mostra o payload de entrada, o objeto JSON de saida e a rastreabilidade da avaliacao.
