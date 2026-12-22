# Segurança e privacidade

A Caderneta usa a sua senha do SGA e do Canvas. Você tem o direito de saber o que acontece com ela.

## O que fica onde

- **Senha**: em `.env`, na pasta do app, com leitura só para o seu usuário. **Não é criptografada**: quem usar a sua conta neste computador consegue ler. Não use em computador compartilhado.
- **No Docker**, os dois ficam no volume `caderneta`, com as mesmas regras.
- **Dados e sessão do navegador**: em `data/`. A sessão dá acesso à sua conta do Canvas; trate a pasta como a senha.
- Os dois estão fora do git, e um teste confere isso.

## Com quem o app fala

- `sistemas.pucminas.br`, `pucminas.instructure.com` e o login da Microsoft, com a sua conta.
- O depósito de arquivos do Canvas (`inscloudgate.net`), quando você baixa um arquivo. A sessão não é enviada para lá.
- O Google Fonts, de onde a página busca a letra. Vai o pedido da fonte, nenhum dado seu.

Não há servidor do projeto, telemetria nem IA.

## O que protege você

- O servidor atende só `127.0.0.1` e recusa pedidos vindos de outros sites.
- No Docker, a janela de login do Canvas aparece na porta 6080, só para `localhost` e com uma senha sorteada a cada início.
- A página nunca recebe a senha de volta.
- Senha recusada não é reenviada, para não bloquear a conta.
- Avisos e confirmações do SGA são sempre recusados pelo navegador do app.
- Páginas escritas por professores abrem isoladas, sem executar código.

## O que você deve saber

- O app entra nos sistemas como você. Use por sua conta e confira as regras da universidade.
- Ler pelo app não marca mensagem como lida, mas pode contar como visita ao curso, que o professor vê.
- Um erro de leitura pode mostrar número errado. Decida pelo SGA.

## Achou uma falha?

Não abra issue pública. Use [Report a vulnerability](https://github.com/zezit/caderneta/security/advisories/new) no GitHub. É um projeto de uma pessoa: a resposta pode levar alguns dias. Falhas do SGA ou do Canvas devem ir para a PUC Minas ou para a Instructure, não para cá.
