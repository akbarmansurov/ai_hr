from src.user.auth.permissions.enum import Permission
from src.user.enums import UserRole

ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    # Admin - full system access for user-related functions
    UserRole.ADMIN: {
        # Dashboard permissions
        Permission.VIEW_DASHBOARD,
        Permission.EDIT_DASHBOARD,
        # User profile permissions
        Permission.VIEW_PROFILE,
        Permission.EDIT_PROFILE,
        # User management permissions
        Permission.VIEW_USERS,
        Permission.CREATE_USER,
        Permission.EDIT_USER,
        Permission.DELETE_USER,
        # Settings permissions
        Permission.VIEW_SETTINGS,
        Permission.EDIT_SETTINGS,
        # System permissions
        Permission.VIEW_LOGS,
        Permission.MANAGE_BACKUPS,
        # Categories
        Permission.CREATE_CATEGORY,
        Permission.VIEW_CATEGORY,
        Permission.EDIT_CATEGORY,
        # Questions
        Permission.CREATE_QUESTION,
        Permission.VIEW_QUESTION,
        Permission.EDIT_QUESTION,
        Permission.DELETE_QUESTION,
        # Exams
        Permission.CREATE_EXAM,
        Permission.VIEW_EXAM,
        Permission.DELETE_EXAM,
        # Attempts
        Permission.CREATE_ATTEMPT,
        Permission.VIEW_ATTEMPT,
        Permission.VIEW_REPORT,
        # Settings
        Permission.VIEW_SETTINGS,
        Permission.EDIT_SETTINGS,
        # System
        Permission.VIEW_LOGS,
        Permission.MANAGE_BACKUPS,
    },
    # Editor - can create and edit content but cannot manage users or system settings
    UserRole.HR: {
        # Dashboard
        Permission.VIEW_DASHBOARD,
        # Profile
        Permission.VIEW_PROFILE,
        Permission.EDIT_PROFILE,
        # Categories
        Permission.CREATE_CATEGORY,
        Permission.VIEW_CATEGORY,
        Permission.EDIT_CATEGORY,
        # Questions
        Permission.CREATE_QUESTION,
        Permission.VIEW_QUESTION,
        Permission.EDIT_QUESTION,
        Permission.DELETE_QUESTION,
        # Exams
        Permission.CREATE_EXAM,
        Permission.VIEW_EXAM,
        Permission.DELETE_EXAM,
        # Attempts
        Permission.CREATE_ATTEMPT,
        Permission.VIEW_ATTEMPT,
        Permission.VIEW_REPORT,
        # Settings
        Permission.VIEW_SETTINGS,
    },
    # Viewer - read-only access to authorized resources
    UserRole.CANDIDATE: {
        Permission.VIEW_PROFILE,
        Permission.START_ATTEMPT,
        Permission.SUBMIT_ANSWER,
        Permission.SUBMIT_ATTEMPT,
    },
}
