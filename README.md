# outlive

Faço backup da minha pasta pessoal no Google Drive todo dia, criptografado, com [restic](https://restic.net) e [rclone](https://rclone.org). Este repositório tem o comando que faz isso, o agendamento e um indicador para a barra do GNOME.

Comecei o projeto em 29/12/2026, depois que o SSD do meu notebook passou a sumir do sistema com o Linux ligado. Minha pasta pessoal tinha 288 GB, mas só uma parte pequena não podia ser baixada ou gerada de novo. O primeiro backup leu 11,9 GB em 214 mil arquivos, enviou 6,6 GB e levou 16 minutos.

O projeto se chama outlive, mas o comando é `backups`.

## Uso

```bash
backups                  # mostra todos os comandos
backups run              # faz um backup completo agora
backups status           # mostra o último backup, o tamanho e a velocidade
backups keys             # envia só as chaves e credenciais
backups login            # refaz o login no Google
backups snapshots        # lista as versões guardadas
backups check            # confere a integridade
```

Os outros comandos do `restic` também funcionam por aqui, já com o repositório e a senha configurados.

### Restaurar

```bash
# Uma pasta
backups restore latest --tag auto --target ~/restaurado --include ~/Documents/Projetos

# As chaves
backups restore latest --tag chaves --target ~/restaurado
```

O `restic` recria o caminho completo dentro do destino. A pasta do exemplo volta em `~/restaurado/home/usuario/Documents/Projetos`.

### Restaurar em outro computador

1. Instale `restic` e `rclone`.
2. Rode `rclone config` e crie um acesso ao Google Drive chamado `gdrive`, com escopo `drive.file`. Use o ID e a chave secreta do **mesmo cliente OAuth** que fez o backup, porque com esse escopo outro app não enxerga os arquivos. Os dois ficam no [Google Cloud Console](https://console.cloud.google.com/auth/clients); no meu caso, no projeto `backup-notebook`. Se não der mais para ver a chave secreta, crie outra para o mesmo cliente.
3. Rode o comando abaixo e digite a senha do backup:

```bash
restic -r rclone:gdrive:backup-notebook restore latest --tag auto --target ~/restaurado
```

### Indicador no GNOME

O ícone na barra mostra o estado e a data do último backup, o tamanho no Drive, os dados protegidos e a velocidade média. Durante um backup, a velocidade atual aparece ao lado dele.

| Cor do ícone | Significado |
|---|---|
| normal | último backup concluído |
| amarelo | alguns arquivos não foram lidos, ou não há backup concluído há mais de 48 horas |
| vermelho | o último backup falhou ou foi interrompido |

O `install.sh` já instala o indicador, mas ele só aparece depois que o GNOME reinicia. Encerre a sessão e entre de novo ou, no X11, use Alt+F2, `r`, Enter. Fiz para o GNOME 46.

A velocidade é medida nas conexões do `rclone` e só conta o tempo em que houve envio. Se um backup envia menos de 1 MB, fica valendo a última medida.

## Instalação

```bash
sudo apt install restic rclone
git clone https://github.com/Ashu11-A/outlive.git
cd outlive
./install.sh --no-timer
```

O comando instalado é um link para esta pasta, então não a apague depois.

Em seguida:

1. Configure o Google Drive, como explico na próxima seção.
2. Revise os arquivos em `~/.config/backups`.
3. Crie o repositório no Drive com `backups init`.
4. Faça o primeiro backup com `backups run`.
5. Rode `./install.sh` para ativar o agendamento.

O instalador cria a senha em `~/.config/backups/password`. **Guarde uma cópia fora do computador.** Sem ela, ninguém recupera os arquivos.

## Google Drive

O app padrão do `rclone` é compartilhado por muita gente e, quando tentei usar, o login estava bloqueado por limite de uso (`rate_limit_exceeded`). Resolvi criando um app só meu:

1. Crie um projeto no [Google Cloud](https://console.cloud.google.com/projectcreate) e ative a Google Drive API.
2. Em Google Auth Platform, configure o app com público **Externo**.
3. Em **Clientes**, crie uma credencial do tipo **App para computador** e baixe o JSON.
4. Em **Branding**, preencha a página inicial e a política de privacidade, e autorize o domínio `google.com`.
5. Em **Público-alvo**, clique em **Publicar app**.
6. Rode `rclone config`, crie o acesso `gdrive` com o ID e a chave secreta do JSON, escolha o escopo `drive.file` e faça o login.

Perdi tempo com duas coisas aqui. A primeira foi o modo de teste, em que o login vence em 7 dias. Publicar o app resolve, mas é preciso fazer login de novo depois para receber um acesso sem esse prazo.

A segunda foi o botão de publicar, que só liberou quando usei links de um PDF público no próprio Drive, no formato `https://drive.google.com/file/d/<id>/view`. Links do Google Docs não eram salvos, e o console não dizia por quê.

Com o escopo `drive.file`, o app só acessa os arquivos que ele mesmo criou e não alcança o resto do Drive.

No meu Drive ficaram duas pastas. `backup-notebook` guarda os dados cifrados e não deve ser alterada à mão. `backup-notebook-paginas` guarda o PDF que citei acima.

## Como funciona

Quando roda, o `backups run`:

1. Remove travas antigas do repositório e testa o acesso ao Drive.
2. Procura chaves e credenciais e as envia em uma versão separada, com a etiqueta `chaves`.
3. Copia os bancos SQLite em uso com a API de backup do SQLite, para a cópia não sair corrompida.
4. Envia o que está em `include.txt`, menos o que `exclude.txt` barra, com a etiqueta `auto`.
5. Mantém 7 versões diárias, 4 semanais e 6 mensais. Aos domingos, libera o espaço das versões removidas.

O systemd roda isso todo dia entre 20h00 e 20h10. Se o computador estava desligado, o backup roda quando a sessão for aberta. Se algo falhar, aparece uma notificação na área de trabalho.

### Configuração

A configuração fica em `~/.config/backups`, fora do repositório, porque tem caminhos pessoais e a senha. O instalador cria os arquivos `.txt` a partir dos modelos em `examples/`.

| Arquivo | Conteúdo |
|---|---|
| `include.txt` | o que entra, um caminho completo por linha |
| `exclude.txt` | o que fica de fora, em padrões do `restic` |
| `keys.txt` | onde e como procurar chaves |
| `databases.txt` | bancos SQLite que precisam de cópia segura |
| `password` | senha do backup |
| `dumps/` | cópias dos bancos e das chaves do sistema |

O modelo de [`exclude.txt`](examples/exclude.txt) já ignora dependências, caches, saídas de compilação, modelos de IA e arquivos com senhas ou chaves. Tirei essas regras da lista que uso e deixei de fora as que só servem para as minhas pastas.

O resultado do último backup fica em `~/.local/state/backups/status.json`.

### Arquivos do projeto

| Caminho | Função |
|---|---|
| `bin/backups` | o comando |
| `lib/keys.py` | localiza chaves e credenciais |
| `lib/databases.py` | copia bancos SQLite em uso |
| `lib/status.py` | registra o resultado e mede a velocidade |
| `gadget/` | extensão do GNOME |
| `systemd/` | serviço e agendamento |
| `examples/` | modelos de configuração |
| `install.sh` | instala o comando, o agendamento e o indicador |

## Por que fiz assim

Escolhi o `restic` em vez de uma cópia simples porque ele cifra antes do envio, comprime, não reenvia dados repetidos e guarda versões. Em troca, não dá para abrir os arquivos pelo site do Drive.

Minha pasta `Documents` vai inteira, menos dependências, compilações, modelos de IA e dados pesados que conferi pasta a pasta. Uma pasta nova na raiz da pasta pessoal só entra se eu a colocar em `include.txt`.

As chaves vão separadas para que o backup geral continue barrando segredos. O `backups` procura por nome a cada execução, então chaves novas entram sozinhas, desde que tenham um nome conhecido.

Uso blocos de 32 MB e 8 conexões porque, com 64 MB e 16 conexões, o envio travou em zero. Os blocos menores cabem inteiros em cada parte enviada pelo `rclone` e chegaram a cerca de 70 Mbit/s.

## Chaves do sistema

Wi-Fi, VPN e chaves SSH do servidor pertencem ao root, e o agendamento não atualiza a cópia delas. Quando algo mudar, refaça a cópia à mão:

```bash
umask 077
sudo tar czf - -C / etc/ssh etc/NetworkManager/system-connections etc/openvpn etc/ssl/private etc/crypttab \
	> ~/.config/backups/dumps/chaves-sistema.tar.gz
```

## Limites

- As senhas salvas nos navegadores não entram.
- Uma chave com nome incomum, ou fora das pastas que `keys.txt` manda procurar, pode escapar da busca. Nesse caso, adicione o caminho dela a `keys.txt`.
- O backup não substitui o conserto do SSD.
