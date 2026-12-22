# BumpReminder

Bot independente para Discord que acompanha confirmações de bump do DISBOARD e envia lembretes por servidor.

## Estado do projeto

Esta é a primeira implementação funcional em desenvolvimento. O detector usa o ID oficial do bot DISBOARD e padrões conservadores de confirmação. **Antes de produção, valide os padrões com exemplos reais de mensagens de sucesso e falha do DISBOARD.** Não trate este detector como universal até concluir essa validação.

## Recursos

- Configuração independente por servidor (multi-tenant).
- `/config canal`, `/config intervalo`, `/config cargo`, `/config ativar`, `/config agradecimento`, `/config status`.
- `/bump status` e `/bump historico`.
- Detecção de confirmação do DISBOARD.
- SQLite com WAL, índices, restrições de duplicidade e agendamento persistente.
- Recuperação de lembretes após reinicialização.
- Menções de cargo controladas por allowlist.
- Testes automatizados.

## Requisitos

- Python 3.12+
- Aplicação/bot criado no Discord Developer Portal.
- Message Content Intent habilitado no portal e no código.
- Permissões: View Channels, Read Message History, Send Messages e Embed Links. O bot não precisa de Administrator.

## Instalação local

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements-dev.txt
copy .env.example .env  # Windows
# cp .env.example .env  # Linux/macOS
```

Preencha `DISCORD_TOKEN` no `.env` e execute `python main.py`.

## Configuração no Discord

1. Convide o bot com os escopos `bot` e `applications.commands`.
2. Ative **Message Content Intent** em Developer Portal > Bot > Privileged Gateway Intents.
3. No servidor, execute `/config canal` e selecione o canal.
4. Execute `/config intervalo` para definir os minutos.
5. Opcionalmente, execute `/config cargo`.
6. Consulte `/config status`.

## Railway

1. Crie um serviço a partir do repositório.
2. Adicione um Volume montado em `/data`.
3. Configure `DISCORD_TOKEN` e `DATABASE_PATH=/data/bumpreminder.db`.
4. O comando de inicialização é `python main.py`.

Sem volume persistente, o banco SQLite pode ser perdido em uma nova implantação.

## Detecção DISBOARD

O bot reconhece apenas mensagens do ID de aplicação `302050872383242240` e exige uma frase positiva conhecida. O conteúdo exato da resposta pode variar. Mantenha fixtures anonimizadas em `tests/fixtures` quando coletar exemplos reais. Não amplie os padrões com base apenas em suposições.

O bot **não executa** `/bump` nem tenta contornar o cooldown do DISBOARD. Ele somente detecta confirmações e lembra os membros.

## Segurança e isolamento

- Toda configuração é indexada por `guild_id`.
- IDs de canal/cargo são escolhidos por opções de slash command no servidor atual.
- Menções `@everyone` e de usuários são bloqueadas.
- O cargo é mencionado apenas quando explicitamente configurado.
- Nunca publique o token ou o arquivo `.env`.

## Limitações conhecidas da primeira versão

- Não há ainda painel único com botões; a configuração é feita por subcomandos `/config`.
- O registro automático depende de validar os padrões de confirmação do DISBOARD em mensagens reais.
- O autor do bump pode não ser identificável em todas as variantes de resposta; o registro do evento continua válido sem atribuição.
- O intervalo configurado é o tempo até o lembrete, não uma alteração no cooldown do DISBOARD.
- Backup automático e comandos de teste/manual serão implementados em uma próxima etapa.

## Desenvolvimento

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Licença

MIT — veja `LICENSE`.
