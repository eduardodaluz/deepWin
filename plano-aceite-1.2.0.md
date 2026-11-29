# Aceite da versão 1.2.0

A 1.2.0 é publicada primeiro como **pré-lançamento**. Ela vira versão final
depois deste aceite, sem trocar os arquivos: basta mudar `"prerelease"` para
`false` em `.github/releases/v1.2.0.json` e disparar `release.yml` de novo.
Se algum item falhar, a correção sai em uma nova versão (1.2.1); os arquivos
publicados nunca são substituídos.

## O que mudou desde a 1.1.0

| Mudança | Risco a cobrir |
| --- | --- |
| Dock separado por área de trabalho | Patch do `TaskManager.qml`, rastreador X11, drop-in com `Wants=` e `QML_XHR_ALLOW_FILE_READ=1`, convivência com a prévia |
| Marcador do pacote do dock no formato 2 | Atualização com a prévia já ativa (marcador formato 1) |
| Quadro Claude extra no painel | Criação e remoção de perfis pela GUI |
| Registro no journal (`-t deepwin`) | Mensagens do painel e do helper; helper sem o módulo de registro |
| Publicador com pré-lançamento | Promoção do mesmo Release a final |

Os demais recursos não mudaram de comportamento; entram só como regressão
rápida após a atualização.

## Ambiente

- VM de aceite em `~/deepwin-vm/` (Deepin 25.2.0, X11, autologin, SSH na
  porta 2222, usuário `deepwin`). Estado preservado do aceite anterior:
  pacote 1.1.0-3 e 9 de 10 recursos ativos, incluindo a prévia do dock.
- **Primeiro bloqueio possível:** a VM tem `dde-shell` 2.0.49; o ajuste por
  área foi escrito e validado na 2.0.61.1 (a prévia ao clicar, na 2.0.52).
  Conferir antes de tudo:

  ```bash
  python3 "${XDG_DATA_HOME:-$HOME/.local/share}/devedu.deepin-configs/runtime/current/gui/dock_preview.py" status --feature workspace
  ```

  Se o QML da 2.0.49 não for compatível, decidir entre atualizar o Deepin da
  VM (o alvo real dos usuários) ou ampliar o patch, o que gera uma 1.2.1.
- Snapshot antes de começar, com a VM desligada:
  `qemu-img snapshot -c pre-1.2.0 ~/deepwin-vm/deepwin-acceptance.qcow2`.
  Restaurar com `qemu-img snapshot -a pre-1.2.0` entre formatos, se preciso.
- Arquivos baixados do pré-lançamento, conferidos com `sha256sum -c`.

## Roteiro

### 1. Atualização do `.deb` com recursos ativos

1. Registrar o estado: `originals.json`, unidades do usuário, drop-in do
   dock, `ls -la` do runtime persistente.
2. `sudo apt install ./devedu.deepin-configs_1.2.0-1_amd64.deb`.
3. Conferir que backups, unidades, flags e wrapper foram preservados e que a
   prévia do dock continua funcionando (marcador antigo reconhecido).
4. Smoke test: `deepwin --check-integrations` com 11 recursos e exit 0.

### 2. Dock separado por área de trabalho

1. Ativar em **Aparência → Dock separado por área de trabalho**; o dock
   recarrega. `systemctl --user is-active deepwin-dock-workspaces.service`.
2. Abrir um app não fixado na área 1 e trocar para a área 2: some do dock.
   Voltar: reaparece.
3. Mover a janela para a área 2 (`xdotool set_desktop_for_window`): aparece
   só no dock da área 2.
4. App fixado com janela só na área 1: continua no dock da área 2.
5. Janela em todas as áreas e app pedindo atenção: aparecem nas duas.
6. Arrastar ícones com um app escondido no meio da lista: a ordem final e a
   ordem gravada em `dockedElements` batem com o que se vê.
7. Desativar só a prévia e depois só o filtro: cada um some sem afetar o
   outro; com os dois desligados, o pacote local e o drop-in são removidos.
8. Reiniciar a sessão: filtro ativo e rastreador no ar após o login.
9. `kill -9` no rastreador: o systemd o reinicia; com ele parado, o dock
   mostra todos os apps.

### 3. Registro no journal

- Cada ação do item 2 aparece em `journalctl --user -t deepwin`, com
  sucesso ou falha.
- Forçar uma falha (por exemplo, um drop-in editado à mão) e conferir a
  linha em `journalctl --user -t deepwin -p err`.
- Início e fim do rastreador registrados.

### 4. Claude extra

- Criar e remover um perfil pelo quadro do painel; conferir o atalho em
  `~/.local/bin` e a preservação de `~/.claude_<nome>` após remover.

### 5. Regressão rápida dos demais recursos

Prévia ao clicar, vírgula na calculadora, Win+Shift+S, colagem Win+V + Enter,
atalhos de área de trabalho e download de paisagens.

### 6. Restauração e remoção

- **Restaurar alterações** com o filtro ativo: drop-in, unidade do
  rastreador e pacote local removidos; dock original carregado.
- `sudo apt remove devedu.deepin-configs` com o filtro ativo: o dock segue
  funcionando pelo runtime persistente; `deepwin-restore dock_workspace`
  desfaz o ajuste.

### 7. Linyaps e portátil

Restaurar o snapshot e repetir os itens 2.1 a 2.3, 3 e 6 com o `.uab`
(o rastreador roda no Python do hospedeiro) e com o portátil.

## Critério para promover

Todos os itens acima sem falha. Registrar os resultados em
`continuidade-desenvolvimento.md`, mudar `"prerelease"` para `false` na
definição e disparar `release.yml`.
