# Canvas

`https://pucminas.instructure.com`, API REST em `/api/v1`, com a sessão do navegador guardada em `data/perfil`.

- **Login:** `/login/microsoft/213`. A sessão do Canvas expira logo, mas a da Microsoft dura: em geral volta sem senha. Se pedir duas etapas, é o botão Conectar Canvas.
- **Um navegador por vez:** `data/perfil` não abre em dois processos. Feche a janela antes de atualizar.
- **Leituras em lote:** `Canvas.lote(caminhos)` faz cinco GETs por vez e junta as páginas. 403 e 404 viram `None`; qualquer outra falha interrompe.
- **Não marcar como lido:** mensagens só com `auto_mark_as_read=false`.
- **Fechado para o aluno:** `analytics` (403), `conferences` (404). Páginas, testes ou Arquivos dão 403/404 quando o professor esconde a aba; os arquivos ainda aparecem pelos módulos e páginas.
- `todo`, `upcoming_events` e `calendar_events` respondem, mas vinham vazios em 21/12/2026. `planner/items` e `missing_submissions` tinham dados.
- Há espaço de curso com o nome em branco: usar `course_code` nesse caso.
- Faltas não estão no Canvas; vêm do SGA e aparecem junto das notas, casadas pelo nome da matéria (`notasMaterias`).
- O espaço da coordenação publica grades, ofertas, calendário e a página de matrícula.
- **Arquivos:** só baixam quando a pessoa clica em Materiais (`POST /api/baixar`, `puc/arquivos.py`), para `data/arquivos/<id>/`. O download segue apenas endereços do Canvas e do depósito da Instructure (`inscloudgate.net`), e o cookie nunca vai para o depósito. Até 500 MB, com o tamanho conferido. A cópia guarda a data do Canvas (`updated_at`) como data do arquivo: tamanho diferente ou data mais nova baixa de novo. Disco cheio para o lote.
- **Endereço com `verifier` ou `token`** dá acesso a quem o tiver: não é guardado. Fica só o id do arquivo.
- Na tela Materiais, imagem e vídeo dentro de página viram link: a página é mostrada isolada, sem buscar nada fora.
- **Registro de acesso:** ler página ou fórum pela API não marca como lido nem cumpre requisito de módulo, mas pelo código público do Canvas conta como visita, que o professor pode ver.
