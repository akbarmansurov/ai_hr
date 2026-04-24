from enum import StrEnum


class Permission(StrEnum):
    # Dashboard permissions
    VIEW_DASHBOARD = "view_dashboard"
    EDIT_DASHBOARD = "edit_dashboard"

    # User profile permissions
    VIEW_PROFILE = "view_profile"
    EDIT_PROFILE = "edit_profile"

    # User management permissions
    VIEW_USERS = "view_users"
    CREATE_USER = "create_user"
    EDIT_USER = "edit_user"
    DELETE_USER = "delete_user"

    # Settings permissions
    VIEW_SETTINGS = "view_settings"
    EDIT_SETTINGS = "edit_settings"

    # System permissions
    VIEW_LOGS = "view_logs"
    MANAGE_BACKUPS = "manage_backups"

    # Question category permissions
    CREATE_CATEGORY = "create_category"
    VIEW_CATEGORY = "view_category"
    EDIT_CATEGORY = "edit_category"

    # Question permissions
    CREATE_QUESTION = "create_question"
    VIEW_QUESTION = "view_question"
    EDIT_QUESTION = "edit_question"
    DELETE_QUESTION = "delete_question"

    # Exam permissions
    CREATE_EXAM = "create_exam"
    VIEW_EXAM = "view_exam"
    DELETE_EXAM = "delete_exam"

    # Attempt permissions
    CREATE_ATTEMPT = "create_attempt"
    VIEW_ATTEMPT = "view_attempt"
    START_ATTEMPT = "start_attempt"
    SUBMIT_ANSWER = "submit_answer"
    SUBMIT_ATTEMPT = "submit_attempt"
    VIEW_REPORT = "view_report"
