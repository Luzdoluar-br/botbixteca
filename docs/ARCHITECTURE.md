# Arquitetura

O bot usa uma arquitetura multi-servidor: `guild_id` é a chave de isolamento de toda configuração e de todos os eventos. Comandos, detector, serviços, persistência e scheduler têm responsabilidades separadas.

## Fluxo

Confirmação do DISBOARD -> detector -> serviço de bump -> transação SQLite (histórico + próximo lembrete) -> scheduler -> notificação.

O scheduler consulta o banco periodicamente. Não usa timers em memória como fonte de verdade; por isso consegue recuperar tarefas pendentes depois de reiniciar.

## Decisões

- SQLite em WAL para uma única instância do bot.
- Horários persistidos em UTC ISO-8601.
- IDs de mensagens únicos para idempotência da detecção.
- `AllowedMentions` explícito para impedir menções em massa.
- Nenhuma permissão Administrator necessária.
