# Sistema de Transferência e Doação entre Lojas

Aplicação web desenvolvida em Python com Flask e MySQL para gerenciar solicitações de transferência e doação entre lojas.

O sistema permite que usuários consultem lojas, criem solicitações de transferência, visualizem solicitações de doação e registrem DANFEs relacionadas aos serviços.

## Tecnologias

- Python
- Flask
- Flask-MySQLdb
- MySQL
- HTML templates do Flask

## Funcionalidades

- Login de usuários.
- Cadastro ou alteração de senha.
- Visualização do dashboard.
- Consulta de outras lojas.
- Criação de solicitações de transferência.
- Consulta de solicitações recebidas.
- Visualização de serviços de doação.
- Confirmação de solicitações.
- Registro de DANFEs e valores.
- Atualização do status do serviço após o registro das DANFEs.

## Estrutura do projeto

O exemplo concentra a aplicação em um único arquivo Python:

```text
.
├── app.py
├── templates/
│   ├── login.html
│   ├── dashboard.html
│   ├── main.html
│   └── donates.html
└── README.md
```

Os templates devem estar no diretório `templates/`, conforme a convenção do Flask.

## Requisitos

- Python 3.9 ou superior.
- MySQL em execução.
- Banco de dados `db_teste` criado e configurado.
- Tabelas utilizadas pela aplicação disponíveis no banco.

## Instalação

Clone o repositório ou copie os arquivos do projeto para um diretório local.

Crie e ative um ambiente virtual:

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux ou macOS:

```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install Flask Flask-MySQLdb
```

## Configuração do banco de dados

A configuração de conexão está no início de `app.py`:

```python
app.config.update(
    MYSQL_HOST="127.0.0.1",
    MYSQL_USER="root",
    MYSQL_PASSWORD="",
    MYSQL_DB="db_teste",
)
```

Ajuste os valores para corresponder à configuração do MySQL do seu ambiente.

A aplicação espera encontrar, entre outras, as tabelas:

- `auth_user`
- `store`
- `service`
- `danfe`

O exemplo utiliza colunas acessadas por posição em algumas consultas. Portanto, a estrutura e a ordem das colunas precisam corresponder ao banco de dados esperado pelo código original.

## Executando a aplicação

Com o ambiente virtual ativo e o MySQL configurado, execute:

```bash
python app.py
```

Por padrão, o Flask inicia o servidor de desenvolvimento em:

```text
http://127.0.0.1:5000
```

## Principais rotas

| Método | Rota | Descrição |
|---|---|---|
| GET | `/login` | Exibe a tela de login |
| POST | `/sing_in` | Processa o login |
| GET | `/register_password/<id_user>` | Exibe a tela de cadastro de senha |
| POST | `/register` | Registra a nova senha |
| GET | `/dashboard/<id_user>` | Exibe o dashboard |
| GET | `/request/<user_id>` | Exibe solicitações e lojas |
| GET | `/list-donates/<user_id>` | Lista serviços de doação |
| GET | `/donate/<user_id>/<service_id>` | Exibe os dados de uma doação |
| GET | `/create-request-service/<user_id>` | Cria uma solicitação |
| GET | `/check-donate-service/<user_id>` | Verifica solicitações de doação |
| POST | `/confirm-request-service` | Confirma uma solicitação |
| POST | `/save-danfes/<user_id>/<service_id>` | Registra DANFEs |

## Organização interna

Embora esteja em um único arquivo, o código separa as responsabilidades em três partes:

- **Controllers:** recebem as requisições HTTP, coletam os parâmetros e direcionam a execução.
- **Services:** concentram as operações e regras relacionadas a usuários, lojas e transferências.
- **Database:** centraliza a execução das consultas e o controle de transações.

## Observações

Este projeto é um exemplo de aplicação Flask com integração MySQL e separação básica de responsabilidades.

A configuração apresentada é voltada a ambiente de desenvolvimento. Antes de utilizar a aplicação em produção, revise as configurações do ambiente, autenticação, autorização, validação de entradas e demais requisitos operacionais.

O código também depende dos templates e do esquema MySQL correspondentes, que não estão incluídos neste exemplo.
