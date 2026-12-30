"""Domain errors for HabitFlow."""


class HabitFlowError(Exception):
    """Base domain error (exit code 1)."""


class ValidationError(HabitFlowError):
    pass


class NotFoundError(HabitFlowError):
    pass


class DuplicateError(HabitFlowError):
    pass


class CorruptDataError(HabitFlowError):
    pass


class ConfirmationRequiredError(HabitFlowError):
    pass
