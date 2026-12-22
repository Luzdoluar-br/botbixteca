# Deploy no Railway

1. Publique o repositório no GitHub.
2. Crie um serviço Railway conectado ao repositório.
3. Adicione Volume e monte em `/data`.
4. Configure `DISCORD_TOKEN` e `DATABASE_PATH=/data/bumpreminder.db`.
5. Configure o bot no Developer Portal e convide-o ao servidor.
6. Verifique os logs de inicialização.

O volume é obrigatório para persistir o SQLite entre deploys.
