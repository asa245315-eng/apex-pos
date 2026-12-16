from services.auth_service import AuthService


class AuthController:
    def __init__(self, view):
        self.view = view
        self.auth_service = AuthService()

    def login(self, username, password):
        user_data = self.auth_service.authenticate(username, password)
        if user_data:
            self.view.show_dashboard(user_data)
            return True
        self.view.show_error("Credenciales incorrectas")
        return False

    def logout(self):
        self.view.show_login()
