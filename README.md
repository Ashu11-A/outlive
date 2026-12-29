# backups

Backup diário e criptografado da pasta pessoal no Google Drive, feito com [restic](https://restic.net) e [rclone](https://rclone.org).

O projeto nasceu em 29/12/2026, depois que o SSD do notebook começou a sumir do sistema com o Linux ligado. A pasta pessoal tinha 288 GB, mas só uma parte pequena não podia ser baixada ou gerada de novo. O primeiro backup leu 11,9 GB em 214 mil arquivos, enviou 6,6 GB e levou 16 minutos.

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

Qualquer outro comando do `restic` também funciona, já com o repositório e a senha configurados.

### Gadget

Um indicador na barra do GNOME mostra o estado do último backup, a data, o tamanho no Drive, os dados protegidos e a velocidade média. Durante um backup, a velocidade atual aparece ao lado do ícone.

| Cor do ícone | Significado |
|---|---|
| normal | último backup concluído |
| amarelo | alguns arquivos não foram lidos, ou não há backup concluído há mais de 48 horas |
| vermelho | o último backup falhou ou foi interrompido |

O `install.sh` instala o gadget. Ele só aparece depois de reiniciar o GNOME: encerre a sessão e entre de novo ou, no X11, use Alt+F2, `r`, Enter. Foi feito para o GNOME 46.

A velocidade é medida nas conexões do `rclone` e considera só o tempo em que houve envio. Backups que enviam menos de 1 MB mantêm a última medida.

### Restaurar

```bash
# Uma pasta
backups restore latest --tag auto --target ~/restaurado --include ~/Documents/Projetos

# As chaves
backups restore latest --tag chaves --target ~/restaurado
```

Os arquivos voltam com o caminho completo dentro do destino, por exemplo `~/restaurado/home/usuario/Documents/Projetos`.

### Restaurar em outro computador

1. Instale `restic` e `rclone`.
2. Rode `rclone config` e crie um acesso ao Google Drive chamado `gdrive`, com escopo `drive.file`. Use o ID e a chave secreta do **mesmo cliente OAuth**: com esse escopo, outro app não enxerga os arquivos do backup. Os dois estão no [Google Cloud Console](https://console.cloud.google.com/auth/clients), no projeto `backup-notebook`. Se a chave secreta não puder mais ser vista, crie outra para o mesmo cliente.
3. Rode o comando abaixo e digite a senha do backup:

```bash
restic -r rclone:gdrive:backup-notebook restore latest --tag auto --target ~/restaurado
```

## Como funciona

A cada execução, `backups run`:

1. Remove travas antigas do repositório e testa o acesso ao Drive.
2. Procura chaves e credenciais e as envia em uma versão separada, com a etiqueta `chaves`.
3. Copia os bancos SQLite em uso com a API de backup do SQLite, para a cópia não sair corrompida.
4. Envia os arquivos de `include.txt`, menos o que `exclude.txt` barra, com a etiqueta `auto`.
5. Mantém 7 versões diárias, 4 semanais e 6 mensais. Aos domingos, libera o espaço das versões removidas.

O systemd roda isso todo dia entre 20h00 e 20h10. Se o computador estava desligado, roda quando a sessão for aberta. Falhas aparecem como notificação na área de trabalho.

### Arquivos

| Caminho | Função |
|---|---|
| `bin/backups` | o comando |
| `lib/keys.py` | localiza chaves e credenciais |
| `lib/databases.py` | copia bancos SQLite em uso |
| `lib/status.py` | registra o resultado e mede a velocidade |
| `gadget/` | extensão do GNOME |
| `systemd/` | serviço e agendamento |
| `examples/` | modelos de configuração |
| `install.sh` | instala o comando e o agendamento |

O resultado do último backup fica em `~/.local/state/backups/status.json`.

A configuração real fica em `~/.config/backups`, fora deste repositório, porque contém caminhos pessoais e a senha:

| Arquivo | Conteúdo |
|---|---|
| `include.txt` | o que entra, um caminho completo por linha |
| `exclude.txt` | o que fica de fora, em padrões do `restic` |
| `keys.txt` | onde e como procurar chaves |
| `databases.txt` | bancos SQLite que precisam de cópia segura |
| `password` | senha do backup |
| `dumps/` | cópias dos bancos e das chaves do sistema |

## Instalação

```bash
sudo apt install restic rclone
./install.sh --no-timer
```

Depois:

1. Configure o Google Drive, como na próxima seção.
2. Revise os arquivos em `~/.config/backups`.
3. Crie o repositório no Drive com `backups init`.
4. Faça o primeiro backup com `backups run`.
5. Rode `./install.sh` para ativar o agendamento.

**Guarde a senha fora do computador.** Sem ela, ninguém recupera os arquivos.

## Google Drive

O app padrão do `rclone` é compartilhado por muita gente e estava com o login bloqueado por limite de uso (`rate_limit_exceeded`). A saída foi criar um app próprio:

1. Crie um projeto no [Google Cloud](https://console.cloud.google.com/projectcreate) e ative a Google Drive API.
2. Em Google Auth Platform, configure o app com público **Externo**.
3. Em **Clientes**, crie uma credencial do tipo **App para computador** e baixe o JSON.
4. Em **Branding**, preencha a página inicial e a política de privacidade, e autorize o domínio `google.com`.
5. Em **Público-alvo**, clique em **Publicar app**.
6. Rode `rclone config`, crie o acesso `gdrive` com o ID e a chave secreta do JSON, escolha o escopo `drive.file` e faça o login.

Dois detalhes custaram tempo:

- **Publicar faz diferença.** Em modo de teste, o login vence em 7 dias. Depois de publicar, é preciso fazer login de novo para receber um acesso sem esse prazo.
- **O formato do link importa.** O botão de publicar só foi liberado com links de um PDF público no próprio Drive, no formato `https://drive.google.com/file/d/<id>/view`. Links do Google Docs não eram salvos, e o console não mostrava o motivo.

O escopo `drive.file` dá acesso só aos arquivos criados pelo app, então o restante do Drive fica fora do alcance dele.

No Drive há duas pastas. `backup-notebook` guarda os dados cifrados e não deve ser alterada à mão. `backup-notebook-paginas` guarda o PDF citado acima.

## Decisões

- **restic em vez de cópia simples:** cifra antes do envio, comprime, não reenvia dados repetidos e guarda versões. Em troca, os arquivos não podem ser abertos pelo site do Drive.
- **Lista do que entra, com exclusões:** `Documents` vai inteira, menos dependências, compilações, modelos de IA e dados pesados conferidos pasta a pasta. Uma pasta nova na raiz da pasta pessoal só entra se for adicionada a `include.txt`.
- **Chaves separadas:** os padrões que barram segredos continuam valendo no backup geral. As chaves são procuradas por nome a cada execução, então as novas entram sozinhas, desde que tenham um nome conhecido.
- **Blocos de 32 MB e 8 conexões:** com blocos de 64 MB e 16 conexões, o envio travou em zero. Blocos menores, que cabem inteiros em cada parte enviada pelo `rclone`, chegaram a cerca de 70 Mbit/s.

## Chaves do sistema

Wi-Fi, VPN e chaves SSH do servidor pertencem ao root e não são atualizadas pelo agendamento. Para refazer a cópia depois de uma mudança:

```bash
umask 077
sudo tar czf - -C / etc/ssh etc/NetworkManager/system-connections etc/openvpn etc/ssl/private etc/crypttab \
	> ~/.config/backups/dumps/chaves-sistema.tar.gz
```

## Limites

- Senhas salvas nos navegadores não entram.
- Uma chave com nome incomum pode escapar da busca. Nesse caso, adicione o caminho dela a `keys.txt`.
- O backup não substitui o conserto do SSD.
