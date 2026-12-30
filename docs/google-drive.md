# Configurar o Google Drive

O `rclone` precisa de um cliente OAuth para acessar o Drive. O cliente padrão dele é compartilhado e [está sendo desativado](https://rclone.org/drive/#making-your-own-client-id), então crie um só seu. Fiz este caminho em dezembro de 2026, com o console em português. Os nomes dos botões podem mudar.

Use em todos os passos a conta Google que vai guardar o backup.

## 1. Crie o projeto e ative a API

1. Abra [Novo projeto](https://console.cloud.google.com/projectcreate), dê um nome (usei `backup-notebook`) e clique em **Criar**.
2. Com esse projeto selecionado no topo da página, abra a [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com) e clique em **Ativar**.

## 2. Configure o app

Abra a [Google Auth Platform](https://console.cloud.google.com/auth/overview/create) e preencha as quatro etapas:

1. **Informações do app:** o nome do app e o seu e-mail de suporte.
2. **Público:** **Externo**.
3. **Dados de contato:** o seu e-mail.
4. **Concluir:** aceite a política de dados do usuário e clique em **Criar**.

## 3. Crie a credencial

1. Em [Clientes](https://console.cloud.google.com/auth/clients/create), escolha **App para computador**, dê um nome e clique em **Criar**.
2. Baixe o JSON na mesma janela. O Google [só mostra a chave secreta inteira nesse momento](https://support.google.com/cloud/answer/15549257).

O JSON tem o `client_id` e o `client_secret`. Guarde os dois junto com a senha do backup, porque você vai precisar deles para restaurar em outro computador. Não coloque o arquivo em um repositório.

## 4. Publique o app

Em modo de teste, o login [vence em 7 dias](https://support.google.com/cloud/answer/15549945) e o backup para de funcionar. Para publicar, o Google pede o link de uma página inicial e o de uma política de privacidade. Usei o mesmo PDF nos dois:

1. Escreva um PDF curto que diga o que o app faz, que é de uso pessoal e que ele só acessa os arquivos que criou no Drive.
2. Envie o PDF para o seu Drive e compartilhe com **Qualquer pessoa com o link**.
3. Copie o link e deixe neste formato, sem nada depois de `view`:

	```text
	https://drive.google.com/file/d/<id>/view
	```

4. Em [Branding](https://console.cloud.google.com/auth/branding), adicione `google.com` em domínios autorizados, cole o link nos campos de página inicial e de política de privacidade e salve.
5. Em [Público-alvo](https://console.cloud.google.com/auth/audience), clique em **Publicar app** e confirme.

A documentação do Google pede uma página [em um domínio seu](https://support.google.com/cloud/answer/15549049). O PDF no Drive foi aceito no meu caso, sem pedir verificação do app, mas isso pode mudar.

Se **Publicar app** continuar desativado, confira se o Branding foi salvo. Links do Google Docs não funcionaram para mim: o console não salvava e não dizia o motivo.

## 5. Conecte o rclone

Rode `rclone config` e responda:

| Pergunta | Resposta |
|---|---|
| `n/s/q` | `n` |
| `name` | `gdrive` |
| `Storage` | `drive` |
| `client_id` | o `client_id` do JSON |
| `client_secret` | o `client_secret` do JSON |
| `scope` | `drive.file` |
| `service_account_file` | deixe vazio |
| `Edit advanced config?` | `n` |
| `Use auto config?` ou `Use web browser...` | `y` |

O navegador abre para o login. Escolha a conta e permita o acesso. Se aparecer um aviso de app não verificado, continue, porque o app é seu. De volta ao terminal, responda `n` para Shared Drive e `y` para manter o acesso.

O nome precisa ser `gdrive`, que é o que o `backups` usa. Com o escopo `drive.file`, o `rclone` só enxerga os arquivos criados por esse mesmo cliente.

Para testar:

```bash
rclone lsd gdrive:
```

Se não aparecer erro, a conexão funciona. A lista fica vazia antes do primeiro backup. Volte para a [instalação](../README.md#instalação).

## Problemas comuns

| Problema | O que fazer |
|---|---|
| `rate_limit_exceeded` no login | O `rclone` está com o cliente padrão. Rode `rclone config`, edite o `gdrive` e preencha o `client_id` e o `client_secret`. |
| O login venceu depois de 7 dias | Publique o app e rode `backups login`. O login feito em modo de teste continua com prazo. |
| Perdi a chave secreta | Abra o cliente em [Clientes](https://console.cloud.google.com/auth/clients) e adicione outra chave. Não crie outro cliente, porque ele não enxerga os backups antigos. |
