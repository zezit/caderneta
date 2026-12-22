# Como contribuir

Obrigado pelo interesse. Não é preciso programar para ajudar: contar que funcionou (ou não) no seu curso já é muito útil, porque o app só foi testado com um aluno.

## Nunca publique dados pessoais

Issues e pull requests são públicos. Antes de enviar:

- **Nada de `.env` ou de `data/`**, nem um pedaço.
- Em imagens, cubra nome, matrícula, notas, faltas, mensagens e nomes de professores e colegas. Se der, reproduza com `make demo`.
- Amostra de teste é inventada. Trocar o nome e manter os seus números não basta.

## Preparar

```bash
make install   # também liga a conferência das mensagens de commit
make demo      # o app com dados inventados
make test      # precisa do Node.js
```

## As três regras

1. **Só leitura.** Nenhum código confirma, envia, entrega ou aceita nada no SGA ou no Canvas.
2. **Determinístico.** Sem IA e sem palpite: a mesma cópia dá o mesmo resultado. Formato inesperado é erro com mensagem. Veja [determinismo.md](docs/contexto/determinismo.md).
3. **Privado.** Nada sai do computador da pessoa.

Um pull request que quebre uma delas não entra, mesmo que o recurso seja bom.

## Mudar o código

- Para uma tela ou fonte nova, comece por [integracoes.md](docs/contexto/integracoes.md): são quatro arquivos novos e nenhum compartilhado.
- Interface, código e documentação são em português.
- Toda mudança de leitura traz teste. Mudou `web/`? Rode também `make telas` e olhe as imagens.
- Para algo grande, abra uma issue antes, para não perder trabalho.

Commits pequenos, um assunto por vez, até 72 caracteres:

```
✨ feat(canvas): lê avisos
🐛 fix(notas): dispensada não conta como falta de nota
📝 docs: explica o login em duas etapas
```

✨ feat, 🐛 fix, ⚡️ perf, ♻️ refactor, 💄 style, ✅ test, 📝 docs, 🔧 chore.

## Com o Claude Code

O repositório traz `CLAUDE.md`, regras, skills e proteções em `.claude/`. As proteções impedem que o assistente leia seu login e seus dados. Você responde pelo que enviar, tenha escrito ou não.
