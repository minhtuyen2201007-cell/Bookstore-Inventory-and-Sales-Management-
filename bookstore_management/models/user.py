class User:
    def __init__(self, user_id, username, password, full_name, role, status=1):
        self.user_id = user_id
        self.username = username
        self.password = password
        self.full_name = full_name
        self.role = role
        self.status = status
