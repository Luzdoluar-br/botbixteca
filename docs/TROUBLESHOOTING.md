# Solução de problemas

**Comandos não aparecem:** aguarde a sincronização global ou reinicie após corrigir permissões da aplicação.

**Não detecta bump:** confirme Message Content Intent no Developer Portal, verifique se o bot oficial do DISBOARD está no servidor e compare a mensagem recebida com os padrões documentados em `detectors/disboard.py`.

**Não envia lembrete:** confira canal selecionado, permissões View Channel/Send Messages e logs do Railway.

**Perde dados após deploy:** configure um Volume Railway em `/data` e `DATABASE_PATH=/data/bumpreminder.db`.
