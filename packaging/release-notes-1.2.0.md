# DeepWin 1.2.0 (pré-lançamento)

> **Pré-lançamento.** Os arquivos passaram na CI dos três formatos, mas o
> aceite em VM com sessão Deepin completa ainda está em andamento. Depois
> dele, este mesmo Release será marcado como versão final, com os mesmos
> arquivos. Para uso sem risco, prefira a
> [1.1.0](https://github.com/eduardodaluz/deepWin/releases/tag/v1.1.0).

## Novidades

- **Dock separado por área de trabalho** (Aparência): aplicativos não fixados
  aparecem só no dock da área em que têm janelas. Fixados, janelas visíveis
  em todas as áreas e apps pedindo atenção continuam em todas. Requer sessão
  X11 e convive com as miniaturas ao clicar; cada switch é independente.
- **Claude extra no painel**: cria e remove perfis de contas claude.ai
  separadas, cada um com o próprio atalho `claude_<nome>`.
- **Registro no journal**: alterações do painel e eventos do ajuste do dock
  ficam em `journalctl --user -t deepwin` (`-p err` mostra só falhas).
- O portátil passa a incluir o gerenciador `claude-extra`.

## Arquivos

- `devedu.deepin-configs_1.2.0-1_amd64.deb` e seu SHA-256.
- `devedu.deepin-configs_1.2.0.0_x86_64_main.uab` e seu SHA-256.
- `DeepWin-1.2.0-amd64-portable.tar.xz` e seu SHA-256.

Confira com `sha256sum -c NOME-DO-ARQUIVO.sha256`; `SHA256SUMS` reúne os três.

## Instalação

Igual à 1.1.0, trocando os nomes dos arquivos:

```bash
sudo apt install ./devedu.deepin-configs_1.2.0-1_amd64.deb
sudo ll-cli install ./devedu.deepin-configs_1.2.0.0_x86_64_main.uab
tar -xJf DeepWin-1.2.0-amd64-portable.tar.xz && ./DeepWin-1.2.0-amd64-portable/deepwin
```

A atualização a partir da 1.1.0 preserva backups e ajustes ativos. Os
requisitos de cada formato estão nas
[notas da 1.1.0](https://github.com/eduardodaluz/deepWin/blob/v1.1.0/packaging/release-notes-1.1.0.md).

## Validação

- 160 testes Python aprovados.
- Dock por área validado em Deepin 25 com `dde-shell` 2.0.61.1 e X11:
  ocultação ao trocar de área, fixados preservados e reordenação por arraste
  com app oculto.
- CI Debian: [build e verificação aprovados](https://github.com/eduardodaluz/deepWin/actions/runs/46170626570).
- CI Linyaps: [build, smoke tests e exportação aprovados](https://github.com/eduardodaluz/deepWin/actions/runs/46170626572).
- CI portátil: [build e verificação aprovados](https://github.com/eduardodaluz/deepWin/actions/runs/46170626597).
- Os três instaladores vêm do mesmo commit de código
  [`0df34d0`](https://github.com/eduardodaluz/deepWin/commit/0df34d0ddd0abe16c24d89371530e78f57dc64d9).
- Pendente para a versão final: aceite em VM, descrito em
  [plano-aceite-1.2.0.md](https://github.com/eduardodaluz/deepWin/blob/v1.2.0/plano-aceite-1.2.0.md).

Licença MIT.
