<img src="app/logo.svg" alt="Logo do Rotula" width="96">

# Rotula: app de rotulagem de dados com Databricks Apps

Um app em Streamlit, hospedado no Databricks Apps, para classificar mensagens de clientes e montar o conjunto de treino de um modelo de texto. Cada clique vira uma linha em uma tabela Delta.

Antes de treinar um classificador, alguém precisa rotular os exemplos. Em planilha, é difícil saber quem classificou o quê e se as pessoas concordam entre si. O app guarda o histórico, mede a concordância e só libera para treino o que teve consenso ou passou por revisão.

As 200 mensagens são fictícias. Os 40 rótulos iniciais são de uma avaliadora também fictícia, `ana.ficticia`, com 6 erros colocados de propósito para que existam divergências.

## O que o app faz

| Aba | Para que serve |
|---|---|
| Rotular | Mostra uma mensagem por vez e grava a categoria escolhida |
| Qualidade dos rótulos | Concordância entre duas pessoas, kappa de Cohen e revisão das divergências |
| Conjunto de treino | Exemplos prontos, com download em CSV |

## Como as pessoas usam

1. Duas pessoas ou mais abrem o app e classificam as mesmas mensagens, sem ver a resposta uma da outra.
2. Quando concordam, a mensagem vai direto para o conjunto de treino.
3. Quando discordam, ela aparece em **Divergências para revisar**, e alguém decide a categoria final.
4. A equipe de ciência de dados baixa o CSV, ou lê as tabelas Delta, e treina o modelo.

As definições de cada categoria ficam em **Como usar**, dentro do app. Se a concordância estiver baixa, o primeiro passo é melhorar essas definições.

## O que a equipe de ciência de dados recebe

| Entrega | Uso |
|---|---|
| Mensagens com categoria final | Treinar e avaliar um classificador de texto |
| Concordância e kappa | Saber se os rótulos são confiáveis antes de treinar |
| Divergências | Encontrar categorias mal definidas ou mensagens ambíguas |
| Histórico de quem rotulou e quando | Auditar e refazer o conjunto de treino |

## Resultado do modelo

O notebook `03_treinar_modelo` treina um classificador simples (TF-IDF com regressão logística) e mede o acerto em 24 mensagens escritas à parte, que nunca entram no treino.

Simulação no computador, com rótulos corretos:

| Exemplos rotulados | Acerto nas 24 mensagens novas |
|---:|---:|
| 40 | 50% (12) |
| 100 | 58% (14) |
| 200 | 62% (15) |

Chutar sempre a mesma categoria acerta 25%. Com só 24 mensagens, cada uma vale 4 pontos percentuais: o teste demonstra o processo e não prova que o modelo serve para uso real.

### Primeira execução no Databricks

| Medida | Resultado |
|---|---:|
| Mensagens rotuladas por duas pessoas (uma fictícia) | 40 |
| Concordância | 30% |
| Kappa de Cohen | 0,07 |
| Divergências, ainda sem revisão | 28 |
| Exemplos que entraram no treino | 12 |
| Acerto nas 24 mensagens novas | 33% (8) |

A rotulagem foi feita com pressa, cerca de 3 segundos por mensagem. O kappa perto de zero mostra que a concordância foi quase a do acaso, sinal para revisar os rótulos antes de usar o modelo. Mesmo entre os 12 exemplos com consenso, 3 estavam errados: duas pessoas podem concordar no erro.

O notebook também classifica o que ninguém rotulou e grava em `previsoes`, da menor para a maior confiança. As primeiras são boas candidatas para rotular em seguida.

## Arquitetura

![O código sai do GitHub para o app Rotula, no Databricks Apps. O app usa o SQL warehouse para ler a tabela mensagens e para ler e gravar na tabela rotulos. Um notebook lê as duas tabelas, treina o modelo e grava a tabela previsoes.](docs/arquitetura.png)

| Parte | O que faz |
|---|---|
| GitHub | Guarda o código que o Databricks publica |
| App Rotula | Mostra as telas em Streamlit, com o login do Databricks |
| SQL warehouse | Executa as consultas do app, com a identidade dele |
| `mensagens` | Textos que precisam de categoria |
| `rotulos` | Histórico de rótulos e decisões, uma linha por clique |
| Notebook de treino | Usa os rótulos confiáveis para treinar e avaliar o modelo |
| `previsoes` | Categoria sugerida para o que ninguém rotulou |

| Decisão | Motivo |
|---|---|
| A tabela de rótulos só recebe linhas novas | Mudar de opinião não apaga o histórico; o app usa a última |
| A sugestão de outra pessoa não aparece ao rotular | Ver a resposta alheia influenciaria a escolha |
| Identidade do app, sem token | Nenhuma senha no repositório |
| Página declarada em português (`iniciar.py`) | Sem isso, o Chrome traduz o texto e muda as mensagens |
| Escrita liberada só na tabela `rotulos` | O app não consegue alterar as mensagens |

## Como rodar no Databricks

Pré-requisito: uma conta no [Databricks Free Edition](https://www.databricks.com/learn/free-edition), sem custo.

### 1. Criar as tabelas

1. Em **Workspace**, clique em **Create > Git folder** e informe o endereço deste repositório.
2. Abra `databricks/01_preparar_tabelas` e clique em **Run all**. A última célula deve mostrar `200 mensagens e 40 rótulos iniciais`.

### 2. Criar o app

1. No seletor de aplicativos, no canto superior direito, abra **Databricks Apps** e clique em **Create app > Create a custom app**.
2. Em **Name app**, dê o nome `rotulagem`.
3. Em **Configure Git repository**, informe o endereço deste repositório, a branch `main` e, em **Source code path**, `app`. Por ser público, ele não precisa de credencial.
4. Em **Configure**, clique em **Add resource > SQL warehouse** e escolha o seu. Mantenha a permissão *Can use* e a chave `sql-warehouse`, que é a usada no `app.yaml`.
5. Clique em **Create app** e espere a máquina ligar, o que leva de 2 a 3 minutos.

### 3. Dar as permissões

1. Abra `databricks/02_dar_permissoes` e execute só a primeira célula de código. Ela cria o campo `id_do_app`.
2. Na página inicial do app, copie o **App ID**. Não use o *OAuth2 App Client ID* da aba Authorization, que é outro valor.
3. No notebook, abra o painel **Parameters** na lateral esquerda, cole o valor e clique em **Run all**.

### 4. Publicar

1. Na página do app, clique em **Deploy** e escolha **From Git**. Se preferir publicar de uma pasta do workspace, informe o caminho da pasta `app`.
2. Quando o status mudar para **Running**, abra o endereço do app.
3. No primeiro acesso, o Databricks pede autorização para o app identificar quem está usando.

### 5. Conferir

```sql
SELECT pessoa, categoria, criado_em
FROM workspace.rotulagem.rotulos
ORDER BY criado_em DESC;
```

O seu rótulo deve estar na primeira linha. A coluna `pessoa` guarda a parte do seu e-mail antes do `@`.

### 6. Treinar o modelo

Depois de rotular as 40 primeiras mensagens e revisar as divergências, abra `databricks/03_treinar_modelo` e clique em **Run all**.

## Rodar no computador

Requer Python 3.11 ou mais novo. No PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r app/requirements.txt pytest scikit-learn==1.9.1
.venv\Scripts\python data/criar_banco_local.py local.db
$env:BANCO_LOCAL = "$PWD\local.db"
cd app
..\.venv\Scripts\python iniciar.py
```

Nesse modo o app usa SQLite no lugar do Databricks. Para treinar com o CSV baixado do app, volte à raiz e rode `.venv\Scripts\python databricks/modelo.py treino.csv`. Para os testes, rode `.venv\Scripts\python -m pytest tests` na raiz.

## O que foi testado

| Parte | Situação |
|---|---|
| Regras, gravação e telas | Testes automáticos e uso no computador, com SQLite |
| Treino e avaliação do modelo | Testes automáticos e notebook simulado no computador |
| Criação das tabelas, permissões e publicação a partir de uma pasta do workspace | Executado no Databricks Free Edition em 28/12/2026 |
| App publicado: login, leitura das tabelas e abertura das telas | Conferido no Databricks em 28/12/2026 |
| Gravação dos rótulos pelo app publicado e notebook de treino | Executado no Databricks em 28/12/2026 |
| Revisão de divergências no app publicado e publicação a partir do GitHub | Ainda não testado no Databricks |

## Limites

- No Free Edition são até 3 apps, e cada um para depois de 24 horas ligado. Basta iniciar de novo.
- O treino roda no notebook, e o app não mostra as previsões.
- As mensagens fictícias seguem modelos de frase parecidos. Mensagens reais variam mais e pedem mais exemplos.
- Qualquer pessoa com acesso ao app pode rotular e revisar.

## Referências

- [Publicar um app](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy)
- [Recursos do app](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/resources)
- [Limites do Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
