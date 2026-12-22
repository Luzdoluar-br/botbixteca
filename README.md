# BumpReminder

Bot Discord para detectar confirmações de bump do DISBOARD e enviar um lembrete automático por servidor.

## Configuração já preparada

O projeto está pré-configurado para:

- Servidor (guild): `1574602193124724876`
- Canal em que o bot monitora a confirmação do DISBOARD: `1584770135150039181`
- Canal de envio dos lembretes: `1584770135150039181` (padrão; pode ser alterado por variável)
- Intervalo inicial: 120 minutos
- Serviço: DISBOARD

O bot ignora mensagens de outros servidores e outros canais. Ele só registra mensagens enviadas pelo bot oficial do DISBOARD (`302050872383242240`) no canal de bump configurado.

## Deploy no Railway

1. Crie um projeto Railway e selecione **Deploy from GitHub Repo**.
2. Escolha `Luzdoluar-br/botbixteca` e a branch `main`.
3. Em **Variables**, adicione:
   - `DISCORD_TOKEN` = token do bot do Discord.
   - `DATABASE_PATH` = `/data/bumpreminder.db`.
   - `REMINDER_ROLE_ID` = ID do cargo a mencionar (opcional; deixe vazio se não quiser menção).
4. Em **Volumes**, crie um volume montado em `/data`. Isso é necessário para o banco SQLite persistir entre deploys.
5. Faça o deploy. O comando de inicialização já está configurado como `python main.py`.

As variáveis `TARGET_GUILD_ID`, `BUMP_CHANNEL_ID` e `REMINDER_CHANNEL_ID` já têm valores padrão no código e no `.env.example`; não precisam ser adicionadas no Railway, a menos que queira substituir os IDs.

## Configuração obrigatória no Discord Developer Portal

No aplicativo do bot:

1. Abra **Bot > Privileged Gateway Intents**.
2. Ative **Message Content Intent**.
3. Salve as alterações.

Convide o bot para o servidor informado com os escopos `bot` e `applications.commands`. Permissões mínimas nos canais monitorado e de lembretes:

- View Channel
- Read Message History
- Send Messages
- Embed Links (somente se forem usados embeds)

Não conceda Administrator.

## Como funciona

1. O bot recebe mensagens do DISBOARD no canal configurado.
2. Confere o ID do autor e procura uma confirmação positiva conhecida.
3. Registra o evento no SQLite, ignorando IDs de mensagem duplicados.
4. Agenda o lembrete para 120 minutos depois (ou o intervalo definido em `DEFAULT_INTERVAL_MINUTES`).
5. No horário, publica no canal de lembretes e menciona somente o cargo definido em `REMINDER_ROLE_ID`, se houver.

O bot não executa o comando de bump e não tenta contornar o cooldown do DISBOARD.

## Comandos

- `/config canal`: altera o canal que recebe lembretes.
- `/config intervalo`: altera o intervalo em minutos (15 a 10080).
- `/config cargo`: configura ou remove o cargo mencionado.
- `/config ativar`: ativa ou pausa os lembretes.
- `/config agradecimento`: ativa ou desativa a mensagem de agradecimento após confirmação.
- `/config status`: mostra a configuração.
- `/bump`: publica o painel visual com último bump, próximo lembrete, total e ranking.
- `/bumpinfo status`: mostra o próximo lembrete.
- `/bumpinfo historico`: mostra os últimos eventos.
- `/bumpon`: publica no canal uma mensagem dizendo que o bot está acompanhando e informa o tempo restante até o próximo lembrete.
- `/ajuda`: mostra ajuda.

Os comandos de configuração exigem a permissão Gerenciar servidor ou Administrador. Eles são sincronizados diretamente no servidor configurado.

## Variáveis

| Variável | Obrigatória | Padrão |
|---|---:|---|
| `DISCORD_TOKEN` | Sim | — |
| `DATABASE_PATH` | Não | `/data/bumpreminder.db` |
| `TARGET_GUILD_ID` | Não | `1574602193124724876` |
| `BUMP_CHANNEL_ID` | Não | `1584770135150039181` |
| `REMINDER_CHANNEL_ID` | Não | igual ao canal de bump |
| `REMINDER_ROLE_ID` | Não | sem menção de cargo |
| `DEFAULT_INTERVAL_MINUTES` | Não | `120` |
| `SCHEDULER_POLL_SECONDS` | Não | `15` |
| `LOG_LEVEL` | Não | `INFO` |

## Testes e validação

Instalação local:

```bash
pip install -r requirements-dev.txt
pytest -q
```

O detector utiliza padrões positivos conservadores, incluindo a resposta conhecida `Bump done!`. A redação de mensagens e embeds do DISBOARD pode mudar. Antes de confiar em produção, confira os logs após um bump real e confirme que o evento aparece em `/bump historico`. Mensagens de cooldown/erro não devem ser consideradas sucesso.

## Segurança

- Nunca publique o token nem o arquivo `.env`.
- O `.gitignore` exclui `.env`, bancos SQLite, logs e caches.
- A configuração e o histórico são separados por `guild_id`.
- Menções em massa e menções a usuários são bloqueadas.
- O cargo só é mencionado se estiver configurado explicitamente.

## Limitações

- O canal de monitoramento é definido por `BUMP_CHANNEL_ID`; o comando `/config canal` altera somente o destino dos lembretes.
- Se `REMINDER_ROLE_ID` não for configurado, o bot envia o lembrete no canal, mas não menciona cargo.
- O autor do bump pode não ser identificável em todas as variantes da resposta do DISBOARD.
- Backup automático ainda não está implementado.
- A entrega é feita por uma única instância do bot com SQLite; não execute duas réplicas simultaneamente usando o mesmo banco.

## Licença

MIT — consulte `LICENSE`.


## Identidade visual dos embeds

Os lembretes e as confirmações automáticas utilizam banners próprios da Gawr Gura:
- `assets/bump_reminder.jpg`: banner enviado junto ao lembrete agendado.
- `assets/bump_confirmed.jpg`: banner enviado junto ao agradecimento após a confirmação do DISBOARD.

Os arquivos são anexados diretamente à mensagem do Discord e exibidos no embed. Mantenha a pasta `assets/` no deploy; sem os arquivos, o bot continua enviando as mensagens em texto/embeds sem imagem.
