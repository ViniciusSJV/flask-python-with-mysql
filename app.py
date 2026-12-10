from flask import Flask, jsonify, render_template, request
from flask_mysqldb import MySQL


app = Flask(__name__)

app.config.update(
    MYSQL_HOST="127.0.0.1",
    MYSQL_USER="root",
    MYSQL_PASSWORD="",
    MYSQL_DB="db_teste",
)

mysql = MySQL(app)


# ---------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------

def json_response(data, status=200):
    """Cria uma resposta JSON padronizada."""
    return jsonify(data), status


def address_text(street, number, city, state):
    """Monta o endereço utilizado nas respostas do sistema."""
    return f"{street} {number} - {city}/{state}"


# ---------------------------------------------------------------------
# DATABASE
# ---------------------------------------------------------------------

class Database:
    """
    Gerencia o cursor e a transação da conexão disponibilizada pelo
    Flask-MySQLdb para a requisição atual.
    """

    def __init__(self):
        self.connection = mysql.connection
        self.cursor = self.connection.cursor()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            if exc_type is None:
                self.connection.commit()
            else:
                self.connection.rollback()
        finally:
            self.cursor.close()

        # Não suprime a exceção original.
        return False

    def execute(self, sql, params=None):
        self.cursor.execute(sql, params or ())

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()


# ---------------------------------------------------------------------
# USER SERVICE
# ---------------------------------------------------------------------

class UserService:

    @staticmethod
    def try_login_user(name, password):
        with Database() as db:
            db.execute(
                """
                SELECT *
                FROM auth_user
                WHERE username = %s AND password = %s
                """,
                (name, password),
            )
            user = db.fetchone()

        if user is None:
            return json_response("Nome ou senha incorretos", 403)

        user_id = str(user[0])
        password_change = user[3]

        if password_change == 0:
            destination = f"/register_password/{user_id}"
        else:
            destination = f"/dashboard/{user_id}"

        return json_response(destination)

    @staticmethod
    def try_register_user(new_password, confirm_password, user_id):
        if new_password != confirm_password:
            return json_response("Senhas nao coincidem", 403)

        with Database() as db:
            db.execute(
                """
                UPDATE auth_user
                SET password = %s, password_change = 1
                WHERE id = %s
                """,
                (new_password, user_id),
            )

        return json_response(f"/dashboard/{user_id}")

    @staticmethod
    def get_name_user(user_id):
        with Database() as db:
            db.execute(
                "SELECT username FROM auth_user WHERE id = %s",
                (user_id,),
            )
            result = db.fetchone()

        return str(result[0]) if result else None

    @staticmethod
    def get_store_user(user_id):
        with Database() as db:
            db.execute(
                "SELECT store_id FROM auth_user WHERE id = %s",
                (user_id,),
            )
            result = db.fetchone()

        return str(result[0]) if result else None

    @staticmethod
    def get_all_manager():
        with Database() as db:
            db.execute("SELECT * FROM auth_user")
            results = db.fetchall()

        return [
            {
                "id": row[0],
                "name": row[2],
                "store_id": row[4],
            }
            for row in results
        ]


# ---------------------------------------------------------------------
# STORE SERVICE
# ---------------------------------------------------------------------

class StoreService:

    @staticmethod
    def get_all_store(user_id):
        store_id = UserService.get_store_user(user_id)

        if store_id is None:
            return []

        with Database() as db:
            db.execute(
                """
                SELECT *
                FROM store
                WHERE store_id != %s
                """,
                (store_id,),
            )
            results = db.fetchall()

        return [
            {
                "id": row[0],
                "name": row[1],
                "end": address_text(row[3], row[9], row[5], row[6]),
                "document": row[2],
            }
            for row in results
        ]


# ---------------------------------------------------------------------
# SERVICE TRANSFER SERVICE
# ---------------------------------------------------------------------

class ServiceTransferService:

    @staticmethod
    def create_request_service(user_id):
        store_id = UserService.get_store_user(user_id)

        if store_id is None:
            return json_response("Usuario nao encontrado", 404)

        with Database() as db:
            db.execute(
                """
                INSERT INTO service (
                    store_id_collect,
                    manager_collect_user_id,
                    status
                )
                VALUES (%s, %s, 'OPEN')
                """,
                (store_id, user_id),
            )

        return json_response(f"/request/{user_id}")

    @staticmethod
    def get_if_user_as_donate_service(user_id):
        store_id = UserService.get_store_user(user_id)

        if store_id is None:
            return json_response("Usuario nao encontrado", 404)

        with Database() as db:
            db.execute(
                """
                SELECT *
                FROM service
                WHERE store_id_delivery = %s
                """,
                (store_id,),
            )
            result = db.fetchone()

        if result is None:
            return json_response("Nenhuma solicitacao encontrada.", 403)

        return json_response(f"/list-donates/{user_id}")

    @staticmethod
    def get_donate_service(service_id):
        with Database() as db:
            db.execute(
                """
                SELECT
                    a.service_id,
                    a.service_type,
                    b.name,
                    b.document,
                    b.street,
                    b.number,
                    b.city,
                    b.state,
                    c.name,
                    c.document,
                    c.street,
                    c.number,
                    c.city,
                    c.state,
                    d.username,
                    e.username
                FROM service AS a
                INNER JOIN store AS b
                    ON a.store_id_delivery = b.store_id
                INNER JOIN store AS c
                    ON a.store_id_collect = c.store_id
                INNER JOIN auth_user AS d
                    ON a.manager_delivery_user_id = d.id
                INNER JOIN auth_user AS e
                    ON a.manager_collect_user_id = e.id
                WHERE a.service_id = %s
                """,
                (service_id,),
            )
            result = db.fetchone()

        if result is None:
            return None

        return {
            "service_id": result[0],
            "service_type": result[1],
            "delivery_name": result[2],
            "delivery_document": result[3],
            "delivery_end": address_text(
                result[4], result[5], result[6], result[7]
            ),
            "collect_name": result[8],
            "collect_codument": result[9],
            "collect_end": address_text(
                result[10], result[11], result[12], result[13]
            ),
            "delivery_manager": result[14],
            "collect_manager": result[15],
        }

    @staticmethod
    def get_all_donate_service_from_store(store_id):
        with Database() as db:
            db.execute(
                """
                SELECT
                    a.service_id,
                    a.service_type,
                    b.name,
                    b.document,
                    b.street,
                    b.number,
                    b.city,
                    b.state,
                    c.name,
                    c.document,
                    c.street,
                    c.number,
                    c.city,
                    c.state,
                    d.username,
                    e.username,
                    a.status
                FROM service AS a
                INNER JOIN store AS b
                    ON a.store_id_delivery = b.store_id
                INNER JOIN store AS c
                    ON a.store_id_collect = c.store_id
                INNER JOIN auth_user AS d
                    ON a.manager_delivery_user_id = d.id
                INNER JOIN auth_user AS e
                    ON a.manager_collect_user_id = e.id
                WHERE a.store_id_delivery = %s
                ORDER BY a.service_id DESC
                """,
                (store_id,),
            )
            service_results = db.fetchall()

            if not service_results:
                return []

            service_ids = [row[0] for row in service_results]
            placeholders = ", ".join(["%s"] * len(service_ids))

            db.execute(
                f"""
                SELECT service_id, danfe_key, value
                FROM danfe
                WHERE service_id IN ({placeholders})
                """,
                tuple(service_ids),
            )
            danfe_results = db.fetchall()

        # Agrupa as DANFEs por serviço, evitando uma consulta por registro.
        danfes_by_service = {}

        for service_id, danfe_key, value in danfe_results:
            danfes_by_service.setdefault(service_id, []).append(
                {
                    "key": danfe_key,
                    "value": value,
                }
            )

        response = []

        for row in service_results:
            response.append(
                {
                    "service_id": row[0],
                    "service_type": row[1],
                    "delivery_name": row[2],
                    "delivery_document": row[3],
                    "delivery_end": address_text(
                        row[4], row[5], row[6], row[7]
                    ),
                    "collect_name": row[8],
                    "collect_codument": row[9],
                    "collect_end": address_text(
                        row[10], row[11], row[12], row[13]
                    ),
                    "delivery_manager": row[14],
                    "collect_manager": row[15],
                    "status": row[16],
                    "danfes": danfes_by_service.get(row[0], []),
                }
            )

        return response

    @staticmethod
    def update_request_service(
        service_id,
        store_id,
        manager_id,
        service_type,
        user_id,
    ):
        with Database() as db:
            db.execute(
                """
                UPDATE service
                SET
                    store_id_delivery = %s,
                    manager_delivery_user_id = %s,
                    service_type = %s
                WHERE service_id = %s
                """,
                (store_id, manager_id, service_type, service_id),
            )

        return json_response(
            {
                "msg": "Solicitacao enviada",
                "goTo": f"/dashboard/{user_id}",
            }
        )

    @staticmethod
    def get_request_service(user_id):
        store_id = UserService.get_store_user(user_id)

        if store_id is None:
            return None

        with Database() as db:
            db.execute(
                """
                SELECT
                    a.*,
                    b.service_type,
                    c.username,
                    b.service_id
                FROM store AS a
                INNER JOIN service AS b
                    ON b.store_id_collect = a.store_id
                INNER JOIN auth_user AS c
                    ON b.manager_collect_user_id = c.id
                WHERE b.store_id_collect = %s
                ORDER BY service_id DESC
                """,
                (store_id,),
            )
            result = db.fetchone()

        if result is None:
            return None

        return {
            "id": result[0],
            "delivery_name": result[1],
            "delivery_end": address_text(
                result[3], result[9], result[5], result[6]
            ),
            "delivery_document": result[2],
            "service_type": result[11],
            "delivery_manager": result[12],
            "service_id": result[13],
        }

    @staticmethod
    def save_danfes(user_id, service_id, danfes, values):
        with Database() as db:
            for danfe, value in zip(danfes, values):
                db.execute(
                    """
                    INSERT INTO danfe (
                        danfe_key,
                        value,
                        service_id,
                        user_id
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (danfe, value, int(service_id), int(user_id)),
                )

            db.execute(
                """
                UPDATE service
                SET status = 'FINISH'
                WHERE service_id = %s
                """,
                (service_id,),
            )

        return json_response(
            {
                "msg": "Danfes salvas",
                "goTo": f"/dashboard/{user_id}",
            }
        )


# ---------------------------------------------------------------------
# CONTROLLERS / ROUTES
# ---------------------------------------------------------------------

@app.route("/login", methods=["GET"])
def login():
    return render_template(
        "login.html",
        showConfirmPassWord=False,
    )


@app.route("/sing_in", methods=["POST"])
def sign_in():
    name = request.form.get("name")
    password = request.form.get("password")

    return UserService.try_login_user(name, password)


@app.route("/register_password/<id_user>", methods=["GET"])
def register_password(id_user):
    return render_template(
        "login.html",
        showConfirmPassWord=True,
        id=id_user,
    )


@app.route("/register", methods=["POST"])
def register():
    new_password = request.form.get("newPassword")
    confirm_password = request.form.get("confirmPassword")
    user_id = request.form.get("idUser")

    return UserService.try_register_user(
        new_password,
        confirm_password,
        user_id,
    )


@app.route("/dashboard/<id_user>", methods=["GET"])
def dashboard(id_user):
    return render_template("dashboard.html", id_user=id_user)


@app.route("/request/<user_id>", methods=["GET"])
def request_service(user_id):
    stores = StoreService.get_all_store(user_id)
    user_name = UserService.get_name_user(user_id)
    managers = UserService.get_all_manager()
    delivery = ServiceTransferService.get_request_service(user_id)

    return render_template(
        "main.html",
        stores=stores,
        user_name=user_name,
        delivery=delivery,
        managers=managers,
        type="request",
        user_id=user_id,
    )


@app.route("/list-donates/<user_id>", methods=["GET"])
def list_donates(user_id):
    store_id = UserService.get_store_user(user_id)
    donates = (
        ServiceTransferService.get_all_donate_service_from_store(store_id)
        if store_id is not None
        else []
    )

    return render_template(
        "donates.html",
        donates=donates,
        user_id=user_id,
    )


@app.route("/donate/<user_id>/<service_id>", methods=["GET"])
def donate_service(user_id, service_id):
    user_name = UserService.get_name_user(user_id)
    delivery = ServiceTransferService.get_donate_service(service_id)

    return render_template(
        "main.html",
        user_name=user_name,
        delivery=delivery,
        type="donate",
        user_id=user_id,
        service_id=service_id,
    )


@app.route("/create-request-service/<user_id>", methods=["GET"])
def create_request_service(user_id):
    return ServiceTransferService.create_request_service(user_id)


@app.route("/check-donate-service/<user_id>", methods=["GET"])
def check_donate_service(user_id):
    return ServiceTransferService.get_if_user_as_donate_service(user_id)


@app.route("/confirm-request-service", methods=["POST"])
def confirm_request_service():
    content = request.get_json() or {}

    return ServiceTransferService.update_request_service(
        content.get("service_id"),
        content.get("store_id"),
        content.get("manager_id"),
        content.get("service_type"),
        content.get("user_id"),
    )


@app.route("/save-danfes/<user_id>/<service_id>", methods=["POST"])
def save_danfes(user_id, service_id):
    danfes = request.form.getlist("danfe")
    values = request.form.getlist("value")

    return ServiceTransferService.save_danfes(
        user_id,
        service_id,
        danfes,
        values,
    )


# ---------------------------------------------------------------------
# APPLICATION
# ---------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
