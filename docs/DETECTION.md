# Detecção do DISBOARD

O detector valida o ID do bot (`302050872383242240`) e procura padrões positivos no conteúdo e nos embeds. A lista atual é deliberadamente pequena e conservadora.

Antes de produção:
1. Colete exemplos reais de confirmação positiva e de cooldown/erro.
2. Remova nomes, IDs pessoais e dados privados das fixtures.
3. Adicione cada exemplo como teste.
4. Garanta que mensagens de cooldown nunca sejam reconhecidas.
5. Não use apenas a palavra `bump` como critério.

O Discord Message Content Intent deve estar habilitado no Developer Portal e no código.
