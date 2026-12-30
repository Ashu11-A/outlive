# outlive

Faz backup diário e criptografado das minhas pastas do Linux no Google Drive. É um script em Bash e Python em cima do [restic](https://restic.net) e do [rclone](https://rclone.org), com um agendamento do systemd e um indicador para o GNOME 46.

Comecei o projeto quando o SSD do meu notebook passou a sumir do sistema com o Linux ligado.

![Menu do indicador no GNOME, com o estado, a data e o tamanho do último backup](docs/indicator.png)

## Instalação

Você precisa de `restic`, `rclone`, `python3` e `flock`.

**1. Conecte o Google Drive.** Siga o [passo a passo](docs/google-drive.md) para criar a credencial no Google e o acesso `gdrive` no rclone.

**2. Instale.**

```bash
git clone https://github.com/Ashu11-A/outlive.git
cd outlive
./install.sh
```

O comando instalado se chama `backups` e fica em `~/.local/bin`. Ele é um link para a pasta clonada, então não apague a pasta.

**3. Guarde a senha** de `~/.config/backups/password` fora do computador. Sem ela não dá para abrir o backup.

**4. Escolha o que salvar** em `~/.config/backups`:

- `include.txt`: pastas do backup. Vem com `Documents` e `Pictures`.
- `exclude.txt`: o que fica de fora, como `node_modules`, caches e modelos de IA.
- `keys.txt`: chaves e credenciais, como `.ssh` e arquivos `.env`, enviadas em um snapshot separado.
- `databases.txt`: bancos SQLite que podem estar em uso na hora do backup.

Os arquivos de credenciais são ignorados no backup normal, e o `keys.txt` só os procura em `Documents`. Se eles estiverem em outra pasta, adicione uma linha `scan <pasta>`.

**5. Crie o repositório e faça o primeiro backup.**

```bash
backups init
backups run
```

Depois disso ele roda todo dia por volta das 20h. O indicador do GNOME aparece quando você sai da sessão e entra de novo.

## Uso

```bash
backups status        # último backup, tamanho e velocidade
backups run           # faz um backup agora
backups keys          # envia só as chaves e credenciais
backups snapshots     # lista as versões guardadas
backups find <nome>   # procura um arquivo nas versões
backups help          # mostra os outros comandos
```

Os comandos do restic também funcionam, por exemplo `backups check`. São mantidas 7 versões diárias, 4 semanais e 6 mensais.

## Restaurar

```bash
# uma pasta
backups restore latest --tag auto --target ~/restaurado --include ~/Documents/projeto

# chaves e credenciais
backups restore latest --tag chaves --target ~/restaurado
```

Os arquivos saem com o caminho completo, por exemplo `~/restaurado/home/usuario/Documents/projeto`.

Em outro computador:

1. Configure o remote `gdrive` com o mesmo ID e a mesma chave secreta. Com o escopo `drive.file`, outro cliente OAuth não enxerga os arquivos do backup.
2. Rode `./install.sh --no-timer`, que instala sem ligar o agendamento.
3. Troque o conteúdo de `~/.config/backups/password` pela senha antiga.
4. Restaure com os comandos acima. Se o nome de usuário mudou, use no `--include` o caminho do computador antigo.
5. Rode `./install.sh` para ligar o agendamento.
